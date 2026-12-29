"""Real football kit photo (front, plain light background) -> cut-out for the land map style. Kits are never drawn. Never commit them (assets/logos/ is git-ignored).
usage: python3 tools/cut_kit.py photo.jpg assets/logos/kits/Real_Madrid.png      White shirts need rembg: pip install rembg onnxruntime"""
import sys,os; import numpy as np; from PIL import Image; from scipy import ndimage as nd
im=Image.open(sys.argv[1]).convert('RGB'); a=np.asarray(im); h,w=a.shape[:2]; big=lambda m:(lambda l,k:l==1+int(np.argmax(nd.sum(m,l,range(1,k+1)))))(*nd.label(m))
try:
    from rembg import remove,new_session; m=np.asarray(remove(im,session=new_session('isnet-general-use'),only_mask=True))>110; m=big(nd.binary_fill_holes(nd.binary_closing(m,iterations=6))); how='rembg'
except ImportError:
    g=np.stack([nd.gaussian_filter(a[...,c].astype(np.float32),1) for c in range(3)],-1); bg=np.median(np.concatenate([g[:,:12].reshape(-1,3),g[:,-12:].reshape(-1,3)]),0); m=np.abs(g-bg).max(-1)>9; m[:int(h*.045),int(w*.6):]=0; m=big(nd.binary_opening(nd.binary_fill_holes(nd.binary_closing(m,iterations=4)),iterations=4)); how='background colour'
m=nd.binary_erosion(m,iterations=2); e=np.clip((nd.gaussian_filter(m.astype(np.float32),2)-.25)/.5,0,1); A=np.dstack([a,e*255]).astype(np.uint8); y,x=np.where(m); A=A[max(0,y.min()-3):y.max()+4,max(0,x.min()-3):x.max()+4]
os.makedirs(os.path.dirname(sys.argv[2]) or '.',exist_ok=True); Image.fromarray(A).resize((int(A.shape[1]*700/A.shape[0]),700),Image.LANCZOS).save(sys.argv[2]); print('saved',sys.argv[2],'cut with',how,'| look at it before using: holes in white parts mean rembg is needed')
