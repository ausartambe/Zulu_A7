"""Best-state fallback: from a negotiation checkpoint, drop the fewest jobs whose footprints still overlap (greedy: the
job in the most shared cells first, ties to the shortest) until no two footprints share a cell; writes the reduced
checkpoint and lists the dropped connections.   python droplegal.py <model_route.json> <ckpt.json> <out_ckpt.json>"""
import sys, os, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import negotiate_c as N
from common import load, save
import run_spec

M = load(sys.argv[1])
ck = load(sys.argv[2])
G = N.G
win = run_spec.WIN
jobs = N.make_jobs(M, run_spec.spec())
neg = N.Neg(M, jobs, win, log=lambda m: None, keepout=run_spec.keepout())
i0, i1, j0, j1 = win
for J in jobs:
    c = ck['jobs'][J['name']]
    if J.get('plane'):
        x, y = c['xy']
        J['path'] = (int(round(y / G)) - i0, int(round(x / G)) - j0)
    else:
        J['path'] = [tuple(p) for p in c['path']]
    J['mask'] = neg.footprint(J, J['path'])
nets = {J['net'] for J in jobs}
alive = list(jobs)
dropped = []
while True:
    occ = np.zeros((4, neg.h, neg.w), np.int16)
    for n in nets:
        m = np.zeros((4, neg.h, neg.w), bool)
        for J in alive:
            if J['net'] == n:
                m |= J['mask']
        occ += m
    over = occ > 1
    if not over.any():
        break
    score = sorted(((int((J['mask'] & over).sum()), -len(J['path']) if not J.get('plane') else 0, J['name'], J)
                    for J in alive), key=lambda t: (-t[0], t[1]))
    J = score[0][3]
    dropped.append((J['name'], score[0][0]))
    alive.remove(J)
out = dict(ck)
out['jobs'] = {k: v for k, v in ck['jobs'].items() if k in {J['name'] for J in alive}}
out['dropped'] = dropped
save(out, sys.argv[3])
print('dropped (job, shared cells at drop):', dropped)
