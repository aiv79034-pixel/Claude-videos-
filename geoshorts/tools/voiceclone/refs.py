import json,soundfile as sf,numpy as np
W=json.load(open('/home/user/Claude-videos-/geoshorts/projects/uclmap/audio/w_raw.json')); y,sr=sf.read('/home/user/Claude-videos-/geoshorts/projects/uclmap/audio/voice_src.wav')
E=[0]+[i+1 for i,(w,_,_) in enumerate(W) if w[-1] in '.?']; R=[]
for i in E:
    for j in E:
        if j>i and 11<=W[j-1][2]-W[i][1]<=14: R.append((W[i][1],W[j-1][2],' '.join(w for w,_,_ in W[i:j])))
for k,t in (('a',7),('b',41),('c',22),('d',62)):
    r=min(R,key=lambda q:abs(q[0]-t)); print(k,r); sf.write(f'ref_{k}.wav',y[max(0,int((r[0]-.08)*sr)):int((r[1]+.15)*sr)],sr)
