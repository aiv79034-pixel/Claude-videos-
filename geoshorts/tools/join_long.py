"""Joins the pieces of a long video by exact frame numbers and adds the sound. usage: python3 tools/join_long.py <out.mp4> <mix.wav> <fps> file:from_frame:first:last ...   (file starts at from_frame of the timeline; frames first..last-1 are used)"""
import subprocess, sys
out, mix, fps, *P = sys.argv[1:]; inp, f, pos = [], [], None
for i, p in enumerate(P):
    n, a, x, y = p.rsplit(':', 3); a, x, y = int(a), int(x), int(y); have = int(subprocess.check_output(['ffprobe', '-v', 'error', '-count_packets', '-select_streams', 'v', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', n]).decode().strip().strip(','))
    if pos is not None and x != pos: raise SystemExit(f'gap: {n} starts at {x}, the last piece ended at {pos}')
    if a > x or a + have < y: raise SystemExit(f'{n} holds {a}..{a + have}, needed {x}..{y}')
    pos = y; inp += ['-i', n]; f.append(f'[{i}:v]trim=start_frame={x - a}:end_frame={y - a},setpts=PTS-STARTPTS[v{i}]')
fc = ';'.join(f) + ';' + ''.join(f'[v{i}]' for i in range(len(P))) + f'concat=n={len(P)}:v=1:a=0[v]'
subprocess.run(['ffmpeg', '-y', '-v', 'error', *inp, '-i', mix, '-filter_complex', fc, '-map', '[v]', '-map', f'{len(P)}:a', '-r', fps, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k', '-t', str(pos / float(fps)), '-movflags', '+faststart', out], check=True); print('joined', len(P), 'pieces', pos, 'frames')
