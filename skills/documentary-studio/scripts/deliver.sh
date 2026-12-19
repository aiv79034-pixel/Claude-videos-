#!/usr/bin/env bash
# Mux picture + mix, make the download copy (<= ~50 MB, 2-pass) and a 540p preview.
# Usage: bash deliver.sh <video.mp4> <mix.wav> <out_prefix>
set -e; V=$1; A=$2; O=$3
ffmpeg -v error -y -i "$V" -i "$A" -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -ar 48000 -shortest -movflags +faststart "${O}_1080p_master.mp4"
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$V"); BR=$(python3 -c "print(int(45e6*8/$D/1000-200))")
ffmpeg -v error -y -i "${O}_1080p_master.mp4" -c:v libx264 -preset slow -b:v ${BR}k -pass 1 -passlogfile /tmp/ds2p -an -f null /dev/null
ffmpeg -v error -y -i "${O}_1080p_master.mp4" -c:v libx264 -preset slow -b:v ${BR}k -pass 2 -passlogfile /tmp/ds2p -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart "${O}_DOWNLOAD.mp4"
ffmpeg -v error -y -i "${O}_1080p_master.mp4" -vf scale=960:-2 -c:v libx264 -crf 26 -preset fast -c:a aac -b:a 128k "${O}_preview_540p.mp4"
ls -la "${O}"_*
