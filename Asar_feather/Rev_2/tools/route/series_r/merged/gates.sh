#!/bin/sh
# merged: rebuild plan/parts/models and run every gate into gates.txt
cd "$(dirname "$0")"
R=../../..
SA=../south_A
SB=../south_B
J=C:/Users/tambe/AppData/Local/Temp/claude/604b57bd2ceda17d/52f614a9-b2f5-42ff-ae9c-6f659acff616/scratchpad/judge_s
REFS="R127 R130 R131 R132 R133 R134"
(
echo '## build'; python build_merged.py; echo
echo '## route_check 0.0762 (plan on model_parts)'; python $R/route_check.py plan.json model_parts.json --clear 0.0762; echo
echo '## route_check 0.077'; python $R/route_check.py plan.json model_parts.json --clear 0.077; echo
echo '## route_conn whole board (default and strict joints) + off-45 board-wide'; python conn.py; echo
echo '## hole_gate (surviving vias + plan vias)'; python $R/hole_gate.py plan.json hole_in.json; echo
echo '## vip_check'; python $R/route/thru_vip_noplug/vip_check.py model_parts.json --plan plan.json; echo
echo '## vip_tight'; python $R/route/thru_vip_noplug/vip_tight.py model_parts.json --plan plan.json; echo
echo '## newpad_gate (new pads vs other-net copper, plan applied)'; python $R/route/led_port/newpad_gate.py model_placed.json $REFS; echo
echo '## pad_gate (copper 0.0762 / mask web 0.10)'; python $R/pad_gate.py model_placed.json $REFS; echo
echo '## body26 (0.66 x 0.36 box >= 0.26 to every other Top body incl. U1/U3)'; python $SB/body26.py model_placed.json comps_merged.json $REFS; echo
echo '## body_check (tools, default 0.10 gate)'; python $R/body_check.py model_placed.json --comps comps_merged.json --refs R127,R130,R131,R132,R133,R134 2>&1 | tail -4; echo
echo '## part_gates (bodies nominal, not under U1/U3, silk 0.26)'; python $SA/part_gates.py model_placed.json parts.json; echo
echo '## silk_gate (south_B silk.json)'; python $SB/silk_gate.py model_placed.json $REFS; echo
echo '## octilinear (plan tracks)'; python $SA/octi_check.py plan.json; echo
echo '## dangling ends (touched nets)'; python $SA/dangle.py model_placed.json D8,D11,D12,D13,D14,D15,SDRAM-D8,SDRAM-D11,SDRAM-D12,SDRAM-D13,SDRAM-D14,SDRAM-D15,BTN,LED1,FPGA-CCLK; echo
echo '## independent clearance + lengths (judge jcheck)'; python $J/jcheck.py model_parts.json plan.json parts.json jcheck_out.json ../model_base.json; echo
echo '## per bit'; python lengths.py
) > gates.txt 2>&1
cat gates.txt
