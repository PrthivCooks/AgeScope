#!/bin/sh
# On a QNX 8.0 guest, run in the directory containing the cross-built binaries.
set -eu
if [ "$#" -ne 2 ]; then
    echo "Usage: sh capture.sh probe|run NEW_DIRECTORY" >&2
    exit 2
fi
case "$1" in probe|run) ;; *) echo "Choose probe or run" >&2; exit 2;; esac
case "$(uname -s)/$(uname -r)" in QNX/8.0*) ;; *) echo "QNX 8.0 target required" >&2; exit 2;; esac
mode=$1
out=$2
mkdir "$out"
uname -a > "$out/target.txt"
tracelogger -s 4 -f "$out/capture.kev" > "$out/logger.log" 2>&1 &
logger=$!
trap 'kill -INT "$logger" 2>/dev/null || true' EXIT
sleep 1
kill -0 "$logger" || { cat "$out/logger.log" >&2; exit 1; }
if [ "$mode" = probe ]; then
    ./qnx-probe
else
    ./qnx-age-workload 36 11 7000 "$out/oracle.csv"
fi
wait "$logger"
trap - EXIT
test -s "$out/capture.kev"
echo "Saved $out/capture.kev"
