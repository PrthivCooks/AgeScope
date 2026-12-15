# Build and capture on QNX SDP 8.0

**Status on the development machine.** The early format smoke test passed. Invoking the native compiler returned shell status 127 because `qcc` was unavailable. No native binary, native trace or QEMU timing is included. This runbook is the pending acceptance test for the optional native adapter.

## Obtain the development environment

1. Each developer using the free non-commercial package signs into their own myQNX account, requests the QNX Everywhere entitlement, accepts it in myQNX License Manager and deploys it to their own account. The account holder reviews and accepts the terms. [Official license walkthrough](https://qnx.github.io/codelabs/get-non-commercial-qnx-license/index.html)
2. Install the official QNX Software Center on a supported development host, sign in and install QNX Software Development Platform 8.0. Include the x86-64 toolchain, headers, host trace tools and QNX Everywhere x86-64 QEMU image. Install a supported QEMU version using the image guide. [Installation](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.qnxsdp.quickstart/topic/install_host.html) · [QEMU image guide](https://www.qnx.com/developers/docs/qnxeverywhere/com.qnx.doc.target_images/topic/qsti_qemu/getting_started.html)
3. In a Bash shell at the repository root, source the environment from the installation directory. The default path below may differ. First build the minimal probe, then the workload.

```sh
. ~/qnx800/qnxsdp-env.sh
command -v qcc traceprinter mkqnximage
qcc -V
make qnx-probe
make qnx
```

The commands use `qcc -Vgcc_ntox86_64`, with the QNX C library and thread support. Keep compiler diagnostics and the selected variant as target evidence. [QNX compiler reference](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/q/qcc.html)

## Boot, transfer and capture

From the installed image's **qemu** directory, run `mkqnximage --run`. The serial console accepts target commands. Use the image's supported file-transfer method to put `build/qnx-probe`, `build/qnx-age-workload` and `qnx/capture.sh` in the same writable target directory. For an SSH-enabled guest with a configured account and a writable home directory, the following commands use the guest address you supply. The image guide explains how to find the address. [Official boot instructions](https://www.qnx.com/developers/docs/qnxeverywhere/com.qnx.doc.target_images/topic/qsti_qemu/getting_started.html)

```sh
# In the host shell, set QNX_GUEST to the configured user@address.
scp build/qnx-probe build/qnx-age-workload qnx/capture.sh "${QNX_GUEST}:"
```

In the target directory, use a root guest session with an instrumented kernel and tracelogger. The capture script creates a **new** directory for each run and stores the target identity and logger diagnostics. It starts a four-second capture and lets the logger initialize for one second. Run the probe and confirm the host can decode it before the workload.

```sh
uname -a
chmod +x qnx-probe qnx-age-workload
sh capture.sh probe probe-run
```

Back on the host, from the repository root, retrieve the probe, export it and verify its single user event. If using a non-default SSH port, apply your configured SSH alias or port option to the transfer commands.

```sh
mkdir -p build/target
scp -r "${QNX_GUEST}:probe-run" build/target/
sh qnx/export.sh build/target/probe-run/capture.kev build/target/probe.txt
python3 -m qnx.verify_probe build/target/probe.txt
```

The verification prints the header-reported source, frequency, CPU and line number. On the target, run `sh capture.sh run workload-run`. Back on the host:

```sh
scp -r "${QNX_GUEST}:workload-run" build/target/
sh qnx/export.sh build/target/workload-run/capture.kev build/target/workload.txt
python3 -m host build/target/workload.txt --budget-us 5000 --explain 1/3 --json build/target/decisions.json --html build/target/report.html
```

The exporter invokes `traceprinter -n -f INPUT -p 'a:0x%016c CPU:%02C %-16Z:%-18z' -o OUTPUT`. Its full-width cycle field and the export header's frequency preserve precision across a low-word rollover. The `-n` option simplifies argument lines. The utility checks the active license. [traceprinter](https://qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/t/traceprinter.html) · [tracelogger](https://qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/t/tracelogger.html) · [counter synchronization](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.sys_arch/topic/kernel_CLOCKANDTIMER.html)

## Acceptance

Verify that the QNX release is 8.0.x, 36 requests are planned, every request has a matched sample and all five stages, and the header-reported source appears in the report. Cross-check sample IDs and classifications against the target oracle with the command below. Independent marker and oracle reads can differ close to the boundary. Inspect any disagreement before making a performance claim. Save the raw export, target identity, toolchain version and whether execution used QEMU or physical hardware. Keep shared traces free of unrelated process or application data.

```sh
python3 -m benchmarks.check_oracle build/target/decisions.json build/target/workload-run/oracle.csv
```

|Symptom|Action|
|---|---|
|No compiler variant or failed license check|Verify deployment to the active account, Software Center packages and sourced environment.|
|Capture is empty|Read logger.log, confirm guest root, instrumented kernel, active logging and event 731. Run the minimal probe first.|
|Probe has valid marker but workload is incomplete|Check capture window, storage, event loss and marker placement. Repeat in a new directory. The gate preserves missing evidence.|
|Default traceprinter text rejected|Re-export the original .kev with the supplied script. Default low-word timestamps lack the required width.|
|Zero linked thread records|Check thread-class capture, client binding and pid/tid. A trace with no captured transitions can still support endpoint age.|
|Different printed schema|Preserve a small authorized raw export and compare with the documented user event and THREAD label shapes before extending the decoder.|

## API references

The adapter creates a same-process private channel, attaches a side-channel connection, runs the receiving loop on a dedicated thread and releases both handles after the client finishes. It handles pulses separately from messages. [ChannelCreate](https://qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/c/channelcreate.html) · [ConnectAttach](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/c/connectattach.html) · [MsgSend](https://qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/m/msgsend.html) · [MsgReceive](https://qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/m/msgreceive.html) · [MsgReply](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/m/msgreply.html) · [ConnectDetach](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/c/connectdetach.html) · [ChannelDestroy](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/c/channeldestroy.html)

The marker header uses the user string event command, the current process ID and the kernel thread ID. The parser recognizes the documented user-string and thread-class labels. [TraceEvent](https://qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/t/traceevent.html) · [user-event output](https://qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.sys_arch/topic/trace_PROACTIVE.html) · [gettid](https://qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/g/gettid.html) · [thread labels](https://qnx.com/developers/docs/8.0/com.qnx.doc.sat/topic/events_Thread_class.html)

## Independent preflight without the SDP

Run `python3 -m host.inspect_qnx examples/kevlint/target-excerpt.txt` before the native probe to exercise the kernel thread decoder on a third-party recording. The 8.0.0 header and 25 thread records have independent provenance. Native acceptance still requires collecting your own application markers. [Provenance](NOVELTY.md)
