# AgeScope: When On-Time Responses Hide Stale Data

**Tagline.** Trace a fast reply back to the sample it used. AgeScope helps QNX-targeted teams debug stale data, gate freshness regressions in CI and see when the evidence is incomplete.

**Category.** Developer Tooling & Host Tools.

## Inspiration

A system can respond on time while acting on outdated information. An automotive perception service may reuse a frame, a medical display may refresh a cached reading, and a robot may consume an earlier pose. These are examples of the timing problem. We wanted a regression test that could tell an embedded developer exactly which sample reached a client, how old it was, and which trace lines supported that answer.

## What it does

AgeScope reads a QNX SDP 8.0 traceprinter export from an instrumented pipeline. It joins the acquisition ID to each request that used it, compares sample age with a configurable budget and decomposes the delay across the message lifecycle. An offline report lets a reviewer select a hidden miss and inspect its evidence. A paired CI gate applies per-stream contracts, compares matched samples across builds, and exports JSON and JUnit. In one measured Linux request, a 0.419 ms round trip returned a 15.281 ms old sample.

## How we built it

The native C adapter targets QNX channels and synchronous send/receive/reply IPC, emits TraceEvent strings and binds the client PID/TID. A Python analyzer uses full-width cycle counts, the trace frequency and a thread-event time window. A separate Linux workload produces reproducible experiments with independently sampled clock references. Each source is labeled in the output.

## Challenges

The same sample may serve several request IDs. A trace can lose internal markers, endpoints or an entire planned request. We introduced acquisition identity, explicit stream counts and independent checks for freshness and phase completeness. A synthetic rollover fixture tests the case where low-word timestamps would produce an invalid duration.

## Accomplishments

Across 400 measured Linux requests with controlled delays, 320 exceeded the 5 ms sample budget. The RPC-only baseline missed 246. AgeScope agreed with the reference clock on all 400. With deliberate marker deletion it retained 345 supported age decisions and marked 55 unknown. The package includes the complete inputs, an offline report, a QNX-format tutorial and a reproducible paired comparison.

Two separately compiled Linux builds both met a 50 ms absolute budget. A six-millisecond consumer delay pushed both matched requests over the permitted 2 ms increase, and CI returned failure. A second send claiming a different sample made one comparison ambiguous. The gate returned UNKNOWN and preserved the supported failure for the other request.

In a separate 432-request concurrency experiment, the clean traces contained one false negative at a 1 ms threshold. Selective accuracy was 431/432 with 100% coverage. After removing use markers, selective accuracy was 371/372 and 60/432 requests were unknown.

## What we learned

A small service time tells only part of the story. Input reuse can dominate a fast interaction, and two individually short phases can exceed a budget together. Keeping a request in the denominator when its evidence disappears changes how a CI result should be interpreted.

## What's next

Collect the first native AgeScope-instrumented QNX 8.0 QEMU trace, check it against the native monotonic reference and measure marker overhead. Then evaluate a representative perception pipeline on supported hardware.

## Evidence of QNX implementation

Review `qnx/age_mark.h`, `qnx/native.c`, `qnx/export.sh`, `host/trace.py` and `host/analysis.py`. Replay `examples/client-states.fixture.txt` to inspect THSEND, THREPLY, THREADY and THRUNNING for the bound client. This is a synthetic QNX-format fixture. Measured performance in this submission comes from Linux. An independent MIT-licensed QNX 8.0 capture also validates the thread-state decoder. The host tool is the demonstrated product; the native adapter has yet to run under a licensed installation.

**Tools used.** An AI coding assistant helped research, implement, test and document the project. The host decoder inventory and trace evidence can be reproduced from the public repository.
