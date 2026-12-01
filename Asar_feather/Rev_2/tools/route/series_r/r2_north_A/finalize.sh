#!/bin/sh
# Fold router outputs into plan.json (assemble: prune + gloss + prune), then run every gate.
#   sh finalize.sh runs/a.json [runs/b.json ...]
cd "$(dirname "$0")"
python merge_out.py runs/final_router.json "$@" || exit 1
python assemble.py runs/final_router.json --out plan.json || exit 1
python -c "import json; json.dump(json.load(open('design_parts.json')) if False else __import__('design').parts_json(), open('parts.json','w'), indent=1)"
sh run_gates.sh plan.json > /dev/null
grep -E "^###|violations|open connections|PASS|FAIL|GATES|EPS|min" gates.txt | head -80
