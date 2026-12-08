# TempoLab V1.0.0

- Added five local synthesized clicks, automated dB gain, mute, independent accent level, pre-limiter peak meter and an instantaneous soft limiter.
- Added a manual grid with individual beat edits, coarse and fine offsets, selected beat highlighting and waveform time labels.
- Refined opening phase selection, stable-grid outlier handling and octave selection using recurrent differences in attack timbre and intensity.
- Added first reliable beat and first downbeat fields. Bar one is left unspecified until a musician identifies it.
- Added codec, phase, gain and long-duration scheduling regressions plus a browser offline PCM verification page.
- Removed unused Librosa and Uvicorn standard extras from runtime installation. Test dependencies are separate.
- See the release measurements for synthetic accuracy, runtime and verification limits.
