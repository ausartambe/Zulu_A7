#!/bin/sh
# r3_final: build the final 16-resistor deliverable (south r2_merged + S1 fix + north r3_north_C) and run EVERY gate
# on the whole combined board -> gates.txt
cd "$(dirname "$0")"
R=../../..
SA=../south_A
J=C:/Users/tambe/AppData/Local/Temp/claude/604b57bd2ceda17d/52f614a9-b2f5-42ff-ae9c-6f659acff616/scratchpad/judge
REFS="R119 R120 R121 R122 R123 R124 R125 R126 R127 R128 R129 R130 R131 R132 R133 R134 R83"
REFC=R119,R120,R121,R122,R123,R124,R125,R126,R127,R128,R129,R130,R131,R132,R133,R134,R83
NETS=$(python -c "import json;P=json.load(open('plan.json'));print(','.join(sorted({x['net'] for k in P for x in P[k]}-{'GND'})))" 2>/dev/null)
(
echo "## r3_final gates  $(date '+%Y-%m-%d %H:%M')"
echo '## build (merge3.py: model_parts from model_base; plan = r2_merged + S1 fix + r3_north_C; checks vs both halves)'; python merge3.py; echo
cp model_placed.json placed.json
echo '## md5'; md5sum ../model_base.json model_parts.json plan.json model_placed.json parts.json moves.json silk_edits.json silk.json comps_final.json hole_in.json; echo
echo '## route_check 0.0762 (plan on model_parts, ALL nets) - read the open count'; python $R/route_check.py plan.json model_parts.json --clear 0.0762; echo
echo '## route_check 0.077'; python $R/route_check.py plan.json model_parts.json --clear 0.077; echo
echo '## route_conn whole board, strict (EPS +1e-4 / -0.01 / -0.02; base / round-1 merged / final) + off-45 board-wide'; python conn.py; echo
echo '## strict2 (EPS +1e-4 / -0.01 / -0.02 / -0.03, whole board): model_base vs final'; python judge/strict2.py ../model_base.json model_placed.json; echo
echo '## judge strict.py rule at EPS -0.02 on the final board'; python - <<'PY'
import json, sys
sys.path.insert(0, '../../..')
import route_conn as C
C.EPS = -0.02
I = C.islands(json.load(open('model_placed.json')))
o = {n: sum(1 for i in v if i['pads']) - 1 for n, v in I.items() if sum(1 for i in v if i['pads']) > 1}
print('EPS -0.02 final opens:', sum(o.values()), o)
PY
echo
echo '## track ends of plan tracks (r2_merged ends.py rule)'; python ends.py model_placed.json plan.json; echo
echo '## judge ends.py (run from series_r on r3_final/placed.json)'; (cd .. && python $J/ends.py r3_final); echo
echo '## dangling ends, ALL nets, strict 0.02 overlap (judge ends2.py): base vs final'; python judge/ends2.py ../model_base.json model_placed.json; echo
echo "## dangling ends on touched nets (south_A dangle.py): base, final  [$NETS]"
echo '# base'; python $SA/dangle.py ../model_base.json "$NETS"
echo '# final'; python $SA/dangle.py model_placed.json "$NETS"; echo
echo '## dead copper / via stacks (r2_review leaf-pruning stub check, all signal nets): base vs final'; python stubs.py ../model_base.json model_placed.json | tail -n 30; echo
echo '## review_r3 (r2_review/review.py pointed at r3_final: completeness, dead stacks incl. GND with plane anchor)'; python review_r3.py 2>&1; echo
echo '## via end layers + collateral + XADC/JTAG proximity (judge extra.py)'; python judge/extra.py M model_placed.json plan.json; echo '  (note: a GND via whose end layer is L2-GND ends ON the GND plane - that is its connection; extra.py exempts only non-GND nets at plane layers)'; echo
echo '## hole_gate 0.24 (model_parts minus remove_vias, + plan vias)'; python $R/hole_gate.py plan.json hole_in.json --pads model_parts.json; echo
echo '## vip_check'; python $R/route/thru_vip_noplug/vip_check.py model_parts.json --plan plan.json; echo
echo '## vip_tight'; python $R/route/thru_vip_noplug/vip_tight.py model_parts.json --plan plan.json; echo
echo '## newpad_gate (new / moved pads vs other-net copper, plan applied)'; python $R/route/led_port/newpad_gate.py model_placed.json $REFS; echo
echo '## pad_gate (copper 0.0762 / mask web 0.10)'; python $R/pad_gate.py model_placed.json $REFS; echo
echo '## body26 (0201 0.66 x 0.36, R83 0402 1.05 x 0.55 >= 0.26 to every other Top body; no pad under U1/U3)'; python bodies.py model_placed.json $REFS; echo
echo '## body_check (tools, default 0.10 gate)'; python $R/body_check.py model_placed.json --comps comps_final.json --refs $REFC 2>&1 | tail -n 4; echo
echo '## judge partsgate (pad-pad other parts >= 0.15, bodies, silk legality, body_check)'; (cd judge && python partsgate.py M ../model_placed.json ../ | sed '/north intact/s/$/   (north segment is cut on purpose: owner-approved north edit)/'); echo
echo '## silk (trimmed silk.json, both U3 edits)'; python silkgate.py model_placed.json $REFS; echo
echo '## octilinear (plan tracks)'; python $SA/octi_check.py plan.json; echo
echo '## independent exact clearance of changed copper (judge jcheck, base = model_base)'; python judge/jcheck.py model_parts.json plan.json parts.json judge/jcheck_out.json ../model_base.json 2>&1; echo
echo '## r2_review drc.py pointed at r3_final (every changed object vs all other-net copper; 0.10 on L3/L4 where either net is in router.py SDRAM set - the review copy prefix test wrongly put SD-CMD/AIN*/ANALOG* under 0.10 too, giving 11 false SD-CMD hits)'; python drc_r3.py 2>&1; echo
echo '## per bit + ripped nets (lengths3.py)'; python lengths3.py; echo
echo '## new copper near XADC / JTAG nets (report only)'; python sens.py; echo
echo '## altium apply data (altium_apply.json)'; python altium_apply.py
) > gates.txt 2>&1
rm -f placed.json
cat gates.txt
