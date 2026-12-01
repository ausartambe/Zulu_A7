#!/bin/sh
# Every gate the task names, on plan.json + model_parts.json (base + the new pads); writes model_placed.json and
# gates.txt.  Run from this directory:  sh run_gates.sh [plan.json]
P=${1:-plan.json}
T=../../..
{
echo "### route_check ($P, clearance 0.0762)"; python $T/route_check.py $P model_parts.json --clear 0.0762
echo; echo "### gates.py (apply, newpad, silk, body box, angles, dangling, lengths)"; python gates.py model_parts.json $P --write model_placed.json
python -c "
import json
S=['Top Layer','L2-GND','L3-SIG','L4-SIG','L5-VCC3V3','Bottom Layer']
M=json.load(open('model_placed.json'))
for v in M['vias']:
    v['from'], v['to'] = v['span'][0], v['span'][-1]
json.dump(M, open('model_placed_ft.json', 'w'))
json.dump({'tracks': [], 'vias': []}, open('empty_plan.json', 'w'))
"
echo; echo "### hole_gate (placed model, every via pair, 0.24 edge to edge in a shared dielectric)"; python $T/hole_gate.py empty_plan.json model_placed_ft.json
echo; echo "### vip_check (no through via in/near an SMD pad)"; python $T/route/thru_vip_noplug/vip_check.py model_parts.json --plan $P --quiet
echo; echo "### vip_tight"; python $T/route/thru_vip_noplug/vip_tight.py model_parts.json --plan $P --quiet
echo; echo "### pad_gate (mask web >= 0.10, copper >= 0.0762, new parts vs every pad)"; python $T/pad_gate.py model_placed.json R119 R120 R121 R122 R123 R124 R125 R126
echo; echo "### body_check (board bodies + the new R0201s, default 0.10 gate)"; python $T/body_check.py model_placed.json --comps comps_north.json --refs R119,R120,R121,R122,R123,R124,R125,R126
echo; echo "### route_conn on the placed model (open connections, whole board)"; python $T/route_conn.py model_placed.json
} > gates.txt 2>&1
cat gates.txt
