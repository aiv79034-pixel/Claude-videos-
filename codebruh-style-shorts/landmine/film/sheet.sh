# usage: sheet.sh prefix times  -> two browsers share the list, one contact sheet
P=$1; IFS=',' read -ra A <<< "$2"; n=${#A[@]}; h=$(((n+1)/2)); X=$(IFS=,; echo "${A[*]:0:$h}"); Y=$(IFS=,; echo "${A[*]:$h}"); rm -f sh/${P}a_*.jpg sh/${P}b_*.jpg
timeout ${3:-95} node shot.cjs $X ${P}a 1 | grep -E "ERR|rror" & timeout ${3:-95} node shot.cjs $Y ${P}b 1 | grep -E "ERR|rror" & wait
ffmpeg -nostdin -y -v error -pattern_type glob -i "sh/${P}[ab]_*.jpg" -vf "scale=432:768,tile=${4:-6}x$(((n+${4:-6}-1)/${4:-6}))" -frames:v 1 sheet_$P.jpg
