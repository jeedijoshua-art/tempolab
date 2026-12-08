from fastapi.testclient import TestClient
from app.main import app
client=TestClient(app)
def test_health(): assert client.get('/api/health').json()=={'status':'ok'}
def test_index(): assert client.get('/').status_code==200
def test_corrupt():
    r=client.post('/api/analyze',files={'file':('broken.wav',b'not audio','audio/wav')})
    assert r.status_code==400
def test_empty():
    r=client.post('/api/analyze',files={'file':('empty.wav',b'','audio/wav')})
    assert r.status_code==400
