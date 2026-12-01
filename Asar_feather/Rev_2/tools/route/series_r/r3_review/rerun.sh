#!/bin/sh
# r3_review: re-run every r3_final gate from its files; outputs only here (gates_rerun.txt)
cd "$(dirname "$0")"
F=../r3_final; R=../../..; SA=../south_A
J=C:/Users/tambe/AppData/Local/Temp/claude/604b57bd2ceda17d/52f614a9-b2f5-42ff-ae9c-6f659acff616/scratchpad/judge
REFS="R119 R120 R121 R122 R123 R124 R125 R126 R127 R128 R129 R130 R131 R132 R133 R134 R83"
REFC=R119,R120,R121,R122,R123,R124,R125,R126,R127,R128,R129,R130,R131,R132,R133,R134,R83
(
echo "## rerun $(date '+%Y-%m-%d %H:%M')"
echo '## md5'; md5sum ../model_base.json $F/model_parts.json $F/plan.json $F/model_placed.json $F/parts.json $F/moves.json $F/silk_edits.json $F/silk.json $F/comps_final.json $F/hole_in.json $F/plan_emit.json $F/FeatherCopper_SeriesR3.pas
echo '## route_check 0.0762'; python $R/route_check.py $F/plan.json $F/model_parts.json --clear 0.0762
echo '## route_check 0.077'; python $R/route_check.py $F/plan.json $F/model_parts.json --clear 0.077
echo '## route_check 0.09 (router default, info)'; python $R/route_check.py $F/plan.json $F/model_parts.json 2>&1 | tail -n 8
echo '## judge strict2'; python $F/judge/strict2.py ../model_base.json $F/model_placed.json
echo '## judge strict.py'; python $J/strict.py $F/model_placed.json 2>&1 | tail -n 5
echo '## judge ends2'; python $F/judge/ends2.py ../model_base.json $F/model_placed.json
echo '## stubs'; (cd $F && python stubs.py ../model_base.json model_placed.json | tail -n 5)
echo '## hole_gate'; python $R/hole_gate.py $F/plan.json $F/hole_in.json
echo '## vip_check'; python $R/route/thru_vip_noplug/vip_check.py $F/model_parts.json --plan $F/plan.json | tail -n 3
echo '## vip_tight'; python $R/route/thru_vip_noplug/vip_tight.py $F/model_parts.json --plan $F/plan.json | tail -n 3
echo '## newpad'; python $R/route/led_port/newpad_gate.py $F/model_placed.json $REFS | tail -n 3
echo '## pad_gate'; python $R/pad_gate.py $F/model_placed.json $REFS | tail -n 3
echo '## body_check'; python $R/body_check.py $F/model_placed.json --comps $F/comps_final.json --refs $REFC 2>&1 | tail -n 4
echo '## body_check whole board (no --refs)'; python $R/body_check.py $F/model_placed.json --comps $F/comps_final.json 2>&1 | tail -n 6
echo '## partsgate'; (cd jdg && python partsgate.py M ../$F/model_placed.json ../$F/ | tail -n 12)
echo '## silkgate'; (cd $F && python silkgate.py model_placed.json $REFS | tail -n 4)
echo '## octi'; python $SA/octi_check.py $F/plan.json
echo '## jcheck'; python $F/judge/jcheck.py $F/model_parts.json $F/plan.json $F/parts.json jcheck_out.json ../model_base.json 2>&1 | head -n 6
echo '## drc_r3'; (cd $F && python drc_r3.py 2>&1 | head -n 3)
echo '## review_r3 sections B-D'; (cd $F && python review_r3.py 2>&1 | sed -n '/=== D/,/=== E/p')
echo '## lengths3'; (cd $F && python lengths3.py | sed -n '/worst/p;/ripped/,$p')
) > gates_rerun.txt 2>&1
