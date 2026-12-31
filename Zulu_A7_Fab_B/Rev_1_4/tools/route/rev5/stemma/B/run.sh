#!/bin/sh
# run.sh <tag> [copper file] [router plans...]: place, hand copper, merge, gate
export PYTHONDONTWRITEBYTECODE=1
D=$(cd "$(dirname "$0")" && pwd -W); S=${REV5_SCRATCH:-${TMPDIR:-/tmp}/rev5_stemma}/B/$1; mkdir -p $S; SP=${SPEC:-$D/spec.json}
python -B $D/../place_rev5.py $SP $S/place | tail -2
python -B $D/hand.py $S/place $S ${C:-copper.py}; shift
python -B $D/../plan_rev5.py merge $S/rip.json $S/hand.json "$@" --out $S/plan0.json
python -B $D/../plan_rev5.py prune $SP $S/plan0.json --out $S/plan.json
python -B $D/../gate_rev5.py x $SP $S/plan.json $S/gate >/dev/null; cut -c1-700 $S/gate/gate.txt
