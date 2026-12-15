"""Recompute submitted counts, fixture digest and example decisions from raw data."""
import csv
import gzip
import hashlib
import json
from pathlib import Path

from host.analysis import analyze
from host.report import render
from host.trace import read_capture
from .run import evaluate, read_oracle

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"


def verify():
    config = json.loads((RESULTS / "config.json").read_text())
    scores = []
    for seed in config["seeds"]:
        capture = read_capture(RESULTS / f"seed-{seed}.trace")
        oracle = read_oracle(RESULTS / f"seed-{seed}.oracle.csv")
        for budget in config["sweep_us"]:
            report = analyze(capture, budget)
            for method in ("RPC only", "Longest single phase", "AgeScope"):
                scores.append(evaluate(oracle, report["rows"], budget, method, seed))
        loss = analyze(read_capture(RESULTS / f"seed-{seed}.loss.trace"), config["budget_us"])
        scores.append(evaluate(oracle, loss["rows"], config["budget_us"], "AgeScope after marker loss", seed))
    with (RESULTS / "scores.csv").open(newline="") as f:
        archived_scores=list(csv.DictReader(f))
    recomputed=[{k:str(v) for k,v in row.items()} for row in scores]
    if recomputed != archived_scores:
        raise ValueError("archived score table differs from recomputation")
    first = analyze(read_capture(RESULTS / "seed-11.trace"), config["budget_us"])
    archived = json.loads((RESULTS / "decisions.json").read_text())
    if json.loads(json.dumps(first)) != archived or (RESULTS / "report.html").read_text() != render(first):
        raise ValueError("report differs from the archived input")
    if (ROOT/"host/report.html").read_bytes() != (RESULTS/"report.html").read_bytes():
        raise ValueError("direct report entry differs from measured report")
    fixture = analyze(read_capture(ROOT/"examples/client-states.fixture.txt"), config["budget_us"])
    if (RESULTS/"qnx-fixture.html").read_text() != render(fixture):
        raise ValueError("QNX fixture report differs from input")
    stress = json.loads((RESULTS/"stress.json").read_text())
    with gzip.open(RESULTS/"stress.trace.gz","rb") as f:
        digest=hashlib.sha256(f.read()).hexdigest()
    if digest != stress["sha256"]:
        raise ValueError("stress trace digest mismatch")
    print(f"Recomputed {len(scores)} paired method/seed/budget records; both HTML reports, JSON and stress digest match.")


if __name__ == "__main__":
    verify()
