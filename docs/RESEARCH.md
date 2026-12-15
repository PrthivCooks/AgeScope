# Project selection · 13 December 2026

A late observation can arrive in a perfectly prompt reply. An engineer testing a periodic perception service needs to know when a sample originated, which request consumed it and where it spent its age budget. A prototype can expose that distinction with bounded instrumentation, a reproducible workload and a host-side decision for each request.

## Selection record

Columns score implementation (20), QNX use (15), novelty (15), impact (15), feasibility (15), demo (10), differentiation (5) and fit (5). These are pre-build engineering judgments. The shortest path to demonstrable evidence, limited hardware and competition from existing tools influence feasibility and differentiation. Ties share a rank by score.

|Concept|Impl|QNX|Nov|Impact|Feas|Demo|Diff|Fit|Total|Reason or dependency|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
|Age budget along synchronous IPC|18|14|12|13|14|9|4|5|89|Join sample age to the QNX message lifecycle. The host can replay trace exports.|
|Boot dependency and timestamp auditor|17|14|10|12|14|8|3|3|81|Fallback. Reconcile mkifs script dependencies with boot timestamps. Strong offline path.|
|Reply-budget decomposition|17|14|9|12|11|8|3|4|78|Strong IPC alignment, but omits input provenance.|
|Selective inference with a deadline|16|10|11|13|9|9|3|5|76|Clockwork and early-exit networks establish prior art. Target execution cost dominates.|
|Dispatch latency regression gate|17|14|6|12|14|8|1|3|75|PulseGuard-RT already analyzes this signal with CI support.|
|Mixed-criticality inference scheduling|16|13|10|13|7|8|3|4|74|Needs interference measurements and a target scheduler.|
|Uncertainty-triggered watchdog|15|11|10|12|9|8|3|5|73|SelectiveNet provides an abstention comparator. Miscalibration evaluation needs a target distribution.|
|Deadline admission for model cascades|15|10|10|12|10|8|3|5|73|Independent early-exit baseline plausible. Model latency on a host transfers poorly.|
|Replayable process restart drills|15|13|10|12|9|8|3|3|73|Controlled fail-stop services feasible. QPLMS integration needs an SDK.|
|Medical edge process recovery|15|13|9|13|7|8|3|4|72|QPLMS already manages restarts. Representative device and failure data missing.|
|Resource-manager latency replay|15|14|10|11|8|8|3|3|72|Needs an actual QNX resource manager and load generator.|
|Cross-sensor timestamp disagreement|14|9|11|12|10|8|3|5|72|Time-sync errors confound physical anomaly labels.|
|Industrial freshness contract compiler|16|11|10|12|10|7|3|3|72|OPC UA time domains bring network synchronization into validation.|
|Priority inheritance visual tutor|15|14|8|10|9|9|3|3|71|Momentics supports inversion diagnosis. Native capture is central.|
|Adaptive shared-memory frame exchange|16|12|9|12|8|7|3|4|71|Memory ownership and coherent timestamping need target testing.|
|Robot callback critical-path explorer|16|9|7|13|11|8|2|4|70|ROS 2 tracing and causal analysis are established.|
|Perception model deployment validator|15|8|9|11|11|8|3|5|70|DeepStream already instruments pipelines. Need a QNX-specific differentiator.|
|IPC saturation and backpressure lab|15|14|8|11|9|8|2|3|70|Compelling demo but queue interpretation needs guest captures.|
|Trajectory uncertainty budget|14|8|11|12|8|9|3|5|70|Domain fit is strong. Vehicle traces and calibration weaken feasibility.|
|Confidence drift in bedside telemetry|14|7|10|12|8|8|3|5|67|OpenICE documents integration needs. Latency and calibration require representative data.|

## Competitive and scientific context

