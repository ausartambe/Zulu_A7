#!/bin/sh
# Rev_1 NPTH fix: the corrected gate set (Rev_2 tools of 2026-11-30, read-only) on the Rev_1 plan -> gates.txt
cd "$(dirname "$0")"
T2=../../../../Rev_2/tools
T1=../..
B=../../../Asar_feather.PrjPcb/asar_feather.PcbDoc
(
echo '## md5'; md5sum $B model_base.json model_parts.json plan.json model_placed.json
echo '## npth_gate base / placed'; python npth_gate.py model_base.json; python npth_gate.py model_placed.json
echo '## route_check 0.0762 (plan on model_parts)'; python $T2/route_check.py plan.json model_parts.json --clear 0.0762
echo '## hole_gate 0.24'; python $T2/hole_gate.py plan.json model_parts.json --pads model_parts.json
echo '## vip_check'; python $T1/route/thru_vip_noplug/vip_check.py model_parts.json --plan plan.json --quiet
echo '## vip_tight'; python $T1/route/thru_vip_noplug/vip_tight.py model_parts.json --plan plan.json --quiet
echo '## pad_gate R80 C168 (Rev_1 Rules6)'; python $T2/pad_gate.py model_placed.json R80 C168 --pcbdoc $B
echo '## float_gate (vs base)'; python $T2/float_gate.py model_placed.json model_base.json
) > gates.txt 2>&1
cat gates.txt
