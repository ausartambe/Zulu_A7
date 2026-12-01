#!/bin/sh
# usage: seq3.sh MODEL SEED OUT RIP SOFT NET1 NET2 ...
MODEL=$1; ACC=$2; OUT=$3; RIP=$4; SOFT=$5; shift 5
cp $ACC $OUT.acc.json; ACC=$OUT.acc.json
for n in "$@"; do
  timeout 1800 python rt.py --model $MODEL --nets $n --clear 0.077 --rip $RIP --soft $SOFT --pops 3000000 --seed $ACC --out $OUT.tmp.json > $OUT.$n.log 2>&1
  grep -v "^rules\|^seeded" $OUT.$n.log | sed "s/^/[$n] /"
  cp $OUT.tmp.json $OUT; cp $OUT $ACC
done
