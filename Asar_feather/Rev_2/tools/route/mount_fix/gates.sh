#!/bin/sh
# mount_fix (all four corners, merged A+B+C+D, Asar Feather Rev 2): whole-board gates -> gates.txt.
#   cd tools/route/mount_fix && sh gates.sh
# Read-only on the board and on every project tool; writes only in this folder (build outputs, keepout.txt, work/).
# One python process at a time.  Expected results are stated before each step.
cd "$(dirname "$0")"
T=../..   # tools/  (gate tools; tools/route/<study>/ for the study gates)
B=../../../Asar_feather.PrjPcb/asar_feather.PcbDoc
PY="python -B"
(
echo '################ mount_fix gates '"$(date '+%Y-%m-%d %H:%M')"
echo '## 0 inputs (board 9909beed, model_base df27fef9 = body_gate/model.json, comps ff32c04e; hole folders as verified)'
md5sum $B model_base.json ../body_gate/model.json ../body_gate/comps.json
for h in A B C D; do md5sum hole$h/plan.json hole$h/parts.json hole$h/silk.json hole$h/model_parts.json hole$h/model_placed.json; done
echo
echo '## 1 build.py (merge of A-D; asserts every input md5, exact + emit-tolerance removal match, no double removal or'
echo '##   double move, each hole model_placed = its parts - remove + add, merged = base - union(remove) + union(add))'
$PY build.py; echo "exit $?"
md5sum plan.json parts.json silk.json comps_after.json model_parts.json model_placed.json
echo
echo '## 2 npth_gate (every copper object incl. pads >= 0.25 from every NPTH wall, all layers): base, placed'
echo '##   expect PASS both (base minimum 0.271 at hole B; placed minimum 1.27 -- per-hole minima in own check N)'
$PY ../npth_fix/npth_gate.py model_base.json; echo "exit $?"
$PY ../npth_fix/npth_gate.py model_placed.json; echo "exit $?"
echo
echo '## 3 route_check --clear 0.0762 CONTROL: empty plan on model_base (expect 0 violations, 0 opens)'
$PY $T/route_check.py work/empty_plan.json model_base.json --clear 0.0762; echo "exit $?"
echo
echo '## 4 route_check --clear 0.0762: merged plan on model_parts (moved pads); 0 opens on the whole board.'
echo '##   expect exactly ONE finding: width VU L3-SIG 0.2500 = the router-table false positive (router asks 1.1 inner;'
echo '##   the Altium rule Width_PWR_U8 is min 0.2; the board VU L3/L5 legs are 0.25 today) -> step 5 is the real gate'
$PY $T/route_check.py plan.json model_parts.json --clear 0.0762; echo "exit $?"
echo
echo '## 5 route_check --clear 0.0762 with router.WIDTH_OVERRIDE = the Altium Width rule for VU/USB5V0 (min 0.2):'
echo '##   expect 0 violations, 0 opens'
$PY holeA/work/route_check_altium_widths.py plan.json model_parts.json --clear 0.0762; echo "exit $?"
echo
echo '## 6 hole_gate 0.24 (all via pairs + drilled pads, whole board). hole_gate adds a plan'"'"'s vias but ignores'
echo '##   remove_vias, so it runs on the PLACED model with an empty plan. control base, then placed (expect PASS both)'
$PY $T/hole_gate.py work/empty_plan.json model_base.json --pads model_base.json; echo "exit $?"
$PY $T/hole_gate.py work/empty_plan.json model_placed.json --pads model_placed.json; echo "exit $?"
echo
echo '## 7 vip_check (no through via in or touching an SMD pad) + vip_tight (NO-PLUG: land >= 0.0762 from pad copper,'
echo '##   hole >= 0.10 from mask): plan on model_parts, then the whole placed board with an empty plan'
$PY ../thru_vip_noplug/vip_check.py model_parts.json --plan plan.json --quiet; echo "exit $?"
$PY ../thru_vip_noplug/vip_tight.py model_parts.json --plan plan.json --quiet; echo "exit $?"
$PY ../thru_vip_noplug/vip_check.py model_placed.json --plan work/empty_plan.json --quiet; echo "exit $?"
$PY ../thru_vip_noplug/vip_tight.py model_placed.json --plan work/empty_plan.json --quiet; echo "exit $?"
echo
echo '## 8 pad_gate on every moved part (copper 0.0762, mask web / sliver from the board Rules6 expansions)'
$PY $T/pad_gate.py model_placed.json LD3 LD4 LD5 R136 U10 C168 C161 R80 R82 U4 C11 --pcbdoc $B; echo "exit $?"
echo
echo '## 9 newpad_gate (moved SMD pads vs every other-net copper of their side, exact geometry, min 0.0762)'
echo '## 9a Top parts: control on model_base, then model_placed'
$PY ../led_port/newpad_gate.py model_base.json LD3 LD4 LD5 R136 U10 U4 C11; echo "exit $?"
$PY ../led_port/newpad_gate.py model_placed.json LD3 LD4 LD5 R136 U10 U4 C11; echo "exit $?"
echo '## 9b Bottom parts (C168 C161 stay on the Bottom, R80 R82 flip to it): Top/Bottom-swapped copies (work/sideswap.py)'
$PY work/sideswap.py model_base.json work/model_base_sideswap.json
$PY work/sideswap.py model_placed.json work/model_placed_sideswap.json
$PY ../led_port/newpad_gate.py work/model_base_sideswap.json C168 C161; echo "exit $? (control, base)"
$PY ../led_port/newpad_gate.py work/model_placed_sideswap.json C168 C161 R80 R82; echo "exit $?"
echo
echo '## 10 float_gate (no floating copper vs base)'
$PY $T/float_gate.py model_placed.json model_base.json; echo "exit $?"
echo
echo '## 11 body_check (3D bodies / courtyards): base control with the saved comps, then placed with comps_after.json'
echo '##   (R136 180, U10 90, R80 Bottom 90, R82 Bottom 0); the 5 base findings are the saved board ones (U7/L3, X2)'
$PY $T/body_check.py model_base.json --comps ../body_gate/comps.json; echo "exit $?"
$PY $T/body_check.py model_placed.json --comps comps_after.json; echo "exit $?"
echo '## 11b moved parts and their neighbours'
$PY $T/body_check.py model_placed.json --comps comps_after.json --refs LD3,LD4,LD5,R136,U10,C168,C161,R80,R82,U4,C11; echo "exit $?"
echo
echo '## 12 release_body_gate verdict on the models (holeC/relgate_plan.py: same code path, EXEMPT list, FAIL/WARN)'
$PY holeC/relgate_plan.py model_base.json ../body_gate/comps.json; echo "exit $? (control, base)"
$PY holeC/relgate_plan.py model_placed.json comps_after.json; echo "exit $?"
echo
echo '## 13 dot_check on the four moved dots (LD3/LD4/LD5 cathode, U4 pin 1), merged silk/texts/bodies'
$PY dot_check_merged.py; echo "exit $?"
echo
echo '## 14 own checks (checks.py): K Level 1 keepout both sides, N NPTH per hole, X hole interaction, C clearance of'
echo '##   all changed copper, E edge, H holes, D dangling ends, P netlist/islands, V via types+widths, M mask, S silk,'
echo '##   L via counts / laser expectation; writes keepout.txt'
$PY checks.py; echo "exit $?"
echo
echo '## 15 pas_check.py: identifiers vs the proven corpus, scopes, guards, scripts = plan/parts/silk; then a CONTROL run'
echo '##   with 4 seeded defects (expect FAIL, >= 4 failures)'
$PY pas_check.py; echo "exit $?"
$PY pas_check.py --control > work/pas_control.txt; echo "exit $? (control: expect 1)"; tail -9 work/pas_control.txt
echo
echo '## 16 laser count for mark_microvias --expect: the SAVED board through mark_microvias.py'"'"'s own parser (read-only,'
echo '##   in memory) must equal model_base (1357); model_placed gives the expect number (1357 - 3 = 1354)'
$PY work/laser_count.py; echo "exit $?"
echo
echo '## 17 board untouched by this run'
md5sum $B
) > gates.txt 2>&1
grep -n "exit \|PASS\|FAIL\|violation\|opens" gates.txt | head -120
