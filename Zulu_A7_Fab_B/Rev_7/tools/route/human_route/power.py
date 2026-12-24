"""power.py RESULT [RESULT ...] [--limit 10] [--json out]  -- field-solved DC resistance of every supply net from its source pad to every
other pad, base against results; and for GND / VCC3V3 pads the resistance of the outer / inner copper to the nearest plane vias
(all plane vias of that copper island tied together).  Lists what got worse by more than --limit percent (and 0.3 mOhm)."""
import json, math, os, sys
from multiprocessing import Pool
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
sys.path.insert(0, HERE)
import judge as J
import copper as K
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import splu
SRC = {'VU': ('U8', '28'), 'USB5V0': ('X1', '1'), 'VBATT': ('X4', '1'), 'VCC1V0': ('L3', '2'), 'VCC1V8': ('L2', '2'), 'VCCADC': ('L7', '2'),
       'FT-VCORE': ('U2', '49'), 'FT-VPHY': ('L4', '1'), 'FT-VPLL': ('L5', '1'), 'PWR_SW': ('U8', '26'), 'PWR_SW1': ('U8', '4'),
       'PWR_SW2': ('U8', '19'), 'PWR_SWAB3': ('U8', '9'), 'PWR_SWCD3': ('U8', '14'), 'NetL3_1': ('U7', '5'), 'GNDADC': ('L6', '2')}
PLANE = {'GND': 'L2-GND', 'VCC3V3': 'L5-VCC3V3'}


def full(path):
    M = J.load(HERE + '/model_base.json')
    if path != 'base':
        r = json.load(open(path)); M['tracks'] = r['tracks']; M['vias'] = r['vias']
        for v in M['vias']:
            v['span'] = J.G.span(v)
    return M


def job(a):
    path, net = a
    M = full(path); out = {}
    if net in SRC:
        F = K.Field(M, net, 0.025)
        for p in M['pads']:
            if p['net'] == net and (p['ref'], p['pad']) != SRC[net]:
                out['%s-%s' % (p['ref'], p['pad'])] = F.resistance(SRC[net], (p['ref'], p['pad']))
        return path, net, out
    pl = PLANE[net]                       # tie the plane: every via of the net that reaches it is grounded with its barrel resistance
    M = dict(M, pads=[p for p in M['pads'] if p['net'] == net], vias=[v for v in M['vias'] if v['net'] == net], tracks=[t for t in M['tracks'] if t['net'] == net])
    F = K.Field(M, net, 0.04)
    gnd = np.zeros(F.n)
    x0, y0, idx, cov = F.lay[pl]
    for q in idx[idx >= 0]:
        gnd[q] = 1e6
    W = F.W; L = (sparse.diags(np.asarray(W.sum(axis=1)).ravel() + gnd + 1e-12) - W).tocsc()
    lu = splu(L, permc_spec='MMD_AT_PLUS_A', options={'SymmetricMode': True}, diag_pivot_thresh=0.0)
    for p in M['pads']:
        w = F.weights(p['ref'], p['pad'])
        if w is None: continue
        rhs = np.zeros(F.n); np.add.at(rhs, w[0], w[1]); x = lu.solve(rhs)
        out['%s-%s' % (p['ref'], p['pad'])] = float(rhs @ x) * 1000
    return path, net, out


if __name__ == '__main__':
    a = sys.argv[1:]; lim = 10.0; js = None
    if '--limit' in a: i = a.index('--limit'); lim = float(a[i + 1]); del a[i:i + 2]
    if '--json' in a: i = a.index('--json'); js = a[i + 1]; del a[i:i + 2]
    cache = HERE + '/power_base.json'
    base = json.load(open(cache)) if os.path.exists(cache) else None
    nets = list(SRC) + list(PLANE)
    jobs = [(p, n) for p in ([] if base else ['base']) + a for n in nets]
    R = {}
    with Pool(8) as P:
        for p, n, o in P.imap_unordered(job, jobs, 1):
            R.setdefault(p, {})[n] = o
    if base is None:
        base = R['base']; json.dump(base, open(cache, 'w'), indent=0)
    if js: json.dump(R, open(js, 'w'), indent=0)
    for p in a:
        worse = []; tot = 0; better = 0
        for n in nets:
            for k, r0 in base[n].items():
                r1 = R[p][n].get(k, float('inf')); tot += 1
                if r1 > r0 * (1 + lim / 100) and r1 - r0 > 0.3: worse.append(((r1 / r0 - 1) * 100, n, k, r0, r1))
                if r1 < r0 * 0.9: better += 1
        print('%s: %d paths, %d better by >10 %%, %d worse by >%g %%' % (p, tot, better, len(worse), lim))
        for w in sorted(worse, reverse=True)[:40]:
            print('   %+6.1f %%  %-9s %-8s %7.2f -> %7.2f mOhm' % w)
