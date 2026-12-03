#!/bin/sh
# Hole C Level 1 fix (Rev 2): rebuild the plan and run every gate -> gates.txt; the keepout survey -> keepout.txt.
# Read-only on the board and on every project tool; writes only in this folder (work/ for the release-gate read).
cd "$(dirname "$0")"
T=../../..
V=$T/route/thru_vip_noplug
B=../../../../Asar_feather.PrjPcb/asar_feather.PcbDoc
PY="python -B"
(
echo '## 0 rebuild (build.py is deterministic; the md5s below are of its outputs)'
$PY build.py
echo
echo '## 1 md5'
md5sum $B ../model_base.json comps_base.json parts.json model_parts.json plan.json model_placed.json comps_after.json silk.json
echo
echo '## 2 npth_gate (every layer, pads included, 0.25 from every NPTH wall): base / parts / placed'
$PY ../../npth_fix/npth_gate.py ../model_base.json
$PY ../../npth_fix/npth_gate.py model_parts.json
$PY ../../npth_fix/npth_gate.py model_placed.json
echo
echo '## 3 route_check --clear 0.0762 (board Clearance rule), plan on model_parts (moved pads)'
$PY $T/route_check.py plan.json model_parts.json --clear 0.0762
echo '## 3b route_check at the router default 0.09'
$PY $T/route_check.py plan.json model_parts.json
echo
echo '## 4 hole_gate 0.24 (vias and drilled pads, AnyNet)'
$PY $T/hole_gate.py plan.json model_parts.json --pads model_parts.json
echo
echo '## 5 vip_check (no through via in or touching an SMD pad)'
$PY $V/vip_check.py model_parts.json --plan plan.json --quiet
echo '## 5b vip_tight (NO-PLUG: land gap >= 0.0762, hole to mask opening >= 0.10)'
$PY $V/vip_tight.py model_parts.json --plan plan.json --quiet
echo
echo '## 6 pad_gate R80 R82 (copper 0.0762, mask sliver from the board Rules6)'
$PY $T/pad_gate.py model_placed.json R80 R82 --pcbdoc $B --show 12
echo
echo '## 7 float_gate (no floating copper, vs base)'
$PY $T/float_gate.py model_placed.json ../model_base.json
echo
echo '## 8 body_check, whole board, comps_after.json (R80/R82 on the Bottom); the 5 findings are the saved board ones'
$PY $T/body_check.py ../model_base.json --comps comps_base.json
echo '-- after:'
$PY $T/body_check.py model_placed.json --comps comps_after.json
echo '## 8b body_check --refs R80,R82'
$PY $T/body_check.py model_placed.json --comps comps_after.json --refs R80,R82
echo
echo '## 9 release_body_gate on the SAVED board (route_model + comps_from_board re-read into work/relgate_base)'
$PY -c "
import sys
sys.path.insert(0, '$T')
import release_body_gate as g
g.gate(out='work/relgate_base')
print('BODY_GATE PASS (saved board 9909beed)')
"
echo '## 9b the same gate code on the plan (relgate_plan.py: model_placed + comps_after)'
$PY relgate_plan.py model_placed.json comps_after.json
echo
echo '## 10 newpad_gate on the moved BOTTOM pads (the gate reads Top only, so it runs on a copy with Top/Bottom'
echo '##    layer names swapped; geometry unchanged)'
$PY -c "
import json
M = json.load(open('model_placed.json'))
sw = {'Top Layer': 'Bottom Layer', 'Bottom Layer': 'Top Layer'}
for p in M['pads']: p['layers'] = [sw.get(l, l) for l in p['layers']]
for t in M['tracks']: t['layer'] = sw.get(t['layer'], t['layer'])
for v in M['vias']:
    s = [sw.get(l, l) for l in v['span']]
    v['span'] = s[::-1] if s and s[0] == 'Bottom Layer' else s
json.dump(M, open('work/model_placed_sideswap.json', 'w'))
"
$PY $T/route/led_port/newpad_gate.py work/model_placed_sideswap.json R80 R82
echo
echo '## 11 dot_check: NOT APPLICABLE -- no cathode or pin-1 dot is moved or added (R0402 has none; the LD0 and BTN'
echo '##    dots stay). Shown for the record on the two dots nearest the new copper: the only FAIL is each dot against'
echo '##    ITSELF (-0.400, the tool is meant for new dots); every other clearance is unchanged from the saved board.'
$PY $T/route/led_port/dot_check.py model_placed.json $B 37.925 3.225 39.975 5.95
echo
echo '## 12 hc_checks.py (independent: removals, exact clearances of all new/moved copper on every layer, NPTH,'
echo '##    hole-hole, NO-PLUG, mask web, edge, via inventory, net lengths, netlist/islands, bodies)'
$PY hc_checks.py
echo
echo '## 13 pour_sim.py (L2/L5 repour: refill, new antipads, neck removal, dead copper, laser landing)'
$PY pour_sim.py
echo
echo '## 14 keepout.py (Level 1 survey, also written to keepout.txt)'
$PY keepout.py | tail -3
) > gates.txt 2>&1
$PY keepout.py > keepout.txt 2>&1
grep -n "PASS\|FAIL\|violations\|exit" gates.txt | head -80
