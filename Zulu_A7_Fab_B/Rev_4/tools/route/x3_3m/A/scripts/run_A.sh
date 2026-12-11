#!/bin/sh
# Strategy A rebuild of tools/route/x3_3m/A/plan_A.json (Fab B Rev 2, X3 -> 3M 2908-05WB-MG). Run from A/work.
# Inputs: ../../prep/{after_rip.json, base_new.json, base_cur.json, rip.json, conflicts.json, keepouts.json}
set -e
S=../scripts
P=../../prep
python $S/manual_x3.py                     # -> manual_x3.json (VU / GND / VCC3V3 hand copper) + xrip_x3.json (9 dead stubs)
# router model = after_rip - xrip + hand copper. NOTE: work/r2.json was routed with manual2.json (one more VU stack at
# (11.45,9.35) that compose then pruned as a dead branch); manual_x3.json is manual2.json without it.
python - <<'PY'
import json, sys
sys.path.insert(0, '../scripts')
import xgeo as X
M = X.load_model(remove=json.load(open('xrip_x3.json')))
H = json.load(open('manual2.json'))
M['tracks'] += H['tracks']; M['vias'] += H['vias']
json.dump(M, open('m2.json', 'w'))
PY
NETS='CHAN21,USB5V0,PWR_CHRG,PWR_PGOODALL,SD-CLK,SD-CMD,SD-DAT2,SD-DAT0,SD-DAT1,SD-DAT3,LD4_A,N$BTN'
python $S/rx.py --model m2.json --nets "$NETS" --widths widths.json --out r2.json --order short > r2.log 2>&1
python $S/compose_x3.py plan_v2.json manual_x3.json r2.json --rip xrip_x3.json
python - <<'PY'
import json, sys
sys.path.insert(0, 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_2/tools')
import compose_plan as CP
P = json.load(open('plan_v2.json')); R2 = json.load(open('r2.json'))
rk = {CP.tkey({k: t[k] for k in ('net', 'layer', 'w', 'x1', 'y1', 'x2', 'y2')}) for t in R2['tracks']}
json.dump({'tracks': [t for t in P['tracks'] if CP.tkey(t) in rk], 'vias': []}, open('v2_routing_only.json', 'w'), indent=1)
PY
python $S/smooth_x3.py plan_v2.json v2_routing_only.json plan_v3s.json
python $S/compose_x3.py plan_v4.json plan_v3s.json --rip xrip_x3.json plan_v3s.json
# plan_A.json = plan_v4.json with a descriptive _meta; gates:
#   python ../scripts/check_x3.py ../plan_A.json ../gates ; python ../scripts/extra_chk.py ../gates ../plan_A.json
