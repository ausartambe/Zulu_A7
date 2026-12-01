#!/bin/sh
# negotiated checkpoint -> plan.json (rip + hand seeds + routed copper, pruned, glossed to 0/45/90) -> model_placed.json etc.
#   NEG_SMALL=1 sh pipeline.sh runs/<run>/ckpt.json      (export the NEG_* environment the run used)
cd "$(dirname "$0")"
set -e
python commit.py model_route.json "$1" runs/final_raw.json
python assemble.py runs/final_raw.json runs/plan_raw.json
python prune.py runs/plan_raw.json runs/plan_pruned.json
python gloss_run.py runs/plan_pruned.json runs/plan_gloss.json
python destair.py runs/plan_gloss.json runs/plan_destair.json
python prune.py runs/plan_destair.json plan.json
python finalize.py
python ../../../route_check.py plan.json model_parts.json --clear 0.0762 | tail -n 25
