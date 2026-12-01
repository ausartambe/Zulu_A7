#!/bin/sh
# Every gate the task names, on plan.json relative to model_parts.json; writes model_placed.json and gates.txt.
#   sh run_gates.sh [plan.json]
cd "$(dirname "$0")"
P=${1:-plan.json}
T=../../../..
REFS="R119 R120 R121 R122 R123 R124 R125 R126"
{
echo "### route_check ($P on model_parts.json, clearance 0.0762)"; python $T/route_check.py $P model_parts.json --clear 0.0762
echo; echo "### route_check (clearance 0.077, the router's rule)"; python $T/route_check.py $P model_parts.json --clear 0.077
echo; echo "### gates.py (apply -> model_placed.json, newpad, silk (trimmed), body26, angles, dangling, lengths)"
python gates.py model_parts.json $P --write model_placed.json --nets A3,BS1,SD-CMD,WE#,CHAN20,LDQM,RAS#,FLASH-D01
echo; echo "### route_conn whole board, default and strict joints (EPS -0.01 / -0.02) + off-45 board-wide"; python conn.py
echo; echo "### ends (every plan track end: exact on centreline / via / pad, offset joints, dangling)"; python ends.py model_placed.json $P
echo; echo "### hole_gate (every via of the placed model, 0.24 edge to edge in a shared dielectric)"
python -c "
import json
M=json.load(open('model_placed.json'))
for v in M['vias']:
    v['from'], v['to'] = v['span'][0], v['span'][-1]
json.dump(M, open('model_placed_ft.json', 'w'))
json.dump({'tracks': [], 'vias': []}, open('empty_plan.json', 'w'))
"
python $T/hole_gate.py empty_plan.json model_placed_ft.json
echo; echo "### vip_check (no through via in / near an SMD pad)"; python $T/route/thru_vip_noplug/vip_check.py model_parts.json --plan $P --quiet
echo; echo "### vip_tight"; python $T/route/thru_vip_noplug/vip_tight.py model_parts.json --plan $P --quiet
echo; echo "### newpad_gate (led_port tool: new pads vs other-net copper, plan applied)"; python $T/route/led_port/newpad_gate.py model_placed.json $REFS
echo; echo "### pad_gate (mask web >= 0.10, copper >= 0.0762)"; python $T/pad_gate.py model_placed.json $REFS
echo; echo "### body_check (board bodies + the new R0201s, default 0.10 gate)"; python $T/body_check.py model_placed.json --comps comps_north.json --refs R119,R120,R121,R122,R123,R124,R125,R126
} > gates.txt 2>&1
cat gates.txt
