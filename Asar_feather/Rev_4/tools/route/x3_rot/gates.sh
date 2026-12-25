#!/bin/sh
# x3_rot (X3 DM3D-SF turned to Bottom rot 270, R80 0.10 mm south, SD fan-in re-routed; Asar Feather Rev 2):
# whole-board gates -> gates.txt.        cd tools/route/x3_rot && sh gates.sh
# Read-only on the board and on every project tool; writes only in this folder (build/route outputs, work/) and the
# three generated Altium scripts in tools/ (emit_scripts.py). One python process at a time.
cd "$(dirname "$0")"
T=../..   # tools/
B=../../../Asar_feather.PrjPcb/asar_feather.PcbDoc
PY="python -B"
(
echo '################ x3_rot gates '"$(date '+%Y-%m-%d %H:%M')"
echo '## 0 inputs (board d341acbe; model_base c6043133 = mount_fix/model_saved_d341acbe = body_gate/model.json; comps 05e1901e)'
md5sum $B model_base.json ../mount_fix/model_saved_d341acbe.json ../body_gate/model.json ../body_gate/comps.json
echo
echo '## 1 build.py (md5 pins; X3 rot 90 -> 270 by pad targets, R80 + laser 0.10 S; rip set exactly once under the exact,'
echo '##   emit_copper and route_check matches; keep-outs; model_parts, model_rip, comps_after, body_mech_x3)'
$PY build.py; echo "exit $?"
echo
echo '## 2 route_x3.py (tools/router.py as a library; deterministic) and finish_x3.py (plan_prune + board-stub pass)'
$PY route_x3.py; echo "exit $?"
$PY finish_x3.py; echo "exit $?"
md5sum parts.json rip.json keepouts.json model_parts.json model_rip.json plan_raw.json plan.json model_placed.json comps_after.json body_mech_x3.json
echo
echo '## 3 npth_gate (every copper object >= 0.25 from every NPTH wall, all layers): base, placed (expect PASS both)'
$PY ../npth_fix/npth_gate.py model_base.json; echo "exit $?"
$PY ../npth_fix/npth_gate.py model_placed.json; echo "exit $?"
echo
echo '## 4 route_check --clear 0.0762: CONTROL empty plan on model_base, then plan.json on model_parts (0 violations, 0 opens)'
$PY $T/route_check.py work/empty_plan.json model_base.json --clear 0.0762; echo "exit $?"
$PY $T/route_check.py plan.json model_parts.json --clear 0.0762; echo "exit $?"
echo
echo '## 5 hole_gate 0.24 (all via pairs + drilled pads, whole board) on base (control) and placed, empty plan'
$PY $T/hole_gate.py work/empty_plan.json model_base.json --pads model_base.json; echo "exit $?"
$PY $T/hole_gate.py work/empty_plan.json model_placed.json --pads model_placed.json; echo "exit $?"
echo
echo '## 6 vip_check + vip_tight (NO-PLUG: no through via in or near an SMD pad): plan on model_parts, then placed board'
$PY ../thru_vip_noplug/vip_check.py model_parts.json --plan plan.json --quiet; echo "exit $?"
$PY ../thru_vip_noplug/vip_tight.py model_parts.json --plan plan.json --quiet; echo "exit $?"
$PY ../thru_vip_noplug/vip_check.py model_placed.json --plan work/empty_plan.json --quiet; echo "exit $?"
$PY ../thru_vip_noplug/vip_tight.py model_placed.json --plan work/empty_plan.json --quiet; echo "exit $?"
echo
echo '## 7 pad_gate on the moved parts (copper 0.0762, mask web >= 0.10 from the board Rules6 expansions: X3 0.04, R80 0.05)'
$PY $T/pad_gate.py model_placed.json X3 R80 --pcbdoc $B; echo "exit $?"
echo
echo '## 8 newpad_gate on the Bottom parts X3 R80 (Top/Bottom-swapped copies; exact geometry, min 0.0762): base control, placed'
$PY work/sideswap.py model_base.json work/model_base_sideswap.json
$PY work/sideswap.py model_placed.json work/model_placed_sideswap.json
$PY ../led_port/newpad_gate.py work/model_base_sideswap.json X3 R80; echo "exit $? (control, base)"
$PY ../led_port/newpad_gate.py work/model_placed_sideswap.json X3 R80; echo "exit $?"
echo
echo '## 9 float_gate (no floating copper vs base)'
$PY $T/float_gate.py model_placed.json model_base.json; echo "exit $?"
echo
echo '## 10 body_check: base control with the saved comps, then placed with comps_after.json (X3 rot 270, body turned)'
$PY $T/body_check.py model_base.json --comps ../body_gate/comps.json; echo "exit $?"
$PY $T/body_check.py model_placed.json --comps comps_after.json; echo "exit $?"
$PY $T/body_check.py model_placed.json --comps comps_after.json --refs X3,R80; echo "exit $? (X3, R80 and neighbours)"
echo
echo '## 11 release_body_gate verdict on the models (mount_fix/holeC/relgate_plan.py: same code path, EXEMPT, FAIL/WARN)'
$PY ../mount_fix/holeC/relgate_plan.py model_base.json ../body_gate/comps.json; echo "exit $? (control, base)"
$PY ../mount_fix/holeC/relgate_plan.py model_placed.json comps_after.json; echo "exit $?"
echo
echo '## 12 own gates (gates_x3.py): K Level 1, O keep-outs, E edge, A ANALOG spacing/broadside, P via in pad, M mask web'
echo '##    R80-2/G3, D dangling ends, S SI lengths, L lasers, V VDD bypass report'
$PY gates_x3.py; echo "exit $?"
echo '## 12b CONTROL: gates_x3.py judging the untouched base board as if it were the saved result (expect FAIL: keep-outs,'
echo '##     plan copper missing, SD-ANALOG at the old X3-2/X3-3, SD-CMD length)'
$PY gates_x3.py model_base.json ../body_gate/comps.json > work/gates_x3_control.txt 2>&1; echo "exit $? (control: expect 1)"
grep '  FAIL\|GATES_X3' work/gates_x3_control.txt
echo
echo '## 13 laser count: the SAVED board through mark_microvias.py'"'"'s own parser (read-only) = model_base; placed = expect N'
$PY work/laser_count.py; echo "exit $?"
echo
echo '## 13b Mechanical-13 bodies of X3 and R80 read from the saved board (olefile), moved with the plan map; X3 = parts.json body_box'
$PY work/body_measure.py; echo "exit $?"
echo
echo '## 13c Bottom silk: SilkToSolderMask / SilkToSilk 10 mil around X3 and R80, base vs placed (X3/R80 own silk turned/moved)'
$PY work/silk_x3.py; echo "exit $?"
echo
echo '## 13d 3D-body ComponentClearance (Rules6 rules, plan view, same side) for X3 and R80: base vs placed'
$PY work/body3d_clear.py; echo "exit $?"
echo
echo '## 14 emit_scripts.py (AsarX3Place_R3, FeatherCopper_X3Rot_R3, AsarX3Keepout_R3) and pas_check_x3.py, then a CONTROL'
echo '##    run with 10 seeded defects (expect FAIL), incl. the R2 Var-interface ViaCount pattern and an un-Nil-guarded move'
$PY emit_scripts.py; echo "exit $?"
$PY pas_check_x3.py; echo "exit $?"
$PY pas_check_x3.py --control > work/pas_control.txt; echo "exit $? (control: expect 1)"; grep -c '  FAIL' work/pas_control.txt; tail -1 work/pas_control.txt
md5sum $T/AsarX3Place_R3.pas $T/AsarX3Place_R3.PrjScr $T/FeatherCopper_X3Rot_R3.pas $T/FeatherCopper_X3Rot_R3.PrjScr $T/AsarX3Keepout_R3.pas $T/AsarX3Keepout_R3.PrjScr
echo
echo '## 14a CONTROL: the superseded R2 place script (work/superseded_R2, review F1) through the signature gate: expect the'
echo '##     Var IPCB_Via finding (exit 0 = finding present)'
$PY -c "import sys; sys.path.insert(0, '../mount_fix'); import pas_check as PC, pas_check_x3 as X; v = [x for x in X.var_params(PC.strip(open('work/superseded_R2/AsarX3Place_R2.pas.txt').read())) if x[2].startswith('ipcb_')]; print('R2 Var interface parameters:', v); sys.exit(0 if v else 1)"; echo "exit $? (control: expect 0)"
echo
echo '## 14b post_apply.py SELF-TEST on model_placed + comps_after (proves the post-apply runner; after the Altium apply it'
echo '##     runs on the saved board extract + comps_from_board output instead)'
$PY post_apply.py model_placed.json comps_after.json > work/post_apply_selftest.txt 2>&1; echo "exit $?"; tail -1 work/post_apply_selftest.txt
echo
echo '## 15 board untouched by this run'
md5sum $B
) > gates.txt 2>&1
grep -n "exit \|PASS\|FAIL\|violations\|open connections" gates.txt | head -120
