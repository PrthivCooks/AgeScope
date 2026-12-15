"""Check a one-stream workload report against separately recorded clock reads."""
import argparse
import csv
import json
from pathlib import Path


def check(report, path):
    with path.open(encoding="ascii", newline="") as f:
        records = list(csv.DictReader(f))
    oracle = {int(r["request"]): r for r in records}
    rows = report["rows"]
    if (len(records) != len(oracle) or len(rows) != len(oracle)
            or {r["request"] for r in rows} != set(oracle) or any(r["stream"] != 1 for r in rows)):
        raise ValueError("expected a single complete request set with unique oracle IDs")
    mismatch, unknown, errors = [], [], []
    for row in rows:
        o = oracle[row["request"]]
        start, sent, used = (int(o[k]) for k in ("sampled_ns", "send_ns", "used_ns"))
        if not start <= sent <= used:
            raise ValueError("nonmonotonic clock reference")
        if row["verdict"] == "Unknown":
            unknown.append(row["request"])
            continue
        expected = "Stale" if used - start > report["budget_us"] * 1000 else "Fresh"
        if row["verdict"] != expected or row["sample"] != int(o["sample"]):
            mismatch.append(row["request"])
        errors.append(abs((used-start)/1000-row["age_us"]))
    return dict(requests=len(rows), disagreements=mismatch, unknown=unknown,
                max_absolute_difference_us=max(errors, default=None))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("decisions", type=Path)
    parser.add_argument("oracle", type=Path)
    args = parser.parse_args()
    try:
        result = check(json.loads(args.decisions.read_text()), args.oracle)
    except (OSError, KeyError, ValueError) as error:
        parser.exit(2, f"oracle: {error}\n")
    print(json.dumps(result, indent=2))
    raise SystemExit(1 if result["disagreements"] or result["unknown"] else 0)
