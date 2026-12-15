"""Decode the AgeScope protocol from a QNX SDP 8 trace export or Linux lab log."""
import hashlib
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

FORMAT = "a:0x%016c CPU:%02C %-16Z:%-18z"
EVENT_ID = 731
MAX_REQUESTS = 100_000
HEADER = re.compile(r"^\s*(TRACE_[A-Z_]+)::\s*(.*?)\s*$")
QNX_EVENT = re.compile(
    r'^\s*(?:a:0x|t:0x)([0-9a-fA-F]{1,16})\s+CPU:\s*(\d+)\s+USREVENT\s*:\s*'
    r'EVENT:\s*(0[xX][0-9a-fA-F]+|\d+)\s*,?\s*STR:\s*"([^"]*)"(?:\s*,\s*d0:\s*0x[0-9a-fA-F]+\s+d1:\s*0x[0-9a-fA-F]+)?\s*$'
)
HOST_EVENT = re.compile(r"^ns:(\d+) (AGE1 .*)$")
THREAD_EVENT = re.compile(
    r"^\s*(?:a:0x|t:0x)([0-9a-fA-F]{1,16})\s+CPU:\s*(\d+)\s+THREAD\s*:\s*(TH[A-Z_]+)\s+"
    r"pid:\s*(\d+)\s*,?\s*tid:\s*(\d+)\b"
)
STAGES = ("sample", "send", "receive", "reply", "use")
FIXTURE = "# AGESCOPE SYNTHETIC FIXTURE"
HOST = "# AGESCOPE LINUX MEASURED v1"
LOSS = "# AGESCOPE DERIVED: deliberate marker loss"


class TraceError(ValueError):
    """The input cannot support a reliable interpretation."""


@dataclass(frozen=True)
class Mark:
    stage: str
    stream: int
    number: int
    sample: int | None
    tick: int
    line: int
    cpu: int | None


@dataclass
class Capture:
    source: str
    release: str
    frequency: int
    digest: str
    marks: list[Mark]
    lines: int
    threads: dict


def decimal(value, name, upper):
    if not re.fullmatch(r"[0-9]{1,20}", value) or not 1 <= int(value) <= upper:
        raise TraceError(f"{name} must be in 1..{upper}")
    return int(value)


def decode_mark(payload, tick, line, cpu):
    tokens = payload.split()
    if len(tokens) < 2 or tokens[0] != "AGE1":
        raise TraceError("expected AGE1 marker")
    stage = tokens[1]
    if stage in ("plan", "end", "sample", "published"):
        size = 4
    elif stage in (*STAGES[1:], "client", "returned"):
        size = 5
    else:
        raise TraceError(f"unrecognized stage {stage!r}")
    if len(tokens) != size:
        raise TraceError(f"{stage} requires {size - 2} integer fields")
    stream = decimal(tokens[2], "stream", 2**31 - 1)
    upper = 2**31 - 1 if stage == "client" else MAX_REQUESTS
    number = decimal(tokens[3], "count or ID", upper)
    sample = decimal(tokens[4], "sample or thread ID", upper) if size == 5 else None
    return Mark(stage, stream, number, sample, tick, line, cpu)


def read_capture(path):
    marks, headers = [], {}
    digest = hashlib.sha256()
    host = fixture = loss = False
    lines = 0
    with Path(path).open("rb") as file:
        for lines, raw in enumerate(file, 1):
            digest.update(raw)
            # Non-project kernel events can contain arbitrary process-name bytes.
            line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
            if lines == 1:
                host, fixture = line == HOST, line == FIXTURE
            if lines > 1 and (line == HOST or line == FIXTURE):
                raise TraceError(f"line {lines}: multiple capture domains")
            if host and HEADER.fullmatch(line):
                raise TraceError(f"line {lines}: QNX metadata inside Linux clock domain")
            if host and line == LOSS:
                loss = True
            try:
                header = HEADER.fullmatch(line)
                if header:
                    key, value = header.groups()
                    if key in headers and headers[key] != value:
                        raise TraceError(f"inconsistent {key}")
                    headers[key] = value
                    continue
                if host:
                    match = HOST_EVENT.fullmatch(line)
                    if not match:
                        if line and not line.startswith("#"):
                            raise TraceError("malformed measured-host record")
                        continue
                    stamp, payload = match.groups()
                    tick, cpu = int(stamp), None
                    if tick > 2**64 - 1:
                        raise TraceError("timestamp exceeds 64 bits")
                else:
                    match = QNX_EVENT.fullmatch(line)
                    if not match:
                        if "AGE1 " in line or line.lstrip().startswith("t:0x") and "USREVENT" in line:
                            raise TraceError(f"invalid marker or cycle width; export with traceprinter -n -p '{FORMAT}'")
                        continue
                    stamp, core, code, payload = match.groups()
                    base = 16 if code.lower().startswith("0x") else 10
                    if int(code, base) != EVENT_ID or not payload.startswith("AGE1 "):
                        continue
                    if len(stamp) != 16 or not line.lstrip().startswith("a:0x"):
                        raise TraceError("AgeScope timing requires the full-width export format")
                    tick, cpu = int(stamp, 16), int(core)
                marks.append(decode_mark(payload, tick, lines, cpu))
            except ValueError as error:
                raise TraceError(f"line {lines}: {error}") from error
    if not marks:
        raise TraceError("no AgeScope markers; check event 731, trace collection and export format")
    if host:
        source = "Linux replay with injected marker loss" if loss else "Measured Linux workload"
        return Capture(source, "Linux", 1_000_000_000,
                       digest.hexdigest(), marks, lines, {})
    release = headers.get("TRACE_SYS_RELEASE", "")
    if headers.get("TRACE_SYSNAME") != "QNX" or not re.fullmatch(r"8\.0(?:[.\-][\w.\-]+)?", release):
        raise TraceError("expected TRACE_SYSNAME:: QNX and a QNX 8.0 release in the export")
    frequency = decimal(headers.get("TRACE_CYCLES_PER_SEC", ""), "TRACE_CYCLES_PER_SEC", 2**63 - 1)
    source = "Synthetic QNX-format fixture" if fixture else "QNX trace export (header-reported)"
    bindings = {(m.number, m.sample) for m in marks if m.stage == "client"}
    threads = defaultdict(list)
    if bindings:
        # CPU buffers may interleave. Collect only bound clients on a second pass.
        second_digest = hashlib.sha256()
        with Path(path).open("rb") as file:
            for n, raw in enumerate(file, 1):
                second_digest.update(raw)
                if b"THREAD" not in raw:
                    continue
                event = THREAD_EVENT.match(raw.decode("ascii", errors="replace"))
                if event:
                    stamp, cpu, state, pid, tid = event.groups()
                    thread = (int(pid), int(tid))
                    if thread in bindings and raw.lstrip().startswith(b"a:0x") and len(stamp) == 16:
                        threads[thread].append((int(stamp, 16), n, state, int(cpu)))
        if digest.digest() != second_digest.digest():
            raise TraceError("input changed during kernel event correlation")
        for events in threads.values():
            events.sort()
    return Capture(source, release, frequency, digest.hexdigest(), marks, lines, threads)
