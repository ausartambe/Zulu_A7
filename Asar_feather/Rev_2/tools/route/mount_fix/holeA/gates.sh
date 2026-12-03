#!/bin/sh
# Hole A (2.54, 2.54) Level 1 fix, Rev 2: every gate on the plan -> gates.txt (read-only on the board; run from anywhere)
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
T2=../../..
B=../../../../Asar_feather.PrjPcb/asar_feather.PcbDoc
(
echo '## md5 (board must be 9909beed)'; md5sum $B ../model_base.json comps_base.json comps_after.json model_parts.json plan.json model_placed.json parts.json silk.json
echo; echo '## build.py (regenerates every json here from ../model_base.json)'; python build.py
echo; echo '## npth_gate base / placed (copper >= 0.25 from every NPTH edge, all layers)'; python $T2/route/npth_fix/npth_gate.py ../model_base.json; python $T2/route/npth_fix/npth_gate.py model_placed.json
echo; echo '## route_check --clear 0.0762 (plan on model_parts: new tracks/vias vs all copper, holes, edge, NPTH 0.127, opens on the whole board)'; python $T2/route_check.py plan.json model_parts.json --clear 0.0762
echo; echo '## route_check --clear 0.0762 with the Altium Width rule for VU (min 0.2; work/route_check_altium_widths.py, as the NO-PLUG gates did)'; python work/route_check_altium_widths.py plan.json model_parts.json --clear 0.0762
echo; echo '## hole_gate 0.24 (plan on model_parts, PTH/NPTH drills from model_parts)'; python $T2/hole_gate.py plan.json model_parts.json --pads model_parts.json
echo; echo '## vip_check (through vias vs SMD pads, NO-PLUG plan)'; python $T2/route/thru_vip_noplug/vip_check.py model_parts.json --plan plan.json --quiet
echo; echo '## vip_tight'; python $T2/route/thru_vip_noplug/vip_tight.py model_parts.json --plan plan.json --quiet
echo; echo '## pad_gate LD3 LD4 LD5 R136 (Rev_2 Rules6 mask expansions)'; python $T2/pad_gate.py model_placed.json LD3 LD4 LD5 R136 --pcbdoc $B
echo; echo '## newpad_gate LD3 LD4 LD5 R136 (moved pads vs all other-net Top copper)'; python $T2/route/led_port/newpad_gate.py model_placed.json LD3 LD4 LD5 R136
echo; echo '## float_gate (placed vs base)'; python $T2/float_gate.py model_placed.json ../model_base.json
echo; echo '## body_check base (whole board, comps_base) -- the reference'; python $T2/body_check.py ../model_base.json --comps comps_base.json
echo; echo '## body_check placed (whole board, comps_after: R136 at 180)'; python $T2/body_check.py model_placed.json --comps comps_after.json
echo; echo '## body_check placed, moved parts only'; python $T2/body_check.py model_placed.json --comps comps_after.json --refs LD3,LD4,LD5,R136
echo; echo '## release_body_gate classification on the placed model (work/body_gate_model.py)'; python work/body_gate_model.py model_placed.json comps_after.json
echo; echo '## release_body_gate classification on the base model (reference)'; python work/body_gate_model.py ../model_base.json comps_base.json
echo; echo '## dot_check (work/dot_check_holeA.py: led_port/dot_check.py with the moved dots), LD3 LD4 LD5 dots + LD6 unchanged'; COMPS=comps_after.json python work/dot_check_holeA.py model_placed.json $B 8.165 2.655 8.165 3.955 8.165 6.385 3.58 5.75
echo; echo '## pour (work/pour.py): raster re-pour of L2/L5 in the corner, base vs placed'; python work/pour.py
echo; echo '## chk.py (work/chk.py): independent geometry checks + keepout'; python work/chk.py
echo; echo '## keepout (work/keepout.py -> keepout.txt): outer copper and bodies within r 2.9, base and after, per side'; python work/keepout.py
) > gates.txt 2>&1
cat gates.txt
