#!/bin/sh
# usage: seq.sh MODEL OUT RIP NET1 NET2 ...  (routes the nets one by one, each run seeded with the previous plan)
MODEL=$1; OUT=$2; RIP=$3; shift 3
ACC=""
for n in "$@"; do
  if [ -n "$ACC" ]; then S="--seed $ACC"; else S=""; fi
  python rt.py --model $MODEL --nets $n --clear 0.077 --rip $RIP --pops 1500000 $S --out $OUT.tmp.json > $OUT.$n.log 2>&1
  tail -3 $OUT.$n.log | sed "s/^/[$n] /"
  cp $OUT.tmp.json $OUT
  ACC=$OUT.acc.json; cp $OUT $ACC
done
