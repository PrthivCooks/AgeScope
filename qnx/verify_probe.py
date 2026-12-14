"""Verify the single marker after licensed traceprinter conversion."""
import argparse
from pathlib import Path

from host.trace import read_capture, TraceError


def verify(path):
    capture = read_capture(path)
    if capture.release == "Linux" or len(capture.marks) != 1:
        raise TraceError("expected only the probe's single marker")
    marker = capture.marks[0]
    if (marker.stage, marker.stream, marker.number) != ("sample", 1, 1):
        raise TraceError("unexpected probe marker")
    return f"{capture.source} | {capture.frequency} ticks/s | CPU {marker.cpu} | line {marker.line}"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    try:
        print(verify(parser.parse_args().trace))
    except (OSError, TraceError) as error:
        parser.exit(2, f"probe: {error}\n")
