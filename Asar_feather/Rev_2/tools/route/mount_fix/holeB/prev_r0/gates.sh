#!/bin/sh
# Hole B gate run (2026-12-02). From this folder: sh gates.sh > gates.txt 2>&1
T=../../..
B=../../../../Asar_feather.PrjPcb/asar_feather.PcbDoc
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
echo; echo "== own checks (keepout, inner pullback, edge, shells, silk, via types, widths, FB vs SW)"; python -B checks.py
echo; echo "== INFORMATIONAL: all four hole plans merged as they stand on disk (A-D), connectivity incl. VU (edited by A and B)"
python -B work/merge_check.py
python -B $T/route_check.py work/merged_plan.json work/merged_parts.json --clear 0.0762
python -B $T/hole_gate.py work/empty_plan.json work/merged_placed.json --pads work/merged_placed.json
python -B ../../npth_fix/npth_gate.py work/merged_placed.json
