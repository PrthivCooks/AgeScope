# AgeScope: When On-Time Responses Hide Stale Data

**Evidence-aware freshness debugging and regression testing for QNX-targeted software.** In one recorded request, the service replied in **0.419 ms**. The client received a sample that was already **15.281 ms** old. Its budget was 5 ms. Reusing the preceding sample explains most of the delay. [Request 3 in the measured trace](results/seed-11.trace) · [Clock reference](results/seed-11.oracle.csv)

AgeScope is a Linux host tool for developers who need to decide whether sensor data remains usable after a synchronous service call. It reads instrumented QNX trace exports, joins acquisition to consumption by sample identity and writes a CI verdict, an offline interactive report and a JSON evidence file. Each measurement points to its source lines. The Linux demonstration executes a seeded two-thread workload with delay and sample-reuse faults.

**Evidence status.** The host implementation and measured Linux experiments ran here. The QNX trace importer and client-thread correlation passed tests on explicitly synthetic fixtures. The native C adapter has been checked against SDP 8.0 documentation. The host decoder also read 25 thread records from an independent QNX 8.0.0 QEMU capture. Licensed compilation, guest execution and an instrumented native AgeScope capture remain unverified.

## Freshness regression testing

Open the [measured request timeline](host/report.html) to see acquisition, send, receipt, reply, consumption and the deadline on one clock. The [two-client experiment](results/concurrency/report.html) also captures publication and return. To compare two matched workload replays and emit a JUnit result, run:

```sh
python3 -m host.regress examples/client-states.fixture.txt examples/ci-candidate.trace examples/contract.json --json build/comparison.json --junit build/junit.xml
python3 -m host.inspect_qnx examples/kevlint/target-excerpt.txt
```

