"""Automatic QC of a rendered video against the measured reference targets.

Usage: python3 tools/qc.py video.mp4 [project_dir]
Writes <video>.qc.json and a side-by-side contact sheet <video>.compare.jpg
(our frames vs reference frames of the same shot type). Scores are only computed
from measurements; categories that need human eyes are listed, not scored.
"""
import json
import os
import subprocess
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "analysis"))

# water: same-method median of refs r2 (36,111,131) & r7 (24,80,145); bg: r7 corners (0,67,52)/(0,30,58)
REF = dict(lufs=-14.6, tp=-1.0, water=(34, 103, 135), land=(95, 104, 57), bg_top=(0, 67, 52), bg_bot=(0, 30, 58),
           wps=(2.38, 2.77), moving=(0.40, 0.70), still_max=4.0, cap_y=0.803)


def loudness(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    tail = r[r.rfind("Summary:"):]
    get = lambda k: float(tail[tail.find(k) + len(k):].split()[0])
    return get("I:"), get("Peak:")


def score(value, target, tol):
    return max(0.0, 100.0 * (1 - abs(value - target) / tol))


def main(video, proj=None):
    from analyze_video import main as cam_main  # noqa
    out = {}
    I, tp = loudness(video)
    out["loudness_lufs"], out["true_peak_dbtp"] = I, tp
    out["score_loudness"] = round(min(score(I, REF["lufs"], 3.0), 100 if tp <= -0.9 else 60), 1)
    # camera statistics with the same analyser used on the references
    tmp = video + ".cam.json"
    small = video + ".small.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-vf", "scale=480:854", "-an", small], check=True)
    cam_main(small, tmp)
    rows = json.load(open(tmp))
    zoom = np.array([np.log(r["scale"]) * 10 for r in rows if "scale" in r and r.get("inliers", 0) > 30])
    pan = np.array([np.hypot(r["tx"], r["ty"]) * 10 / 480 for r in rows if "tx" in r and r.get("inliers", 0) > 30])
    moving = float(np.mean((np.abs(zoom) > 0.05) | (pan > 0.03)))
    run = best = 0
    for r in rows[1:]:
        s = abs(np.log(r.get("scale", 1))) * 10 < 0.03 and np.hypot(r.get("tx", 0), r.get("ty", 0)) * 10 / 480 < 0.02
        run = run + 1 if s else 0
        best = max(best, run)
    cuts = [r["t"] for r in rows if r.get("hist_corr", 1) < 0.45]
    out.update(camera_moving_share=round(moving, 2), longest_still_s=best / 10, hard_cuts=cuts,
               globe_share=round(float(np.mean([r["globe"] for r in rows])), 2))
    lo, hi = REF["moving"]
    out["score_camera_activity"] = round(100 if lo <= moving <= hi else score(moving, (lo + hi) / 2, 0.5), 1)
    # colour: map frames vs reference medians
    cap = cv2.VideoCapture(small)
    water, land, tops, bots = [], [], [], []
    i = 0
    while True:
        ok, f = cap.read()
        if not ok:
            break
        if i % 15 == 0:
            rgb = f[..., ::-1].astype(np.float32)[:640]
            row = rows[min(len(rows) - 1, i // 3)]
            if row["globe"]:
                tops.append(rgb[5:30, 5:30].reshape(-1, 3).mean(0))
                bots.append(f[-30:-5, 5:30, ::-1].reshape(-1, 3).astype(np.float32).mean(0))
            else:
                w = (rgb[..., 2] > rgb[..., 0] + 25) & (rgb[..., 2] >= rgb[..., 1] - 5)
                if w.mean() > 0.05:
                    water.append(np.median(rgb[w], 0))
                if (~w).mean() > 0.05:
                    land.append(np.median(rgb[~w], 0))
        i += 1
    def dist(a, b):
        return float(np.abs(np.median(a, 0) - np.array(b)).mean()) if len(a) else None
    out["water_median"] = np.median(water, 0).round().tolist() if water else None
    out["land_median_incl_overlays"] = np.median(land, 0).round().tolist() if land else None
    out["bg_top"] = np.median(tops, 0).round().tolist() if tops else None
    out["bg_bottom"] = np.median(bots, 0).round().tolist() if bots else None
    out["score_water_colour"] = round(score(dist(water, REF["water"]) or 0, 0, 40), 1) if water else None
    out["score_background"] = round(score((dist(tops, REF["bg_top"]) + dist(bots, REF["bg_bot"])) / 2, 0, 40), 1) if tops else None
    if proj and os.path.exists(os.path.join(proj, "words.json")):
        w = json.load(open(os.path.join(proj, "words.json")))
        wps = len(w["words"]) / w["duration"]  # same definition as REFERENCE_ANALYSIS (words / video length)
        out["narration_wps"] = round(wps, 2)
        lo, hi = REF["wps"]
        out["score_pace"] = 100.0 if lo <= wps <= hi else round(score(wps, (lo + hi) / 2, 1.0), 1)
    out["needs_human_review"] = ["globe realism", "flag readability", "transition feel", "sound design taste",
                                 "character consistency"]
    os.remove(small)
    json.dump(out, open(video + ".qc.json", "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
