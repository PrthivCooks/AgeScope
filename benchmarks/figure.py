"""Plot the original measured observations and paired decisions at the design budget."""
import argparse
import csv
import json
from pathlib import Path


def plot(folder):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    with (folder / "paired.csv").open() as f:
        pairs = list(csv.DictReader(f))
    with (folder / "scores.csv").open() as f:
        scores = list(csv.DictReader(f))
    budget_us = json.loads((folder / "config.json").read_text())["budget_us"]
    fig, (ax, bars) = plt.subplots(1, 2, figsize=(11.1, 4.35), gridspec_kw={"width_ratios": [1.25, 1]})
    fig.subplots_adjust(left=.08, right=.98, top=.80, bottom=.19, wspace=.42)
    fig.suptitle("Freshness at the reply boundary", x=.08, ha="left", fontsize=18, fontweight="bold")
    budget = budget_us / 1000
    for tag, color in zip(("nominal","input backlog","slow service","split delay","sample reuse"),
                          ("#899c9a","#15856d","#d07939","#627cb3","#a64770")):
        points=[r for r in pairs if r["scenario"]==tag]
        ax.scatter([float(r["rpc_us"])/1000 for r in points],
                   [float(r["age_us"])/1000 for r in points],s=13,c=color,label=tag,alpha=.69,linewidths=0)
    ax.axvline(budget, color="#363e41",ls="--",lw=.8)
    ax.axhline(budget, color="#363e41",ls="--",lw=.8)
    ax.set(xlabel="RPC round trip (ms)",ylabel="Sample age at use (ms)")
    ax.set_title("A   Paired request observations",loc="left",fontsize=11)
    ax.legend(fontsize=7,frameon=False,ncol=2,loc="upper right")
    methods=["RPC only","Longest single phase","AgeScope"]
    vals=[]
    for m in methods:
        s=[r for r in scores if r["method"]==m and int(r["budget_us"])==budget_us]
        vals.append(sum(int(r["fn"]) for r in s))
    bars.barh(range(3), vals,color=["#a25f3e","#78958e","#2b675d"],height=.55)
    bars.set(yticks=range(3),yticklabels=["RPC only","Longest phase","AgeScope"],xlabel="Stale requests labeled fresh")
    bars.invert_yaxis()
    bars.set_xlim(0,max(vals+[1])*1.20)
    for i,v in enumerate(vals): bars.text(v+max(vals+[1])*.025,i,str(v),va="center",fontsize=10)
    bars.set_title("B   Misses against the clock oracle",loc="left",fontsize=11)
    for a in (ax,bars):
        a.spines[["top","right"]].set_visible(False)
        a.tick_params(labelsize=8)
        a.grid(axis="x",alpha=.15)
    fig.text(.08,.035,f"Measured Linux workload  ·  {len(pairs)} requests  ·  injected delays  ·  {budget:g} ms freshness budget",fontsize=9)
    fig.savefig(folder / "freshness.png",dpi=190,bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    plot(parser.parse_args().folder)
