import time
import numpy as np
from app.config import SAMPLE_RATE
from app.analysis.audio_loader import load_audio
from app.analysis.tempo import estimate, tempo_map
from app.analysis.meter import estimate_meter
from app.schemas import AnalysisResult

def analyze(path, filename, progress=lambda stage: None):
    start=time.perf_counter(); progress('Reading audio')
    y, meta=load_audio(path); meta['filename']=filename
    peak=float(np.max(np.abs(y), initial=0)); warnings=[]
    # Uniform scaling preserves dynamics and accent ratios.
    if peak>0: y /= peak
    progress('Extracting rhythmic features')
    bpm, beats, alternatives, onset=estimate(y,SAMPLE_RATE,progress=progress)
    progress('Evaluating time signature')
    meter, grouping, downbeats, meters, mlevel, mreason=estimate_meter(y,SAMPLE_RATE,beats)
    progress('Validating results')
    mapping=tempo_map(beats,meta['duration']); values=np.array([p['bpm'] for p in mapping if p['bpm'] is not None]); changes=[]
    if bpm is None:
        confidence='Undetermined'; reason='Insufficient rhythmic evidence.'; stability='Undetermined'; warnings.append('No reliable beat grid could be established.')
    else:
        diffs=np.diff(beats); cv=float(np.std(diffs)/np.mean(diffs)) if len(diffs)>1 else 1
        confidence='Moderate' if len(beats)>=12 and cv<.08 else 'Low'
        reason='Beat intervals are consistent, but tempo octave and tracking errors remain possible.' if confidence=='Moderate' else 'Beat intervals or rhythmic evidence are inconsistent.'
        spread=float((np.percentile(values,85)-np.percentile(values,15))/np.median(values)) if len(values)>1 else 0
        stability='Stable' if len(values)>1 and spread<.025 else ('Variable' if len(values)>1 and spread>.07 else 'Some variation' if len(values)>1 else 'Undetermined')
        if stability=='Variable' and len(values)>=5:
            ordered=np.diff(values)
            if max(np.mean(ordered>0),np.mean(ordered<0))>=.8: stability='Gradual tempo drift'
        if stability in ('Variable','Gradual tempo drift'): changes.append('Local tempo varies substantially; inspect the tempo graph and beat grid.')
        warnings.append('Tempo may be perceived at half or double the reported pulse; verify the beat grid.')
    warnings.append('Meter and downbeats are experimental; bar accents cannot reliably identify written time signature.')
    if peak<1e-5: warnings.append('The recording is silent or extremely quiet.')
    edges=np.linspace(0,len(y),min(4096,len(y))+1,dtype=int)
    waveform=[round(float(np.max(np.abs(y[edges[i]:edges[i+1]]),initial=0)),4) for i in range(len(edges)-1)]
    peaks=[[round(float(y[a:b].min()),4),round(float(y[a:b].max()),4)] for a,b in zip(edges,edges[1:])]
    reliable=None
    for i in range(max(0,len(beats)-3)):
        group=np.diff(beats[i:i+4])
        if np.ptp(group)<.12*np.median(group):
            reliable=round(float(beats[i]),3)
            break
    return AnalysisResult(metadata=meta,bpm=round(bpm,2 if stability=='Stable' and len(beats)>=16 else 1) if bpm else None,bpm_unit=('dotted quarter' if meter in ('6/8','9/8','12/8') else 'eighth note' if meter=='7/8' else 'quarter note' if meter else 'detected pulse'),alternative_tempos=alternatives,tempo_confidence={'level':confidence,'explanation':reason},stability=stability,tempo_min=float(np.min(values)) if len(values) else None,tempo_max=float(np.max(values)) if len(values) else None,tempo_changes=changes,tempo_map=mapping,time_signature=meter,beats_per_bar=grouping,alternative_meters=meters,meter_confidence={'level':mlevel,'explanation':mreason},meter_changes='Not reliably supported',beats=[round(float(x),3) for x in beats],downbeats=downbeats,first_reliable_beat=reliable,first_downbeat=downbeats[0] if downbeats else None,first_detected_beat=round(float(beats[0]),3) if len(beats) else None,first_beat=round(float(beats[0]),3) if len(beats) else None,waveform=waveform,waveform_peaks=peaks,warnings=warnings,processing_seconds=round(time.perf_counter()-start,3))
