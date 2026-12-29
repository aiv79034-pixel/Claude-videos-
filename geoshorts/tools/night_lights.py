"""City lights of any part of the world (NASA Black Marble) as a see-through picture for the night beats of the land map style.
usage: python3 tools/night_lights.py <project> [lon0 lon1 lat0 lat1]   -> build/<project>_night.png + .json   (default Europe -32 62 27 73)"""
import urllib.request,io,sys,math,json,os,concurrent.futures as cf; import numpy as np; from PIL import Image
P=sys.argv[1]; L0,L1,A0,A1=map(float,sys.argv[2:6]) if len(sys.argv)>5 else (-32,62,27,73); z=6; n=2**z; X=lambda lo:(lo+180)/360*n; Y=lambda la:(1-math.asinh(math.tan(math.radians(la)))/math.pi)/2*n
x0,x1,y0,y1=int(X(L0)),int(X(L1)),int(Y(A1)),int(Y(A0)); im=Image.new('RGB',((x1-x0+1)*256,(y1-y0+1)*256)); bad=0
def g(a):
    for k in range(4):
        try: return a,Image.open(io.BytesIO(urllib.request.urlopen(f'https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/VIIRS_Black_Marble/default/2016-01-01/GoogleMapsCompatible_Level8/{z}/{a[1]}/{a[0]}.png',timeout=30).read())).convert('RGB')
        except Exception: pass
    return a,None
for (x,y),t in cf.ThreadPoolExecutor(12).map(g,[(x,y) for x in range(x0,x1+1) for y in range(y0,y1+1)]):
    if t: im.paste(t,((x-x0)*256,(y-y0)*256))
    else: bad+=1
v=np.asarray(im).astype(np.float32)@np.array([.35,.45,.2],np.float32); v=np.clip((v-38)/170,0,1)**.85*255-6; h,w=v.shape; e=lambda k,a,b:np.clip(np.minimum(np.arange(k)/a,(k-np.arange(k))/b),0,1)
v=np.clip(v,0,255)*e(h,300,900)[:,None]*e(w,300,300)[None,:]; o=np.zeros((h,w,4),np.uint8); o[...,:3]=(214,226,250); o[...,3]=np.clip(v*1.05,0,255); os.makedirs('build',exist_ok=True); Image.fromarray(o,'RGBA').save(f'build/{P}_night.png')
lo=lambda x:x/n*360-180; la=lambda y:math.degrees(math.atan(math.sinh(math.pi*(1-2*y/n)))); json.dump([lo(x0),lo(x1+1),la(y1+1),la(y0)],open(f'build/{P}_night.json','w')); print('night picture',(w,h),'missing tiles',bad)
