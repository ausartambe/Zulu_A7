#!/bin/sh
# Redraw all seven sheets and check them:  bash build.sh <folder with the seven original SchDocs> <work folder>
# The originals are the sheets of commit 6c484b1. The result is in <work folder>/out, pictures in <work folder>/pic.
cd "$(dirname "$0")" || exit 1
S="$1"; O="$2"; mkdir -p "$O/out" "$O/pic"
for n in 0 1 2 3 4 5 6; do
  (python -B sheet$n.py "$S" "$O/out" > "$O/log$n.txt" 2>&1; echo "$n $(head -1 "$O/log$n.txt" | cut -c1-200)"
   python -B render.py "$O/out/zulu_a7_$n.SchDoc" "$O/pic" --dpi 200 > /dev/null) &
done; wait
python -B check.py "$O/out" "$S" --notes
