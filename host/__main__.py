import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

from .analysis import analyze
from .trace import read_capture, TraceError


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", delete=False) as temp:
        name = temp.name
        try:
            temp.write(data)
            temp.flush()
            os.replace(name, path)
        finally:
            Path(name).unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(prog="python3 -m host", description="Test a sample-age budget from trace evidence.")
    parser.add_argument("trace", type=Path)
    parser.add_argument("--budget-us", type=int, required=True)
    parser.add_argument("--json", type=Path, help="write all decisions and source line references")
    parser.add_argument("--html", type=Path, help="write a self-contained interactive evidence report")
    parser.add_argument("--gate", action="store_true", help="exit 1 on breach or 3 on incomplete evidence")
    parser.add_argument("--explain", metavar="STREAM/REQUEST", help="print the source lines and timing for one request")
    args = parser.parse_args()
    try:
        paths = [p.resolve() for p in (args.trace, args.json, args.html) if p]
        if len(set(paths)) != len(paths):
            raise TraceError("use distinct paths for input, JSON and HTML")
        result = analyze(read_capture(args.trace), args.budget_us)
        selected = None
        if args.explain is not None:
            for row in result["rows"]:
                if f"{row['stream']}/{row['request']}" == args.explain:
                    selected = row
                    break
            if selected is None:
                raise TraceError(f"unknown request {args.explain!r}; use an existing stream/request pair")
        if args.json:
            save(args.json, json.dumps(result, separators=(",", ":"), allow_nan=False) + "\n")
        if args.html:
            from .report import render
            save(args.html, render(result))
        s = result["summary"]
        print(f"{result['gate']} | {result['source']} | {s['requests']} planned | "
              f"{s['stale']} stale | {s['hidden']} missed by RPC | {s['unknown']} unknown")
        for issue in result["issues"]:
            print(issue, file=sys.stderr)
        if selected is not None:
            def display(value):
                return "unknown" if value is None else f"{value / 1000:.3f} ms"
            print(f"Request {args.explain}   Sample {selected['sample']}   {selected['verdict']}")
            print(f"Age {display(selected['age_us'])}   RPC {display(selected['rpc_us'])}   "
                  f"Budget {display(result['budget_us'])}")
            for phase, duration in zip(result["phases"], selected["phases_us"] or ()):
                print(f"  {phase:12} {display(duration):>12}")
            for stage, entries in selected["evidence"].items():
                lines = ", ".join(str(m["line"]) for m in entries) or "missing"
                print(f"  {stage:12} source line {lines}")
            for note in selected["notes"]:
                print(note)
            context = selected["kernel_context"]
            if context:
                print(f"Bound client PID {context['pid']} TID {context['tid']} | "
                      f"{context['count']} observed thread transitions")
                for event in context["events"]:
                    print(f"  {event['state']:12} +{event['offset_us']:.1f} us  "
                          f"CPU {event['cpu']}  line {event['line']}")
        if args.gate:
            return {"PASS": 0, "BREACH": 1, "INCOMPLETE": 3}[result["gate"]]
        return 0
    except (OSError, TraceError) as error:
        print(f"agescope: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
