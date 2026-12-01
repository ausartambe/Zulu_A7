#!/bin/sh
# Independent re-run of the r2_merged gates (reads r2_merged read-only; writes only here)
cd "$(dirname "$0")"
R=../../..
G=../r2_merged
SA=../south_A
REFS="R127 R128 R129 R130 R131 R132 R133 R134 R83"
NETS=D8,D9,D10,D11,D12,D13,D14,D15,SDRAM-D8,SDRAM-D9,SDRAM-D10,SDRAM-D11,SDRAM-D12,SDRAM-D13,SDRAM-D14,SDRAM-D15,BTN,LED1,N\$LD1A,FPGA-CCLK,A4,LED0_B
J=C:/Users/tambe/AppData/Local/Temp/claude/604b57bd2ceda17d/52f614a9-b2f5-42ff-ae9c-6f659acff616/scratchpad/judge
echo '## md5'; md5sum ../model_base.json $G/model_parts.json $G/plan.json $G/model_placed.json $G/parts.json $G/moves.json $G/silk.json $G/hole_in.json
echo '## route_check 0.0762'; python $R/route_check.py $G/plan.json $G/model_parts.json --clear 0.0762
echo '## route_check 0.077'; python $R/route_check.py $G/plan.json $G/model_parts.json --clear 0.077
echo '## round-1 judge strict.py'; (cd $J && sed -n 1,200p strict.py | head -5)
echo '## strict2 (EPS to -0.03)'; python $G/judge/strict2.py ../model_base.json $G/model_placed.json
echo '## ends2'; python $G/judge/ends2.py ../model_base.json $G/model_placed.json
echo '## hole_gate'; python $R/hole_gate.py $G/plan.json $G/hole_in.json
echo '## vip_check'; python $R/route/thru_vip_noplug/vip_check.py $G/model_parts.json --plan $G/plan.json
echo '## vip_tight'; python $R/route/thru_vip_noplug/vip_tight.py $G/model_parts.json --plan $G/plan.json
echo '## newpad'; python $R/route/led_port/newpad_gate.py $G/model_placed.json $REFS
echo '## pad_gate'; python $R/pad_gate.py $G/model_placed.json $REFS
echo '## body_check'; python $R/body_check.py $G/model_placed.json --comps $G/comps_merged.json --refs R127,R128,R129,R130,R131,R132,R133,R134,R83 2>&1 | tail -n 6
echo '## octi'; python $SA/octi_check.py $G/plan.json
echo '## dangle touched nets'; python $SA/dangle.py ../model_base.json $NETS; python $SA/dangle.py $G/model_placed.json $NETS
