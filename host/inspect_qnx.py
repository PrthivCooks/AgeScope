"""Inventory kernel evidence in a traceprinter export, including unmarked captures."""
from collections import Counter
import argparse
import json
from pathlib import Path
from .trace import HEADER, THREAD_EVENT


def inspect(path):
    headers, states, clients = {}, Counter(), set()
    for line in path.read_text(errors="replace").splitlines():
        h = HEADER.match(line)
        if h:
            headers[h[1]] = h[2]
        match = THREAD_EVENT.match(line)
        if match:
            states[match[3]] += 1
            clients.add((int(match[4]), int(match[5])))
    if headers.get("TRACE_SYSNAME") != "QNX" or not states:
        raise ValueError("expected QNX metadata and identifiable thread records")
    return dict(release=headers.get("TRACE_SYS_RELEASE"), frequency=int(headers["TRACE_CYCLES_PER_SEC"]),
                states=dict(states), thread_records=states.total(), distinct_threads=len(clients))


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    args=parser.parse_args()
    print(json.dumps(inspect(args.export),indent=2))