The second command inventories an independently recorded QNX 8.0 trace excerpt. The target adapter still awaits licensed execution. [Comparison with prior work](docs/NOVELTY.md) · [Regression tutorial](codelab/README.md) · [Additional experiments](docs/TECHNICAL_REPORT.md#concurrent-stream-experiment)

## Try it in a minute

From the repository root on Linux, with Python 3.10+ available, replay a recorded request. Use the HTML control **Hidden misses**, select a request and open **Inspect trace lines** to see its acquisition and consumption. Serve the generated report on localhost to inspect it in a browser.

```sh
python3 -m host results/seed-11.trace --budget-us 5000 --explain 1/3 --html build/first-report.html
python3 -m http.server 8000 --bind 127.0.0.1 --directory build
```

The terminal prints `BREACH` and identifies request 3 as a reuse of sample 2. Open `http://127.0.0.1:8000/first-report.html` in your browser. A pre-generated [measured report](results/report.html), [QNX-format example report](results/qnx-fixture.html) and [narrated local demonstration](demo/agescope.mp4) are included. Git hosting services may display the HTML source; open the local copy after cloning or extracting the archive.

## Build and reproduce

The analyzer uses the Python standard library. The Linux workload needs a C11 compiler, libc with pthreads and Make. The report-control tests use Node.js 18+. Matplotlib is needed only to regenerate the scientific figure. The runnable target and host bench have distinct source files and log identities.

```sh
make
make verify
make demo
make benchmark
python3 -m benchmarks.figure build/benchmark
python3 -m benchmarks.stress
python3 -m benchmarks.contention build/concurrency
python3 -m benchmarks.release_gate build/two-builds
```

`make demo` writes a fresh Linux measurement, clock reference, JSON and HTML to `build/`. `make benchmark` writes five new runs under `build/benchmark/`. Timings change with machine load. The captured submission data live under `results/`. To use a different workload mix, copy [the experiment configuration](benchmarks/config.json), change seeds, request count, fault duration or budget, and pass its path with `python3 -m benchmarks.run --config PATH --output build/custom`. Include the design budget in the budget sweep.

## Why QNX

QNX `MsgSend` can block first for a receiver and then for a reply. A ready receiver can eliminate the SEND-blocked phase altogether. The receiving thread can inherit a sender's priority. A short round trip can therefore coexist with a stale input upstream. Instrumenting the same kernel trace that records thread transitions lets an engineer examine both sample identity and the client that waited. Timing alone cannot identify the cause of a scheduler decision. [QNX synchronous IPC](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.sys_arch/topic/ipc_Sync_messaging.html) · [message priority inheritance](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.sys_arch/topic/ipc_Priority_inheritance_messages.html)

|File|Role|
|---|---|
|[qnx/native.c](qnx/native.c)|Private channel, side-channel connection, native MsgSend / MsgReceive / MsgReply and cleanup|
|[qnx/age_mark.h](qnx/age_mark.h)|Reusable TraceEvent user markers and a client PID/TID binding|
|[qnx/probe.c](qnx/probe.c)|Minimal one-marker native compatibility check|
|[qnx/capture.sh](qnx/capture.sh) · [qnx/export.sh](qnx/export.sh)|Target capture with tracelogger, licensed host export with 64-bit traceprinter cycle counts|
|[host/trace.py](host/trace.py)|Event-class decoding, target/release/frequency checks, optional THREAD-event index by bound client|
|[host/analysis.py](host/analysis.py)|Request and sample join, exact tick threshold, evidence completeness and kernel event window|
|[src/workload.c](src/workload.c) · [src/linux_transport.c](src/linux_transport.c)|Seeded sensor/service workload and measured Linux pipe transport|

### Native path

On a licensed x86-64 Linux SDP 8.0 development host, source the installation environment and cross-build for the x86-64 QNX QEMU image. Run the probe before collecting a workload trace. [Exact deployment, capture, export and verification commands](docs/QNX.md)

```sh
. ~/qnx800/qnxsdp-env.sh
make qnx QNX_VARIANT=gcc_ntox86_64
```

### Architecture

```mermaid
flowchart LR
  A[Acquisition with sample ID] --> B[Client sends request]
  B -->|MsgSend| C[Service receives]
  C --> D[Service replies]
  D --> E[Client consumes sample]
  A & B & C & D & E --> T[TraceEvent markers]
  T --> K[tracelogger .kev]
  H[Kernel thread transitions] --> K
  K --> P[traceprinter 64-bit export]
  P --> J[Host join by stream, sample and request]
  J --> R[CI gate, JSON, offline report]
```

Each stream declares its expected request count. A single acquisition can feed several requests. The CLI compares acquisition-to-use age and send-to-use RPC time against the same budget. Optional thread records are matched by PID, TID and time. [Wire protocol, error semantics and deployment boundaries](docs/TECHNICAL_REPORT.md)

## Measured results

At 5 ms, the clock reference classified 320 of 400 requests as stale. Testing the RPC duration alone missed 246. Testing each phase separately missed 89. AgeScope agreed with the reference on all 400 requests. After deterministic marker removal, 55 ages were unknown and 315 requests retained a full phase breakdown. These are measurements of an intentionally fault-heavy Linux bench. They establish diagnostic behavior on these inputs. [Raw runs](results/runs.csv) · [paired comparisons](results/scores.csv) · [method and limitations](docs/TECHNICAL_REPORT.md)

![Sample age plotted against RPC time and missed violations for three methods](results/freshness.png)

## CI and limitations

Add `--gate` to make the process status actionable. Exit 0 means the complete trace meets the budget, 1 indicates at least one breach, 2 indicates invalid input or an I/O error, and 3 indicates incomplete evidence. An incomplete gate takes precedence over breaches; the JSON still lists every known violation. Without `--gate`, a completed analysis exits successfully so reports can be saved even when a workload misses its budget.

The capture needs application markers and a shared synchronized counter on one target. Uninstrumented binaries, physical sensor-to-actuator latency and cross-device clock drift are outside the measurement. Thread transitions are corroborating observations. They do not establish server CPU time or prove a scheduling cause. The experiment supplies no WCET bound or medical/automotive safety qualification.

[Beginner codelab](codelab/README.md) · [Research and 20-concept ranking](docs/RESEARCH.md) · [Submission audit](SUBMISSION_READY.md) · [License](LICENSE)

At a 1 ms budget the separate concurrent experiment contained one genuine false negative in 432 clean requests. Selective accuracy was 431/432 with full coverage. A controlled two-build regression and a conflicting-marker example exercise CI failure and abstention. [Release audit and denominators](SUBMISSION_READY.md) · [Reproduce the gate](codelab/README.md#reproduce-a-build-regression-and-an-evidence-conflict)
