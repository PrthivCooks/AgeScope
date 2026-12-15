"""Join evidence by stream, request and sample identity. Keep arithmetic in ticks."""
from collections import Counter, defaultdict
from bisect import bisect_left
from math import ceil

from .trace import MAX_REQUESTS, STAGES, TraceError

PHASES = ("Before send", "Handoff", "Service", "Return")
MISSING = "Unknown"


def percentile(values, quantile):
    if not values:
        return None
    ordered = sorted(values)
    return ordered[ceil(quantile * len(ordered)) - 1]


def analyze(capture, budget_us, stream_budgets=None):
    if not 1 <= budget_us <= 10**12:
        raise TraceError("budget must be in 1..1000000000000 microseconds")
    plans, ends, clients = {}, {}, {}
    samples, stages = defaultdict(list), defaultdict(lambda: defaultdict(list))
    publications = defaultdict(list)
    streams = set()
    for mark in capture.marks:
        key = (mark.stream, mark.number)
        streams.add(mark.stream)
        if mark.stage in ("plan", "end"):
            dest = plans if mark.stage == "plan" else ends
            if mark.stream in dest:
                raise TraceError(f"line {mark.line}: duplicate {mark.stage} for stream {mark.stream}")
            dest[mark.stream] = mark
        elif mark.stage == "client":
            if mark.stream in clients:
                raise TraceError(f"line {mark.line}: duplicate client binding")
            clients[mark.stream] = mark
        elif mark.stage == "published":
            publications[key].append(mark)
        elif mark.stage == "sample":
            samples[key].append(mark)
        else:
            stages[key][mark.stage].append(mark)
    if streams != set(plans):
        raise TraceError("stream lacks a plan marker; request coverage is unknown")
    if sum(p.number for p in plans.values()) > MAX_REQUESTS:
        raise TraceError(f"capture exceeds {MAX_REQUESTS} planned requests")
    for stream, request in stages:
        if request > plans[stream].number:
            raise TraceError(f"request {stream}/{request} exceeds its plan")
    issues = []
    for stream, plan in plans.items():
        end = ends.get(stream)
        if end is None:
            issues.append(f"Stream {stream} lacks its closing marker")
        elif end.number != plan.number or end.tick < plan.tick:
            raise TraceError(f"stream {stream} has conflicting plan/end markers")
    for m in capture.marks:
        if m.tick < plans[m.stream].tick or m.stream in ends and m.tick > ends[m.stream].tick:
            raise TraceError(f"line {m.line}: marker outside stream bounds")

    def us(ticks):
        return ticks * 1_000_000 / capture.frequency

    def verdict(ticks, limit):
        return "Stale" if ticks * 1_000_000 > limit * capture.frequency else "Fresh"

    rows = []
    for stream, plan in sorted(plans.items()):
        limit = (stream_budgets or {}).get(stream, budget_us)
        for request in range(1, plan.number + 1):
            observed = stages.get((stream, request), {})
            ids = {m.sample for records in observed.values() for m in records}
            sample_id = next(iter(ids)) if len(ids) == 1 else None
            records = {"sample": samples.get((stream, sample_id), []), **observed}
            extended = list(STAGES)
            publication = publications.get((stream, sample_id))
            if publication:
                records["published"] = publication
                extended.insert(1, "published")
            if "returned" in records:
                extended.insert(-1, "returned")
            evidence = {name: [{"line": m.line, "tick": str(m.tick), "cpu": m.cpu}
                               for m in records.get(name, [])] for name in extended}
            missing = [name for name in STAGES if not records.get(name)]
            duplicate = [name for name in extended if len(records.get(name, [])) > 1]
            notes = []
            if missing:
                notes.append("Missing " + ", ".join(missing))
            if duplicate:
                notes.append("Duplicate " + ", ".join(duplicate))
            if len(ids) > 1:
                notes.append("Conflicting sample IDs")
            ticks = {s: items[0].tick for s, items in records.items() if len(items) == 1}
            ordered = [ticks[s] for s in extended if s in ticks]
            reversed_time = any(b < a for a, b in zip(ordered, ordered[1:]))
            if reversed_time:
                notes.append("Reversed stage times")
            valid = len(ids) == 1 and not duplicate and not reversed_time
            row = dict(stream=stream, request=request, sample=sample_id, age_us=None,
                       rpc_us=None, verdict=MISSING, rpc_verdict=MISSING, phases_us=None,
                       largest_phase=None, evidence=evidence, notes=notes, kernel_context=None)
            if valid and "use" in ticks:
                for origin, duration, status in (("sample", "age_us", "verdict"),
                                                 ("send", "rpc_us", "rpc_verdict")):
                    if origin in ticks:
                        endpoint = ticks.get("returned", ticks["use"]) if origin == "send" else ticks["use"]
                        delta = endpoint - ticks[origin]
                        row[duration], row[status] = us(delta), verdict(delta, limit)
            if valid and not missing:
                delta = [ticks[b] - ticks[a] for a, b in zip(STAGES, STAGES[1:])]
                row["phases_us"] = [us(x) for x in delta]
                row["largest_phase"] = PHASES[delta.index(max(delta))]
            if len(extended) > len(STAGES) and valid:
                row["intervals_us"] = {
                    name: us(ticks[last]-ticks[first])
                    for name,first,last in (("Producer","sample","published"),("Cache","published","send"),
                                            ("IPC call","send","returned"),("Consumer","returned","use"))
                    if first in ticks and last in ticks
                }
            binding = clients.get(stream)
            if (binding and valid and "send" in ticks and "use" in ticks
                    and binding.tick <= ticks["send"]):
                events = capture.threads.get((binding.number, binding.sample), [])
                lo = bisect_left(events, (ticks["send"],))
                hi = bisect_left(events, (ticks.get("returned", ticks["use"]) + 1,))
                row["kernel_context"] = dict(pid=binding.number, tid=binding.sample,
                    binding_line=binding.line, count=hi-lo,
                    events=[dict(state=state, line=line, cpu=cpu, offset_us=us(tick-ticks["send"]))
                            for tick, line, state, cpu in events[lo:min(hi, lo+16)]])
            physical_lines = [records[name][0].line for name in extended if len(records.get(name, [])) == 1]
            if any(b < a for a,b in zip(physical_lines,physical_lines[1:])):
                row["file_order_differs"] = True
            if stream_budgets:
                row["budget_us"] = limit
            rows.append(row)
    counts = Counter(r["verdict"] for r in rows)
    ages = [r["age_us"] for r in rows if r["age_us"] is not None]
    summary = dict(requests=len(rows), fresh=counts["Fresh"], stale=counts["Stale"],
                   unknown=counts[MISSING],
                   hidden=sum(r["verdict"] == "Stale" and r["rpc_verdict"] == "Fresh" for r in rows),
                   incomplete=sum(r["phases_us"] is None for r in rows),
                   p50_us=percentile(ages, 0.5), p99_us=percentile(ages, 0.99),
                   max_us=max(ages, default=None))
    gate = "INCOMPLETE" if issues or summary["incomplete"] else ("BREACH" if counts["Stale"] else "PASS")
    return dict(schema=1, source=capture.source, release=capture.release, frequency=capture.frequency,
                input_sha256=capture.digest, lines=capture.lines, budget_us=budget_us, gate=gate,
                phases=PHASES, issues=issues, summary=summary, rows=rows)
