import asyncio
import os
import tempfile
import threading
import time
import uuid
from pathlib import Path
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from app.analysis.audio_loader import AudioError
from app.analysis.pipeline import analyze
from app.config import MAX_UPLOAD_BYTES
from app.schemas import AnalysisResult

ROOT=Path(__file__).resolve().parent.parent
app=FastAPI(title='TempoLab', version='1.0.0')
app.mount('/static', StaticFiles(directory=ROOT/'static'), name='static')
semaphore=threading.BoundedSemaphore(1)
jobs={}
lock=threading.Lock()

@app.get('/')
def index(): return FileResponse(ROOT/'static'/'index.html')

@app.get('/api/health')
def health(): return {'status':'ok'}

class UploadLimit:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http' or scope['method'] != 'POST':
            return await self.app(scope, receive, send)
        remaining = MAX_UPLOAD_BYTES + 65536  # multipart envelope
        async def bounded_receive():
            nonlocal remaining
            message = await receive()
            remaining -= len(message.get('body', b''))
            if remaining < 0:
                from starlette.formparsers import MultiPartException
                raise MultiPartException('Upload exceeds the configured limit.')
            return message
        await self.app(scope, bounded_receive, send)


app.add_middleware(UploadLimit)
slots = threading.BoundedSemaphore(3)


async def save_upload(file):
    suffix=Path(file.filename or '').suffix.lower()
    if suffix not in {'.mp3','.wav','.m4a','.flac','.aiff','.aif','.ogg'}:
        raise HTTPException(400,'Unsupported file extension. Choose MP3, WAV, M4A, FLAC, AIFF or OGG.')
    name=Path((file.filename or 'audio').replace('\\','/')).name[:200]
    fd,path=tempfile.mkstemp(prefix='tempolab-',suffix=suffix)
    try:
        with os.fdopen(fd,'wb') as out:
            size=0
            while chunk:=await file.read(1024*1024):
                size+=len(chunk)
                if size>MAX_UPLOAD_BYTES: raise HTTPException(413,'File exceeds the configured upload limit.')
                out.write(chunk)
        if not size: raise HTTPException(400,'The uploaded file is empty.')
        return path,name
    except BaseException:
        os.unlink(path); raise
    finally: await file.close()

async def reserve_upload(file):
    if not slots.acquire(blocking=False):
        await file.close()
        raise HTTPException(429, 'Analysis queue is full. Try again shortly.')
    try:
        return await save_upload(file)
    except BaseException:
        slots.release()
        raise


def run_analysis(path,name,progress=lambda s:None):
    try:
        with semaphore: return analyze(path,name,progress)
    finally:
        os.unlink(path)
        slots.release()

@app.post('/api/analyze',response_model=AnalysisResult)
async def analyze_endpoint(file:UploadFile=File(...)):
    path,name=await reserve_upload(file)
    try: return await asyncio.shield(asyncio.to_thread(run_analysis,path,name))
    except AudioError as exc: raise HTTPException(400,str(exc)) from exc

def work(job,path,name):
    def progress(stage):
        with lock: jobs[job]['stage']=stage
    try:
        result=run_analysis(path,name,progress)
        with lock: jobs[job].update(status='complete',result=result.model_dump())
    except Exception as exc:
        with lock: jobs[job].update(status='error',error=str(exc) if isinstance(exc,AudioError) else 'Analysis failed unexpectedly.')

@app.post('/api/jobs')
async def create_job(file:UploadFile=File(...)):
    path,name=await reserve_upload(file); job=uuid.uuid4().hex
    with lock:
        now=time.time()
        for key in list(jobs):
            if jobs[key]['created']<now-3600 and jobs[key]['status']!='running': del jobs[key]
        completed = [key for key, value in jobs.items() if value['status'] != 'running']
        for key in completed[:-8]: del jobs[key]
        jobs[job]={'status':'running','stage':'Waiting for analysis','created':now}
    threading.Thread(target=work,args=(job,path,name),daemon=True).start()
    return {'id':job}

@app.get('/api/jobs/{job}')
def job_status(job:str):
    with lock:
        if job not in jobs: raise HTTPException(404,'Job not found.')
        return dict(jobs[job])
