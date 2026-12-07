"""Render a scene.

  python3 src/render_film.py dreams --stills 0,40,72,...      # QC stills (previews/frames/)
  RENDER_SCALE=0.5 python3 src/render_film.py dreams --preview # half-res preview mp4 with the mix
  python3 src/render_film.py dreams --final                    # 1080x1920 master -> output/ (RENDER_SCALE=1 for 1440x2560)
Options: --frames A-B (subset), --out PATH, --audio PATH, --crf N
"""
import sys, os, argparse, importlib, time
if "--final" in sys.argv and "RENDER_SCALE" not in os.environ:
    os.environ["RENDER_SCALE"] = "0.75"  # creator decision: final master at 1080x1920
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine.core import P, FPS, W, H
from engine.render import render, stills

ap = argparse.ArgumentParser()
ap.add_argument("scene"); ap.add_argument("--stills"); ap.add_argument("--preview", action="store_true")
ap.add_argument("--final", action="store_true"); ap.add_argument("--frames"); ap.add_argument("--out")
ap.add_argument("--audio"); ap.add_argument("--crf", type=int, default=17); ap.add_argument("--workers", type=int, default=4)
a = ap.parse_args()

mod = importlib.import_module(f"scenes.{a.scene}")
film = mod.build(); t = time.time(); film.prepare(); print(f"prepare {time.time() - t:.0f}s", flush=True)
names = {"dreams": "DREAMS_ALTERNATE_REALITIES_TEST_V1"}
if a.stills:
    idx = [int(x) for x in a.stills.split(",")]
    stills(film, idx, P("previews", "frames")); print("stills ->", P("previews", "frames"))
    sys.exit()
frames = None
if a.frames:
    s, e = a.frames.split("-"); frames = range(int(s), int(e) + 1)
audio = a.audio or P("renders", f"{a.scene}_mix.wav")
audio = audio if os.path.exists(audio) and frames is None else None
if a.final:
    out = a.out or P("output", names.get(a.scene, a.scene) + ".mp4")
    render(film, out, frames, audio=audio, crf=a.crf, workers=a.workers, preset="slow")
else:
    out = a.out or P("previews", f"{a.scene}_preview_{W}x{H}.mp4")
    render(film, out, frames, audio=audio, crf=20, workers=a.workers, preset="medium")
