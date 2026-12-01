#!/bin/sh
# usage: seq2.sh MODEL SEED OUT RIP NET1 NET2 ...
MODEL=$1; ACC=$2; OUT=$3; RIP=$4; shift 4
cp $ACC $OUT.acc.json; ACC=$OUT.acc.json
for n in "$@"; do
  timeout 900 python rt.py --model $MODEL --nets $n --clear 0.077 --rip $RIP --pops 3000000 --seed $ACC --out $OUT.tmp.json > $OUT.$n.log 2>&1
  tail -2 $OUT.$n.log | sed "s/^/[$n] /"
  cp $OUT.tmp.json $OUT; cp $OUT $ACC
done
