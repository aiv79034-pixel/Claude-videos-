import sys,subprocess,numpy as np
w,h=108,192;b=subprocess.run(['ffmpeg','-v','error','-i',sys.argv[1],'-vf',f'scale={w}:{h}','-f','rawvideo','-pix_fmt','gray','-'],capture_output=True).stdout
a=np.frombuffer(b,np.uint8).reshape(-1,h,w).astype(float);d=np.abs(np.diff(a,axis=0)).mean((1,2));n=len(d);print('frames',n+1)
med=np.array([np.median(d[max(0,i-4):i+5]) for i in range(n)])
print('sudden jumps:',[(round((i+1)/30,2),float(round(d[i],1)),float(round(med[i],1))) for i in range(n) if d[i]-med[i]>4])
