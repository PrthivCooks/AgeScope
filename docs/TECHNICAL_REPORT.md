# Measuring age at the reply boundary

## Finding

The most instructive pair is requests 2 and 3 of seed 11. Both consume sample 2. Request 2 takes 3.807 ms to return and consumes the sample at 7.586 ms. Request 3 returns in 0.419 ms and consumes that same sample at 15.281 ms. Changing the RPC threshold alone would miss the information shared by these two rows. Their source markers both point to line 8. [Raw trace](../results/seed-11.trace) · [Independent read points](../results/seed-11.oracle.csv)

## Instrumentation contract

The application assigns a stream to one client and a positive ID to each acquisition. The request/reply protocol carries the original sample ID. `AGE1` strings use QNX user event 731. Phases are application-visible boundaries around IPC calls. Their elapsed times include tracing, code around the call, scheduler delays and any deliberate waits.

|Payload after AGE1|Meaning|
|---|---|
|`plan STREAM COUNT`|Open a finite stream with requests numbered 1 through COUNT.|
|`client STREAM PID TID`|Optional association with the client thread. One binding per stream lifetime.|
|`sample STREAM SAMPLE`|Acquire a new sample. A sample ID occurs once and may be referenced repeatedly.|
|`send STREAM REQUEST SAMPLE`|Client enters the measured round trip.|
|`receive STREAM REQUEST SAMPLE`|Server has returned from receiving the message.|
|`reply STREAM REQUEST SAMPLE`|Server is about to reply.|
|`use STREAM REQUEST SAMPLE`|Client consumes the returned value.|
|`end STREAM COUNT`|Close the planned stream. A missing end marks the capture incomplete.|

Stream and client IDs must fit a positive signed 32-bit integer. Request/sample IDs range from 1 to 100,000; the total number of planned requests per capture has the same cap. Two streams can reuse the same request numbers. Concatenated stream lifetimes need distinct stream IDs. Known chronology is checked by tick value, allowing same-tick events and out-of-order text from different CPUs. Duplicate stages or conflicting identities make the affected verdict unknown. A missing plan prevents a coverage claim. An entirely absent stream cannot be discovered from its own trace.

### Kernel correlation

The first pass decodes request markers and records client bindings. A second pass over a QNX-format file collects THREAD events for just the bound PID/TID pairs. The input digest must agree on both passes. A sorted index locates the inclusive send-to-use window, retaining the count and first 16 observations per request. A matching state is evidence of a transition; no continuous-state duration is inferred. The included fixture exercises a competing TID, another CPU and an event just beyond the window. Capture filters may legitimately leave the list empty.

### Exact comparisons

Let A be the acquisition tick, S the send tick, U the consumption tick, F the header frequency in ticks per second and B the budget in microseconds. Stale means `(U-A) × 1,000,000 > B × F`. The RPC-only baseline substitutes S for A. Equality meets the budget. Integer arithmetic determines the verdict before conversion for display. Phase widths are successive differences across sample, send, receive, reply and use. A retained endpoint verdict with missing internal evidence still makes the strict CI gate incomplete.

```mermaid
sequenceDiagram
    participant P as Producer / client
    participant S as Service thread
    participant T as Trace
    P->>T: Sample s captured
    Note over P: Input may wait or be reused
    P->>T: Send request r for s
    P->>S: MsgSend
    S->>T: Receive r for s
    Note over S: Service residence
    S->>T: Reply r for s
    S->>P: MsgReply
    P->>T: Use r for s
    Note over T: Host joins r to original acquisition s
```

## Experiments

The Linux bench uses a client and a worker in one process, communicating via two blocking pipes. A seeded integer generator chooses nominal timing, held input, slow service, delay split between two phases, or a reused sample. The configured fault size is 7 ms. Every run generates a measured marker log plus separately sampled CLOCK_MONOTONIC timestamps bracketing acquisition, send and use. The reference clock shares the machine and clock domain with marker timing. It checks placement and reconstruction; it is not an independent physical sensor. The benchmark performs each comparison on the same requests, with the same budget and oracle.

