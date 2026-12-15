"""Exercise a larger, interleaved QNX-format fixture with a known clock and verdict."""
import argparse
import gzip
import json
from pathlib import Path
import resource
import shutil
from tempfile import TemporaryDirectory
from time import perf_counter

from host.analysis import analyze
from host.trace import read_capture, FIXTURE


def run(count, save_gzip=None):
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "stress.txt"
        with path.open("w") as f:
            f.write(FIXTURE + "\nTRACE_SYSNAME:: QNX\nTRACE_SYS_RELEASE:: 8.0.0\nTRACE_CYCLES_PER_SEC:: 1000000\n")
            def mark(tick, stage, stream, number, sample=""):
                payload = f"AGE1 {stage} {stream} {number}{sample}"
                f.write(f'a:0x{tick:016x} CPU:{stream-1:02} USREVENT:EVENT:731 STR:"{payload}"\n')
            start=2**32-512
            for stream in (1,2):
                mark(start,"plan",stream,count)
            for i in range(1,count+1):
                for stage, offset in zip(("sample","send","receive","reply","use"),(0,5200,5240,5500,5510)):
                    for stream in (1,2):
                        mark(start+i*8000+offset,stage,stream,i,"" if stage=="sample" else f" {i}")
            for stream in (1,2):
                mark(start+(count+1)*8000,"end",stream,count)
        before=perf_counter()
        report=analyze(read_capture(path),5000)
        seconds=perf_counter()-before
        assert report["summary"]["hidden"] == count*2 and report["summary"]["unknown"] == 0
        if save_gzip:
            with path.open("rb") as src, gzip.open(save_gzip,"wb") as dest:
                shutil.copyfileobj(src,dest)
        return dict(source="Synthetic QNX-format stress fixture analyzed on Linux",requests=count*2,
                    input_lines=report["lines"],expected_hidden=count*2,observed_hidden=report["summary"]["hidden"],
                    seconds=seconds,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                    sha256=report["input_sha256"])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--per-stream",type=int,default=5000)
    parser.add_argument("--save-gzip",type=Path,help="retain the exact generated input")
    args=parser.parse_args()
    if not 1 <= args.per_stream <= 50000:
        parser.error("per-stream must be in 1..50000")
    print(json.dumps(run(args.per_stream,args.save_gzip),indent=2))
