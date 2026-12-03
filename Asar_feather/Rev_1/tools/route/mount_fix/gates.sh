#!/bin/sh
# mount_fix PORTED TO REV 1 (all four corners, the merged Rev 2 delta, Asar Feather Rev 1): whole-board gates -> gates.txt
#   cd Rev_1/tools/route/mount_fix && sh gates.sh
# Read-only on both boards, on every project tool and on the Rev 2 folder; writes only in this folder (build outputs,
# compare.txt, keepout.txt, work/). One python process at a time. Expected results are stated before each step.
# Gate tools: the corrected 2026-11-30 set from Rev_2/tools (read-only) where Rev_1/tools has an older copy or none
# (route_check, router, hole_gate, pad_gate, float_gate, led_port/newpad_gate), as Rev_1/tools/route/npth_fix/gates.sh;
# Rev_1/tools for the byte-identical ones and for the Rev 1 data (body_check, release_body_gate, mark_microvias,
# npth_gate, vip_check / vip_tight with pad_truth.json, led_port/dot_check with picture_dump.json, emit_copper).
cd "$(dirname "$0")"
T1=../..                                   # Rev_1/tools
T2=../../../../Rev_2/tools                 # Rev_2/tools (gate set, read-only)
M2=$T2/route/mount_fix                     # the merged Rev 2 delta (read-only)
B=../../../Asar_feather.PrjPcb/asar_feather.PcbDoc
PY="python -B"
REFS="LD3 LD4 LD5 R136 U10 C168 C161 R80 R82 U4 C11"
(
echo '################ mount_fix Rev 1 gates '"$(date '+%Y-%m-%d %H:%M')"
echo '## 0 inputs (Rev 1 board f1c7daee, model_base 71963043 = body_gate/model.json, comps 1e66fbc9; Rev 2 board 9909beed and'
echo '##   the merged Rev 2 delta as gated in Rev_2/tools/route/mount_fix/gates.txt)'
md5sum $B model_base.json ../body_gate/model.json ../body_gate/comps.json
md5sum $T2/../Asar_feather.PrjPcb/asar_feather.PcbDoc $M2/model_base.json $M2/plan.json $M2/parts.json $M2/silk.json $M2/comps_after.json $M2/model_parts.json $M2/model_placed.json
echo '## 0b re-read the Rev 1 board (KiCad python, read-only): route_model + comps_from_board must reproduce model_base and'
echo '##   body_gate/comps.json byte for byte'
KP="C:/Program Files/KiCad/10.0/bin/python.exe"
(cd $T1 && ASAR_MODEL=route/mount_fix/work/model_reread.json "$KP" route_model.py > route/mount_fix/work/reread.log 2>&1); echo "exit $?"
(cd $T1 && "$KP" comps_from_board.py route/mount_fix/work/comps_reread.json >> route/mount_fix/work/reread.log 2>&1); echo "exit $?"
md5sum work/model_reread.json model_base.json work/comps_reread.json ../body_gate/comps.json
cmp work/model_reread.json model_base.json && cmp work/comps_reread.json ../body_gate/comps.json && echo 'RE-READ: identical'
echo
echo '## 0c raw_check (olefile only): every removal = exactly one primitive of the Rev 1 PcbDoc by emit_copper'"'"'s criteria,'
echo '##   guard point free, no addition already present, every moved pad at its FROM place / side / net, counts = model'
$PY work/raw_check.py; echo "exit $?"
echo
echo '## 1 compare_r1_r2.py: Rev 1 vs Rev 2 inside every region of the delta (+1.0 mm): copper, comps, Components6, silk,'
echo '##   Rules6. expect DIFFERENT copper (USB_D_P/N 0.15 vs 0.10, BTN, A2/A3/D6/SD-CMD/CHAN20 west of U4) on nets the'
echo '##   delta does not touch, nearest 0.465 mm from its new copper -> NO INTERACTION, exit 0'
$PY compare_r1_r2.py > /dev/null; echo "exit $?"
grep -n "region [A-D]\|only Rev\|COMPARE\|INTERACTION\|differing nets\|effective\|rules .* / \|plan remove\|Rev 1 [0-9]*, Rev 2" compare.txt | grep -v "only Rev 1 0, only Rev 2 0" | head -120
echo '   (full output: compare.txt)'
echo
echo '## 2 build.py (Rev 1 port: asserts every input md5; moved parts'"'"' pads / Components6 / comps equal Rev 2; every'
echo '##   removal exactly once in the Rev 1 base, exact and emit_copper match; Rev 1 delta = Rev 2 delta; plan / parts /'
echo '##   silk byte-identical to Rev 2)'
$PY build.py; echo "exit $?"
md5sum plan.json parts.json silk.json comps_after.json model_parts.json model_placed.json
cmp plan.json $M2/plan.json && cmp parts.json $M2/parts.json && cmp silk.json $M2/silk.json && echo 'plan / parts / silk byte-identical to Rev 2'
echo
echo '## 3 npth_gate (every copper object incl. pads >= 0.25 from every NPTH wall, all layers): base, placed (expect PASS both)'
$PY ../npth_fix/npth_gate.py model_base.json; echo "exit $?"
$PY ../npth_fix/npth_gate.py model_placed.json; echo "exit $?"
echo
echo '## 4 route_check --clear 0.0762 CONTROL: empty plan on model_base (expect 0 violations, 0 opens)'
$PY $T2/route_check.py work/empty_plan.json model_base.json --clear 0.0762; echo "exit $?"
echo
echo '## 5 route_check --clear 0.0762: the plan on model_parts (moved pads); 0 opens on the whole board. expect exactly ONE'
echo '##   finding: width VU L3-SIG 0.2500 = the router-table false positive (router asks 1.1 inner; the Altium rule'
echo '##   Width_PWR_U8 is min 0.2; the board VU L3/L5 legs are 0.25 today) -> step 6 is the real gate'
$PY $T2/route_check.py plan.json model_parts.json --clear 0.0762; echo "exit $?"
echo
echo '## 6 route_check --clear 0.0762 with router.WIDTH_OVERRIDE = the Altium Width rule for VU/USB5V0 (min 0.2):'
echo '##   expect 0 violations, 0 opens'
$PY work/route_check_altium_widths.py plan.json model_parts.json --clear 0.0762; echo "exit $?"
echo
echo '## 7 hole_gate 0.24 (all via pairs + drilled pads, whole board; it ignores remove_vias, so the PLACED model with an'
echo '##   empty plan). control base, then placed (expect PASS both)'
$PY $T2/hole_gate.py work/empty_plan.json model_base.json --pads model_base.json; echo "exit $?"
$PY $T2/hole_gate.py work/empty_plan.json model_placed.json --pads model_placed.json; echo "exit $?"
echo
echo '## 8 vip_check (no through via in or touching an SMD pad) + vip_tight (NO-PLUG: land >= 0.0762 from pad copper,'
echo '##   hole >= 0.10 from mask): plan on model_parts, then the whole placed board with an empty plan (Rev 1 pad_truth)'
$PY $T1/route/thru_vip_noplug/vip_check.py model_parts.json --plan plan.json --quiet; echo "exit $?"
$PY $T1/route/thru_vip_noplug/vip_tight.py model_parts.json --plan plan.json --quiet; echo "exit $?"
$PY $T1/route/thru_vip_noplug/vip_check.py model_placed.json --plan work/empty_plan.json --quiet; echo "exit $?"
$PY $T1/route/thru_vip_noplug/vip_tight.py model_placed.json --plan work/empty_plan.json --quiet; echo "exit $?"
echo
echo '## 9 pad_gate on every moved part (copper 0.0762, mask web / sliver from the REV 1 board Rules6 expansions)'
$PY $T2/pad_gate.py model_placed.json $REFS --pcbdoc $B --truth $T1/route/thru_vip_noplug/pad_truth.json; echo "exit $?"
echo
echo '## 10 newpad_gate (moved SMD pads vs every other-net copper of their side, exact geometry, min 0.0762)'
echo '## 10a Top parts: control on model_base, then model_placed'
$PY $T2/route/led_port/newpad_gate.py model_base.json LD3 LD4 LD5 R136 U10 U4 C11; echo "exit $?"
$PY $T2/route/led_port/newpad_gate.py model_placed.json LD3 LD4 LD5 R136 U10 U4 C11; echo "exit $?"
echo '## 10b Bottom parts (C168 C161 stay on the Bottom, R80 R82 flip to it): Top/Bottom-swapped copies (work/sideswap.py)'
$PY work/sideswap.py model_base.json work/model_base_sideswap.json
$PY work/sideswap.py model_placed.json work/model_placed_sideswap.json
$PY $T2/route/led_port/newpad_gate.py work/model_base_sideswap.json C168 C161; echo "exit $? (control, base)"
$PY $T2/route/led_port/newpad_gate.py work/model_placed_sideswap.json C168 C161 R80 R82; echo "exit $?"
echo
echo '## 11 float_gate (no floating copper vs base)'
$PY $T2/float_gate.py model_placed.json model_base.json; echo "exit $?"
echo
echo '## 12 body_check (3D bodies / courtyards): base control with the saved Rev 1 comps, then placed with comps_after.json'
echo '##   (R136 180, U10 90, R80 Bottom 90, R82 Bottom 0); the base findings are saved-board items'
$PY $T1/body_check.py model_base.json --comps ../body_gate/comps.json; echo "exit $?"
$PY $T1/body_check.py model_placed.json --comps comps_after.json; echo "exit $?"
echo '## 12b moved parts and their neighbours'
$PY $T1/body_check.py model_placed.json --comps comps_after.json --refs LD3,LD4,LD5,R136,U10,C168,C161,R80,R82,U4,C11; echo "exit $?"
echo
echo '## 13 release_body_gate verdict on the models (work/relgate_plan.py: same code path, EXEMPT list, FAIL/WARN)'
$PY work/relgate_plan.py model_base.json ../body_gate/comps.json; echo "exit $? (control, base)"
$PY work/relgate_plan.py model_placed.json comps_after.json; echo "exit $?"
echo
echo '## 14 dot_check on the four moved dots (LD3/LD4/LD5 cathode, U4 pin 1), merged silk/texts/bodies, Rev 1 board'
$PY dot_check_merged.py; echo "exit $?"
echo
echo '## 15 own checks (checks.py, Rev 1 port): K Level 1 keepout both sides, N NPTH per hole, X hole interaction,'
echo '##   C clearance of all changed copper vs the REV 1 board, E edge, H holes, D dangling ends, P netlist/islands,'
echo '##   V via types+widths, M mask (Rev 1 Rules6), S silk, L via counts; writes keepout.txt'
$PY checks.py; echo "exit $?"
echo
echo '## 16 pas_check.py (Rev 1 port): identifiers vs the proven Rev_1 corpus, scopes, Rev_1 guards, scripts = plan/parts/'
echo '##   silk; then a CONTROL run with 4 seeded defects (expect FAIL, >= 4 failures)'
$PY pas_check.py; echo "exit $?"
$PY pas_check.py --control > work/pas_control.txt; echo "exit $? (control: expect 1)"; tail -9 work/pas_control.txt
echo
echo '## 17 Rev 1 scripts vs the merged Rev 2 scripts: only guards and comment/message lines differ'
$PY work/script_diff.py; echo "exit $?"
echo
echo '## 18 laser count for mark_microvias --expect: the SAVED Rev 1 board through mark_microvias.py'"'"'s own parser'
echo '##   (read-only, in memory) must equal model_base (1369); model_placed gives the expect number (1369 - 3 = 1366)'
$PY work/laser_count.py; echo "exit $?"
echo
echo '## 19 boards untouched by this run'
md5sum $B $T2/../Asar_feather.PrjPcb/asar_feather.PcbDoc
) > gates.txt 2>&1
grep -n "exit \|PASS\|FAIL\|violation\|opens\|COMPARE\|INTERACTION\|RE-READ" gates.txt | head -160
