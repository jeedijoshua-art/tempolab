# TempoLab V1.0.0 release measurements

The existing implementation and release candidate ran on identical deterministic 26-second fixtures on one Apple Silicon Mac. There were 19 constant-tempo recordings, two varying-tempo recordings and one aperiodic noise recording. One-to-one event matching uses a 20 ms tolerance. Timing quantiles describe matched events only. Precision and recall also count extra or missing beats.

| Metric | Before | Release candidate |
|---|---:|---:|
| Mean absolute BPM error | 4.9332 | 0.0016 |
| Median absolute BPM error | 0.0000 | 0.0000 |
| Exact pulse within 4% | 18/19 | 19/19 |
| Half time | 0/19 | 0/19 |
| Double time | 1/19 | 0/19 |
| Beat precision (pooled) | 0.9484 | 0.9962 |
| Beat recall (pooled) | 0.9950 | 0.9962 |
| Beat F1 (macro) | 0.9772 | 0.9961 |
| Downbeat F1 (macro) | 0.9502 | 0.9710 |
| Labelled meter | 3/3 | 3/3 |
| Matched beat error median / p95 (ms) | 0.238 / 0.465 | 0.238 / 0.465 |
| First detected beat error median / worst (ms) | 0.000 / 2170.000 | 0.000 / 0.000 |
| Warm median analysis (s) | 0.091 | 0.093 |
| Python peak RSS (MiB) | 148.5 | 148.6 |

The suite includes clean integer and decimal tempos, quiet sections, missing beats, extra subdivisions, syncopation, noise and compound and odd meter. The former double-time case is a synthetic pattern with alternating attack timbres. It is part of the development suite. No held-out independently annotated music was evaluated. FFT and decoding timings include FFmpeg invocation, and peak RSS covers Python and fixture generation but excludes child processes and browser memory.

Thirty-six automated tests passed. Extra codec tests re-encoded identical ground truth as 44.1 kHz WAV and FLAC and 48 kHz MP3 and M4A. Each met 0.1 BPM, median <10 ms and p95 <20 ms thresholds. Browser-specific encoder padding remains unmeasured. All eight candidate meter interpretations were additionally tested using known beat times.

The production scheduler passed controlled-clock JavaScriptCore tests for 30, 180, 300 and 600 seconds with uneven scheduler wakeups. Every timestamp, including beginning, middle and end, was within 1 ns of its requested time with ideal media and audio clocks. No expected events were missing or duplicated. This is an arithmetic bound, not a physical latency measurement. The tests also exercised cancellation, seek/restart, gain boost, mute, unity reset and mode edits. SafariDriver did not start and headless Chrome exited before rendering. An offline PCM test page is included; actual rendered onsets, live Safari synchronization, audible gain and hardware latency remain unverified.

The direct API, queued upload, root page and health endpoints passed in-process tests. The server initialized but the execution environment denied loopback binding. A local Terminal launch and Safari listening test remain release checks.
