#!/bin/sh
# south_A: rebuild the model from parts.json and re-run every gate into gates.txt
cd "$(dirname "$0")"
R=../../..
python build.py parts.json > /dev/null
python apply.py model_parts.json model_placed.json plan.json > /dev/null
(
echo '## route_check (3 mil)'; python $R/route_check.py plan.json model_parts.json --clear 0.0762; echo
echo '## hole_gate'; python hole_model.py model_parts.json plan.json hole_in.json; python $R/hole_gate.py plan.json hole_in.json; echo
echo '## vip_check'; python ../../thru_vip_noplug/vip_check.py model_parts.json --plan plan.json; echo
echo '## vip_tight'; python ../../thru_vip_noplug/vip_tight.py model_parts.json --plan plan.json; echo
echo '## newpad_gate (new pads vs other-net Top copper, plan applied)'; python ../../led_port/newpad_gate.py model_placed.json R127 R130 R131 R132 R133 R134; echo
echo '## pad_gate (mask sliver / pad-pad)'; python $R/pad_gate.py model_placed.json R127 R130 R131 R132 R133 R134; echo
echo '## part_gates (bodies 0.26, not under U1/U3, silk 0.26)'; python part_gates.py model_placed.json parts.json; echo
echo '## octilinear (all plan tracks)'; python octi_check.py plan.json; echo
echo '## dangling ends (touched nets)'; python dangle.py model_placed.json D11,D12,D13,D14,D15,SDRAM-D8,SDRAM-D11,SDRAM-D12,SDRAM-D13,SDRAM-D14,SDRAM-D15,BTN,LED1,FPGA-CCLK; echo
echo '## SDRAM-Dn stub length per bit'; python stub_len.py model_placed.json parts.json
) > gates.txt 2>&1
cat gates.txt
