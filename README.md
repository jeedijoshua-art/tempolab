# TempoLab V1.0.0

Run from the project directory on macOS. The interface and API share one local server.

```sh
cd tempolab
./run.sh
```

Open http://127.0.0.1:8000. Stop with Ctrl-C. On a fresh checkout run `./setup.sh` first using Python 3.12. FFmpeg and ffprobe must be on PATH. No weights, accounts or external services are required. If the port is busy, use `PORT=8001 ./run.sh`. An “operation not permitted” error during bind means the launching environment must allow loopback listeners.

## Working with a track

Browse or drop MP3, WAV, M4A, FLAC, AIFF or OGG audio. Analysis reads the complete recording and reports progress from the worker. Browser playback uses the original local file. Convert a copy to WAV if the browser cannot decode it. Zoom and pan the waveform before clicking to seek. The marker density changes with the displayed duration. Gold lines are bar starts.

The result cards always show the original analysis. Detected mode follows its timestamps, including variable timing. Fixed BPM uses a constant pulse. Manual beat grid retains the detected timing and lets you move an individual beat. Select that mode, click the waveform near a beat to highlight it, use the seek slider to select its destination, then choose “Move selected beat here”. Fine offsets shift the manual grid. The original timestamps remain available in Detected mode. Choose a candidate, halve/double the pulse, tap several times, enter a BPM, or change the first beat offset. “First beat here” moves the start of the grid. “Downbeat here” starts a new fixed grid with a bar accent at the playhead. “Reset to detected” discards corrections. Logic settings reflect the active grid and include a quarter-note conversion for compound and eighth-note pulses. A single project tempo cannot reproduce a variable recording.

Click gain covers −60 dB through +18 dB with unity as its default. Mute and Reset gain are independent of song volume. The accent slider adjusts downbeat level. Five synthesized click presets share a short attack envelope. The meter reads the click bus before the combined output soft limiter. The limiter has no lookahead and leaves headroom below full scale.

## Analysis

FFmpeg reads metadata and decodes one local mono analysis signal at 22.05 kHz. NumPy/SciPy compute positive spectral changes in four frequency bands in bounded FFT batches. Relative local attack magnitude suppresses weak subdivisions. Candidate periods come from autocorrelation and inter-onset intervals, including octave and ternary relationships. Selection scores recurrence, coverage and intervening attacks. A phase tracker scores recurrent opening phases and checks alternating attack brightness and level for subdivision evidence. It follows local onsets, tolerates misses and refits the stable interval against indexed beat times. Nine-second overlapping windows reject isolated outliers. Missing measurements create breaks in the tempo graph. Stability and confidence are heuristic. Weak rhythms, long rests, polyrhythms and expressive timing remain challenging.

Meter scoring compares accent groups of 2, 3, 4, 5 and 7, their strongest phases, and evidence for binary versus ternary subdivisions. Possible written interpretations include 2/4, 3/4, 4/4, 5/4, 7/8 and compound 6/8, 9/8 and 12/8. The odd-meter hypotheses depend on the detected pulse. A repeated group of seven eighth notes can be followed differently by a performer. The algorithm abstains when the notation evidence is weak. Meter changes are unsupported.

The canvas uses signed min/max buckets, a capped 2× backing scale and separate playhead. The metronome streams media through a shared Web Audio output and schedules timestamped oscillators up to 90 ms ahead. Pause, seek, waiting and grid changes cancel queued oscillators. Playback does not require a second full-song decoded buffer. Physical output latency and browser media-clock precision can affect audible alignment.

## Limits and API

Defaults are 100 MiB per file, 900 seconds decoded duration, one active analysis and three admitted analyses including queued work. Configure via `TEMPOLAB_MAX_UPLOAD_MB`, `TEMPOLAB_MAX_DURATION_SECONDS`, `TEMPOLAB_MIN_BPM` and `TEMPOLAB_MAX_BPM` (default search 28–320). Use positive limits and a minimum BPM below the maximum. Completed job results are held briefly in bounded process memory. Audio temporary files are removed after processing. The original remains unchanged.

GET / and GET /api/health serve the interface and health status. POST /api/analyze returns the complete result. POST /api/jobs accepts a multipart file and returns an id for GET /api/jobs/{id}. Existing absolute waveform peaks remain available alongside signed waveform_peaks.

## Verification

```sh
.venv/bin/python -m pip install -r requirements-test.txt
.venv/bin/python -m pytest -q
.venv/bin/python -m tests.benchmark
```

Open `tests/offline_audio.html` in a Web Audio browser to render and measure actual click onset times. See [release measurements](benchmarks/RELEASE.md), [earlier benchmark results](benchmarks/REPORT.md) and [model review](MODEL_REVIEW.md). No independently annotated music corpus was available locally. The measurements describe the included synthetic recordings. Safari playback, actual audio-device latency and real-world meter accuracy remain unverified.

FastAPI and Uvicorn serve vanilla HTML, CSS and JavaScript. NumPy, SciPy and FFmpeg handle analysis. Uploads stay on the local server. A 900-second stereo track decoded into a second 48 kHz float playback buffer would use about 330 MiB, so playback remains streamed. Safari activation, physical output offsets and encoder-specific browser decoding still need live verification.
