"""UNSEALED renderer.  python3 src/render.py case001 [--stills 0,45] [--preview] [--final] [--audio mix.wav]
Final masters are 1080x1920 (RENDER_SCALE=0.75 of the engine's 1440 base); previews 720x1280."""
import sys, os
if "RENDER_SCALE" not in os.environ:
    os.environ["RENDER_SCALE"] = "0.5" if "--preview" in sys.argv or "--stills" in sys.argv else "0.75"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import argparse, importlib, time
import unsealed  # sets up engine path
from engine.render import render, stills
from engine.core import W, H
ap = argparse.ArgumentParser(); ap.add_argument("ep"); ap.add_argument("--stills"); ap.add_argument("--preview", action="store_true")
ap.add_argument("--final", action="store_true"); ap.add_argument("--audio"); ap.add_argument("--out")
a = ap.parse_args(); ROOT = unsealed.ROOT
film = importlib.import_module(a.ep).build(); t = time.time(); film.prepare(); print(f"prepare {time.time() - t:.0f}s", flush=True)
if a.stills:
    stills(film, [int(x) for x in a.stills.split(",")], os.path.join(ROOT, "previews", "frames")); sys.exit()
audio = a.audio or os.path.join(ROOT, "output", f"{a.ep}_mix.wav")
audio = audio if os.path.exists(audio) else None
names = {"case001": "UNSEALED_CASE001_MOON_LANDING"}
out = a.out or os.path.join(ROOT, "output" if a.final else "previews", f"{names.get(a.ep, a.ep)}{'' if a.final else '_preview'}_{W}x{H}.mp4")
render(film, out, audio=audio, crf=17 if a.final else 20, preset="slow" if a.final else "medium")
