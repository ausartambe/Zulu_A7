#!/bin/sh
# X3 turn (Hirose DM3D-SF rot 90 -> 270, Bottom) on Asar Feather Rev 1: whole-board offline gates -> gates.txt
#   cd Rev_1/tools/route/x3_rot && sh gates.sh
# Read-only on the board (the KiCad re-read runs on a scratch copy in work/scratch, deleted afterwards), on every
# project tool and on the Rev 2 folder; writes only in this folder plus the three generated Altium scripts in
# Rev_1/tools (step 17 regenerates them byte-identically). One python process at a time. The router itself
# (route_x3.py, ~15 min) is not re-run here: plan_raw.json is its recorded output, and steps 2-3 rebuild everything
# downstream of it.
# Gate tools: the corrected 2026-11-30 set from Rev_2/tools (read-only: route_check, router, hole_gate, pad_gate,
# float_gate, led_port/newpad_gate), as mount_fix/gates.sh; Rev_1/tools for the Rev 1 data (body_check,
# release_body_gate, mark_microvias, npth_gate, vip_check / vip_tight with pad_truth.json, emit_copper, plan_prune).
cd "$(dirname "$0")"
T1=../..                                   # Rev_1/tools
T2=../../../../Rev_2/tools                 # Rev_2/tools (gate set, read-only)
B=../../../Asar_feather.PrjPcb/asar_feather.PcbDoc
PY="python -B"
KP="${KICAD_PYTHON:-$PROGRAMFILES/KiCad/10.0/bin/python.exe}"   # KiCad 10 python; set KICAD_PYTHON to override
SCR=work/scratch
(
echo '################ x3_rot Rev 1 gates '"$(date '+%Y-%m-%d %H:%M')"
echo '## 0 inputs: board 8a6e6844, model_base 750dfde3 = mount_fix/model_saved_8a6e6844.json, comps_base bd2a09b4 ='
echo '##   mount_fix/comps_saved_8a6e6844.json; the design record; the router output'
md5sum $B model_base.json ../mount_fix/model_saved_8a6e6844.json comps_base.json ../mount_fix/comps_saved_8a6e6844.json
md5sum design_2026-12-04.json plan_raw.json
echo
echo '## 0b KiCad re-read of a SCRATCH COPY of the board (route_model + comps_from_board with ASAR_PCB): must reproduce'
echo '##   model_base.json and comps_base.json byte for byte'
mkdir -p $SCR && cp $B $SCR/asar_feather.PcbDoc && md5sum $SCR/asar_feather.PcbDoc
(ASAR_PCB=route/x3_rot/$SCR/asar_feather.PcbDoc ASAR_MODEL=route/x3_rot/work/model_reread.json; export ASAR_PCB ASAR_MODEL
 cd $T1 && "$KP" route_model.py > route/x3_rot/work/reread.log 2>&1; echo "route_model exit $?"
 "$KP" comps_from_board.py route/x3_rot/work/comps_reread.json >> route/x3_rot/work/reread.log 2>&1; echo "comps_from_board exit $?")
md5sum work/model_reread.json model_base.json work/comps_reread.json comps_base.json
cmp work/model_reread.json model_base.json && cmp work/comps_reread.json comps_base.json && echo 'RE-READ: identical'
rm -rf $SCR
echo
echo '## 0c raw_check (olefile only): removals = exactly one raw primitive by emit_copper criteria, guard point free,'
echo '##   X3 / R80 FROM records and pads, R80 laser, no Bottom fill / arc / region / keep-out yet, counts = model_base'
$PY work/raw_check.py; echo "exit $?"
echo
echo '## 1 inputs rebuilt and unchanged: build_parts.py (parts, keepouts, comps_after, model_parts, body_mech X3) and'
echo '##   make_inputs.py (rip, fixed, route_cfg)'
F1="parts.json keepouts.json comps_after.json model_parts.json body_mech_x3_rot270.json rip.json fixed.json route_cfg.json"
md5sum $F1 > work/md5_inputs_before.txt
$PY build_parts.py > work/build_parts.log 2>&1; echo "build_parts exit $?"
$PY make_inputs.py; echo "make_inputs exit $?"
md5sum $F1 | cmp - work/md5_inputs_before.txt && echo 'INPUTS: rebuilt byte-identical'
cat work/md5_inputs_before.txt
echo
echo '## 2 build_plan.py: plan_prune on the router output, removals exactly once in model_base AND model_parts (exact and'
echo '##   emit_copper match), guard via free, no duplicate via -> plan.json, model_placed.json'
$PY build_plan.py; echo "exit $?"
md5sum plan.json model_placed.json
echo
echo '## 3 npth_gate (every copper object >= 0.25 from every NPTH wall, all layers): base, placed (expect PASS both)'
$PY ../npth_fix/npth_gate.py model_base.json; echo "exit $?"
$PY ../npth_fix/npth_gate.py model_placed.json; echo "exit $?"
echo
echo '## 4 route_check CONTROL: empty plan on model_base, --clear 0.0762 (expect 0 violations, 0 opens)'
$PY $T2/route_check.py work/empty_plan.json model_base.json --clear 0.0762; echo "exit $?"
echo
echo '## 5 route_check: the plan on model_parts (X3 / R80 moved), router clearance 0.09 and then the Altium 0.0762;'
echo '##   0 violations, 0 open connections on the whole board'
$PY $T2/route_check.py plan.json model_parts.json; echo "exit $?"
$PY $T2/route_check.py plan.json model_parts.json --clear 0.0762; echo "exit $?"
echo
echo '## 6 hole_gate 0.24 (all via pairs + drilled pads, whole board; the PLACED model with an empty plan): base, placed'
$PY $T2/hole_gate.py work/empty_plan.json model_base.json --pads model_base.json; echo "exit $?"
$PY $T2/hole_gate.py work/empty_plan.json model_placed.json --pads model_placed.json; echo "exit $?"
echo
echo '## 7 vip_check (no through via in / touching an SMD pad) + vip_tight (NO-PLUG: land >= 0.0762 from pad copper, hole'
echo '##   >= 0.10 from mask): plan on model_parts, then the whole placed board with an empty plan (Rev 1 pad_truth)'
$PY $T1/route/thru_vip_noplug/vip_check.py model_parts.json --plan plan.json --quiet; echo "exit $?"
$PY $T1/route/thru_vip_noplug/vip_tight.py model_parts.json --plan plan.json --quiet; echo "exit $?"
$PY $T1/route/thru_vip_noplug/vip_check.py model_placed.json --plan work/empty_plan.json --quiet; echo "exit $?"
$PY $T1/route/thru_vip_noplug/vip_tight.py model_placed.json --plan work/empty_plan.json --quiet; echo "exit $?"
echo
echo '## 8 pad_gate on X3 and R80 (copper 0.0762; mask web / sliver from the Rev 1 board Rules6 expansions: X3 0.04,'
echo '##   R80 0.05 default): base control, then placed'
$PY $T2/pad_gate.py model_base.json X3 R80 --pcbdoc $B --truth $T1/route/thru_vip_noplug/pad_truth.json; echo "exit $? (control, base)"
$PY $T2/pad_gate.py model_placed.json X3 R80 --pcbdoc $B --truth $T1/route/thru_vip_noplug/pad_truth.json; echo "exit $?"
echo
echo '## 9 newpad_gate on the Bottom parts X3 and R80 (moved pads vs every other-net copper of their side, exact, min'
echo '##   0.0762) on Top/Bottom-swapped copies (work/sideswap.py): base control, then placed'
$PY work/sideswap.py model_base.json work/model_base_sideswap.json
$PY work/sideswap.py model_placed.json work/model_placed_sideswap.json
$PY $T2/route/led_port/newpad_gate.py work/model_base_sideswap.json X3 R80; echo "exit $? (control, base)"
$PY $T2/route/led_port/newpad_gate.py work/model_placed_sideswap.json X3 R80; echo "exit $?"
echo
echo '## 10 float_gate (no floating copper vs base)'
$PY $T2/float_gate.py model_placed.json model_base.json; echo "exit $?"
echo
echo '## 11 body_check (3D bodies / courtyards): base with comps_base, placed with comps_after (X3 rot 270 + its'
echo '##   re-derived body_mech entry). body_check exits 1 on the saved board itself (5 findings: U7/L3, X2 vs C101/C102/'
echo '##   C139, all release_body_gate WARN items); the gate is: placed findings == base findings, nothing new'
$PY $T1/body_check.py model_base.json --comps comps_base.json > work/body_base.txt 2>&1; echo "exit $?"; cat work/body_base.txt
$PY $T1/body_check.py model_placed.json --comps comps_after.json > work/body_placed.txt 2>&1; echo "exit $?"; cat work/body_placed.txt
cmp work/body_base.txt work/body_placed.txt && echo 'BODY_CHECK: placed findings identical to the saved board (nothing new)'
$PY $T1/body_check.py model_placed.json --comps comps_after.json --refs X3,R80,R81,R82,C11,C12,C3,X5,X2,LD0,U4; echo "exit $?"
echo
echo '## 12 release_body_gate verdict on the models (work/relgate_plan.py: same code path, EXEMPT list, FAIL/WARN)'
$PY work/relgate_plan.py model_base.json comps_base.json; echo "exit $? (control, base)"
$PY work/relgate_plan.py model_placed.json comps_after.json; echo "exit $?"
echo
echo '## 13 own checks (checks.py): K Level 1 at holes A-D both sides, F Hirose areas, N NPTH, C clearance, E edge (via'
echo '##   lands >= 0.40), H holes, D dangling, P netlist / islands, V via types / widths, M mask webs (R80-2 to G3),'
echo '##   I vias in pads, A SD vs ANALOG-IO0/1, S SD lengths, B bypass report (with the C3 site search), L via counts;'
echo '##   writes keepout.txt, checks.json'
$PY checks.py; echo "exit $?"
echo
echo '## 13b C3 site cross-check (report only, NOT part of the plan): the Top site checks.py section B found, judged by the'
echo '##   project gates on scratch copies (work/c3_site.py): route_check at 0.09 and 0.0762, pad_gate C3 (Rules6 webs),'
echo '##   the release body gate verdict and body_check on C3'
$PY work/c3_site.py; echo "exit $?"
$PY $T2/route_check.py work/c3site_plan.json work/c3site_model.json; echo "exit $?"
$PY $T2/route_check.py work/c3site_plan.json work/c3site_model.json --clear 0.0762; echo "exit $?"
$PY $T2/pad_gate.py work/c3site_model.json C3 --pcbdoc $B --truth $T1/route/thru_vip_noplug/pad_truth.json; echo "exit $?"
$PY work/relgate_plan.py work/c3site_model.json work/c3site_comps.json; echo "exit $?"
$PY $T1/body_check.py work/c3site_model.json --comps work/c3site_comps.json --refs C3; echo "exit $?"
echo
echo '## 14 SD lengths U1 -> X3 per net (sd_len.py), before and after'
$PY sd_len.py; echo "exit $?"
echo
echo '## 15 laser count for mark_microvias --expect: the SAVED board through mark_microvias.py'"'"'s own parser (read-only,'
echo '##   in memory) = model_base = 1366; model_placed = 1366 - removed + added'
$PY work/laser_count.py; echo "exit $?"
echo
echo '## 16 scripts regenerated byte-identically (emit_scripts.py runs emit_copper.py on plan.json)'
S6="$T1/AsarX3Place_R1.pas $T1/AsarX3Place_R1.PrjScr $T1/FeatherCopper_X3Rot_R1.pas $T1/FeatherCopper_X3Rot_R1.PrjScr $T1/AsarX3Keepout_R1.pas $T1/AsarX3Keepout_R1.PrjScr"
md5sum $S6 > work/md5_scripts_before.txt
$PY emit_scripts.py; echo "exit $?"
md5sum $S6 | cmp - work/md5_scripts_before.txt && echo 'SCRIPTS: regenerated byte-identical'
cat work/md5_scripts_before.txt
echo
echo '## 17 pas_check.py: identifiers vs the proven corpus, scopes, Chr(92) guards, scripts = plan / parts / keepouts;'
echo '##   then a CONTROL run with 7 seeded defects (expect FAIL, >= 7 failures)'
$PY pas_check.py; echo "exit $?"
$PY pas_check.py --control > work/pas_control.txt; echo "exit $? (control: expect 1)"; grep -c "  FAIL" work/pas_control.txt; tail -1 work/pas_control.txt
echo
echo '## 18 board untouched by this run'
md5sum $B
) > gates.txt 2>&1
grep -n "exit \|PASS\|FAIL\|violation\|open\|RE-READ\|INPUTS:\|SCRIPTS:\|identical" gates.txt | head -200
