import sys,numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as G
def tone(f,W,H,ex=1.0):
    a=np.fromfile(f,np.float32).reshape(H,W,3); a=np.nan_to_num(a); br=np.maximum(a-1.0,0); s=max(W,H)/1600; bl=sum(k*G(br,(r*s,r*s,0)) for r,k in ((5,.30),(18,.26),(60,.22))); a=(a+bl)*ex
    a=(a*(2.51*a+.03))/(a*(2.43*a+.59)+.14); return np.clip(a,0,1)**(1/2.2)
if __name__=='__main__':
    f,W,H,o=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]; Image.fromarray((tone(f,W,H)*255).astype(np.uint8)).save(o)
