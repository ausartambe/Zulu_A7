#!/bin/sh
# r2_merged: rebuild the merged set (north none + r2_south_B) and run EVERY gate on the combined board -> gates.txt
cd "$(dirname "$0")"
R=../../..
SA=../south_A
REFS="R127 R128 R129 R130 R131 R132 R133 R134 R83"
NETS=D8,D9,D10,D11,D12,D13,D14,D15,SDRAM-D8,SDRAM-D9,SDRAM-D10,SDRAM-D11,SDRAM-D12,SDRAM-D13,SDRAM-D14,SDRAM-D15,BTN,LED1,N\$LD1A,FPGA-CCLK,A4,LED0_B
(
echo "## r2_merged gates  $(date '+%Y-%m-%d %H:%M')"
echo '## build (merge.py: model_parts from model_base, both halves combined, checks vs r2_south_B)'; python merge.py; echo
echo '## md5'; md5sum ../model_base.json model_parts.json plan.json model_placed.json parts.json moves.json silk_edits.json silk.json comps_merged.json; echo
echo '## model provenance'; python verify_parts.py | tail -n 2; echo
echo '## route_check 0.0762 (plan on model_parts, ALL nets)'; python $R/route_check.py plan.json model_parts.json --clear 0.0762; echo
echo '## route_check 0.077'; python $R/route_check.py plan.json model_parts.json --clear 0.077; echo
echo '## route_conn whole board, strict (EPS +1e-4 / -0.01 / -0.02) + off-45 board-wide'; python conn.py; echo
echo '## judge strict2.py (EPS +1e-4 / -0.01 / -0.02 / -0.03, whole board, base vs merged)'; python judge/strict2.py ../model_base.json model_placed.json; echo
echo '## track ends of plan tracks (judge ends.py rule)'; python ends.py model_placed.json plan.json; echo
echo '## dangling ends, ALL nets, strict 0.02 overlap (judge ends2.py): base vs merged'; python judge/ends2.py ../model_base.json model_placed.json; echo
echo '## dangling ends on touched nets (south_A dangle.py): base, now'
echo '# base'; python $SA/dangle.py ../model_base.json $NETS
echo '# r2_merged'; python $SA/dangle.py model_placed.json $NETS; echo
echo '## via end layers + collateral + XADC/JTAG proximity (judge extra.py)'; python judge/extra.py M model_placed.json plan.json; echo
echo '## hole_gate 0.24 (model_parts minus remove_vias, + plan vias)'; python $R/hole_gate.py plan.json hole_in.json; echo
echo '## vip_check'; python $R/route/thru_vip_noplug/vip_check.py model_parts.json --plan plan.json; echo
echo '## vip_tight'; python $R/route/thru_vip_noplug/vip_tight.py model_parts.json --plan plan.json; echo
echo '## newpad_gate (new / moved pads vs other-net copper, plan applied)'; python $R/route/led_port/newpad_gate.py model_placed.json $REFS; echo
echo '## pad_gate (copper 0.0762 / mask web 0.10)'; python $R/pad_gate.py model_placed.json $REFS; echo
echo '## body26 (0201 0.66 x 0.36, R83 0402 1.05 x 0.55 >= 0.26 to every other Top body; no pad under U1/U3)'; python bodies.py model_placed.json $REFS; echo
echo '## body_check (tools, default 0.10 gate)'; python $R/body_check.py model_placed.json --comps comps_merged.json --refs R127,R128,R129,R130,R131,R132,R133,R134,R83 2>&1 | tail -n 4; echo
echo '## judge partsgate (pad-pad other parts >= 0.15, bodies, silk legality, body_check)'; (cd judge && python partsgate.py M ../model_placed.json ../); echo
echo '## silk (trimmed silk.json)'; python silkgate.py model_placed.json $REFS; echo
echo '## octilinear (plan tracks)'; python $SA/octi_check.py plan.json; echo
echo '## independent exact clearance of changed copper + lengths (judge jcheck)'; python judge/jcheck.py model_parts.json plan.json parts.json judge/jcheck_out.json ../model_base.json; echo
echo '## per bit'; python lengths.py; echo
echo '## new copper near XADC / JTAG nets (report only)'; python sens.py
echo; echo '## altium apply data (altium_apply.json)'; python altium_apply.py
) > gates.txt 2>&1
cat gates.txt
