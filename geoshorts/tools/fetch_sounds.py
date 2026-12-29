#!/usr/bin/env python3
"""Download the Mixkit SFX used by assets/sfx/library.json and the BGM (#667) that are not in git.
The Mixkit id is the number at the end of each file name. usage: python3 tools/fetch_sounds.py"""
import os, re, sys, json, urllib.request
from concurrent.futures import ThreadPoolExecutor
A = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets')
jobs = {}
for r in json.load(open(os.path.join(A, 'sfx', 'library.json')))['roles'].values():
    i = re.search(r'(\d+)\.mp3$', r['file']).group(1)
    jobs[os.path.join(A, 'sfx', 'mixkit', r['file'])] = f'https://assets.mixkit.co/active_storage/sfx/{i}/{i}-preview.mp3'
for i in (667, 564, 616, 364): jobs[os.path.join(A, 'music', f'mixkit_{i}.mp3')] = f'https://assets.mixkit.co/music/{i}/{i}.mp3'
def get(job):
    path, url = job
    if os.path.exists(path): return True
    try:
        b = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 asset-fetch'}), timeout=60).read()
        os.makedirs(os.path.dirname(path), exist_ok=True); open(path + '.part', 'wb').write(b); os.replace(path + '.part', path); return True
    except Exception as e: print('FAILED', os.path.basename(path), url, e); return False
with ThreadPoolExecutor(6) as ex: ok = list(ex.map(get, jobs.items()))
print(f'{sum(ok)}/{len(ok)} sounds ready'); sys.exit(0 if all(ok) else 1)
