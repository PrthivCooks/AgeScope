"""Linux lab: two concurrent streams, in-process queues, burst producers and a pinned CPU load."""
import argparse
import csv
import json
import os
import resource
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from queue import Queue
from statistics import median
from time import monotonic_ns as now

from host.analysis import analyze
from host.trace import HOST, read_capture


def collect(count, instrument):
    marks, oracle = [], []
    def mark(stage, stream, number, sample=None):
        if instrument:
            marks.append((now(), stage, stream, number, sample))
    def producer(s, out):
        for i in range(1,count+1):
            if i % 4 != 0:
                origin = now()
                direct = now()
                sample = i
                mark("sample",s,i)
                if i%9 == 0: time.sleep(.001)
                mark("published",s,i)
            out.put((i,sample,origin,direct))
            if i%6 == 0: time.sleep(.0015)
    def service(s, incoming, done):
        for _ in range(count):
            i,sample = incoming.get()
            mark("receive",s,i,sample)
            if i % 7 == 0: time.sleep(.0008)
            mark("reply",s,i,sample)
            done.put(i)
    def client(s, jobs, incoming, done):
        for _ in range(count):
            i,sample,start,direct=jobs.get()
            sent=now()
            mark("send",s,i,sample)
            incoming.put((i,sample))
            if done.get() != i:
                raise ValueError("unexpected reply")
            returned=now()
            mark("returned",s,i,sample)
            if i%8==0: time.sleep(.001)
            mark("use",s,i,sample)
            direct_age=now()-direct
            oracle.append(dict(stream=s,request=i,sample=sample,age_ns=now()-start,
                               direct_ns=direct_age,rpc_ns=returned-sent))
    for s in (1,2): mark("plan",s,count)
    start=now()
    with ThreadPoolExecutor(max_workers=6) as pool:
        jobs=[]
        for s in (1,2):
            q,requests,replies=Queue(),Queue(),Queue()
            jobs.extend((pool.submit(service,s,requests,replies),pool.submit(client,s,q,requests,replies),
                         pool.submit(producer,s,q)))
        for job in jobs: job.result(timeout=30)
    elapsed=now()-start
    for s in (1,2): mark("end",s,count)
    return marks,oracle,elapsed


def score(expected,observed):
    tp=fp=tn=fn=unknown=0
    for truth,pred in zip(expected,observed,strict=True):
        if pred is None: unknown+=1
        elif pred and truth: tp+=1
        elif pred: fp+=1
        elif truth: fn+=1
        else: tn+=1
    def ratio(a,b): return a/b if b else None
    return dict(tp=tp,fp=fp,tn=tn,fn=fn,unknown=unknown,precision=ratio(tp,tp+fp),
        recall=ratio(tp,sum(expected)),false_alarm_rate=ratio(fp,len(expected)-sum(expected)),
        coverage=1-unknown/len(expected),unknown_rate=unknown/len(expected),
        selective_accuracy=ratio(tp+tn,tp+tn+fp+fn))


def run(out):
    out.mkdir(parents=True,exist_ok=True)
    times, results=[],[]
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    for load in (False,True):
        burner=subprocess.Popen([sys.executable,"-c","while True: pass"]) if load else None
        try:
            for rep in range(3):
                for enabled in ((False,True) if rep%2==0 else (True,False)):
                    marks,oracle,elapsed=collect(36,enabled)
                    times.append(dict(contention=load,rep=rep,markers=enabled,wall_ns=elapsed))
                    if not enabled: continue
                    prefix=out/f"load-{int(load)}-run-{rep}"
                    prefix.with_suffix(".oracle.json").write_text(json.dumps(oracle))
                    for variant in ("clean","loss","duplicate","reordered","clock"):
                        records=list(marks)
                        if variant=="loss": records=[m for m in marks if not(m[1]=="use" and m[3]%7==0)]
                        if variant=="duplicate": records += [m for m in marks if m[1]=="send" and m[3]%7==0]
                        if variant=="reordered": records.reverse()
                        if variant=="clock": records=[(m[0]-10**9,*m[1:]) if m[1]=="receive" and m[3]%7==0 else m for m in marks]
                        path=out/(prefix.name+"-"+variant+".trace")
                        with path.open("w") as f:
                            print(HOST,file=f)
                            print("# Linux controlled queue workload; transformation "+variant,file=f)
                            for tick,stage,s,num,sample in records:
                                print(f"ns:{tick} AGE1 {stage} {s} {num}"+(f" {sample}" if sample else ""),file=f)
                        origins={(s,num):t for t,stage,s,num,_ in records if stage=="sample"}
                        uses={(s,num):(t,sample) for t,stage,s,num,sample in records if stage=="use"}
                        for budget in (1000,5000,10000):
                            start=now()
                            try:
                                rep_rows=analyze(read_capture(path),budget)["rows"]
                            except ValueError:
                                if variant!="clock": raise
                                rep_rows=[]
                            runtime=now()-start
                            full={(r["stream"],r["request"]):r["verdict"] for r in rep_rows}
                            predictions={k:[] for k in ("rpc","direct","endpoint_join","agescope")}
                            expected=[]
                            for o in oracle:
                                k=(o["stream"],o["request"])
                                expected.append(o["age_ns"]>budget*1000)
                                predictions["rpc"].append(o["rpc_ns"]>budget*1000)
                                predictions["direct"].append(o["direct_ns"]>budget*1000)
                                u=uses.get(k)
                                predictions["endpoint_join"].append(None if not u else u[0]-origins[(k[0],u[1])]>budget*1000)
                                v=full.get(k,"Unknown")
                                predictions["agescope"].append(None if v=="Unknown" else v=="Stale")
                            for method,values in predictions.items():
                                results.append(dict(contention=load,rep=rep,variant=variant,budget_us=budget,
                                    method=method,parse_ns=runtime if method=="agescope" else None,**score(expected,values)))
        finally:
            if burner: burner.terminate(); burner.wait()
    (out/"scores.json").write_text(json.dumps(results,indent=1))
    (out/"timing.json").write_text(json.dumps(dict(runs=times,peak_process_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),indent=1))
    print("Wrote",len(results),"method comparisons")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    run(p.parse_args().output)
