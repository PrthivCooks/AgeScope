"""Build and measure a controlled Linux regression; retain the raw records and gate exits."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

from host.analysis import analyze
from host.trace import read_capture

ROOT = Path(__file__).resolve().parents[1]


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    source = (ROOT / "src/workload.c").read_text()
    hook = '        mark("use", seq, sample);'
    if source.count(hook) != 1:
        raise ValueError("consumer hook changed")
    contract = {"streams": {"1": 50000}, "max_increase_us": 2000}
    (out / "contract.json").write_text(json.dumps(contract, indent=2) + "\n")
    for name, code in (("baseline", source), ("candidate", source.replace(hook, "        delay_us(6000);\n" + hook))):
        cfile = out / (name + ".c")
        cfile.write_text(code)
        binary = out / name
        subprocess.run(["cc", "-std=c11", "-O2", "-D_POSIX_C_SOURCE=200809L", "-pthread",
                        "-I", ROOT / "src", cfile, ROOT / "src/linux_transport.c", "-o", binary], check=True)
        trace = out / (name + ".trace")
        with trace.open("w") as stream:
            subprocess.run([binary.resolve(), "2", "11", "100", out / (name + ".csv")], stdout=stream, check=True)
        report = analyze(read_capture(trace), 50000)
        if any(row["verdict"] != "Fresh" for row in report["rows"]):
            raise RuntimeError("absolute precondition failed; inspect timing and host load")
        print(name, [round(row["age_us"], 3) for row in report["rows"]], "us", flush=True)
    lines = (out / "candidate.trace").read_text().splitlines()
    send = next(s for s in lines if " AGE1 send 1 1 " in s)
    # A second send claims a different sample for the same request. Its origin is ambiguous.
    lines.insert(lines.index(send) + 1, send.rsplit(" ", 1)[0] + " 2")
    (out / "ambiguous.trace").write_text("\n".join(lines) + "\n")
    (out / "missing.trace").write_text("\n".join(s for s in lines if " AGE1 use 1 1 " not in s and s != send.rsplit(" ", 1)[0] + " 2") + "\n")
    for candidate, expected in (("baseline", 0), ("candidate", 1), ("ambiguous", 3), ("missing", 3)):
        command = [sys.executable, "-m", "host.regress", out / "baseline.trace", out / (candidate + ".trace"),
                   out / "contract.json", "--json", out / (candidate + ".json"), "--junit", out / (candidate + ".xml")]
        result = subprocess.run(command)
        if result.returncode != expected:
            raise RuntimeError(f"{candidate} expected {expected}, got {result.returncode}")
        print(f"{candidate}: exit {expected}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    run(parser.parse_args().output.resolve())
