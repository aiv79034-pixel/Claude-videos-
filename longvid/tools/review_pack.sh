#!/usr/bin/env bash
# Builds side-by-side REFERENCE | OURS comparison images for the reviewer agent -> longvid/build/review/
set -e
cd "$(dirname "$0")/.."
REF=/home/user/Claude-videos-/refs/long1/ff
mkdir -p build/review
node tools/render.mjs projects/match/scene.js --w 854 --h 480 --stills 0.3 --out build/match/m >/dev/null
node tools/render.mjs projects/match2/scene.js --w 854 --h 480 --stills 0.3 --out build/match/s >/dev/null
node tools/render.mjs projects/match3/scene.js --w 1315 --h 920 --stills 0.3 --out build/match/so >/dev/null
python3 - <<'PY'
from PIL import Image, ImageDraw
REF='/home/user/Claude-videos-/refs/long1/ff/'
def pair(a,b,out,label):
    W=a.width+b.width; H=max(a.height,b.height)+40
    S=Image.new('RGB',(W,H),'white'); d=ImageDraw.Draw(S)
    S.paste(a,(0,40)); S.paste(b,(a.width,40)); d.text((10,10),'REFERENCE',fill='black'); d.text((a.width+10,10),'OURS - '+label,fill='black'); S.save(out)
pair(Image.open(REF+'067.png').crop((480,40,854,480)).resize((748,880)), Image.open('build/match/m_still_0.30.png').crop((480,40,854,480)).resize((748,880)), 'build/review/1_crowd_heads.png','senate crowd heads (same scale)')
pair(Image.open(REF+'022.png').crop((280,140,600,420)).resize((640,560)), Image.open('build/match/s_still_0.30.png').crop((280,140,600,420)).resize((640,560)), 'build/review/2_senator.png','standing senator, angry, pointing')
a=Image.open(REF+'021.png').crop((40,105,135,275)).resize((285,510)); b=Image.open(REF+'078.png').crop((270,210,380,440)).resize((244,510))
r=Image.new('RGB',(529,510),'white'); r.paste(a,(0,0)); r.paste(b,(285,0))
pair(r, Image.open('build/match/so_still_0.30.png').resize((729,510)), 'build/review/3_soldiers.png','Roman soldiers (red) + ally (blue)')
PY
ls build/review