Run sizes were 80 requests each with seeds 11, 29, 47, 71 and 97. The raw workload yielded 80 nominal, 80 input backlog, 73 slow service, 90 split and 77 sample-reuse requests. None of these frequencies estimate production fault rates. The controls are intentionally easy to separate around 5 ms. Capture writing and oracle reads perturb the workload. Measured latencies depend on host load. [Configuration](../results/config.json) · [Transport and host](../results/environment.json) · [Request-level values](../results/paired.csv)

|5 ms comparison|True stale|False stale|True fresh|Missed stale|Unknown|Full phase breakdown|
|---|---:|---:|---:|---:|---:|---:|
|Round trip alone|74|0|80|246|0|0|
|Longest individual phase|231|0|80|89|0|400|
|AgeScope|320|0|80|0|0|400|
|AgeScope after marker deletion|273|0|72|0|55|315|

The first ablation removes acquisition history by using RPC duration. The second retains all four phase widths but only tests the largest against the budget. Several modest delays can add up to a breach. Across all requests, measured age averaged 7.957 ms, with nearest-rank p99 of 23.654 ms and maximum 33.862 ms. RPC time averaged 2.603 ms with p99 of 8.049 ms. The largest absolute age difference from the bracketing reference was 267.58 µs. Measurements near a threshold can disagree even when both paths function correctly. [Per-run metrics](../results/runs.csv)

|Seed|Stale|Missed by RPC|p99 age (ms)|
|---:|---:|---:|---:|
|11|64|50|15.479|
|29|60|45|23.553|
|47|65|53|23.274|
|71|65|51|33.862|
|97|66|47|31.153|

At budgets of 3, 5, 8 and 12 ms, the RPC baseline missed 157, 246, 134 and 60 stale requests respectively. The endpoint rule agreed with its clock reference at all four budgets in these recordings. A deterministic loss experiment removed each seventh use and each eleventh receive. It retained an age verdict for 345/400 requests (86.25%) and all phase widths for 315/400 (78.75%). Every evaluated method is deterministic. These results do not establish generalization to unseen hardware or statistical estimates of field sensitivity. [Complete sweep](../results/scores.csv) · [Loss transform](../benchmarks/run.py)

![Request pairs and false negatives at 5 ms](../results/freshness.png)

## Scale and validation

A synthesized 50,008-line QNX-format stream crossed a low-word counter rollover and interleaved two clients across 10,000 requests. The host reconstructed all 10,000 expected hidden misses. The measured parse/join took 0.554 s with process peak RSS of 70,120 KiB for that run. The compressed raw input, deterministic generator and digest allow exact input reconstruction. The elapsed time includes Python parsing and analysis and excludes HTML generation and fixture writing. Native throughput is unmeasured. [Stress record](../results/stress.json) · [Generator](../benchmarks/stress.py)

The host compiler, unit tests, real-workload integration, sanitizer pass, compilation checks, codelab replay and final release checks are recorded in [the engineering log](../PROGRESS.md). The HTML report embeds every decision as JSON and pages the ledger. Parsing memory grows with retained markers, matched thread events and planned rows. The 100,000 request cap constrains report size by row count; very large unrelated kernel captures still incur scan time.

## Limits of interpretation

- A trace records application acquisition. Sensor exposure, buffering before acquisition and physical actuation require additional instrumentation.
- One synchronized target clock, application-propagated IDs and truthful marker placement are assumptions. A hash identifies the exact file; its metadata do not authenticate a capture.
- A complete valid transaction cannot demonstrate that an entirely separate stream was captured. Known-plan accounting finds missing requests in observed streams.
- Stage spans overlap infrastructure and scheduler work. They locate a long interval and support further investigation in the QNX profiler.
- QNX-source and QEMU instructions are supplied. Native compilation, instrumentation overhead, sustained target load and real-device measurements require a licensed run. This offline diagnostic does not enforce deadlines.

