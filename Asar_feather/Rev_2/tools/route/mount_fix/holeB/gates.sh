#!/bin/sh
# Hole B gate run, round 2 (2026-12-02). From this folder: sh gates.sh > gates.txt 2>&1
# Rev 2 standard gates, own checks, the round-1 verifier's scripts (verify/), a control run of the new own-check
# sections on round 1, then the same gate set on the Rev 1 build (rev1/, Rev 1 board / model / comps / Rules6).
T=../../..
B=../../../../Asar_feather.PrjPcb/asar_feather.PcbDoc
R1=../../../../../Rev_1
B1=$R1/Asar_feather.PrjPcb/asar_feather.PcbDoc
M1=$R1/tools/route/mount_fix/model_base.json
echo "################################ REV 2"
echo "== inputs (board must be 9909beed..., model_base = body_gate/model.json)"
md5sum $B ../model_base.json ../../body_gate/model.json ../../body_gate/comps.json
echo; echo "== build"; python -B build.py
md5sum plan.json model_parts.json model_placed.json comps_after.json parts.json silk.json
echo; echo "== npth_gate base (control)"; python -B ../../npth_fix/npth_gate.py ../model_base.json
echo; echo "== npth_gate placed"; python -B ../../npth_fix/npth_gate.py model_placed.json
echo; echo "== route_check (plan on model_parts, 0.0762, edge 0.30)"; python -B $T/route_check.py plan.json model_parts.json --clear 0.0762
echo; echo "== hole_gate on the placed model (removals applied; hole_gate itself ignores remove_vias)"
python -B $T/hole_gate.py work/empty_plan.json model_placed.json --pads model_placed.json
echo; echo "== hole_gate base (control)"; python -B $T/hole_gate.py work/empty_plan.json ../model_base.json --pads ../model_base.json
echo; echo "== vip_check (no through via in a pad, 0.05)"; python -B ../../thru_vip_noplug/vip_check.py model_parts.json --plan plan.json --quiet
echo; echo "== vip_tight (0.10)"; python -B ../../thru_vip_noplug/vip_tight.py model_parts.json --plan plan.json --quiet
echo; echo "== pad_gate (mask webs / slivers) U10 C168 C161"; python -B $T/pad_gate.py model_placed.json U10 C168 C161 --pcbdoc $B
echo; echo "== newpad_gate U10 (Top copper vs the new pads)"; python -B ../../led_port/newpad_gate.py model_placed.json plan.json U10
echo; echo "== float_gate"; python -B $T/float_gate.py model_placed.json ../model_base.json
echo; echo "== body_check base (control)"; python -B $T/body_check.py ../model_base.json
echo; echo "== body_check placed (all parts)"; python -B $T/body_check.py model_placed.json --comps comps_after.json
echo; echo "== body_check placed, moved and neighbouring parts"; python -B $T/body_check.py model_placed.json --comps comps_after.json --refs U10,C168,C161,C164,C148
echo; echo "== body_check U10 at gap 0.25"; python -B $T/body_check.py model_placed.json --comps comps_after.json --refs U10 --gap 0.25
echo; echo "== own checks (keepout, inner pullback, edge, shells, silk, via types, widths, FB vs SW, VU vs VCC1V0,"
echo "   dangling ends, moved pads vs all copper, via holes vs PTH/NPTH, via lands vs mask openings)"; python -B checks.py
echo; echo "== CONTROL: the new own-check sections on round 1 (work/control_round1 = round-1 placed model, md5 3b99e9ed)"
echo "   expected: FAIL with the VU antenna (7.315,16.835) and VU 0.100 from VCC1V0"
python -B work/control_round1/make.py; md5sum work/control_round1/model_placed.json
HOLEB_DIR=work/control_round1 python -B checks.py | sed -n '/new VU copper/p;/== A/,/== P/p;/OWN CHECKS/p'
echo; echo "== verifier scripts (verify/, read-only logic) on the round-2 files"
(cd verify && for s in v1_apply.py v2_geom.py v2b_h2h.py v3_conn.py v3b_vias.py v4_mask.py v5_altium_bodies.py v6_bodies.py v7_silk.py v8_elec.py; do
  echo "######## $s"; python -B "$s"; done) > gates_verify.txt 2>&1
