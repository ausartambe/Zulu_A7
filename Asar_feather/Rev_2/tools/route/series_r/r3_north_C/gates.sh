#!/bin/sh
# r3_north_C: every gate on the combined board (south r2_merged + S1 fix + north approach C) -> gates.txt
cd "$(dirname "$0")"
R=../../..
J=C:/Users/tambe/AppData/Local/Temp/claude/604b57bd2ceda17d/52f614a9-b2f5-42ff-ae9c-6f659acff616/scratchpad/judge
REFS="R119 R120 R121 R122 R123 R124 R125 R126"
(
echo "## r3_north_C gates  $(date '+%Y-%m-%d %H:%M')"
echo '## md5'; md5sum ../r2_merged/model_placed.json model_parts.json plan.json model_placed.json parts.json moves.json silk_edits.json silk.json comps.json hole_in.json; echo
echo '## provenance (model_parts = r2_merged placed + S1 + re-net + pads; model_placed = model_parts + plan, exact)'; python verify.py; echo
echo '## route_check 0.0762 (plan on model_parts, ALL nets)'; python $R/route_check.py plan.json model_parts.json --clear 0.0762; echo
echo '## route_check 0.077'; python $R/route_check.py plan.json model_parts.json --clear 0.077; echo
echo '## strict route_conn, whole board (judge strict2 logic: EPS +1e-4 / -0.01 / -0.02 / -0.03), start vs placed'; python ../r2_merged/judge/strict2.py ../r2_merged/model_placed.json model_placed.json; echo
echo '## track ends of plan tracks (judge ends.py, run from series_r on r3_north_C/placed.json = model_placed.json)'; (cd .. && python $J/ends.py r3_north_C); echo
echo '## dangling ends, ALL nets, strict 0.02 overlap (judge ends2.py): start vs placed'; python ../r2_merged/judge/ends2.py ../r2_merged/model_placed.json model_placed.json; echo
echo '## dead copper / via stacks (r2_review leaf-pruning stub check, all signal nets): start vs placed'; python stubs.py ../r2_merged/model_placed.json model_placed.json | tail -n 25; echo
echo '## hole_gate 0.24 (model_parts minus remove_vias, + plan vias)'; python $R/hole_gate.py plan.json hole_in.json; echo
echo '## vip_check'; python $R/route/thru_vip_noplug/vip_check.py model_parts.json --plan plan.json; echo
echo '## vip_tight'; python $R/route/thru_vip_noplug/vip_tight.py model_parts.json --plan plan.json; echo
echo '## newpad_gate (new pads vs other-net copper, plan applied)'; python $R/route/led_port/newpad_gate.py model_placed.json $REFS; echo
echo '## pad_gate (copper 0.0762 / mask web 0.10)'; python $R/pad_gate.py model_placed.json $REFS; echo
echo '## body26 (0201 0.66 x 0.36 >= 0.26 to every other Top body; no pad under U1/U3)'; python bodies.py model_placed.json $REFS; echo
echo '## body_check (tools, default 0.10 gate)'; python $R/body_check.py model_placed.json --comps comps.json --refs R119,R120,R121,R122,R123,R124,R125,R126 2>&1 | tail -n 4; echo
echo '## silk (trimmed silk.json)'; python silkgate.py model_placed.json $REFS; echo
echo '## octilinear (plan tracks)'; python ../south_A/octi_check.py plan.json; echo
echo '## independent exact clearance of changed copper (judge jcheck)'; python ../r2_merged/judge/jcheck.py model_parts.json plan.json parts.json jcheck_out.json ../r2_merged/model_placed.json 2>&1 | head -n 40; echo
echo '## lengths / vias per bit and per ripped net'; python lengths.py model_placed.json; echo
echo '## new copper near XADC / JTAG nets (report only)'; python sens.py
) > gates.txt 2>&1
cat gates.txt
