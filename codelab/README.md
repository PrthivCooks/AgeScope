# Find stale samples in a QNX message pipeline

**Outcome.** Explain how a reply that arrives inside 5 ms can deliver a sample older than 5 ms. Find the evidence for one request, damage a trace in a controlled way and use a CI exit status. Allow 15 minutes for the host lab. A native extension requires an activated SDP 8.0 installation.

## 1 · Follow one request

Start in the repository root with Python 3.10 or newer. Use the small hand-authored QNX-format fixture first. It contains application events as well as thread state changes for a client and a worker. Every number in this first exercise is synthetic.

```sh
python3 -m host examples/client-states.fixture.txt --budget-us 5000 --explain 1/1
```

Look for **6.472 ms age** and **0.328 ms RPC**. The sample spent 6.144 ms before send. Open the fixture and locate lines 7, 8 and 16. Subtracting the acquisition tick from the use tick measures the age. Subtracting the send tick from the same use tick measures the round trip. The declared frequency is one million ticks per second.

The optional client binding identifies PID 4113, TID 1. Four of its transitions occur inside this RPC window. Find the worker's sleep on line 12. Its thread ID is 2, so the join excludes it. An absent SEND-blocked transition can be normal when a receiver is already waiting. [QNX IPC lifecycle](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.sys_arch/topic/ipc_Sync_messaging.html)

## 2 · Test the same question with measured data

```sh
python3 -m host results/seed-11.trace --budget-us 5000 --explain 1/3 --html build/lab.html
```

Open the local HTML file. Choose **Hidden misses**, click **1 / 3**, then expand **Inspect trace lines**. Request 3 uses sample 2. Its source line is also the acquisition for request 2. The client received its reply in 0.419 ms and the sample age reached 15.281 ms. Read the raw lines to check that the join followed the reused sample. **Export decisions** saves the values and evidence references as JSON.

## 3 · See how an incomplete capture behaves

```sh
python3 -m host results/seed-11.loss.trace --budget-us 5000 --explain 1/7 --gate
echo "$?"
```

The use marker for request 7 is missing. Its age is unknown and the strict gate returns 3. Try request 11 instead. Its receive marker is missing, but its acquisition and use markers still support an age verdict. The four-phase decomposition needs the missing timestamp.

## 4 · Create a new measurement

On Linux, install your distribution's C compiler and Make if needed. Run:

```sh
make demo
python3 -m host build/demo.trace --budget-us 5000 --explain 1/3
```

Open `build/demo.html`. This run measures two threads exchanging requests and replies through Linux pipes. Increase the 7000 µs fault parameter to 10000 and compare a fresh report.

```sh
build/age-workload 36 11 10000 build/long-oracle.csv > build/long.trace
python3 -m host build/long.trace --budget-us 5000 --html build/long.html
```

## 5 · Instrument a QNX application

A client stream needs a unique positive ID and sequential request IDs. Keep the sample ID when data is reused. Include `qnx/age_mark.h`. At stream startup, emit `age_mark("plan", stream, expected_requests, 0)` and bind the client with `age_bind_client(stream)`. Check each return value for -1. At acquisition emit `age_mark("sample", stream, sample_id, 0)`. Put the request ID and original sample ID in the IPC message. Emit `send` before MsgSend, `receive` after MsgReceive, `reply` before MsgReply and `use` where the client consumes the reply. Each takes `stream, request_id, sample_id`. Close the stream with `age_mark("end", stream, expected_requests, 0)`.

Follow the [native runbook](../docs/QNX.md) to compile the probe, capture it under tracelogger, verify its traceprinter export, and then repeat with the complete supplied workload. The native extension is prepared for the licensed environment; its execution is pending. The format fixture lets a beginner verify the host steps immediately.

**Check your result.** A service optimization reduces only the service interval. Which request could still miss its freshness budget after eliminating that interval entirely? In fixture request 1, the pre-send delay alone exceeds 5 ms. Moving the acquisition later or selecting a newer available sample would address that observation. Testing either change on the intended target is a separate experiment.

## 6 · Fail a regression before shipping

Start with the released capture excerpt. Run `python3 -m host.inspect_qnx examples/kevlint/target-excerpt.txt`. Check for release 8.0.0, 25 thread records and 13 threads. This recording has no application IDs, so only the kernel inventory is available.

Use the following small **synthetic** matched replays for the CI exercise. The JSON contract sets the absolute stream-1 budget to 20 ms and the allowed increase to 1 ms. Both candidates meet the absolute budget. The second candidate consumes its answer 4.352 ms later than baseline.

```sh
python3 -m host.regress examples/client-states.fixture.txt examples/ci-candidate.trace examples/contract.json --junit build/pass.xml
python3 -m host.regress examples/client-states.fixture.txt examples/ci-regression.trace examples/contract.json --json build/regression.json --junit build/fail.xml
echo "$?"
```

Expect PASS (0), then FAIL (1). Delete the use marker in a scratch copy and repeat. UNKNOWN (3) appears as a JUnit error. Invalid files and configuration return 2. Separate files can use different counter origins. The gate compares elapsed times on matching clock frequencies, source types and releases. Match workload, stream, request and sample IDs across builds. Changed samples or missing evidence make causal comparison ambiguous.

The [Actions workflow](../.github/workflows/freshness.yml) executes the passing example and retains results even after a failed check. In a target pipeline, supply the accepted release export as baseline and the newly captured replay as candidate. Review the first over-budget marker, prior sample use, producer/cache intervals and any bound-client READY-to-RUNNING transitions before attributing the regression to scheduling.

## Reproduce a build regression and an evidence conflict

From the repository root on Linux, build two versions of the C workload. The candidate adds a 6 ms wait between client return and consumption. The script runs each executable with identical arguments, keeps the independent reference clocks, then checks the exit status of every comparison. The absolute budget is 50 ms and the permitted age increase is 2 ms. Fresh timings depend on host load.

```sh
python3 -m benchmarks.release_gate build/two-builds
r=results/release
python3 -m host.regress "$r/baseline.trace" "$r/candidate.trace" "$r/contract.json"
echo "$?"
diff -u "$r/candidate.trace" "$r/ambiguous.trace"
python3 -m host.regress "$r/baseline.trace" "$r/ambiguous.trace" "$r/contract.json"
echo "$?"
```

In the archived run both requests satisfied the absolute budget in both builds. Both ages increased by over 6 ms, so the first gate exits 1. In the second replay, two sends claim different samples for request 1. The gate exits 3 and retains request 2's measured failure in JSON. For a missing endpoint, open the [missing-use report](../results/release/missing.html). Its Unknown filter isolates request 1. To practice on authentic QNX records, follow the [pinned capture walkthrough](../examples/kevlint/README.md).

To run the failing CI demonstration, open **Actions → Freshness replay → Run workflow**, select `candidate` and run it on main. The compare step exits 1 and the final step uploads the JUnit and JSON artifacts. The `baseline` option is the pass control.
