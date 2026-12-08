import subprocess
import numpy as np
import pytest
import soundfile as sf
from app.analysis.pipeline import analyze
from app.analysis.tempo import phase_origin
from tests.benchmark import fixture, SR


def test_pickup_and_missing_attack():
    truth=np.arange(1.12,12,.5)
    observed=np.r_[.86,np.delete(truth,3)]
    assert observed[phase_origin(observed,np.ones(len(observed)),.5)]==truth[0]


@pytest.mark.parametrize('codec,rate',[('wav',44100),('mp3',48000),('flac',44100),('m4a',48000)])
def test_decoder_alignment(tmp_path,codec,rate):
    source=tmp_path/'original.wav'
    path=tmp_path/('encoded.'+codec)
    audio,truth,_,_=fixture(107.53,'clean')
    sf.write(source,audio,SR)
    subprocess.run(['ffmpeg','-loglevel','error','-i',str(source),'-ar',str(rate),str(path)],check=True)
    result=analyze(path,path.name)
    assert result.metadata.sample_rate==rate
    assert abs(result.bpm-107.53)<.1
    assert len(result.beats)==len(truth)
    errors=np.abs(np.asarray(result.beats)-truth)
    assert np.median(errors)<.010 and np.percentile(errors,95)<.020
    assert abs(result.first_reliable_beat-truth[0])<.020
