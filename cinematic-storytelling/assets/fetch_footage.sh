#!/usr/bin/env bash
# Re-download the licensed stock footage listed in ASSET_MANIFEST.json (mp4 files are not committed).
cd "$(dirname "$0")/.." && python3 -c "
import json;[print(a['download_url'],a['file']) for a in json.load(open('ASSET_MANIFEST.json'))['assets'] if a['type']=='footage']" |
while read url file; do [ -f "$file" ] || { mkdir -p "$(dirname "$file")"; curl -sfL -o "$file" "$url" && echo "got $file"; }; done
