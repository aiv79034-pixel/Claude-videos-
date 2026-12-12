#!/usr/bin/env bash
# Re-download the Mixkit sound effects listed in ASSET_MANIFEST.json (Mixkit Sound Effects Free License).
cd "$(dirname "$0")/.." && mkdir -p assets/sfx/original && python3 -c "
import json;[print(a['download_url'],a['file']) for a in json.load(open('ASSET_MANIFEST.json'))['assets'] if a['type']=='sfx']" |
while read url file; do [ -f "$file" ] || { curl -sfL -o "$file" "$url" && echo "got $file"; }; done
