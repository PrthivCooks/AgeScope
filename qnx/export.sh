#!/bin/sh
# Run inside a licensed SDP 8.0 host environment.
set -eu
if [ "$#" -ne 2 ]; then
    echo "Usage: sh qnx/export.sh INPUT.kev NEW_OUTPUT.txt" >&2
    exit 2
fi
if ! command -v traceprinter >/dev/null 2>&1; then
    echo "traceprinter is unavailable. Source the licensed SDP 8.0 environment first." >&2
    exit 2
fi
if [ ! -r "$1" ] || [ -e "$2" ]; then
    echo "Supply a readable .kev file and a new output path." >&2
    exit 2
fi
temp=$(mktemp "${2}.XXXXXX")
trap 'rm -f "$temp"' EXIT
traceprinter -n -f "$1" -p 'a:0x%016c CPU:%02C %-16Z:%-18z' -o "$temp"
# Linking publishes the fully written file without replacing a concurrent export.
ln "$temp" "$2"
