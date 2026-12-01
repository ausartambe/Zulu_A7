"""Shared-cell clusters of a negotiation checkpoint: python hotspots.py <model_route.json> <ckpt.json>"""
import sys, os, json
import numpy as np
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import negotiate_c as N
from common import load
import run_spec

M = load(sys.argv[1])
ck = load(sys.argv[2])
spec = run_spec.spec()
G = N.G
win = run_spec.WIN
jobs = N.make_jobs(M, spec)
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
    neg.set_net_mask(J['net'])
over = neg.occ > 1
print('shared cells', int(over.sum()))
for k, l in enumerate(N.ROUTE):
    lab, n = ndimage.label(over[k], structure=np.ones((3, 3)))
    for c in range(1, n + 1):
        a = np.argwhere(lab == c)
        who = sorted(J['name'] for J in jobs if J['mask'] is not None and J['mask'][k][lab == c].any())
        print('%-12s cells %4d  x %.2f-%.2f y %.2f-%.2f  %s' % (l, len(a), (a[:, 1].min() + j0) * G, (a[:, 1].max() + j0) * G,
                                                               (a[:, 0].min() + i0) * G, (a[:, 0].max() + i0) * G, ' '.join(who)))
