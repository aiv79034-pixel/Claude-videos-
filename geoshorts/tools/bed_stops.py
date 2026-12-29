"""Music bed in the reference's way: one steady beat at the reference's tempo, a short full stop before each punch line, then the
beat comes back on the first word with another part of the same track. Measured on refs/nfl/ref.mp4 (118 BPM, stops 0.3-0.5 s).

usage: python tools/bed_stops.py track.mp3 out.wav duration 'stop:restart,stop:restart' [--bpm 118] [--offsets a,b,c]
"""
import sys,argparse,subprocess,tempfile,os
import numpy as np, soundfile as sf, librosa
ap=argparse.ArgumentParser(); ap.add_argument('track'); ap.add_argument('out'); ap.add_argument('dur',type=float); ap.add_argument('stops'); ap.add_argument('--bpm',type=float,default=118); ap.add_argument('--offsets',default=''); a=ap.parse_args()
SR=48000; w=tempfile.mktemp('.wav')
def dec(af=[]): subprocess.check_call(['ffmpeg','-y','-v','error','-i',a.track,*af,'-ac','2','-ar',str(SR),w]); return sf.read(w,dtype='float32')[0]
y=dec(); m=librosa.resample(y.mean(1),orig_sr=SR,target_sr=22050); o=librosa.onset.onset_strength(y=m,sr=22050,hop_length=256); bpm=float(np.atleast_1d(librosa.feature.tempo(onset_envelope=o,sr=22050,hop_length=256,start_bpm=a.bpm))[0])
k=min((a.bpm/(bpm*f) for f in (1,2,.5)),key=lambda r:abs(np.log(r))); k=k if .9<k<1.12 else 1
if abs(k-1)>.004: y=dec(['-af',f'atempo={k:.5f}'])
m=librosa.resample(y.mean(1),orig_sr=SR,target_sr=22050); o=librosa.onset.onset_strength(y=m,sr=22050,hop_length=256); _,b=librosa.beat.beat_track(onset_envelope=o,sr=22050,hop_length=256,bpm=bpm*k,units='time'); print('track bpm',round(bpm,1),'speed',round(k,3),'beats',len(b),'length',round(len(y)/SR,1))
S=[tuple(map(float,q.split(':'))) for q in a.stops.split(',')]; seg=list(zip([0]+[r for _,r in S],[s for s,_ in S]+[a.dur])); off=[float(v) for v in a.offsets.split(',')] if a.offsets else None
out=np.zeros((int(a.dur*SR),2),np.float32); cur=b[b>1][0]
for i,(p,q) in enumerate(seg):
    st=b[np.argmin(np.abs(b-(off[i] if off else cur)))]; n=int((q-p)*SR); x=y[int((st-.012)*SR):][:n].copy(); f=int(.004*SR); g=int(.07*SR)
    if len(x)<n: raise SystemExit(f'track too short for part {i}')
    x[:f]*=np.linspace(0,1,f)[:,None]
    if i<len(seg)-1: x[-g:]*=np.linspace(1,0,g)[:,None]**1.5
    c=int(p*SR); out[c:c+n]=x[:len(out)-c]; print(f'part {i}: video {p:.2f}-{q:.2f} from track {st:.2f}'); cur=st+(q-p)+8*60/a.bpm
sf.write(a.out,out,SR)
