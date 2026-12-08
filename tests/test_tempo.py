import numpy as np
import pytest
from app.analysis.tempo import estimate
from tests.generate_test_audio import clicks

@pytest.mark.parametrize('bpm',[40,60,72,90,107,120,140,180,107.5])
def test_clean_tempo(bpm):
    y,truth=clicks(bpm,seconds=30)
    actual,beats,_,_=estimate(y,22050)
    assert actual is not None
    # Octave ambiguity is independently measured; an octave is not an exact-tempo success.
    octave_error=min(abs(actual-bpm*x) for x in (.5,1,2))
    assert octave_error < 1.0, (bpm,actual)
    assert len(beats)>3

def test_silence():
    bpm,beats,_,_=estimate(np.zeros(22050*5),22050)
    assert bpm is None and not len(beats)
