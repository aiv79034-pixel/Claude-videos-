"""Render every missing frame of a shot, several programs side by side. Stop and start it as often as you like: finished frames stay.
python render_shot.py <shot|all> [1080x1920] [16]      JOBS=2 sets how many side by side (one needs 5-6 GB of memory)"""
import subprocess, sys, os, time, shots
H = os.path.dirname(os.path.abspath(__file__)); os.chdir(H); res = sys.argv[2] if len(sys.argv) > 2 else "1080x1920"; smp = sys.argv[3] if len(sys.argv) > 3 else "16"
try: ram = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2 ** 30
except (ValueError, OSError): ram = 8
JOBS = int(os.environ.get("JOBS", max(1, min(4, os.cpu_count() // 2, int(ram // 6)))))
def good(p):                                                   # a frame that was cut off half way is drawn again
    try:
        with open(p, "rb") as f: f.seek(-12, 2); return f.read()[4:8] == b"IEND"
    except OSError: return False
def missing(s): return [f for f in range(1, shots.SHOTS[s]["n"] + 1) if not good(f"out/fr_{s}_{res.split('x')[0]}/{f:04d}.png")]
os.makedirs("out", exist_ok=True); bad = 0
for s in (list(shots.SHOTS) if sys.argv[1] == "all" else [sys.argv[1]]):
    todo = missing(s); t = time.time(); print(f"{s}: {len(todo)} frames to draw, {JOBS} side by side", flush=True); ps = []
    for j in range(min(JOBS, len(todo))):
        with open(f"out/render_{s}_{j}.log", "w") as log: ps.append(subprocess.Popen([sys.executable, "test.py", "--", s, res, smp, ",".join(map(str, todo[j::JOBS]))], stdout=log, stderr=subprocess.STDOUT, env=dict(os.environ, OUTSET="fr", EGL_LOG_LEVEL="fatal")))
    [p.wait() for p in ps]; left = missing(s); bad += len(left)
    if todo: print(f"{s}: {len(todo) - len(left)} drawn in {time.time() - t:.0f} s" + (f", still missing {left}: see out/render_{s}_*.log" if left else ""), flush=True)
sys.exit(1 if bad else 0)
