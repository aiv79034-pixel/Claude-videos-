"""Contact sheets of stills with timecodes: python3 tools/sheet.py <prefix> <out_prefix> [per_row]"""
import glob, subprocess, sys
pre, outp = sys.argv[1], sys.argv[2]; per = int(sys.argv[3]) if len(sys.argv) > 3 else 12
fs = sorted(glob.glob(pre + '*.jpg'))
for k in range(0, len(fs), per):
    part = fs[k:k + per]
    while len(part) < 2: part = part + part
    ins = sum([['-i', f] for f in part], [])
    flt = ''.join(f'[{i}]drawtext=text={int(part[i][-9:-4]) / 30:.1f}:x=8:y=8:fontsize=28:fontcolor=yellow:box=1:boxcolor=black[v{i}];' for i in range(len(part)))
    flt += ''.join(f'[v{i}]' for i in range(len(part))) + f'hstack={len(part)},scale=2000:-1'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *ins, '-filter_complex', flt, f'{outp}{k // per}.jpg'])
