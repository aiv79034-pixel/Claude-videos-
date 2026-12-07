"""Full render (ONLY after the stills are approved): frames -> ffmpeg (H.264, 1080x1920, 30 fps) + final mix."""
import os, sys, subprocess, numpy as np
from scene import build, sfx_cues
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
from audio.mix import mix
from core.stage import FPS, W, H
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'out'); os.makedirs(OUT, exist_ok=True)
v, DUR = build()
mix(os.path.join(HERE, 'vo.wav'), sfx_cues(v), os.path.join(HERE, '..', '..', '..', 'assets', 'sfx', 'bgm_comical.mp3'),
    DUR, os.path.join(OUT, 'mix.wav'))
n = int(DUR * FPS)
p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                      '-i', '-', '-i', os.path.join(OUT, 'mix.wav'), '-c:v', 'libx264', '-preset', 'slow', '-crf', '17',
                      '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart',
                      os.path.join(OUT, 'named_after.mp4')], stdin=subprocess.PIPE)
for i in range(n):
    p.stdin.write(v.frame(i / FPS).tobytes())
    if i % 60 == 0:
        print(f'{i}/{n}', flush=True)
p.stdin.close(); p.wait()
