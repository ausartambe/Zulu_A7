#!/bin/sh
# usage: gates.sh PLAN  (model_pre.json, parts.json in this directory) -> prints every gate
T=../../..
P=$1
REFS="R127 R131 R132 R133 R134"
python apply_plan.py model_pre.json $P model_placed.json && python -c "import json; M=json.load(open('model_pre.json')); [v.update({'from': v['span'][0], 'to': v['span'][-1]}) for v in M['vias']]; json.dump(M, open('model_pre_ft.json', 'w'))"
echo "=== route_check (--clear 0.0762)"; python $T/route_check.py $P model_pre.json --clear 0.0762
echo "=== hole_gate"; python $T/hole_gate.py $P model_pre_ft.json
echo "=== vip_check"; python $T/route/thru_vip_noplug/vip_check.py model_pre.json --plan $P --quiet
echo "=== vip_tight"; python $T/route/thru_vip_noplug/vip_tight.py model_pre.json --plan $P --quiet
echo "=== newpad_gate"; python newpad_gate.py model_placed.json $REFS
echo "=== pad_gate"; python $T/pad_gate.py model_placed.json $REFS
echo "=== silk_gate"; python silk_gate.py model_placed.json $REFS
echo "=== body26 (0.66 x 0.36 box, 0.26)"; python body26.py model_placed.json comps_sb.json $REFS
echo "=== body_check (tools/body_check.py, default 0.10, refs)"; python $T/body_check.py model_placed.json --comps comps_sb.json --refs R127,R131,R132,R133,R134
echo "=== lengths"; python lengths.py $P model_placed.json
