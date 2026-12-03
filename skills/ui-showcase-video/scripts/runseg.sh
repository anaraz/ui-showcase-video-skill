#!/bin/bash
# usage: cat segs.txt | xargs -P 2 -I{} ./runseg.sh "{}"   (env: PAGE=abs/path/index.html, SCALE=1|2)
# skips segments that already have the full frame count, so a killed render can be resumed.
set -- $1
DIR="$(cd "$(dirname "$0")" && pwd)"
mkdir -p seg
[ -f seg/$1.mp4 ] && [ "$(ffprobe -v error -count_packets -select_streams v -show_entries stream=nb_read_packets -of csv=p=0 seg/$1.mp4)" = "$(( $3 - $2 ))" ] && exit 0
SCALE=${SCALE:-1} node "$DIR/render.js" "$PAGE" seg/$1.mp4 60 $4 $2 $3 $5 > seg/$1.log 2>&1
