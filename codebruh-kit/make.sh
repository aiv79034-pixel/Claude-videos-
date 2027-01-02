#!/usr/bin/env bash
# ./make.sh ref RECORDING | voice FILM [seeds] [paragraphs] | test FILM t1,t2,.. | look FILM file | jerk FILM from to | render FILM [parts] | sound FILM | video FILM | all FILM
set -e; [ "$1" = ref ] && set -- ref "$(realpath "$2")"; cd "$(dirname "$0")"; C=$1; F=$2; D=films/$F; PY=.venv/bin/python
build(){ mkdir -p $D/build; npx esbuild $D/film.js --bundle --outfile=$D/build/$1.js --log-level=error; }
frames(){ python3 -c "import json;print(int((json.load(open('$D/w.json'))[-1][1]+1.6)*30))"; }
case $C in
 ref) $PY voice/ref.py "$F";;
 voice) $PY voice/say.py $F ${3:-2} $4; $PY voice/join.py $F;;
 test) build film; node tools/shot.cjs $F $3 ${4:-s}; $PY tools/sheet.py $D/shots/sheet_${4:-s}.jpg ${5:-8} 300 $D/shots/${4:-s}_*.jpg; echo $D/shots/sheet_${4:-s}.jpg;;
 look) build film; node tools/shot.cjs $F @$3 ${4:-n}; $PY tools/sheet.py $D/shots/sheet_${4:-n}.jpg ${5:-6} 430 $D/shots/${4:-n}_*.jpg; echo $D/shots/sheet_${4:-n}.jpg;;
 jerk) build film; node tools/jerk.cjs $F $3 $4;;
 render) build render; N=$(frames); K=${3:-4}; q=$((N/K)); for i in $(seq 0 $((K-1))); do b=$(((i+1)*q)); [ $i = $((K-1)) ] && b=$N; node tools/render.cjs $F $((i*q)) $b & done; wait; echo "$(ls $D/frames/*.jpg | wc -l) of $N frames";;
 sound) (cd $D && ../../$PY sound.py);;
 video) N=$(frames); [ "$(ls $D/frames/*.jpg | wc -l)" -ge $N ] || { echo "frames are missing: ./make.sh render $F"; exit 1; }; ffmpeg -y -v error -framerate 30 -i $D/frames/%05d.jpg -i $D/final.wav -c:v libx264 -preset medium -crf 15 -pix_fmt yuv420p -c:a aac -b:a 256k -shortest -movflags +faststart $D/$F.mp4; ls -la $D/$F.mp4;;
 all) ./make.sh voice $F; ./make.sh render $F; ./make.sh sound $F; ./make.sh video $F;;
 *) sed -n 2p "$0"; exit 1;;
esac