The RTCSA 2026 Data Age Analyzer poster is close prior art. It follows data through ROS 2 publish/subscribe traces and localizes freshness misses. We adapt the question to a tagged synchronous QNX request, compare it to an RPC-only gate and preserve the lines a reviewer can inspect. We claim neither invention of data age nor exhaustive coverage of prior work. ROS 2 tracing demonstrates why application-level correlation helps explain distributed latency. pyCPA addresses model-based path analysis. [IEEE poster](https://ieeexplore.ieee.org/abstract/document/11662193/) · [ros2_tracing](https://arxiv.org/abs/2201.00393) · [message-flow analysis](https://arxiv.org/abs/2204.10208) · [ACM reaction-time analysis](https://dl.acm.org/doi/10.1145/3609390) · [pyCPA](https://pycpa.readthedocs.io/en/latest/modules/path_analysis.html)

Momentics analyzes thread interaction and priority inversion. PulseGuard-RT already provides an offline QNX latency dashboard with CI checks. Those findings ruled out a general scheduling dashboard. AgeScope instead makes a sample-to-consumption assertion that can remain undecidable when evidence is lost. The boot fallback would pair QNX startup timing with declarations in an IFS buildfile. QNX already documents both primitives. [Momentics](https://qnx.com/developers/docs/8.0/com.qnx.doc.ide.userguide/topic/detecting_priority_inversion.html) · [PulseGuard-RT](https://github.com/samertall/pulseguard-rt) · [timestamp](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.fastboot/topic/fb_timestamp.html) · [mkifs](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/m/mkifs.html)

Inference admission, rejection and early exit all have meaningful baselines. Clockwork studies predictable DNN service, SelectiveNet learns rejection and ClassyNet explores edge early exits. NVIDIA's reference applications already expose instrumentation for video inference. Device-specific model timing and well-labeled data would be essential to a stronger claim in these tracks. [Clockwork](https://arxiv.org/abs/2006.02464) · [SelectiveNet](https://proceedings.mlr.press/v97/geifman19a) · [ClassyNet](https://ieeexplore.ieee.org/abstract/document/10365527/) · [DeepStream](https://github.com/NVIDIA/DeepStream/blob/main/docs/text/DS_ref_app_deepstream.mdx)

ROS perception graphs illustrate timing and freshness risks in robotics and automotive software. Industrial field networks explicitly define synchronized time domains. Research on surgical-device networks examines bounded communication delays, while OpenICE documents the difficulty of integrating medical devices. AgeScope's experiment uses a local synthetic sensor workload. These applications motivate the engineering question and supply no field validation. [RTCSA case study](https://ieeexplore.ieee.org/abstract/document/11662193/) · [OPC Foundation](https://reference.opcfoundation.org/specs/OPC-10000-82/full) · [medical timing study](https://link.springer.com/article/10.1007/s11548-026-03801-1) · [OpenICE design](https://biomed.mgb.org/main/NewsItems/MiddlewareRequirementsforICE.pdf)

QNX channels allow synchronous send, receive and reply. The receiver can inherit the sender's priority. Mutex protocols, runnable-thread priorities and QPLMS process supervision address separate classes of scheduling and recovery problems. A reply's latency cannot reveal pre-send sample residency. Capturing user markers alongside instrumented kernel events connects the two timescales while keeping queries off the target. [QNX IPC](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.sys_arch/topic/ipc_Sync_messaging.html) · [inheritance](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.sys_arch/topic/ipc_Priority_inheritance_messages.html) · [scheduling](https://qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.sys_arch/topic/kernel_Scheduling_priority.html) · [synchronization](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.sys_arch/topic/kernel_SYNCHRO.html) · [QPLMS](https://qnx.com/developers/docs/8.0/com.qnx.doc.plms/topic/plms_overview.html) · [QNX ports and samples](https://github.com/qnx)

## Competition intelligence

The sponsor lists Sheridan Ethier (middleware engineering), Patrick Murtha (product management), Cris Sinnott (open-source engineering), Andy Gryc (developer ecosystem), Dongkai Guo (software development), John Dallas (academic partnerships), Morgan McKeen (developer engagement marketing), Mike Shane (systems software) and John Hanam (developer relations). The public roles informed the choice to pair auditable raw input with a beginner walkthrough. Individual judging preferences are unknown. QNX's earlier winners list identifies AgniSense (QNX India eHack) for cockpit safety and Omni-Assist (YHack 2026) for accessible mobility. Schedulix is a public QNX E-HACK repository. The Global event is still accepting entries, with winners scheduled for February 2027. [Event and judges](https://qnx.devpost.com/) · [earlier projects and winners](https://qnx.software/en/blog/2026/qnx-hackathon-projects-2026h1) · [Schedulix](https://github.com/Abdul99Aleem/Schedulix) · [schedule](https://qnx.devpost.com/details/dates)

The rules permit host tools targeting SDP 8.0. Technical implementation, design, impact and innovation/AI creativity carry equal weight after a viability screen. The deadline is 15 December at 14:00 EST, corresponding to 16 December at 00:30 IST. The headline figure is $50,000. See the final submission audit for award combinations and entry checks. [Official rules](https://qnx.devpost.com/rules) · [event listing](https://qnx.devpost.com/)
