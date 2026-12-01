#!/bin/sh
# r2_south_A: rebuild plan/parts/models and run every gate into gates.txt
cd "$(dirname "$0")"
R=../../..
SA=../south_A
J=C:/Users/tambe/AppData/Local/Temp/claude/604b57bd2ceda17d/52f614a9-b2f5-42ff-ae9c-6f659acff616/scratchpad/judge_s
REFS="R127 R128 R129 R130 R131 R132 R133 R134 R83"
NETS=D8,D9,D10,D11,D12,D13,D14,D15,SDRAM-D8,SDRAM-D9,SDRAM-D10,SDRAM-D11,SDRAM-D12,SDRAM-D13,SDRAM-D14,SDRAM-D15,BTN,LED1,N\$LD1A,FPGA-CCLK
(
echo '## build'; python build.py; echo
echo '## route_check 0.0762 (plan on model_parts)'; python $R/route_check.py plan.json model_parts.json --clear 0.0762; echo
echo '## route_check 0.077'; python $R/route_check.py plan.json model_parts.json --clear 0.077; echo
echo '## route_conn whole board (default and strict joints, EPS -0.02 = judge strict.py) + off-45 board-wide'; python conn.py; echo
echo '## track ends (judge ends.py rule: every plan track end exactly on centreline / via / pad)'; python ends.py model_placed.json plan.json; echo
echo '## dangling ends on touched nets (south_A dangle.py): base, round-1 merged, now'
echo '# base'; python $SA/dangle.py ../model_base.json $NETS
echo '# round-1 merged'; python $SA/dangle.py ../merged/model_placed.json $NETS
echo '# r2_south_A'; python $SA/dangle.py model_placed.json $NETS; echo
echo '## hole_gate (surviving vias + plan vias)'; python $R/hole_gate.py plan.json hole_in.json; echo
echo '## vip_check'; python $R/route/thru_vip_noplug/vip_check.py model_parts.json --plan plan.json; echo
echo '## vip_tight'; python $R/route/thru_vip_noplug/vip_tight.py model_parts.json --plan plan.json; echo
echo '## newpad_gate (new / moved pads vs other-net copper, plan applied)'; python $R/route/led_port/newpad_gate.py model_placed.json $REFS; echo
echo '## pad_gate (copper 0.0762 / mask web 0.10)'; python $R/pad_gate.py model_placed.json $REFS; echo
echo '## bodies (0201 0.66 x 0.36, R83 0402 1.05 x 0.55 >= 0.26 to every other Top body; no pad under U1/U3)'; python bodies.py model_placed.json $REFS; echo
echo '## body_check (tools, default 0.10 gate)'; python $R/body_check.py model_placed.json --comps comps_r2.json --refs R127,R128,R129,R130,R131,R132,R133,R134,R83 2>&1 | tail -4; echo
echo '## silk (trimmed silk.json)'; python silkgate.py model_placed.json $REFS; echo
echo '## octilinear (plan tracks)'; python $SA/octi_check.py plan.json; echo
echo '## independent clearance + lengths (judge jcheck)'; python $J/jcheck.py model_parts.json plan.json parts.json jcheck_out.json ../model_base.json; echo
echo '## per bit'; python lengths.py; echo
echo '## new copper near XADC / JTAG nets (report only)'; python sens.py; echo
echo '## model_parts provenance'; python verify_parts.py
) > gates.txt 2>&1
cat gates.txt
