"""Chunked spectral flux, event-pair pulse scoring, and adaptive phase tracking."""
import os
import numpy as np
from scipy.ndimage import median_filter
from scipy.signal import find_peaks, correlate

MIN_BPM = float(os.getenv('TEMPOLAB_MIN_BPM', '28'))
MAX_BPM = float(os.getenv('TEMPOLAB_MAX_BPM', '320'))


def features(y, sr, hop):
    size = 512
    window = np.hanning(size)
    freq = np.fft.rfftfreq(size, 1/sr)
    edges = np.searchsorted(freq, [0, 220, 1000, 4000])
    padded = np.pad(y, (size-hop, size))
    frames = np.lib.stride_tricks.sliding_window_view(padded, size)[::hop]
    onset = np.empty(len(frames))
    previous = np.zeros(size//2+1)
    for start in range(0, len(frames), 1024):
        spectrum = np.log1p(4*np.abs(np.fft.rfft(frames[start:start+1024]*window)))
        delta = np.maximum(0, np.diff(spectrum, axis=0, prepend=previous[None]))
        previous = spectrum[-1]
        bands = np.add.reduceat(delta, edges, axis=1)
        onset[start:start+len(delta)] = np.sum(np.sqrt(bands), axis=1)
    return np.maximum(0, onset-median_filter(onset,size=17))


def nearest(times, points):
    right = np.clip(np.searchsorted(times, points), 0, len(times)-1)
    left = np.maximum(0, right-1)
    return np.where(abs(times[left]-points)<abs(times[right]-points),left,right)


def rank_periods(times, amps, onset, step):
    minimum, maximum = 60/MAX_BPM, 60/MIN_BPM
    ac = correlate(onset-onset.mean(),onset-onset.mean(),mode='full',method='fft')[len(onset)-1:]
    lags = find_peaks(ac[:int(maximum/step)+2])[0]
    lags = lags[(lags*step>=minimum)&(lags*step<=maximum)]
    candidates = list(lags[np.argsort(ac[lags])[-12:]]*step)
    # Add the dominant inter-onset modes, including their subdivision interpretations.
    diff = np.diff(times)
    hist, bins = np.histogram(diff, bins=np.arange(.02,maximum+.015,.01))
    for j in np.argsort(hist)[-5:]:
        sample = diff[(diff>=bins[j])&(diff<bins[j+1])]
        if len(sample): candidates.append(float(np.median(sample)))
    candidates = sorted({round(float(p)*k,4) for p in candidates for k in (.5,1,2,3) if minimum<=p*k<=maximum})
    weights = np.minimum(amps,np.quantile(amps,.9))
    scores=[]
    for p in candidates:
        target=times+p
        idx=nearest(times,target)
        alignment=np.exp(-.5*((times[idx]-target)/min(.055,p*.09))**2)
        # Alignment alone rewards every integer multiple. Count pulse steps per salient onset.
        continuity=np.average(alignment,weights=weights)
        paired=np.minimum(weights,weights[idx])*alignment
        occupancy=min(1., paired.sum()/max(weights.mean()*(times[-1]-times[0])/p,1e-9))
        lag=min(len(ac)-1,round(p/step))
        score=.55*continuity+.25*occupancy+.20*max(0,ac[lag]/max(ac[0],1e-9))
        # Prefer an immediate recurrence over skipping equally salient intervening events.
        between=(np.searchsorted(times,target-.06*p)-np.arange(len(times))-1).clip(0)
        score-=.14*np.average(np.minimum(between,3),weights=weights)
        scores.append((score,p))
    return sorted(scores,reverse=True)


def phase_origin(times, amps, period):
    """Choose the earliest attack supported by a recurring phase in the opening."""
    candidates = np.flatnonzero(times < times[0] + 8*period)[:64]
    scores = []
    for i in candidates:
        expected = times[i] + period * np.arange(8)
        expected = expected[expected <= times[-1]+.04]
        idx = nearest(times, expected)
        distance = np.abs(times[idx]-expected)
        reference=max(np.percentile(amps[candidates],80),1e-8)
        score = np.sum(np.minimum(1,amps[idx]/(.45*reference))*np.exp(-.5*(distance/min(.045,.09*period))**2))
        scores.append(score)
    best = max(scores)
    winner=candidates[next(i for i, score in enumerate(scores) if score >= best-.65)]
    # A later, unbroken run can identify the phase even if an early attack
    # is missing. Recover earlier attacks that agree with that phase.
    current=winner
    local_period=period
    while current>0:
        found=False
        for steps in (1,2):
            expected=times[current]-steps*local_period
            previous=int(nearest(times, expected))
            if previous>=current:continue
            interval=(times[current]-times[previous])/steps
            if abs(interval/local_period-1)<.16 and amps[previous]>.16*amps[winner]:
                current=previous
                local_period=.6*local_period+.4*interval
                found=True
                break
        if not found:break
    return current


def timbre_pulse(y, sr, beats):
    """An alternating high subdivision and stronger low attack can mark one pulse."""
    if len(beats)<16:
        return beats
    levels, brightness = [], []
    for t in beats:
        start=max(0,round(t*sr))
        attack=y[start:start+round(.035*sr)]
        if len(attack)<4:return beats
        rms=np.linalg.norm(attack)+1e-8
        levels.append(rms)
        brightness.append(np.linalg.norm(np.diff(attack))/rms)
    count=len(beats)//2*2
    levels=np.array(levels[:count]).reshape(-1,2)
    brightness=np.array(brightness[:count]).reshape(-1,2)
    low=np.argmin(np.median(brightness,axis=0))
    high=1-low
    contrasts=(brightness[:,high]>1.6*brightness[:,low]) & (levels[:,low]>1.05*levels[:,high])
    if contrasts.mean()>.85 and np.median(np.diff(beats))/np.mean(np.diff(beats))>.96:
        return beats[low::2]
    return beats


def track(times, amps, period):
    # Follow period changes only when supported by successive local intervals.
    origin=phase_origin(times, amps, period)
    beats=[times[origin]]
    while beats[-1]+period*.60<=times[-1]:
        target=beats[-1]+period
        lo,hi=np.searchsorted(times,[target-.32*period,target+.32*period])
        if lo==hi:
            later=np.searchsorted(times,target)
            if later>=len(times):break
            if times[later]-target>2*period:
                beats.append(times[later])
                continue
            beats.append(target)
            continue
        delta=times[lo:hi]-target
        likelihood=amps[lo:hi]**.4*np.exp(-.5*(delta/(period*.15))**2)
        chosen=times[lo+np.argmax(likelihood)]
        period=.65*period+.35*(chosen-beats[-1])
        beats.append(chosen)
    return np.asarray(beats)


def estimate(y,sr,hop=110,progress=lambda stage:None):
    onset=features(y,sr,hop)
    none=(None,np.array([]),[],onset)
    if onset.max(initial=0)<1e-6:return none
    floor=np.median(onset)+.08*np.percentile(onset,99)
    peaks=find_peaks(onset,height=max(.005*onset.max(),floor),distance=max(1,int(.055*sr/hop)),prominence=max(floor*.6,.001))[0]
    if len(peaks)<5:return none
    # FFT windows see the attack across several frames. Refit the leading energy edge.
    times=[]
    for frame in peaks:
        center=frame*hop
        a=max(0,center-512); b=min(len(y),center+hop)
        segment=np.abs(y[a:b])
        if not len(segment):continue
        threshold=max(.12*segment.max(),2*np.median(segment[:max(1,len(segment)//5)]))
        crossings=np.flatnonzero(segment>=threshold)
        times.append((a+crossings[0] if len(crossings) else center)/sr)
    times=np.asarray(times); amps=onset[peaks[:len(times)]]
    progress('Detecting tempo')
    # Use local loudness to separate attacks from weak subdivisions. A moving
    # reference follows level changes between sections of the recording.
    magnitude=np.asarray([np.max(np.abs(y[max(0,int(t*sr)-hop):min(len(y),int(t*sr)+4*hop)]),initial=0) for t in times])
    left=np.searchsorted(times,times-1.8)
    right=np.searchsorted(times,times+1.8)
    reference=np.array([np.quantile(magnitude[a:b],.85) for a,b in zip(left,right)])
    keep=magnitude>=np.maximum(.31*reference,.001*np.max(magnitude))
    if np.count_nonzero(keep)>=5:
        times=times[keep]
        amps=magnitude[keep]
    # Discard leading diffuse noise when a later group of sharp attacks
    # establishes the pulse. Ratios are local so quiet rhythmic intros survive.
    contrasts=[]
    for t in times:
        i=int(t*sr)
        background=y[max(0,i-int(.08*sr)):max(0,i-int(.015*sr))]
        attack=y[max(0,i):i+int(.035*sr)]
        if len(background)<int(.015*sr):
            background=y[i+int(.05*sr):i+int(.10*sr)]
        bg=np.sqrt(np.mean(background**2)) if len(background) else 0
        fg=np.sqrt(np.mean(attack**2)) if len(attack) else 0
        contrasts.append(fg/max(1e-7,bg))
    clear=np.flatnonzero(np.asarray(contrasts)>3)
    if len(clear)>=5 and clear[0]>0 and np.median(np.asarray(contrasts)[:clear[0]])<1.4:
        times=times[clear[0]:]
        amps=amps[clear[0]:]
    ranked=rank_periods(times,amps,onset,hop/sr)
    if not ranked or ranked[0][0]<.39:return none
    _,period=ranked[0]
    ac=correlate(onset-onset.mean(),onset-onset.mean(),method='fft')[len(onset)-1:]
    if ac[min(len(ac)-1, round(period*sr/hop))]<.06*ac[0]:return none
    progress('Tracking beats and downbeats')
    beats=timbre_pulse(y,sr,track(times,amps,period))
    if len(beats)<5:return none
    intervals=np.diff(beats)
    slope=np.median(intervals)
    index=np.r_[0,np.cumsum(np.maximum(1,np.rint(intervals/slope)))]
    intercept=np.median(beats-index*slope)
    mask=abs(beats-index*slope-intercept)<min(.055,.1*slope)
    if mask.mean()>.82 and mask.sum()>=8:
        slope, intercept=np.polyfit(index[mask],beats[mask],1)
        fitted=intercept+slope*index
        # Replace isolated phase slips only on a demonstrably tight constant grid.
        residual=beats-fitted
        if np.quantile(abs(residual),.8)<.008:
            isolated=(abs(residual)>.020)&(abs(residual)<.13*slope)
            isolated[1:-1] &= (abs(residual[:-2])<.012)&(abs(residual[2:])<.012)
            isolated[[0,-1]]=False
            beats=np.where(isolated,fitted,beats)
    bpm=60/slope
    alternatives=[round(bpm*.5,2),round(bpm*2,2)]
    return float(bpm),beats,alternatives,onset


def tempo_map(beats,duration):
    points=[]
    for t in np.arange(0,duration,3):
        local=beats[(beats>=t-4.5)&(beats<t+4.5)]
        intervals=np.diff(local)
        value=None
        if len(intervals)>=4:
            med=np.median(intervals)
            good=intervals[abs(intervals-med)<.10*med]
            if len(good)>=max(4,.75*len(intervals)) and min(abs(local-t))<1.6*med:
                value=round(float(60/np.mean(good)),2)
        points.append({'time':float(t),'bpm':value})
    return points
