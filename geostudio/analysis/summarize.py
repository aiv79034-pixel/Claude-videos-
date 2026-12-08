"""Turn cam*.json into camera statistics: segments of motion, zoom speed, hard cuts,
globe vs map share. Prints a markdown table + per-video event timeline."""
import json
import sys

import numpy as np

out = []
for i in range(1, 8):
    rows = json.load(open(f"analysis/out/cam{i}.json"))
    T = rows[-1]["t"]
    globe = np.mean([r["globe"] for r in rows])
    cuts = [r["t"] for r in rows if r.get("hist_corr", 1) < 0.45]
    zoom = [np.log(r["scale"]) * 10 for r in rows if "scale" in r and r.get("inliers", 0) > 30]  # log-zoom per second
    pan = [np.hypot(r["tx"], r["ty"]) * 10 / 480 for r in rows if "tx" in r and r.get("inliers", 0) > 30]  # frame-widths/s
    rot = [abs(r["rot_deg"]) * 10 for r in rows if "rot_deg" in r and r.get("inliers", 0) > 30]
    zoom, pan, rot = map(np.array, (zoom, pan, rot))
    moving = np.mean((np.abs(zoom) > 0.05) | (pan > 0.03)) if len(zoom) else 0
    # still holds: longest run of near-zero motion
    still = [(abs(np.log(r.get("scale", 1))) * 10 < 0.03 and np.hypot(r.get("tx", 0), r.get("ty", 0)) * 10 / 480 < 0.02) for r in rows[1:]]
    run = best = 0
    for s in still:
        run = run + 1 if s else 0
        best = max(best, run)
    lowsharp = [r["t"] for r in rows if r["sharp"] < 40]
    out.append(dict(v=i, dur=T, globe_share=round(globe, 2), cuts=len(cuts), cut_times=cuts,
                    moving_share=round(float(moving), 2),
                    zoom_p95=round(float(np.percentile(np.abs(zoom), 95)), 2) if len(zoom) else 0,
                    zoom_max=round(float(np.abs(zoom).max()), 2) if len(zoom) else 0,
                    pan_p95=round(float(np.percentile(pan, 95)), 2) if len(pan) else 0,
                    rot_p95=round(float(np.percentile(rot, 95)), 2) if len(rot) else 0,
                    longest_still_s=round(best / 10, 1),
                    blur_frames=len(lowsharp)))

print("| ref | dur s | globe share | hard cuts | camera moving | |zoom| p95 (ln/s) | |zoom| max | pan p95 (fw/s) | rot p95 (deg/s) | longest still s | blurred frames (0.1s) |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
for o in out:
    print(f"| r{o['v']} | {o['dur']} | {o['globe_share']} | {o['cuts']} | {o['moving_share']} | {o['zoom_p95']} | {o['zoom_max']} | {o['pan_p95']} | {o['rot_p95']} | {o['longest_still_s']} | {o['blur_frames']} |")
print()
for o in out:
    print(f"r{o['v']} cuts at: {o['cut_times']}")
json.dump(out, open("analysis/out/camera_summary.json", "w"), indent=1)
