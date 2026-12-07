import cv2, numpy as np, sys, json
path=sys.argv[1]; cap=cv2.VideoCapture(path); orb=cv2.ORB_create(1500)
bf=cv2.BFMatcher(cv2.NORM_HAMMING,crossCheck=True)
prev=None; rows=[]; i=0
while True:
    ok,f=cap.read()
    if not ok: break
    g=cv2.cvtColor(cv2.resize(f,(270,480)),cv2.COLOR_BGR2GRAY)
    g[int(480*.62):int(480*.78)]=0  # mask caption band
    k,d=orb.detectAndCompute(g,None)
    r=dict(f=i,s=1,rot=0,tx=0,ty=0,ok=0,inl=0)
    if prev is not None and d is not None and prev[1] is not None and len(k)>20:
        m=bf.match(prev[1],d)
        if len(m)>15:
            a=np.float32([prev[0][x.queryIdx].pt for x in m]); b=np.float32([k[x.trainIdx].pt for x in m])
            M,inl=cv2.estimateAffinePartial2D(a,b,method=cv2.RANSAC,ransacReprojThreshold=2)
            if M is not None:
                s=float(np.hypot(M[0,0],M[1,0])); 
                r.update(s=s,rot=float(np.degrees(np.arctan2(M[1,0],M[0,0]))),tx=float(M[0,2]-(1-M[0,0])*135+M[0,1]*240),ty=float(M[1,2]-(1-M[1,1])*240-M[1,0]*135),ok=1,inl=int(inl.sum()))
    rows.append(r); prev=(k,d); i+=1
json.dump(rows,open(sys.argv[2],'w'))
