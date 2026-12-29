import json,math
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from shapely.geometry import shape
Image.MAX_IMAGE_PIXELS=None
import glob
f=sorted(glob.glob('data/ne/*admin_1*states*json'))[0]; G=json.load(open(f))['features']
N={'Louisiana':'#8a4b22','Arkansas':'#2f6fd6','Missouri':'#e23b3b','Iowa':'#f3c79a','Minnesota':'#ffffff','Tennessee':'#4a4f57','Kentucky':'#e8a13a'}
P={x['properties']['name']:shape(x['geometry']) for x in G if x['properties'].get('admin','').startswith('United States') and x['properties'].get('name')}
T=Image.open('build/_world_globetales/north_america.jpg').convert('RGB'); B=(-170,-50,5,75)
def view(b,H):
    x0=(b[0]-B[0])/(B[1]-B[0])*T.width; x1=(b[1]-B[0])/(B[1]-B[0])*T.width; y0=(B[3]-b[3])/(B[3]-B[2])*T.height; y1=(B[3]-b[2])/(B[3]-B[2])*T.height
    k=1/math.cos(math.radians((b[2]+b[3])/2)); W=int(H*(b[1]-b[0])/((b[3]-b[2])*k)); im=T.crop((int(x0),int(y0),int(x1),int(y1))).resize((W,H),Image.LANCZOS)
    return im,lambda p:((p[0]-b[0])/(b[1]-b[0])*W,(b[3]-p[1])/(b[3]-b[2])*H)
b=(-101,-80.5,27.5,50.5); im,pj=view(b,1200); d=ImageDraw.Draw(im,'RGBA')
for n,g in P.items():
    for q in getattr(g,'geoms',[g]):
        pts=[pj(p) for p in q.exterior.coords]
        if n in N: c=tuple(int(N[n][i:i+2],16) for i in(1,3,5)); d.polygon(pts,fill=c+(215,)); d.line(pts+[pts[0]],fill=(255,255,255,255),width=4)
        else: d.line(pts+[pts[0]],fill=(255,255,255,90),width=2)
ex,ey=pj((-92.3,42.35)); r=17
for dx in(-20,22): d.ellipse((ex+dx-r,ey-r,ex+dx+r,ey+r),fill='white',outline='black',width=3); d.ellipse((ex+dx+1,ey-7,ex+dx+15,ey+7),fill='black')
ft=ImageFont.truetype('assets/fonts/LibreFranklin.ttf',34); ft.set_variation_by_axes([800])
for n,t in {'Minnesota':'HAT','Missouri':'SHIRT','Arkansas':'PANTS','Louisiana':'BOOTS','Tennessee':'PAN','Kentucky':'CHICKEN'}.items():
    c=P[n].representative_point() if n!='Louisiana' else type(P[n].centroid)(-92.4,31.2); x,y=pj((c.x,c.y)); d.text((x,y),t,font=ft,fill='white',stroke_width=4,stroke_fill='black',anchor='mm')
im.save('deliver/usa_chef_proof.jpg',quality=90); print(im.size)
