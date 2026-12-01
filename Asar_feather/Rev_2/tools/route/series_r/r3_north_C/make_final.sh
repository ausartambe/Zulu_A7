#!/bin/sh
# Reproduce the delivered plan.json from the converged negotiation (runs/a2_converged.json, it 53, 0 shared cells):
#   1 pipeline: commit -> assemble (rip + hand seeds) -> prune -> gloss -> destair -> prune
#   2 CHAN20 as one clean L3 polyline (chan20_fix.py)
#   3 SD-CMD re-routed alone on the finished board in the direct topology (U1 -> X3, R35-1 pull-up branch -> X3):
#     U1->X3 13.1 mm of new copper instead of 20.4 via R35
#   4 prune -> gloss -> destair -> prune -> finalize -> route_check
cd "$(dirname "$0")"
set -e
export NEG_SMALL=1 NEG_MARGIN=0.005
python rip.py > /dev/null
sh pipeline.sh runs/a2_converged.json > runs/make_final_1.log 2>&1
python chan20_fix.py plan.json runs/plan_c20.json
python - <<'PY'
from common import *
import copy
P = load('runs/plan_c20.json'); MP = load('model_parts.json')
Q = copy.deepcopy(P)
Q['tracks'] = [t for t in Q['tracks'] if t['net'] != 'SD-CMD']
Q['vias'] = [v for v in Q['vias'] if v['net'] != 'SD-CMD']
save(apply(copy.deepcopy(MP), Q), 'runs/m_noSD.json')
PY
rm -rf runs/rSD_x3
NEG_SDCMD=x3 python run_c.py runs/m_noSD.json runs/rSD_x3 --iters 4 --only SD-CMDa,SD-CMDb > /dev/null 2>&1
python commit.py runs/m_noSD.json runs/rSD_x3/ckpt.json runs/sd_raw.json
python - <<'PY'
from common import *
P = load('runs/plan_c20.json'); R = load('runs/sd_raw.json')
P['tracks'] = [t for t in P['tracks'] if t['net'] != 'SD-CMD'] + R['tracks']
P['vias'] = [v for v in P['vias'] if v['net'] != 'SD-CMD'] + R['vias']
save(P, 'runs/plan_sd.json', 0)
PY
python prune.py runs/plan_sd.json runs/plan_sd_p.json > /dev/null
python gloss_run.py runs/plan_sd_p.json runs/plan_sd_g.json > /dev/null
python destair.py runs/plan_sd_g.json runs/plan_sd_d.json > /dev/null
python prune.py runs/plan_sd_d.json plan.json | tail -n 1
python finalize.py
python ../../../route_check.py plan.json model_parts.json --clear 0.0762 | tail -n 4
md5sum plan.json
