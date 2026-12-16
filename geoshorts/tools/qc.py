"""Automatic QC: measure a render with the SAME probes used on the references and score each category.

usage: python3 tools/qc.py build/<p>/<video>.mp4 projects/<p> [--pairs t_ours:R:t_ref,...]
Writes build/<p>/qc/QC_REPORT.md + side-by-side comparison sheets.

Scoring (documented, reproducible): each measurable category gets
    score = 100 * clamp(1 - err / tol)
where err is the measured deviation from the reference value/range and tol the deviation at which the category
counts as clearly off (tolerances below). Categories that need human judgement are NOT given a number by this
tool; they are listed as "visual review" with the comparison sheet path.
"""
import sys, os, json, math, subprocess, argparse
import numpy as np, cv2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from analyze_refs import motion  # same flow probe as the references

REF_DIR = os.path.join(ROOT, 'analysis')


def frames(path, every=1, size=(480, 854)):
    cap = cv2.VideoCapture(path); i = 0
    while True:
        ok, f = cap.read()
        if not ok: break
        if i % every == 0: yield i, cv2.resize(f, size, interpolation=cv2.INTER_AREA)
        i += 1


def colour_stats(imgs):
    oc, ve = [], []
    for f in imgs:
        rgb = f[:, :, ::-1].astype(float); hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
        o = (hsv[..., 0] > 85) & (hsv[..., 0] < 115) & (hsv[..., 1] > 90)
        v = (hsv[..., 0] > 25) & (hsv[..., 0] < 45) & (hsv[..., 1] > 60) & (hsv[..., 2] < 200)
        oc.append(rgb[o]); ve.append(rgb[v])
    return np.concatenate(oc).mean(0), np.concatenate(ve).mean(0)


def globe_circle(f):
    g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32)
    m = cv2.GaussianBlur(g, (0, 0), 3); sd = np.sqrt(np.maximum(cv2.GaussianBlur(g * g, (0, 0), 3) - m * m, 0))
    mask = (sd > 3.5).astype(np.uint8); mask[:200] = 0; mask[640:720] = 0
    cnts, _ = cv2.findContours(cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8)), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not cnts: return None
    (x, y), R = cv2.minEnclosingCircle(max(cnts, key=cv2.contourArea))
    return x, y, R


def bg_colour(f):
    return f[5, 240][::-1].astype(int), f[845, 240][::-1].astype(int)


def caption_box(f):
    m = (f.min(2) > 225).astype(np.uint8); m[:640] = 0; m[740:] = 0
    ys, xs = np.nonzero(m)
    if len(ys) < 30: return None
    rows = np.bincount(ys, minlength=854); band = np.nonzero(rows > 2)[0]
    if len(band) == 0: return None
    return band.min(), band.max(), (xs.min() + xs.max()) / 2


def cam_stats(path):
    prev = None; ls, sp = [], []
    for i, f in frames(path):
        if prev is not None:
            m = motion(prev, f)
            if m and m[4] > 0.3: ls.append(math.log(m[2])); sp.append(math.hypot(m[0], m[1]))
            else: ls.append(0); sp.append(0)
        prev = f
    ls, sp = np.array(ls), np.array(sp); k = np.ones(3) / 3
    mov = (np.abs(np.convolve(ls, k, 'same')) > 0.004) | (np.convolve(sp, k, 'same') > 1.0)
    segs, s = [], None
    for i, v in enumerate(mov):
        if v and s is None: s = i
        if not v and s is not None:
            if i - s >= 4: segs.append((s, i))
            s = None
    n = len(mov)
    durs = [(e - s) / 30 for s, e in segs]
    stills, p = [], 0
    for s, e in segs: stills.append((s - p) / 30); p = e
    stills.append((n - p) / 30)
    return dict(pct_moving=float(mov.mean() * 100), moves_per_10s=len(segs) / (n / 30) * 10,
                med_move_s=float(np.median(durs)) if durs else 0, max_still_s=float(max(stills)))


