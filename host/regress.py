"""Gate matched workload replays against absolute stream budgets and paired age drift."""
import argparse
import json
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

from .__main__ import save
from .analysis import analyze
from .trace import read_capture, TraceError


def limits(config):
    if not isinstance(config, dict) or set(config) != {"streams","max_increase_us"} or not isinstance(config["streams"],dict):
        raise ValueError("contract needs streams and max_increase_us")
    budgets = {}
    for key, value in config["streams"].items():
        stream = int(key)
        if str(stream) != key or stream < 1 or type(value) is not int or not 1 <= value <= 10**12:
            raise ValueError("invalid stream or integer budget")
        budgets[stream] = value
    drift = config["max_increase_us"]
    if not budgets or type(drift) is not int or drift < 0:
        raise ValueError("expected stream budgets and nonnegative integer drift")
    return budgets, drift


def compare(before, after, config):
    budgets, drift = limits(config)
    base, current = [analyze(c, 1, budgets) for c in (before, after)]
    problems = list(base["issues"]) + list(current["issues"])
    def clock_signature(capture):
        # Derived marker-loss replays share their originating Linux clock.
        return capture.release, capture.frequency, capture.source.startswith("Synthetic")
    if clock_signature(before) != clock_signature(after):
        problems.append("Capture sources, releases or clock frequencies differ")
    def indexed(report):
        return {(r["stream"],r["request"]):r for r in report["rows"]}
    old, new = indexed(base), indexed(current)
    if {s for s,_ in old} != set(budgets) or {s for s,_ in new} != set(budgets):
        problems.append("Contract stream set differs from capture")
    cases = []
    for key in sorted(old.keys() | new.keys()):
        a,b = old.get(key),new.get(key)
        reason = []
        delta = None
        if problems or not a or not b or a["sample"] != b["sample"] or a["notes"] or b["notes"]:
            verdict = "UNKNOWN"
            reason = list(problems)
            if not a or not b:
                reason.append("Unmatched request ID")
            elif a["sample"] != b["sample"]:
                reason.append("Sample lineage changed")
            for label,row in (("baseline",a),("current",b)):
                if row: reason.extend(label+" — "+note for note in row["notes"])
        else:
            def ticks(row):
                return int(row["evidence"]["use"][0]["tick"]) - int(row["evidence"]["sample"][0]["tick"])
            diff = ticks(b)-ticks(a)
            delta = diff * 1e6 / after.frequency
            if b["verdict"] == "Stale":
                reason.append("Absolute freshness contract exceeded")
            if diff*1_000_000 > drift*after.frequency:
                reason.append("Paired age increase exceeded")
            verdict = "FAIL" if reason else "PASS"
        cases.append(dict(stream=key[0],request=key[1],sample=b["sample"] if b else None,
                          baseline_age_us=a["age_us"] if a else None,age_us=b["age_us"] if b else None,
                          delta_us=delta,verdict=verdict,reasons=reason,evidence=b["evidence"] if b else {},
                          intervals_us=b.get("intervals_us") if b else None,
                          baseline_evidence=a["evidence"] if a else {},
                          kernel_context=b["kernel_context"] if b else None))
    states={c["verdict"] for c in cases}
    return dict(verdict="UNKNOWN" if problems or "UNKNOWN" in states else "FAIL" if "FAIL" in states else "PASS",
                contract=config,baseline_sha256=before.digest,current_sha256=after.digest,issues=problems,cases=cases)


def junit(result):
    cases=result["cases"]
    suite=ET.Element("testsuite",name="AgeScope",tests=str(len(cases)),
                     errors=str(sum(c["verdict"]=="UNKNOWN" for c in cases)),
                     failures=str(sum(c["verdict"]=="FAIL" for c in cases)))
    for c in cases:
        case=ET.SubElement(suite,"testcase",classname=f"stream.{c['stream']}",name=f"request.{c['request']}")
        if c["verdict"]!="PASS":
            child=ET.SubElement(case,"failure" if c["verdict"]=="FAIL" else "error",message=", ".join(c["reasons"]))
            child.text=json.dumps(c)
    return ET.tostring(suite,encoding="unicode")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("baseline","current","contract"):
        p.add_argument(name,type=Path)
    p.add_argument("--json",type=Path)
    p.add_argument("--junit",type=Path)
    a=p.parse_args()
    try:
        inputs={i.resolve() for i in (a.baseline,a.current,a.contract)}
        outputs=[i.resolve() for i in (a.json,a.junit) if i]
        if inputs.intersection(outputs) or len(outputs)!=len(set(outputs)):
            raise ValueError("outputs must have distinct new destinations from inputs")
        result=compare(read_capture(a.baseline),read_capture(a.current),json.loads(a.contract.read_text()))
        if a.json: save(a.json,json.dumps(result,indent=2)+"\n")
        if a.junit: save(a.junit,junit(result)+"\n")
        print(f"{result['verdict']} | {len(result['cases'])} paired cases")
        return {"PASS":0,"FAIL":1,"UNKNOWN":3}[result["verdict"]]
    except (OSError,ValueError,TypeError,KeyError) as error:
        print(f"agescope: {error}",file=sys.stderr)
        return 2


if __name__=="__main__":
    sys.exit(main())
