# AgeScope voiceover · 2 minutes 44 seconds

Record one quiet take on your phone. Start the timer with your first word. Pause briefly between cues and use the times as a guide. A little variation is fine. Pronounce QNX “cue en ex,” CI “see eye,” and AgeScope “age scope.” Send the original M4A, WAV or MP3. I can trim pauses and line it up with the footage.

**0:00–0:13**  
How old was the information when the client actually used it? A reply can arrive on time, even when the sensor reading inside it is already stale. AgeScope lets a developer follow that reading back to its acquisition.

**0:13–0:25**  
Here I'm analyzing one of five measured Linux benchmark traces. The workload deliberately reuses samples and introduces delays. Each request carries a sample identity, so the tool can follow reuse across requests.

**0:25–0:40**  
This is the interactive report, served locally. The ledger lets me move between requests from this same recording. Request one uses a fresh sample. Now I'll go back to request three.

**0:40–0:54**  
Request three used sample two. Its round trip took 0.419 milliseconds. At consumption, the reading was 15.281 milliseconds old. The freshness budget was five milliseconds.

**0:54–1:07**  
Open the trace evidence. Line eight records acquisition. Line thirteen records the send, and line sixteen records consumption. The reading was already over budget before the client sent its request.

**1:07–1:22**  
What if the last marker disappears? Here I've opened a measured trace with one use record deliberately removed. Filtering for unknown isolates the affected request. Without a consumption timestamp, its age stays unknown.

**1:22–1:34**  
Now for a build comparison. The absolute budget is fifty milliseconds, with a separate two millisecond limit on how much older a matched sample may become.

**1:34–1:49**  
These are two separately compiled Linux builds. The candidate adds a six millisecond wait before consumption. Both builds satisfy the absolute limit. The paired gate still exits one. The recorded ages show the increase for each request.

**1:49–2:05**  
A different input adds a second send that names a conflicting sample. Here is the extra line. The gate exits three. The other request still has a supported failure, and the report preserves that finding.

**2:05–2:27**  
For the QNX integration, these are actual thread records from an independently published QNX 8.0.0 virtual machine capture. The host decoder identifies twenty five records across thirteen threads. This excerpt has no application markers, so it cannot supply a sample age.

**2:27–2:44**  
The automated checks replay the archived results and exercise the dashboard controls. Synthetic fixtures test the marker join. The native adapter still needs a licensed target run. What a developer gets today is a host tool that shows which sample regressed, and the evidence behind the decision.
