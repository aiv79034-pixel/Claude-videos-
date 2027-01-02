#!/bin/bash
# sheet.sh PREFIX t1,t2,... COLS : frames in two processes, then one contact sheet
P=$1;C=${3:-8};rm -f sh/${P}[ab]_*.jpg;IFS=, read -ra T <<< "$2";n=${#T[@]};h=$(((n+1)/2));a=$(IFS=,;echo "${T[*]:0:h}");b=$(IFS=,;echo "${T[*]:h}")
timeout ${4:-280} node shot.cjs $a ${P}a ${5:-.7} & [ -n "$b" ] && timeout ${4:-280} node shot.cjs $b ${P}b ${5:-.7} & wait
i=0;rm -rf sh/_$P;mkdir sh/_$P;for f in sh/${P}a_*.jpg sh/${P}b_*.jpg;do [ -f $f ] && ln -s ../../$f sh/_$P/$(printf %03d $i).jpg&&i=$((i+1));done;ffmpeg -nostdin -y -v error -i sh/_$P/%03d.jpg -vf "scale=300:-2,tile=${C}x$(((i+C-1)/C))" -frames:v 1 sh/$P.png;echo done $i