**Evidence inventory.** Native QNX runs 0. QEMU runs 0. Measured Linux runs 5 in the scientific dataset. Intentional synthetic inputs include the hand-authored schema fixtures, the stress trace and benchmark delay scenarios. The 5 ms budget is an experiment setting.

## Concurrent stream experiment

Six Linux lab captures add 432 distinct requests. Each run has two producers, two clients and two services using in-process queues. Producers emit bursts of six and reuse every fourth sample. Some requests have controlled producer, service or consumer waits. Three repeats have a competing CPU-bound process pinned to the same logical CPU and three omit it. These are intentionally stressed timings. Host scheduling noise remains in the observations. Replays at three thresholds and five evidence conditions produce 360 method comparisons. Replays of one capture share the same requests. [Experiment](../benchmarks/contention.py) · [All observations and reference logs](../results/concurrency/) · [Complete scores](../results/concurrency/scores.json)

|Complete capture at 1 ms, all 432 requests|True stale|Missed stale|False stale|True fresh|
|---|---:|---:|---:|---:|
|Independently timed RPC|6|206|0|220|
|Timestamp carried with sample and checked at consumption|212|0|0|220|
|Keyed sample/use endpoint join|211|1|0|220|
|AgeScope evidence checks|211|1|0|220|

The direct check and the reference take separate reads from the same monotonic clock. The conventional endpoint join uses the same marker stream as AgeScope and keys by stream, sample and request. Complete-case precision was 1.0 and false alarm rate 0 for all methods. AgeScope recall was 211/212 (99.5%) with full coverage. The direct check was the best clean-case timing classifier here. Timing reads straddle instrumentation calls, so a near-boundary disagreement is possible. A single clock tick is the export resolution. We claim no numerical confidence bound for marker placement, trace loss or scheduler interference.

At 1 ms, removing every seventh use reduced supported age decisions to 372/432. Duplicating every seventh send also yielded 60 unknowns. A simple endpoint join retains decisions on duplicate sends because it never uses send evidence. The direct check remains available in the independent in-process measurement channel. Reversing the file order retained all clean decisions and flags the reordering in each row. Moving selected receive ticks one second backwards put them outside the plan. The parser rejected those captures; evaluation counts their cases as unknown. Rates for every configuration at 1, 5 and 10 ms are in scores.json. Unknowns count against recall when their oracle case is stale. Undefined rates are JSON null.

Median whole-workload wall times (markers disabled/enabled) were 14.48/14.31 ms without a competing process and 17.36/16.81 ms with one. Three alternated-order repetitions are too noisy to isolate marker overhead. These samples do not establish negative cost. Median clean parse and analysis took 5.72 ms for 72 requests. Peak experiment-process RSS was 21,120 KiB including Python and stored results, excluding the competing process. [Timing samples](../results/concurrency/timing.json)

Run `python3 -m benchmarks.contention build/concurrency` from the root on Linux. For a known input, reproduce a report with `python3 -m host results/concurrency/load-0-run-0-clean.trace --budget-us 1000 --html build/burst.html`.

### Interpreting causes

Optional published and returned markers split acquisition-to-publication (producer), publication-to-send (cache residence), send-to-return (IPC round trip) and return-to-use (consumer). Repeated acquisitions are joined by stream and sample ID. The timeline identifies the first observed endpoint beyond the deadline with its raw line. A bound thread's consecutive observed READY and RUNNING markers yield a dispatch interval, conditional on the captured transitions being complete. Queueing, preemption and code execution can coexist within a phase. An interval or deliberately injected sleep cannot establish which scheduler decision caused a field failure. Older captures still support their original four phases. [Prior art and native validation](NOVELTY.md)

The release audit identifies the single near-threshold false negative and separates conditional accuracy, coverage and abstentions. It also records the two-build drift failure and the QNX fixture's upstream chain of custody. [Release findings](../SUBMISSION_READY.md)
