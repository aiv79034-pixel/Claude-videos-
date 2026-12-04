#!/bin/bash
# full render: prefetch tiles, 4 parallel chunks, concat, audio mix, mux
set -e
cd "$(dirname "$0")/.."
python3 test/scene.py prefetch
N=$(python3 -c "import sys;sys.argv=['x'];exec(open('test/scene.py').read().split('if __name__')[0]);print(int(DUR*30))" 2>/dev/null | tail -1)
Q=$(( (N+3)/4 ))
for i in 0 1 2 3; do
  python3 test/scene.py render test/out/part$i.mp4 $((i*Q)) $(( (i+1)*Q < N ? (i+1)*Q : N )) > test/out/part$i.log 2>&1 &
done
wait
printf "file 'part0.mp4'\nfile 'part1.mp4'\nfile 'part2.mp4'\nfile 'part3.mp4'\n" > test/out/list.txt
ffmpeg -v error -y -f concat -safe 0 -i test/out/list.txt -c copy test/out/video.mp4
python3 test/scene.py mix
ffmpeg -v error -y -i test/out/video.mp4 -i test/mix.wav -c:v copy -c:a aac -b:a 192k -shortest test/out/test_video.mp4
echo DONE