grep -n "PROBLEMS\|equals\|INSIDE r2.50\| fails:\|antenna endpoints\|pad island\|floating copper\|min web\|margin over\|pad->net\|VU<->VCC1V0\|mech mismatch\|Traceback" gates_verify.txt
echo "   (full output: gates_verify.txt)"
echo; echo "== INFORMATIONAL: all four hole plans merged as they stand on disk (A-D), connectivity incl. VU (edited by A and B)"
python -B work/merge_check.py
python -B $T/route_check.py work/merged_plan.json work/merged_parts.json --clear 0.0762
python -B $T/hole_gate.py work/empty_plan.json work/merged_placed.json --pads work/merged_placed.json
python -B ../../npth_fix/npth_gate.py work/merged_placed.json

echo; echo "################################ REV 1 (build.py --rev1 -> rev1/)"
echo "== inputs (Rev 1 board must be f1c7daee..., model_base = Rev 1 body_gate/model.json)"
md5sum $B1 $M1 $R1/tools/route/body_gate/model.json $R1/tools/route/body_gate/comps.json
echo; echo "== build"; python -B build.py --rev1
(cd rev1 && md5sum plan.json model_parts.json model_placed.json comps_after.json parts.json silk.json)
echo; echo "== Rev 1 plan vs Rev 2 plan (identical edit?)"; python -B -c "
import json
for f in ('plan.json', 'parts.json', 'silk.json'):
    a, b = json.load(open(f)), json.load(open('rev1/' + f))
    print('  %-10s identical: %s' % (f, a == b))"
echo; echo "== npth_gate base / placed"; python -B ../../npth_fix/npth_gate.py $M1; python -B ../../npth_fix/npth_gate.py rev1/model_placed.json
echo; echo "== route_check (plan on model_parts, 0.0762)"; python -B $T/route_check.py rev1/plan.json rev1/model_parts.json --clear 0.0762
echo; echo "== hole_gate placed / base"; python -B $T/hole_gate.py work/empty_plan.json rev1/model_placed.json --pads rev1/model_placed.json
python -B $T/hole_gate.py work/empty_plan.json $M1 --pads $M1
echo; echo "== vip_check / vip_tight"; python -B ../../thru_vip_noplug/vip_check.py rev1/model_parts.json --plan rev1/plan.json --quiet
python -B ../../thru_vip_noplug/vip_tight.py rev1/model_parts.json --plan rev1/plan.json --quiet
echo; echo "== pad_gate U10 C168 C161 (Rev 1 Rules6)"; python -B $T/pad_gate.py rev1/model_placed.json U10 C168 C161 --pcbdoc $B1
echo; echo "== newpad_gate U10"; python -B ../../led_port/newpad_gate.py rev1/model_placed.json rev1/plan.json U10
echo; echo "== float_gate"; python -B $T/float_gate.py rev1/model_placed.json $M1
echo; echo "== body_check base (control) / placed / moved+neighbours / U10 at 0.25"
python -B $T/body_check.py $M1 --comps $R1/tools/route/body_gate/comps.json
python -B $T/body_check.py rev1/model_placed.json --comps rev1/comps_after.json
python -B $T/body_check.py rev1/model_placed.json --comps rev1/comps_after.json --refs U10,C168,C161,C164,C148
python -B $T/body_check.py rev1/model_placed.json --comps rev1/comps_after.json --refs U10 --gap 0.25
echo; echo "== own checks --rev1 (writes rev1/keepout.txt)"; python -B checks.py --rev1
echo; echo "== verifier scripts, Rev 1 copies (rev1/verify_r1/: Rev 1 PcbDoc decoded independently)"
(cd rev1/verify_r1 && for s in v1_apply.py v2_geom.py v2b_h2h.py v3_conn.py v3b_vias.py v4_mask.py v5_altium_bodies.py v6_bodies.py v7_silk.py v8_elec.py; do
  echo "######## $s"; python -B "$s"; done) > rev1/gates_verify_r1.txt 2>&1
grep -n "PROBLEMS\|equals\|INSIDE r2.50\| fails:\|antenna endpoints\|pad island\|floating copper\|min web\|margin over\|pad->net\|VU<->VCC1V0\|mech mismatch\|Traceback" rev1/gates_verify_r1.txt
echo "   (full output: rev1/gates_verify_r1.txt)"
