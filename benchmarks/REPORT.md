# TempoLab V2 verification

The baseline was executed before editing the analysis engine. Both runs used the same Python 3.12 environment and 22 deterministic, 26-second WAV recordings. The original suite passed 15 tests. V2 passed 31. The test client emitted one Starlette deprecation warning.

| Measurement | Original | V2 |
|---|---:|---:|
| Exact pulse within 4%, 19 constant-tempo cases | 18/19 | 18/19 |
| Octave-tolerant pulse within 4% | 19/19 | 19/19 |
| Half-time / double-time errors | 1 / 0 | 0 / 1 |
| Mean absolute BPM error | 4.783 | 4.933 |
| Median absolute BPM error | 0.030 | 0.000 |
| Mean absolute relative BPM error | 2.69% | 5.26% |
| Beat F1, macro average across 21 rhythmic cases | 0.864 | 0.977 |
| Downbeat F1, same cases | 0.868 | 0.950 |
| Correct written meter on three labelled subdivision patterns | 0/3 | 3/3 |
| Meter abstentions across all 22 cases | 22 | 18 |
| Pulse abstentions on the one aperiodic case | 0/1 | 1/1 |
| First analysis in fresh Python process | 1.052 s | 0.089 s |
| Median of remaining analyses | 0.115 s | 0.091 s |
| Peak Python process RSS over benchmark | 378.3 MiB | 150.4 MiB |

F1 uses one-to-one matches within 20 ms. Relative error divides absolute BPM error by the annotated BPM. A half-time error is within 4% of half the annotation and double time is defined analogously. Variable-tempo and aperiodic fixtures have no scalar tempo annotation. Meter denominators are the generator's chosen interpretation. Eight additional classifier tests use known beat times, which isolates grouping and subdivision interpretation from beat tracking.

All 11 clean V2 fixtures returned the annotated BPM to the displayed precision and achieved beat and downbeat F1 of 1.0. The remaining octave failure was 187.4 BPM on a 93.7 BPM rhythm with nearly equal offbeats. The baseline instead missed the 180 BPM clean fixture. Doubling has a larger absolute and relative cost than halving. The noise fixture had beat F1 of 0.883. The drift and step fixtures returned “Gradual tempo drift” and “Variable” respectively.

Times include decode and the analysis pipeline, exclude fixture generation and interpreter startup, and use the existing machine caches. Peak RSS includes the fixture generator and imported Python libraries but excludes FFmpeg child processes and the browser. A separate fresh process imported the application and verified the health and root routes in-process in 0.63 seconds wall time.

The macOS JavaScriptCore regression executes the production scripts with controlled clocks and geometry. It checked 200 repeated canvas draws at a reported 3× device scale (capped at 2×), zoomed seeking, 119 expected scheduled beats over a simulated 60 seconds, 100 stop/restart cycles, fixed-tempo halving/doubling, offset changes and restoration. Scheduled time error under the ideal controlled clocks was below one nanosecond. This test measures arithmetic and cancellation bookkeeping. SafariDriver exited before creating a browser session. Browser layout, real audio latency, device synchronization and long-session browser memory remain unmeasured.

The API passed actual WAV upload, decoding, job polling and result validation through FastAPI's in-process transport. Uvicorn initialized, then the sandbox denied binding the loopback port. Launch from Terminal for live use. The reference recording that prompted the 63.17 BPM example and independent annotated real-world music were unavailable. No recommendation about that recording’s musical pulse follows from these tests.

Per-recording data: [baseline](baseline.json) and [V2](v2.json).
