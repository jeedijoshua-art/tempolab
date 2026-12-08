"""Run with python -m tests.benchmark. F1 uses one-to-one matches within 20 ms."""
import json
import resource
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import soundfile as sf
from app.analysis.pipeline import analyze

SR = 22050


def fixture(bpm, kind):
    rng = np.random.default_rng(471)
    duration = 26
    noise = .014 if kind in ('noise', 'aperiodic') else .00002
    y = rng.normal(0, noise, SR * duration)
    beats = []
    group = {'compound': 2, 'odd': 5}.get(kind, 4)
    t = 2.17
    def hit(start, amplitude, hz):
        i = int(start * SR)
        samples = np.arange(min(1000, len(y) - i)) / SR
        y[i:i+len(samples)] += amplitude*np.exp(-samples*100)*np.sin(2*np.pi*hz*samples)
    while t < duration - 1:
        i = len(beats)
        beats.append(t)
        period = 60/(bpm + (18*t/duration if kind == 'drift' else 24*(t>13) if kind == 'step' else 0))
        if kind != 'missing' or i%9 != 5:
            gain = .02 if kind == 'quiet' and t>10 else 1
            hit(t, gain*(.85 if i%group==0 else .44), 880)
        if kind in ('straight','odd','compound','syncopated','octave'):
            fractions = (1/3, 2/3) if kind=='compound' else (.5,)
            for f in fractions:
                hit(t+period*f, .4 if kind=='octave' else .35 if kind=='syncopated' and i%3==1 else .095, 2200)
        t += period
    if kind=='aperiodic':
        return rng.normal(0,.01,len(y)), [], [], None
    return y, beats, beats[::group], {'straight':'4/4','odd':'5/4','compound':'6/8'}.get(kind)


def f1(reference, observed):
    i = j = hits = 0
    while i<len(reference) and j<len(observed):
        error = observed[j]-reference[i]
        if abs(error)<=.020:
            hits+=1
            i+=1
            j+=1
        elif error<0:
            j+=1
        else:
            i+=1
    return 2*hits/max(1,len(reference)+len(observed))


def main():
    cases = [(b,'clean') for b in (40,60,63,72,90,107,120,126,140,180,107.53)]
    cases += [(93.7,k) for k in ('straight','odd','compound','syncopated','missing','octave','quiet','noise','drift','step','aperiodic')]
    rows=[]
    with tempfile.TemporaryDirectory() as directory:
        path=Path(directory)/'fixture.wav'
        for bpm, kind in cases:
            y, beats, bars, signature=fixture(bpm,kind)
            sf.write(path,y,SR)
            start=time.perf_counter()
            r=analyze(path,'fixture.wav')
            errors=[]
            j=0
            for beat in beats:
                while j<len(r.beats) and r.beats[j]<beat-.020:
                    j+=1
                if j<len(r.beats) and abs(r.beats[j]-beat)<=.020:
                    errors.append(1000*abs(r.beats[j]-beat))
                    j+=1
            rows.append(dict(matches=len(errors), reference_count=len(beats), estimate_count=len(r.beats),
                             timing_ms=errors, first_error_ms=1000*abs(r.first_beat-beats[0]) if r.first_beat is not None and beats else None,
                             kind=kind,truth=bpm if beats and kind not in ('step','drift') else None,bpm=r.bpm,beat_f1=f1(beats,r.beats),bar_f1=f1(bars,r.downbeats),meter=r.time_signature,label=signature,seconds=time.perf_counter()-start,stability=r.stability))
    print(json.dumps(dict(rows=rows,peak_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/(1048576 if sys.platform=='darwin' else 1024)),indent=2))

if __name__=='__main__':
    main()
