# Engineering log

## December 13, 2026 · scope and environment

Verified the host-tool route, single-category requirement, video limit and award caps in the official rules. Inspected the machine before choosing the architecture. No activated SDK tools, guest image, system QEMU or KVM device surfaced in the development environment. Native compilation and capture require a licensed environment. The first executable check targets the interface between the QNX kernel event and the host reader.

Reviewed 20 candidates across tracing, runtime assurance, boot, IPC, recovery and inference. Selected AgeScope, a host analyzer for freshness contracts on a QNX synchronous message path. The fallback is a boot dependency/timestamp auditor. Next steps are to build the parser, run a complete transaction through it, add the measured workload and check the evidence package.

## Environment and compatibility probe

Ubuntu 24.04.2 LTS, Linux x86-64, Ryzen 5 5600H (6 cores / 12 logical CPUs), 7.2 GiB system RAM and 4 GiB swap. The CPU advertises AMD-V. PCI reports an AMD display controller (1002:1638), and this execution environment exposes neither /dev/dri nor /dev/kvm. No GPU compute was used. About 121 GiB of workspace storage was available during inspection.

GCC 13.3, system Clang 18.1.3, Make, Python 3.12.3, Node 18.19, Git, Matplotlib, Pillow and FFmpeg were present. The first clang on PATH was an older 3.4 build; analysis used /usr/bin/clang explicitly. qcc, q++, mkqnximage, tracelogger/traceprinter tools and a QEMU system emulator were unavailable on the checked paths. Searches of standard SDK locations and project files found no usable SDP environment. The QNX probe build attempt stopped at “qcc: command not found”. No unofficial SDK or proprietary binaries were added.

The first host compatibility test parsed one documented user-string event shape, a synthetic 64-bit tick above the 32-bit boundary and the header frequency. A two-request end-to-end fixture then produced two hidden misses. Both tests preceded the native workload and UI work.

## Measurement and implementation

Built sample-identity correlation, phase accounting, a planned-request denominator, strict gate, per-line provenance and offline report. Added the QNX native private-channel workload, reusable marker header, PID/TID binding, optional kernel-state index, capture script and licensed export path. The first Linux bench attempt hit a socket send restriction in the workspace. Two anonymous pipes provided the required blocking request/reply workload. All measured Linux results use that transport.

Executed five seeded Linux runs and retained all raw markers and reference-clock samples. A 5 ms budget yielded 320/400 stale requests. The RPC baseline missed 246 of those. Endpoint comparisons agreed with the reference on the complete dataset. Removing every seventh use and every eleventh receive left 345 age decisions and 315 complete phase breakdowns. Added a distinct provenance label to the derived loss traces. Recomputed all 65 method/seed/budget records from source.

## Quality assurance and release

- Ran 23 Python unit, integration and CLI tests, including error paths, actual C workload execution, counter rollover, stream separation, recovery of reused sample identity and incomplete evidence.
- Exercised the report controller under Node using view test doubles. Selection, filtering, paging, evidence, missing-marker views and the downloadable JSON payload passed. JavaScript syntax and report regeneration checks passed. Chrome startup failed on the restricted socket operation, and the desktop browser disallowed local-file preview. Pixel-level browser inspection remains open.
- GCC compiled the host workload with warnings as errors. Clang static analysis, GCC analyzer compilation, Python compilation checks and shell syntax checks ran on the host-accessible code. An AddressSanitizer + UndefinedBehaviorSanitizer build completed a 16-request run without reported findings. Leak detection was disabled for that run.
- Ran the synthetic 10,000-request parser stress case and saved the exact compressed trace and its hash. Generated and inspected the measured scientific figure.
- Recorded the host CLI through a pseudo-terminal. Generated the narrated MP4, English captions and timecoded storyboard. FFprobe identified H.264 video, AAC audio and timed text; full audio/video decoding succeeded. Representative frames were inspected. Video duration is 135.46 seconds.
- Prepared the public README, MIT license, source and competitor analysis, native acceptance guide, technical report, codelab, Devpost draft and award audit. Extracted the release ZIP into a clean directory and rebuilt it. The packaged source passed make verify, a fresh 400-request benchmark, figure regeneration, the host codelab commands and the oracle replay. All 52 local Markdown links resolved. [Verification transcript](results/validation.txt)

## Outstanding work

The account holder must obtain the SDP entitlement and install the official tools for native compilation and capture. The team should visually review the offline HTML, confirm entrant eligibility and authorship, approve publication and provide the public repository, tutorial and YouTube URLs. The organizer determines eligibility and awards. No publishing or submission has occurred.

## December 14 · independent validation and regression testing

Located a MIT-licensed excerpt from a QNX 8.0 QEMU trace recorded by the kevlint author. Tested 25 real thread records and two short official manual examples against the shared event grammar. Retried make qnx-probe and checked qemu-system-x86_64. The compiler and emulator remain unavailable.

Added optional publication and RPC-return markers, four measured subintervals, per-stream contracts, paired baseline drift, conservative CI decisions and JUnit output. The second experiment pins two stream pipelines and optionally a competing process to one logical CPU. Retained all 360 method comparisons and all six measured inputs with derived loss, duplication, reordering and clock-fault replays.

Replaced the exposed template with a complete offline report, added a synchronized timeline with deadline and line evidence, regenerated the video, and checked its audio/video decode. Browser Use URL policy again blocked the existing file tab. Visual browser sign-off remains pending. The clean-case direct timestamp check was the strongest timing classifier at 1 ms. The revised claim concerns auditability and regression evidence. No external publication occurred.
