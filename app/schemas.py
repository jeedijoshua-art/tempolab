from pydantic import BaseModel

class Metadata(BaseModel):
    filename: str
    duration: float
    sample_rate: int
    channels: int
    format: str

class Confidence(BaseModel):
    level: str
    explanation: str

class TempoPoint(BaseModel):
    time: float
    bpm: float | None

class AnalysisResult(BaseModel):
    metadata: Metadata
    bpm: float | None
    bpm_unit: str
    alternative_tempos: list[float]
    tempo_confidence: Confidence
    stability: str
    tempo_min: float | None
    tempo_max: float | None
    tempo_changes: list[str]
    tempo_map: list[TempoPoint]
    time_signature: str | None
    beats_per_bar: int | None
    alternative_meters: list[str]
    meter_confidence: Confidence
    meter_changes: str
    beats: list[float]
    downbeats: list[float]
    first_detected_beat: float | None = None
    first_reliable_beat: float | None = None
    first_downbeat: float | None = None
    bar_one: float | None = None
    first_beat: float | None
    waveform_peaks: list[tuple[float,float]] = []
    waveform: list[float]
    warnings: list[str]
    processing_seconds: float
