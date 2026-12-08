import json
import subprocess
import numpy as np

from app.config import MAX_DURATION, SAMPLE_RATE

class AudioError(ValueError):
    pass

def load_audio(path):
    try:
        probe = subprocess.run(['ffprobe', '-protocol_whitelist','file,pipe','-format_whitelist','mp3,wav,mov,flac,aiff,ogg', '-v', 'error', '-select_streams', 'a:0', '-show_entries', 'stream=sample_rate,channels,codec_name:format=duration,format_name', '-of', 'json', str(path)], capture_output=True, text=True, timeout=20, check=True)
        info = json.loads(probe.stdout)
        stream = info['streams'][0]
        duration = float(info['format']['duration'])
        sr, channels = int(stream['sample_rate']), int(stream['channels'])
        if not 0 < duration <= MAX_DURATION:
            raise AudioError(f'Audio duration must be greater than zero and at most {MAX_DURATION:g} seconds.')
        if channels < 1 or sr < 1:
            raise AudioError('Invalid audio metadata.')
        # Decode once, with bounded output; no shell and no modification of the source.
        proc = subprocess.run(['ffmpeg', '-v', 'error', '-nostdin','-protocol_whitelist','file,pipe','-format_whitelist','mp3,wav,mov,flac,aiff,ogg', '-i', str(path), '-map', '0:a:0', '-ac', '1', '-ar', str(SAMPLE_RATE), '-t',str(MAX_DURATION+1),'-f', 'f32le', '-'], capture_output=True, timeout=180, check=True)
        y = np.frombuffer(proc.stdout, dtype='<f4').copy()
        if len(y) < SAMPLE_RATE // 4 or len(y) > MAX_DURATION * SAMPLE_RATE or not np.isfinite(y).all():
            raise AudioError('Audio is empty, invalid, or exceeds the duration limit.')
        return y, {'duration': len(y)/SAMPLE_RATE, 'sample_rate': sr, 'channels': channels, 'format': stream.get('codec_name', 'unknown')}
    except AudioError:
        raise
    except (subprocess.SubprocessError, OSError, ValueError, KeyError, IndexError, json.JSONDecodeError) as exc:
        raise AudioError('Could not decode audio. The file may be empty, corrupted, or unsupported; FFmpeg and ffprobe are required.') from exc
