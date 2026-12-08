from app.analysis.meter import estimate_meter
from tests.generate_test_audio import clicks

def test_meter_notation_not_fabricated():
    y,beats=clicks(120,meter=3)
    meter,group,downbeats,alternatives,confidence,reason=estimate_meter(y,22050,beats)
    assert meter is None
    assert confidence in ('Low','Undetermined')
    assert reason
