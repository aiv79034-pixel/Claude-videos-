"""Cut a flat green/magenta background away, keep only the big objects (small marks in the corner fall away), save tight PNGs.
usage: python3 tools/key_props.py in.png out_prefix [g|m] [max_side] [n objects]"""
import sys,numpy as np,cv2
f,out,bg=sys.argv[1:4]; mx=int(sys.argv[4]) if len(sys.argv)>4 else 900; n=int(sys.argv[5]) if len(sys.argv)>5 else 1
I=cv2.imread(f)[...,:3].astype(np.float32); b,g,r=cv2.split(I)
k=(g-np.maximum(r,b)) if bg=='g' else (np.minimum(r,b)-g); a=np.clip(1-(k-25)/110,0,1)
m=(a>.5).astype(np.uint8); m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((9,9),np.uint8)) if n==1 else m; c,L,S,_=cv2.connectedComponentsWithStats(m); big=sorted(range(1,c),key=lambda i:-S[i,4])[:n]; big.sort(key=lambda i:S[i,0])
if bg=='g': g2=np.minimum(g,np.maximum(r,b)); J=cv2.merge([b,g2,r])
else: q=np.maximum(np.minimum(r,b)-g,0); J=cv2.merge([b-q,g,r-q])
for j,i in enumerate(big):
    keep=cv2.dilate((L==i).astype(np.uint8),np.ones((7,7),np.uint8)); A=a*keep; x,y,w,h=S[i,:4]; p=4; s=np.s_[max(0,y-p):y+h+p,max(0,x-p):x+w+p]
    o=np.dstack([J[s],A[s]*255]).clip(0,255).astype(np.uint8); t=mx/max(o.shape[:2]); o=cv2.resize(o,None,fx=t,fy=t,interpolation=cv2.INTER_AREA) if t<1 else o; name=out+('' if n==1 else str(j))+'.png'; cv2.imwrite(name,o); print(name,o.shape)
