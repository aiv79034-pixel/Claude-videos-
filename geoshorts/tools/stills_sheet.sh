# usage: bash tools/stills_sheet.sh project "t,t,t" "t,t" ... -> build/<p>/s1.jpg (3 pages in parallel)
cd "$(dirname "$0")/.."; P=$1; shift; mkdir -p build/$P/stills; rm -f build/$P/stills/still_*.png build/$P/s?.jpg
n=0; for s in "$@"; do node engine/render.mjs $P --w ${SW:-540} --h ${SH:-960} --stills $s 2>&1 | grep -iE "error|not def" | head -3 & n=$((n+1)); [ $((n%4)) = 0 ] && wait; done; wait
cd build/$P/stills; ffmpeg -v error -y -pattern_type glob -i "still_*.png" -vf "scale=${TW:-300}:-1,tile=${TI:-6x2}" ../s%d.jpg; ls ../s?.jpg
