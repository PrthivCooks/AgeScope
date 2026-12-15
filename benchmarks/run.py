"""Execute paired baselines on the same trace and separate monotonic oracle."""
import argparse
import csv
import json
import platform
import subprocess
import sys
from pathlib import Path
from time import perf_counter_ns

from host.analysis import analyze, percentile
from host.trace import read_capture, HOST, LOSS

ROOT = Path(__file__).resolve().parents[1]


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def read_oracle(path):
    with path.open(encoding="ascii", newline="") as f:
        return {int(r["request"]): r for r in csv.DictReader(f)}


def drop_records(source, dest, config):
    with source.open() as inp, dest.open("w") as out:
        for line in inp:
            if line.rstrip() == HOST:
                out.write(line)
                out.write(LOSS + "\n")
                continue
            cols = line.split()
            if len(cols) == 6 and cols[1] == "AGE1":
                if cols[2] == "use" and int(cols[4]) % config["drop_use_every"] == 0:
                    continue
                if cols[2] == "receive" and int(cols[4]) % config["drop_receive_every"] == 0:
                    continue
            out.write(line)


def evaluate(oracle, rows, budget, method, seed):
    counts = dict(tp=0, fp=0, tn=0, fn=0, unknown=0, decomposed=0)
    for r in rows:
        o = oracle[r["request"]]
        stale = int(o["used_ns"]) - int(o["sampled_ns"]) > budget * 1000
        if int(o["sample"]) != r["sample"] and r["sample"] is not None:
            raise ValueError("sample identity mismatch")
        if method == "RPC only":
            decision = r["rpc_verdict"]
        elif method == "Longest single phase":
            phases = r["phases_us"]
            decision = "Unknown" if phases is None else ("Stale" if max(phases) > budget else "Fresh")
        else:
            decision = r["verdict"]
        if decision == "Unknown":
            counts["unknown"] += 1
        elif decision == "Stale":
            counts["tp" if stale else "fp"] += 1
        else:
            counts["fn" if stale else "tn"] += 1
        if r["phases_us"] is not None and method != "RPC only":
            counts["decomposed"] += 1
    return dict(seed=seed, method=method, budget_us=budget, **counts)


def run(output, config):
    output.mkdir(parents=True, exist_ok=True)
    summaries, scores, paired = [], [], []
    (output / "config.json").write_text(json.dumps(config, indent=2) + "\n")
    (output / "environment.json").write_text(json.dumps({
        "system": platform.system(), "kernel": platform.release(), "machine": platform.machine(),
        "python": platform.python_version(), "compiler": subprocess.check_output(
            ["cc", "--version"], text=True).splitlines()[0], "transport": "two anonymous pipes, two threads",
        "clock": "CLOCK_MONOTONIC", "target_runs": 0
    }, indent=2) + "\n")
    for seed in config["seeds"]:
        trace = output / f"seed-{seed}.trace"
        oracle_path = output / f"seed-{seed}.oracle.csv"
        with trace.open("wb") as out:
            subprocess.run([ROOT / "build/age-workload", str(config["count"]), str(seed),
                            str(config["fault_us"]), oracle_path], stdout=out, check=True, timeout=180)
        oracle = read_oracle(oracle_path)
        start = perf_counter_ns()
        capture = read_capture(trace)
        report = analyze(capture, config["budget_us"])
        analysis_ns = perf_counter_ns() - start
        if len(oracle) != len(report["rows"]):
            raise ValueError("oracle and trace disagree on request count")
        incomplete = output / f"seed-{seed}.loss.trace"
        drop_records(trace, incomplete, config)
        damaged = analyze(read_capture(incomplete), config["budget_us"])
        errors = []
        for r in report["rows"]:
            o = oracle[r["request"]]
            age_ns = int(o["used_ns"]) - int(o["sampled_ns"])
            error = abs(age_ns / 1000 - r["age_us"])
            errors.append(error)
            paired.append(dict(seed=seed, request=r["request"], sample=r["sample"], scenario=o["scenario"],
                               oracle_age_us=age_ns / 1000, age_us=r["age_us"], rpc_us=r["rpc_us"],
                               **dict(zip(["before_send_us","handoff_us","service_us","return_us"], r["phases_us"]))))
        summaries.append(dict(seed=seed, **report["summary"], parse_analyze_ms=analysis_ns / 1e6,
                              max_oracle_delta_us=max(errors), p99_oracle_delta_us=percentile(errors,.99)))
        for budget in config["sweep_us"]:
            rows = analyze(capture, budget)["rows"]
            for method in ("RPC only", "Longest single phase", "AgeScope"):
                scores.append(evaluate(oracle, rows, budget, method, seed))
        scores.append(evaluate(oracle, damaged["rows"], config["budget_us"], "AgeScope after marker loss", seed))
    write_csv(output / "runs.csv", summaries)
    write_csv(output / "scores.csv", scores)
    write_csv(output / "paired.csv", paired)
    print(f"Saved {len(paired)} measured Linux requests across {len(summaries)} seeds to {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--config", type=Path, default=ROOT / "benchmarks/config.json")
    args = parser.parse_args()
    run(args.output, json.loads(args.config.read_text()))
