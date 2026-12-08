"""Re-render part of a video and splice it in (frame accurate), then remux with a fresh mix.

Usage: python3 tools/splice.py projects.languages.scene <base.mp4> <t_from> <out.mp4> [preview|final]
Renders [t_from, end] with the current scene code, joins it after the first t_from seconds of base.mp4,
and muxes the project's freshly mixed audio.
"""
import importlib
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from engine import config as C  # noqa: E402
from engine.audio import mix  # noqa: E402
from engine.render import render  # noqa: E402


def main(mod_name, base, t_from, out, mode="preview"):
    mod = importlib.import_module(mod_name)
    W, H = C.PREVIEW if mode == "preview" else C.FINAL
    here = os.path.dirname(mod.__file__)
    tail = os.path.join(here, "out", "tail.mp4")
    render(mod.build, tail, W, H, mod.DUR, audio=None, t0=t_from, workers=4)
    mixwav = os.path.join(here, "out", "mix.wav")
    mix(os.path.join(here, "voice.wav"), mod.sound_cues(), mod.DUR, mixwav,
        music=os.path.join(C.DATA, "music", "mk_514.mp3"), music_segments=mod.music_segments())
    n = int(round(t_from * C.FPS))
    fc = f"[0:v]trim=end_frame={n},setpts=PTS-STARTPTS[a];[1:v]setpts=PTS-STARTPTS[b];[a][b]concat=n=2:v=1:a=0[v]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", base, "-i", tail, "-i", mixwav, "-filter_complex", fc,
                    "-map", "[v]", "-map", "2:a", "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
                    "-profile:v", "high", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", out],
                   check=True)
    print("wrote", out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4], sys.argv[5] if len(sys.argv) > 5 else "preview")