def audio_stats(path):
    rep = subprocess.run(['ffmpeg', '-nostats', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    s = rep[rep.rfind('Summary:'):]
    g = lambda k: float(s.split(k)[1].split()[0])
    import soundfile as sf
    tmp = '/tmp/_qc.wav'; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', path, '-vn', '-ac', '2', '-ar', '44100', tmp])
    x, sr = sf.read(tmp)
    mid, side = (x[:, 0] + x[:, 1]) / 2, (x[:, 0] - x[:, 1]) / 2
    width = 10 * math.log10((side ** 2).mean() / (mid ** 2).mean() + 1e-12)
    return dict(lufs=g('I:'), lra=g('LRA:'), tp=g('Peak:'), width=width)


def sc(err, tol):
    return round(100 * max(0.0, min(1.0, 1 - err / tol)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('video'); ap.add_argument('project')
    ap.add_argument('--pairs', default='')
    ap.add_argument('--colour-pairs', default='', help='t_ours:R:t_ref of UNFILLED map views of comparable geography')
    a = ap.parse_args()
    out = os.path.join(os.path.dirname(a.video), 'qc'); os.makedirs(out, exist_ok=True)
    cues = json.load(open(os.path.join(os.path.dirname(a.video), 'cues.json')))
    rep, scores = [], {}
    # ---------- map realism / colour grading ----------
    # content-matched: compare our unfilled map frames with reference frames of comparable geography
    # (deep Pacific vs shallow Mediterranean differ by ~25 levels, so unmatched comparisons are meaningless)
    ours = [f for i, f in frames(a.video, every=15)]
    is_globe = lambda f: np.abs(f[5, 240][::-1].astype(int) - [0, 66, 51]).mean() < 22 and np.abs(f[845, 240][::-1].astype(int) - [0, 29, 57]).mean() < 22
    def grab(path, t):
        c = cv2.VideoCapture(path); c.set(cv2.CAP_PROP_POS_FRAMES, int(float(t) * 30)); ok, f = c.read()
        return cv2.resize(f, (480, 854), interpolation=cv2.INTER_AREA)
    cps = [p.split(':') for p in a.colour_pairs.split(',') if p]
    if cps:
        errs = []
        for t, r, tr in cps:
            oo, ov = colour_stats([grab(a.video, t)]); ro, rv = colour_stats([grab(os.path.join(ROOT, 'refs', r + '.mp4'), tr)])
            e_oc = float(np.abs(oo - ro).mean()); e_ve = float(np.abs(ov - rv).mean()) if len(ov) and len(rv) else e_oc
            errs.append((e_oc + e_ve) / 2)
            rep.append(f'| Map colour {t}s vs {r} {tr}s | ocean {oo.round()} vs {ro.round()} (Δ {e_oc:.1f}); vegetation {ov.round()} vs {rv.round()} (Δ {e_ve:.1f}) | tol 30 |')
        scores['Map realism / colour grade'] = sc(float(np.mean(errs)), 30)
    else:
        map_frames = [f for f in ours if not is_globe(f)]
        ref_imgs = [cv2.imread(os.path.join(REF_DIR, p)) for p in ['R1/frames/R1_000.00.jpg', 'R3/frames/R3_000.40.jpg', 'R2/frames/R2_000.40.jpg', 'R4/frames/R4_000.40.jpg', 'R6/frames/R6_001.20.jpg']]
        ro, rv = colour_stats(ref_imgs); oo, ov = colour_stats(map_frames)
        e_oc = float(np.abs(oo - ro).mean()); e_ve = float(np.abs(ov - rv).mean())
        scores['Map realism / colour grade (unmatched content)'] = sc((e_oc + e_ve) / 2, 30)
        rep.append(f'| Map colour (unmatched) | ocean {oo.round()} vs ref {ro.round()} (Δ {e_oc:.1f}); vegetation {ov.round()} vs ref {rv.round()} (Δ {e_ve:.1f}) | tol 30 |')
    # ---------- globe appearance ----------
    gl = []
    for i, f in frames(a.video, every=3):
        if not is_globe(f): continue
        c = globe_circle(f)
        if c and 180 < c[2] < 300: gl.append((i, c, bg_colour(f)))
    if gl:
        R = np.median([c[1][2] for c in gl]); cy = np.median([c[1][1] for c in gl])
        top = np.median([c[2][0] for c in gl], 0); bot = np.median([c[2][1] for c in gl], 0)
        e = abs(R / 480 - 0.552) / 0.552 * 100 + abs(cy / 854 - 0.503) * 100 + (np.abs(top - [0, 66, 51]).mean() + np.abs(bot - [0, 29, 57]).mean()) / 2
        scores['Globe appearance'] = sc(e, 25)
        rep.append(f'| Globe | halo-disc R/w {R / 480:.3f} (ref 0.552), cy/h {cy / 854:.3f} (ref 0.503), bg top {top} (ref [0 66 51]), bottom {bot} (ref [0 29 57]) | tol 25 |')
    # ---------- typography ----------
    boxes = [caption_box(f) for f in ours]; boxes = [b for b in boxes if b]
    if boxes:
        y0 = np.median([b[0] for b in boxes]); y1 = np.median([b[1] for b in boxes]); cx = np.median([b[2] for b in boxes])
        e = abs((y0 + y1) / 2 - 686) + abs((y1 - y0) - 18) + abs(cx - 240) * 0.5
        scores['Typography (captions)'] = sc(e, 20)
        rep.append(f'| Captions | text band y {y0:.0f}-{y1:.0f} (ref 677-695), centre x {cx:.0f} (ref 240) | tol 20 px |')
    # ---------- camera ----------
    cs = cam_stats(a.video); ref = json.load(open(os.path.join(REF_DIR, 'camera_stats.json')))
    rm = np.array([[v['pct_moving'], v['moves_per_10s'], v['med_move_s']] for v in ref.values()])
    lo, hi = rm.min(0), rm.max(0)
    def outside(v, l, h): return 0 if l <= v <= h else min(abs(v - l), abs(v - h)) / max(h - l, 1e-6)
    e = outside(cs['pct_moving'], lo[0], hi[0]) + outside(cs['moves_per_10s'], lo[1], hi[1]) + outside(cs['med_move_s'], lo[2], hi[2])
    scores['Camera fluidity / rhythm'] = sc(e, 1.5)
    rep.append(f"| Camera | moving {cs['pct_moving']:.0f}% (ref {lo[0]:.0f}-{hi[0]:.0f}), moves/10s {cs['moves_per_10s']:.1f} (ref {lo[1]:.1f}-{hi[1]:.1f}), median move {cs['med_move_s']:.2f}s (ref {lo[2]:.2f}-{hi[2]:.2f}), longest still {cs['max_still_s']:.1f}s | tol: 1.5 range-widths |")
    # ---------- audio ----------
    au = audio_stats(a.video)
    e = abs(au['lufs'] + 14.6) * 10 + max(0, au['tp'] + 0.5) * 20 + max(0, abs(au['lra'] - 2.9) - 1.1) * 10 + max(0, au['width'] + 20) * 2
    scores['Audio mix (loudness/peak/LRA/width)'] = sc(e, 40)
    rep.append(f"| Audio | {au['lufs']} LUFS (ref -14.6), TP {au['tp']} dBTP (ref -0.5..-1.0), LRA {au['lra']} (ref 1.8-3.9), side-mid {au['width']:.1f} dB (ref -23..-25) | tol 40 pts |")
    # ---------- narration sync ----------
    words = json.load(open(os.path.join(a.project, 'audio', 'script_words.json')))
    caps = json.load(open(os.path.join(a.project, 'audio', 'captions.json')))
    lag = [abs(c['t0'] - min(w['t0'] for w in words if w['line'] == c['line'] and w['t0'] >= c['t0'] - 0.1)) for c in caps]
    scores['Narration sync (captions)'] = sc(float(np.mean(lag)), 0.25)
    rep.append(f'| Caption sync | mean |caption start - word start| = {np.mean(lag) * 1000:.0f} ms | tol 250 ms |')
    # ---------- comparison sheet ----------
    pairs = [p.split(':') for p in a.pairs.split(',') if p]
    if pairs:
        tiles = []
        cap = cv2.VideoCapture(a.video)
        for t, r, tr in pairs:
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(float(t) * 30)); ok, f = cap.read()
            rc = cv2.VideoCapture(os.path.join(ROOT, 'refs', r + '.mp4')); rc.set(cv2.CAP_PROP_POS_FRAMES, int(float(tr) * 30)); ok2, g = rc.read()
            f = cv2.resize(f, (360, 640)); g = cv2.resize(g, (360, 640)) if ok2 else np.zeros_like(f)
            cv2.putText(f, f'OURS {t}s', (8, 24), 0, 0.7, (0, 255, 255), 2); cv2.putText(g, f'{r} {tr}s', (8, 24), 0, 0.7, (0, 255, 255), 2)
            tiles.append(np.hstack([f, g]))
        rows = [np.hstack(tiles[i:i + 2] + [np.zeros_like(tiles[0])] * (2 - len(tiles[i:i + 2]))) for i in range(0, len(tiles), 2)]
        cv2.imwrite(os.path.join(out, 'compare.jpg'), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 85])
    md = ['# QC report', '', f'Video: `{a.video}`', '', '## Measured categories (score = 100·(1 − err/tol))', '',
          '| Category | Score |', '|---|---|'] + [f'| {k} | {v} |' for k, v in scores.items()] + \
         ['', '## Measurements', '', '| Probe | Result | Tolerance |', '|---|---|---|'] + rep + \
         ['', '## Visual review (judged against `qc/compare.jpg`, not auto-scored)', '',
          'Flag appearance, character consistency, transition quality, music similarity, sound design, overall quality.']
    open(os.path.join(out, 'QC_REPORT.md'), 'w').write('\n'.join(md) + '\n')
    print('\n'.join(md))


if __name__ == '__main__':
    main()
