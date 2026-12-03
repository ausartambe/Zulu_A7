#!/bin/sh
# Hole D adversarial verification (own code). Read-only on the board. Outputs v*.txt beside this file.
# dec.json: study decoder ext.py re-run on the saved 9909beed board; model_regen.json: route_model.py re-run (== model_base.json).
cd "$(dirname "$0")"
python -B rules_dump.py > rules_dump.txt
python -B v1_apply.py > v1_apply.txt
python -B v2_copper.py > v2_copper.txt
python -B v3_pour.py > v3_pour.txt
python -B v4_mask_body_silk.py > v4_mask_body_silk.txt
python -B v5_electrical.py > v5_electrical.txt
python -B pic.py
grep -h -E "^STEP|PASS|FAIL" v1_apply.txt v2_copper.txt v4_mask_body_silk.txt | grep -E "^STEP"
