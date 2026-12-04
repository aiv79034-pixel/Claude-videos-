#!/bin/bash
# full render: prefetch tiles, 4 parallel chunks, concat, audio mix, mux
set -e
cd "$(dirname "$0")/../.."
python3 videos/antarctica/scene.py prefetch
N=$(python3 videos/antarctica/scene.py frames 2>/dev/null | tail -1)
echo "frames: $N"
Q=$(( (N+3)/4 ))
for i in 0 1 2 3; do
  python3 videos/antarctica/scene.py render videos/antarctica/out/part$i.mp4 $((i*Q)) $(( (i+1)*Q < N ? (i+1)*Q : N )) > videos/antarctica/out/part$i.log 2>&1 &
done
wait
printf "file 'part0.mp4'\nfile 'part1.mp4'\nfile 'part2.mp4'\nfile 'part3.mp4'\n" > videos/antarctica/out/list.txt
ffmpeg -v error -y -f concat -safe 0 -i videos/antarctica/out/list.txt -c copy videos/antarctica/out/video.mp4
python3 videos/antarctica/scene.py mix
ffmpeg -v error -y -i videos/antarctica/out/video.mp4 -i videos/antarctica/mix.wav -c:v copy -c:a aac -b:a 192k -shortest videos/antarctica/out/antarctica.mp4
echo DONE
