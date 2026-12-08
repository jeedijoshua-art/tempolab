import numpy as np

def clicks(bpm=120, seconds=20, meter=4, sr=22050, intro=1, noise=0, drift=0):
    rng=np.random.default_rng(42); y=rng.normal(0,noise,int(sr*seconds)).astype(np.float32); beats=[]; t=float(intro); i=0
    while t<seconds-.1:
        beats.append(t); n=int(sr*.035); env=np.exp(-np.arange(n)/(sr*.006)); pulse=np.sin(2*np.pi*1400*np.arange(n)/sr)*env*(1 if i%meter==0 else .45); j=int(t*sr); y[j:j+n]+=pulse[:max(0,min(n,len(y)-j))]; t+=60/(bpm+drift*t/seconds); i+=1
    return y,np.array(beats)
