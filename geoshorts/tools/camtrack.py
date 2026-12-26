"""Track the camera of a flat-map video against the NASA map (SIFT + homography): lon, lat, span, roll, perspective per sample.
usage (from geoshorts/, mkdir -p build/camtrack): python3 tools/camtrack.py prep; python3 tools/camtrack.py f7 5   -> build/camtrack/cam_f7.json"""
import sys,numpy as np,cv2,json,subprocess
S='build/camtrack/'; import os
W=6000
if not os.path.exists(S+'merc.npy'):
    sys.path.insert(0,'.'); from engine.bake import tiles
    e=tiles.equirect(-180,180,-85,85,5); y=lambda la:np.arcsinh(np.tan(np.radians(la))); H=int(W*2*y(80)/(2*np.pi)); Y=np.linspace(y(80),-y(80),H); la=np.degrees(np.arctan(np.sinh(Y)))
    m=cv2.remap(e,np.linspace(0,e.shape[1]-1,W,dtype=np.float32)[None].repeat(H,0),((85-la)/170*e.shape[0]).astype(np.float32)[:,None].repeat(W,1),cv2.INTER_AREA if 0 else cv2.INTER_LINEAR); np.save(S+'merc.npy',cv2.cvtColor(m,cv2.COLOR_RGB2GRAY))
if sys.argv[1]=='prep':
    M=np.load(S+'merc.npy'); cl=cv2.createCLAHE(4,(16,16)); sf=cv2.SIFT_create(60000,contrastThreshold=.008); k,d=sf.detectAndCompute(cl.apply(M),None); np.savez(S+'feat.npz',p=np.float32([q.pt for q in k]),d=d.astype(np.uint8)); print(M.shape,len(k)); sys.exit()
f,fps=sys.argv[1],float(sys.argv[2]); z=np.load(S+'feat.npz'); P,D=z['p'],z['d'].astype(np.float32); fl=cv2.FlannBasedMatcher(dict(algorithm=1,trees=4),dict(checks=48)); fl.add([D]); fl.train()
H=int(np.load(S+'merc.npy',mmap_mode='r').shape[0]); cl=cv2.createCLAHE(4,(8,8)); sf=cv2.SIFT_create(2500,contrastThreshold=.01)
p=subprocess.Popen(['ffmpeg','-v','error','-i',f'refs/new5/{f}.mp4','-vf',f'fps={fps}','-f','rawvideo','-pix_fmt','gray','-'],stdout=subprocess.PIPE); out=[]; i=0
yy=lambda py:np.degrees(np.arctan(np.sinh((H/2-py)*2*np.pi/W)))
while True:
    b=p.stdout.read(480*854)
    if len(b)<480*854: break
    I=np.frombuffer(b,np.uint8).reshape(854,480).copy(); t=i/fps; i+=1; k,d=sf.detectAndCompute(cl.apply(I),None)
    if d is None or len(k)<20: out.append((t,None)); continue
    m=[a for a,c in fl.knnMatch(d.astype(np.float32),k=2) if a.distance<.75*c.distance]
    if len(m)<14: out.append((t,None)); continue
    A=np.float32([k[a.queryIdx].pt for a in m]); B=np.float32([P[a.trainIdx] for a in m]); h,q=cv2.findHomography(A,B,cv2.USAC_MAGSAC,5,maxIters=8000)
    if h is None or q.sum()<14: out.append((t,None)); continue
    g=lambda x,y:(lambda v:v[:2]/v[2])(h@[x,y,1]); c=g(240,427); dx=(g(260,427)-g(220,427))/40; s=np.hypot(*dx); sc=lambda y:np.hypot(*(g(260,y)-g(220,y)))/40
    if not 0<s<30: out.append((t,None)); continue
    lat=yy(c[1]); out.append((round(t,3),dict(lon=round(c[0]/W*360-180,3),lat=round(float(lat),3),span=round(float(s*480/W*40030*np.cos(np.radians(lat)))),roll=round(float(np.degrees(np.arctan2(dx[1],dx[0]))),2),persp=round(float((sc(80)/sc(774))-1),3),n=int(q.sum()))))
json.dump(out,open(S+f'cam_{f}.json','w')); print(f,len(out),'tracked',sum(o[1] is not None for o in out))
