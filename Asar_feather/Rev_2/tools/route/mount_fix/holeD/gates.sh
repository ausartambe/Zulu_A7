#!/bin/sh
# Hole D Level 1 fix (Rev 2): the full gate set -> gates.txt, own r 2.9 measurement -> keepout.txt.  Read-only on the board.
# Gate tools are the Rev_2 ones of 2026-11-30 (route_check, hole_gate, vip_check/vip_tight, pad_gate, float_gate,
# npth_gate, newpad_gate, body_check, release_body_gate's checks, dot_check) plus measure.py (own exact checks covering
# the known blind spots: pad_gate's same-net skip, hole_gate ignoring remove_vias, route_check's NPTH rule, newpad's
# plan handling).
cd "$(dirname "$0")"
T=../../..
B=../../../../Asar_feather.PrjPcb/asar_feather.PcbDoc
PY="python -B"
(
echo '## build.py'
$PY build.py
echo
echo '## md5 after the build (board 9909beed expected; model_base = route_model of that board)'
md5sum $B ../model_base.json comps_base.json build.py model_parts.json plan.json model_placed.json parts.json silk.json
echo
echo '## npth_gate (every copper object >= 0.25 from every NPTH edge): base, then placed'
$PY $T/route/npth_fix/npth_gate.py ../model_base.json; echo "exit $?"
$PY $T/route/npth_fix/npth_gate.py model_placed.json; echo "exit $?"
echo
echo '## route_check --clear 0.0762: control (empty plan on model_base), then plan.json on model_parts.json'
$PY $T/route_check.py empty_plan.json ../model_base.json --clear 0.0762; echo "exit $?"
$PY $T/route_check.py plan.json model_parts.json --clear 0.0762; echo "exit $?"
echo
echo '## hole_gate 0.24 (all via pairs + drilled pads of the whole board): control model_base, then model_placed'
echo '## (hole_gate adds a plan'"'"'s vias but does not apply remove_vias, so it is run on the placed model with an empty plan)'
$PY $T/hole_gate.py empty_plan.json ../model_base.json; echo "exit $?"
$PY $T/hole_gate.py empty_plan.json model_placed.json; echo "exit $?"
echo '## (for the record: plan.json on model_parts.json pairs each removed via with its own replacement -- not a board state)'
$PY $T/hole_gate.py plan.json model_parts.json --pads model_parts.json; echo "exit $? (expected 1: the 3 pairs are removed-vs-new vias)"
echo
echo '## vip_check (through vias vs SMD pads, NO-PLUG plan) on model_parts.json + plan.json'
$PY $T/route/thru_vip_noplug/vip_check.py model_parts.json --plan plan.json --quiet; echo "exit $?"
echo
echo '## vip_tight (land >= 0.0762 from pad copper, hole >= 0.10 from mask) on model_parts.json + plan.json'
$PY $T/route/thru_vip_noplug/vip_tight.py model_parts.json --plan plan.json --quiet; echo "exit $?"
echo
echo '## pad_gate U4 C11 (copper 0.0762, mask sliver from the board Rules6) on model_placed.json'
$PY $T/pad_gate.py model_placed.json U4 C11 --pcbdoc $B; echo "exit $?"
echo
echo '## newpad_gate U4 C11 (moved pads vs all other-net Top copper): control model_base, then model_placed'
$PY $T/route/led_port/newpad_gate.py ../model_base.json U4 C11; echo "exit $?"
$PY $T/route/led_port/newpad_gate.py model_placed.json U4 C11; echo "exit $?"
echo
echo '## float_gate (vs base)'
$PY $T/float_gate.py model_placed.json ../model_base.json; echo "exit $?"
echo
echo '## body_check --refs U4,C11 (comps_base.json = comps_from_board.py of 9909beed; no part rotates or flips): base, placed'
$PY $T/body_check.py ../model_base.json --comps comps_base.json --refs U4,C11; echo "exit $?"
$PY $T/body_check.py model_placed.json --comps comps_base.json --refs U4,C11; echo "exit $?"
echo '## body_check, whole board, placed (the 5 findings are pre-existing, identical on model_base: U7/L3, X2/C101/C102/C139)'
$PY $T/body_check.py model_placed.json --comps comps_base.json; echo "exit $? (1 = the 5 pre-existing warn-level findings)"
echo
echo '## release_body_gate checks on the model (FAIL/WARN as the release gate classifies them): base, placed'
$PY release_gate_on_model.py ../model_base.json comps_base.json; echo "exit $?"
$PY release_gate_on_model.py model_placed.json comps_base.json; echo "exit $?"
echo
echo '## dot_check on U4 pin-1 dot (own DOTS entry and own outline excluded, see dot_check_moved.py)'
$PY dot_check_moved.py; echo "exit $?"
echo
echo '## own checks (measure.py checks): every changed object, all layers'
$PY measure.py checks; echo "exit $?"
echo
echo '## own r 2.9 measurement summary (full listing in keepout.txt)'
$PY measure.py keepout > keepout.txt
grep -e '^===' -e '^--' -e '=>' keepout.txt
) > gates.txt 2>&1
cat gates.txt
