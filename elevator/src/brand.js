// "freakclips" channel branding: fonts, in-world signs (canvas textures) and the 2D screen overlay.
import * as THREE from 'three';

export const BRAND = { name: 'freakclips', pink: '#ff2e88', yellow: '#ffd23f', cream: '#fff4e0' };

export async function loadFonts() {
  const list = [['Anton', 'assets/fonts/Anton-Regular.ttf'], ['Bebas', 'assets/fonts/BebasNeue-Regular.ttf'], ['Pacifico', 'assets/fonts/Pacifico-Regular.ttf']];
  await Promise.all(list.map(async ([n, u]) => { const f = new FontFace(n, `url(${u})`); await f.load(); document.fonts.add(f); }));
}

function canvasTex(w, h, draw) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}

// brass lettering on the lobby wall above the elevator
export function lobbySign() {
  const t = canvasTex(1024, 256, (g, w, h) => {
    g.clearRect(0, 0, w, h); g.textAlign = 'center'; g.textBaseline = 'middle';
    g.font = '118px Bebas'; g.letterSpacing = '10px';
    const grd = g.createLinearGradient(0, 40, 0, 200); grd.addColorStop(0, '#fff0b8'); grd.addColorStop(0.5, '#d4a24a'); grd.addColorStop(1, '#8a5a1c');
    g.shadowColor = 'rgba(0,0,0,0.6)'; g.shadowBlur = 8; g.shadowOffsetY = 4; g.fillStyle = grd; g.fillText('FREAKCLIPS TOWER', w / 2, h / 2 + 6);
  });
  const m = new THREE.MeshStandardMaterial({ map: t, transparent: true, metalness: 0.6, roughness: 0.35, emissive: 0x6b4a18, emissiveMap: t, emissiveIntensity: 0.35 });
  return new THREE.Mesh(new THREE.PlaneGeometry(2.6, 0.65), m);
}

// pink neon script sign for the street (glows at dusk/night)
export function neonSign() {
  const t = canvasTex(1024, 320, (g, w, h) => {
    g.fillStyle = '#120a10'; g.fillRect(0, 0, w, h); g.strokeStyle = '#3a2430'; g.lineWidth = 10; g.strokeRect(5, 5, w - 10, h - 10);
    g.textAlign = 'center'; g.textBaseline = 'middle'; g.font = '150px Pacifico';
    g.shadowColor = BRAND.pink; g.shadowBlur = 40; g.fillStyle = '#ffd1e6'; g.fillText('freakclips', w / 2, h / 2 - 10); g.shadowBlur = 18; g.fillText('freakclips', w / 2, h / 2 - 10);
  });
  const m = new THREE.MeshStandardMaterial({ map: t, emissive: 0xffffff, emissiveMap: t, emissiveIntensity: 1.2, roughness: 0.6 });
  return new THREE.Mesh(new THREE.BoxGeometry(2.4, 0.75, 0.08), [null, null, null, null, m, null].map((x) => x || new THREE.MeshStandardMaterial({ color: 0x1a1216 })));
}

// newspaper front page with the masthead
export function newsTex() {
  return canvasTex(1024, 1400, (g, w, h) => {
    g.fillStyle = '#ece6d6'; g.fillRect(0, 0, w, h); g.fillStyle = '#151515'; g.textAlign = 'center';
    g.font = '120px Anton'; g.fillText('THE FREAKCLIPS TIMES', w / 2, 150);
    g.fillRect(40, 175, w - 80, 6); g.font = '34px Bebas'; g.fillText('EST. TODAY  ·  STILL WAITING EDITION  ·  PRICE: YOUR TIME', w / 2, 220); g.fillRect(40, 238, w - 80, 3);
    g.font = '96px Anton'; g.fillText('MAN HOLDS ELEVATOR,', w / 2, 350); g.fillText('REFUSES TO LET GO', w / 2, 450);
    g.fillStyle = '#9a958a'; g.fillRect(60, 490, 560, 380);
    g.fillStyle = '#3a3a3a';
    for (let col = 0; col < 3; col++) for (let y = 900; y < h - 40; y += 26) { const x0 = 60 + col * 310; g.fillRect(x0, y, 280 - ((y * 7 + col * 13) % 5) * 18, 9); }
    for (let y = 500; y < 870; y += 26) g.fillRect(650, y, 310 - ((y * 3) % 4) * 20, 9);
  });
}

// cup sleeve
export function cupTex() {
  return canvasTex(512, 128, (g, w, h) => {
    g.fillStyle = '#7a4a2a'; g.fillRect(0, 0, w, h); g.fillStyle = BRAND.cream; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.font = '56px Pacifico'; g.fillText('freakclips', w / 2, h / 2);
  });
}

// screen overlay drawn on top of each final frame (display space)
// mode: watermark always; tag = big branded tag {a: alpha}; end = end card {a}
export function drawOverlay(g, W, H, o) {
  const s = H / 1920;
  g.save(); g.textBaseline = 'alphabetic';
  // watermark, top-right under the safe zone
  g.globalAlpha = 0.85 * (o.wm ?? 1);
  g.font = `${46 * s}px Anton`; const txt = '@freakclips'; const tw = g.measureText(txt).width;
  const x = W - 48 * s - tw, y = 250 * s;
  g.shadowColor = 'rgba(0,0,0,0.55)'; g.shadowBlur = 10 * s; g.shadowOffsetY = 3 * s;
  g.fillStyle = BRAND.cream; g.fillText('@', x, y); const aw = g.measureText('@').width;
  g.fillStyle = BRAND.yellow; g.fillText('freak', x + aw, y); const fw = g.measureText('freak').width;
  g.fillStyle = BRAND.pink; g.fillText('clips', x + aw + fw, y);
  g.restore();
  if (o.end > 0) {
    const a = o.end; g.save(); g.globalAlpha = a * 0.72; g.fillStyle = '#000'; g.fillRect(0, 0, W, H); g.globalAlpha = a;
    const k = 0.9 + 0.1 * Math.min(1, a * 1.2); g.translate(W / 2, H * 0.47); g.scale(k, k); g.textAlign = 'center';
    g.font = `${210 * s}px Pacifico`; g.shadowColor = BRAND.pink; g.shadowBlur = 45 * s; g.fillStyle = '#ffe3f0'; g.fillText('freakclips', 0, 0);
    g.restore();
  }
}
