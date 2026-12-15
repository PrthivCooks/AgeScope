# AgeScope release audit

## Archived accuracy at a 1 ms budget

The two-stream experiment includes 432 requests across six Linux captures. A stale reference age is greater than 1,000,000 ns. Selective accuracy divides correct decisions by all decided cases. Coverage and unknown rate divide by every planned request.

|Trace condition|TP|TN|FP|FN|Unknown|Selective accuracy|Coverage|Unknown rate|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|Clean|211|220|0|1|0|431/432 (99.77%)|432/432 (100%)|0%|
|Use markers removed|180|191|0|1|60|371/372 (99.73%)|372/432 (86.11%)|60/432 (13.89%)|
|Send markers duplicated|180|191|0|1|60|371/372 (99.73%)|372/432 (86.11%)|60/432 (13.89%)|

The clean false negative occurred under load in run 2, stream 2, request 10, sample 10. Line 117 records acquisition at 113091148862430 ns. Line 166 records use at 113091149862138 ns. Their difference is 999,708 ns, a supported Fresh verdict. The bracketing reference reads yielded 1,000,378 ns, and the direct timestamp estimate was 1,000,028 ns. The trace interval is 670 ns shorter than the reference interval. The code takes the reference start before the acquisition marker and the reference stop after the use marker. That ordering explains why the readings can straddle the threshold. The archive cannot apportion the difference between the two ends. Clean stale recall was 211/212 (99.53%). [Trace](results/concurrency/load-1-run-2-clean.trace) · [Clock reference](results/concurrency/load-1-run-2.oracle.json) · [Collection code](benchmarks/contention.py)

The separate 400-request benchmark at 5 ms had 320 stale requests, 246 missed by the RPC-only baseline, and full agreement between the endpoint-based verdict and the reference. Marker removal left 345 supported ages and 55 unknowns. These are controlled, fault-injected workloads measured on Linux. They establish the behavior on the supplied traces. [Results and limitations](docs/TECHNICAL_REPORT.md)

## Release checks

- Clean extraction ran the C build, all 30 Python tests, Node report-control tests, the 65 archived method/seed/budget comparisons, the five-seed benchmark, the stress experiment, the scientific figure and the two-stream load experiment. Fresh measurements vary with scheduling.
- Two Linux C builds were measured with the same seed and matched sample identities. For requests 1 and 2 the baseline ages were 0.597 and 0.694 ms, and candidate ages were 6.664 and 6.761 ms. All four met the 50 ms budget. Increases above 2 ms failed the paired check with exit 1. The conflicting-send and missing-use derivatives returned UNKNOWN with exit 3. The known failure of request 2 remained visible. [Build and measure](benchmarks/release_gate.py) · [Raw evidence](results/release)
- QNX-specific decoding was verified against a byte-checked, MIT-licensed upstream QNX 8.0.0 QEMU trace. The 100-line excerpt contains 25 thread records and 13 distinct PID/TID pairs. Synthetic marked fixtures exercise the separate application join. The native target adapter has yet to be compiled and run with a licensed SDK. [Integrity, attribution and reproduction](examples/kevlint/README.md)
- The HTTP dashboard was exercised at desktop and narrow mobile widths. Checks covered request changes, trace disclosure, filtering, paging, missing evidence and browser console errors. [Desktop](demo/dashboard.jpg) · [Mobile](demo/mobile.jpg) · [Evidence](demo/evidence.jpg)
- The 164.4-second H.264/AAC screen recording includes the team’s English voiceover and synchronized captions. The full recording decoded. Sampled frames showed the actual outputs. The final mix measured −16.2 LUFS integrated and −1.7 dBFS true peak. [Recording](demo/RECORDING.md)

## License and submission

AgeScope source is MIT licensed. The third-party capture retains its upstream notice. Python standard-library modules implement the analyzer. The optional figure uses Matplotlib, the test controller uses Node.js, and the Linux experiment uses a C compiler and pthreads. Those runtimes and the licensed QNX SDP are external prerequisites. The video production tools are external prerequisites for editing. [AgeScope license](LICENSE) · [Capture notice](examples/kevlint/COPYING) · [Recording credits](demo/RECORDING.md)

The selected category is Developer Tooling & Host Tools. The codelab teaches QNX-specific inspection and freshness regression testing. The official rules explicitly accept QNX-specific output from host tools. They require a public licensed repository, a public YouTube video, English project details, one category, build instructions and the codelab URL for that bonus. The submission deadline is 15 December 2026 at 19:00 UTC (16 December at 00:30 IST). Final submission and the representative's review remain with the team. [Official rules](https://qnx.devpost.com/rules) · [Project story](docs/DEVPOST.md) · [Codelab](codelab/README.md)
