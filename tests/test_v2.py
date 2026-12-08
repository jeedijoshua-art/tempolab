import time
import numpy as np
import pytest
import soundfile as sf
from fastapi.testclient import TestClient
from app.main import app
from app.analysis.tempo import estimate,tempo_map
from tests.benchmark import fixture, f1, SR


@pytest.mark.parametrize('bpm',[40,63,107.53,126,180])
def test_transient_grid(bpm):
    audio,truth,_,_=fixture(bpm,'clean')
    actual,beats,_,_=estimate(audio,SR)
    assert abs(actual-bpm)<.1
    assert f1(truth,beats)>.98


def test_missing_interval_not_tempo_change():
    beats=np.delete(np.arange(0,28,.5),[12,34])
    points=tempo_map(beats,28)
    assert all(abs(p['bpm']-120)<.1 for p in points if p['bpm'])


def test_job_full_path(tmp_path):
    y,_,_,_=fixture(107.53,'straight')
    path=tmp_path/'source.wav'
    sf.write(path,y,SR)
    with TestClient(app) as client, path.open('rb') as audio:
        job=client.post('/api/jobs',files={'file':('source.wav',audio)}).json()['id']
        for _ in range(200):
            state=client.get('/api/jobs/'+job).json()
            if state['status']!='running':break
            time.sleep(.025)
        assert state['status']=='complete',state
        result=state['result']
        assert abs(result['bpm']-107.53)<.1
        assert len(result['waveform'])==len(result['waveform_peaks'])
        assert all(-1<=lo<=hi<=1 for lo,hi in result['waveform_peaks'])


@pytest.mark.parametrize('group,division,label',[(2,2,'2/4'),(3,2,'3/4'),(4,2,'4/4'),(5,2,'5/4'),(7,2,'7/8'),(2,3,'6/8'),(3,3,'9/8'),(4,3,'12/8')])
def test_subdivision_interpretations(group,division,label):
    from app.analysis.meter import estimate_meter
    y=np.zeros(30*SR)
    beats=np.arange(.3,29,.58)
    for i,t in enumerate(beats):
        for j in range(division):
            start=int((t+.58*j/division)*SR)
            gain=.9 if j==0 and i%group==0 else .45 if j==0 else .10
            samples=np.arange(800)/SR
            y[start:start+800]+=gain*np.exp(-100*samples)*np.sin(2*np.pi*640*samples)
    answer=estimate_meter(y,SR,beats)
    assert answer[0]==label
    assert f1(beats[::group],answer[2])==1
