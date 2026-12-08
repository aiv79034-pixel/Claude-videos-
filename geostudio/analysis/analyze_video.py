"""Quantitative camera / edit analysis of a reference video.

For every pair of frames sampled at 10 fps it estimates the global 2D similarity
transform (scale, rotation, translation) with ORB features + RANSAC, detects
hard cuts with histogram correlation and classifies each frame as
'globe' (teal/navy space background visible in corners) or 'map'.

Usage: python3 analyze_video.py ref.mp4 out.json
"""
import json
import sys

import cv2
import numpy as np

FPS = 10


def frames(path):
    cap = cv2.VideoCapture(path)
    src_fps = cap.get(cv2.CAP_PROP_FPS)
    step = max(1, round(src_fps / FPS))
    i = 0
    while True:
        ok, f = cap.read()
        if not ok:
            break
        if i % step == 0:
            yield i / src_fps, f
        i += 1


def is_space_bg(f):
    """Globe shots have the dark teal->navy gradient in all four corners."""
    h, w = f.shape[:2]
    pts = [f[5:30, 5:30], f[5:30, w - 30:w - 5], f[h - 30:h - 5, 5:30], f[h - 30:h - 5, w - 30:w - 5]]
    hits = 0
    for p in pts:
        b, g, r = p.reshape(-1, 3).mean(0)
        sat_teal = (g > r + 15) and (b > r) and (r < 60) and p.reshape(-1, 3).std(0).max() < 12
        hits += sat_teal
    return hits >= 3


def main(path, out):
    orb = cv2.ORB_create(1500)
    prev = None
    rows = []
    for t, f in frames(path):
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        # mask captions / text area roughly (lower third centre) to avoid tracking text
        mask = np.full(g.shape, 255, np.uint8)
        h, w = g.shape
        mask[int(h * 0.76):int(h * 0.86), :] = 0
        kp, des = orb.detectAndCompute(g, mask)
        hist = cv2.calcHist([cv2.resize(f, (64, 112))], [0, 1, 2], None, [8, 8, 8], [0, 256] * 3)
        cv2.normalize(hist, hist)
        row = {"t": round(t, 3), "globe": bool(is_space_bg(f)), "mean_rgb": [round(x, 1) for x in f.reshape(-1, 3).mean(0)[::-1]],
               "sharp": round(float(cv2.Laplacian(g, cv2.CV_64F).var()), 1)}
        if prev is not None:
            pkp, pdes, phist = prev
            row["hist_corr"] = round(float(cv2.compareHist(phist, hist, cv2.HISTCMP_CORREL)), 3)
            if des is not None and pdes is not None and len(kp) > 20 and len(pkp) > 20:
                bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
                m = sorted(bf.match(pdes, des), key=lambda x: x.distance)[:400]
                if len(m) > 15:
                    a = np.float32([pkp[x.queryIdx].pt for x in m])
                    b = np.float32([kp[x.trainIdx].pt for x in m])
                    M, inl = cv2.estimateAffinePartial2D(a, b, method=cv2.RANSAC, ransacReprojThreshold=3)
                    if M is not None:
                        s = float(np.hypot(M[0, 0], M[1, 0]))
                        row["scale"] = round(s, 4)
                        row["rot_deg"] = round(float(np.degrees(np.arctan2(M[1, 0], M[0, 0]))), 3)
                        row["tx"] = round(float(M[0, 2] + (s - 1) * w / 2), 2)
                        row["ty"] = round(float(M[1, 2] + (s - 1) * h / 2), 2)
                        row["inliers"] = int(inl.sum())
        prev = (kp, des, hist)
        rows.append(row)
    json.dump(rows, open(out, "w"))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
