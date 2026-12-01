#!/bin/sh
# Round-2 north B: every gate on plan.json + model_parts.json -> gates.txt (verbatim tool output).  sh run_gates.sh
cd "$(dirname "$0")"
T=../../..
SA=../south_A
SB=../south_B
J=C:/Users/tambe/AppData/Local/Temp/claude/604b57bd2ceda17d/52f614a9-b2f5-42ff-ae9c-6f659acff616/scratchpad/judge_s
REFS="R119 R120 R121 R122 R123 R124 R125 R126"
NETS=D0,D1,D2,D3,D4,D5,D6,D7,SDRAM-D0,SDRAM-D1,SDRAM-D2,SDRAM-D3,SDRAM-D4,SDRAM-D5,SDRAM-D6,SDRAM-D7,A3,BS1,SD-CMD,WE#,FLASH-D01
(
echo '## finalize (model_placed = model_parts + plan, exact)'; python finalize.py plan.json; echo
echo '## route_check 0.0762 (plan on model_parts)'; python $T/route_check.py plan.json model_parts.json --clear 0.0762; echo
echo '## route_check 0.077 (router rule)'; python $T/route_check.py plan.json model_parts.json --clear 0.077; echo
echo '## STRICT connectivity: route_conn whole board at EPS +1e-4 / -0.01 / -0.02 + off-45 board-wide'; python conn.py; echo
echo '## dangling ends of plan tracks (judge ends.py, adapted to paths)'; python ends2.py model_placed.json plan.json; echo
echo '## dangling ends / useless vias on touched nets (south_A dangle.py)'; python $SA/dangle.py model_placed.json $NETS; echo
echo '## hole_gate 0.24 (model vias minus remove_vias + plan vias)'; python $T/hole_gate.py plan.json hole_in.json; echo
echo '## vip_check'; python $T/route/thru_vip_noplug/vip_check.py model_parts.json --plan plan.json; echo
echo '## vip_tight'; python $T/route/thru_vip_noplug/vip_tight.py model_parts.json --plan plan.json; echo
echo '## newpad_gate (led_port original: new pads vs other-net copper, plan applied)'; python $T/route/led_port/newpad_gate.py model_placed.json $REFS; echo
echo '## pad_gate (copper 0.0762 / mask web 0.10)'; python $T/pad_gate.py model_placed.json $REFS; echo
echo '## body26 (0.66 x 0.36 box >= 0.26 to every other Top body incl. U1/U3)'; python $SB/body26.py model_placed.json comps_north.json $REFS; echo
echo '## body_check (tools, default 0.10 gate)'; python $T/body_check.py model_placed.json --comps comps_north.json --refs R119,R120,R121,R122,R123,R124,R125,R126 2>&1 | tail -4; echo
echo '## gates.py (newpad, silk vs TRIMMED silk.json, body box, angles, dangling, lengths)'; python gates.py model_parts.json plan.json --nets A3,BS1,SD-CMD,WE#,FLASH-D01; echo
echo '## octilinear (plan tracks)'; python $SA/octi_check.py plan.json; echo
echo '## independent clearance + lengths (judge jcheck)'; python $J/jcheck.py model_parts.json plan.json parts.json jcheck_out.json ../model_base.json; echo
echo '## per bit lengths (before / after)'; python lengths.py model_placed.json
) > gates.txt 2>&1
cat gates.txt
