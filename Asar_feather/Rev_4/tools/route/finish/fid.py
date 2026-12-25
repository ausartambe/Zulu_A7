"""fid.py -- fiducial sites for Asar Rev 4 under the board's OWN rules (rules.txt), on the board after a_copper (C38 on the Top).

    python -B fid.py [X,Y,LAYER ...]     margins of the planned six (or of the given points) and the best free sites per side

A fiducial: 1.0 mm round copper dot, no net, no paste; mask opening per parts/c_fid.json (2.0 mm for FD1 and FD4-FD6, 1.6 mm for FD2, FD3).
Needs, from the dot centre:  copper of any kind >= R + 0.05 (the mask overlaps it; the clearance rule Clearance_FIDUCIAL keeps the
fill at that radius); any other mask opening >= R + 0.10 (MinimumSolderMaskSliver 0.1); print >= R + 0.254 (SilkToSolderMaskClearance
10 mil); part bodies and pad boxes >= R + 0.10 (parts are placed after the fiducials are read; nothing may overhang the opening); outline >= 1.5; mounting-hole centres >= 3.5; outside the panel tab windows and
the X3 no-copper areas grown 0.20.  R = opening radius.  Print = Rev 3 GTO / GBO raster of the DFM review (the Rev 4 print is the same
but for the REV4 legend), with the planned 'A7' move.
"""
import tempfile
import json
import math
import os
import sys

import numpy as np

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
sys.path.insert(0, HERE)
import fx  # noqa: E402

SCR = os.path.join(os.environ.get('ASAR_FINISH_SCRATCH', os.path.join(tempfile.gettempdir(), 'asar_finish')), 'dfm') + '/'
T, B = fx.T, fx.B
EXP = {'U1': 0.0, 'U2': 0.035, 'R130': 0.035, 'R133': 0.035, 'C3': 0.02, 'X3': 0.04}
OPEN = {T: 0.90, B: 1.00}
BODY = {'U1': (10, 10), 'U2': (9, 9), 'U3': (8, 8), 'U8': (4, 5), 'U10': (2, 3)}
CF = json.load(open(HERE + '/parts/c_fid.json'))
PLAN = [(p['pad'], p['layers'][0], p['x'], p['y'], p['mask']) for p in CF['pads']]          # the planned six, with their opening radius
TABS = [[2.6, 0, 5.2, 1.0], [45.6, 0, 48.2, 1.0], [2.6, 21.86, 6.0, 22.86], [45.6, 21.86, 48.2, 22.86], [0, 2.6, 1.0, 5.2]]
A7_OLD, A7_NEW = tuple(CF['texts']['move'][0]['from'][:2]), tuple(CF['texts']['move'][0]['to'][:2])


def rasters(M, g, L):
    cu = fx.own(g, M, L, None)                                   # every net: own() of net None draws nothing, so build by hand
    cu = g.empty()
    for t in M['tracks']:
        if t['layer'] == L:
            g.seg(cu, t['x1'], t['y1'], t['x2'], t['y2'], t['w'] / 2)
    for v in M['vias']:
        if L in v['span']:
            g.seg(cu, v['x'], v['y'], v['x'], v['y'], v['size'] / 2)
    for p in M['pads']:
        if L in fx.G.pad_layers(p) and not (p['drill'] > 0 and not p['plated']):
            g.pad(cu, p, 0)
    op = g.empty()
    for p in M['pads']:
        if p['drill'] > 0:
            g.seg(op, p['x'], p['y'], p['x'], p['y'], max(p['w'], p['h'], p['drill']) / 2 + .05)
        elif L in p['layers']:
            g.pad(op, p, EXP.get(p['ref'], .05))
    ink = np.load(SCR + ('ink_T.npy' if L == T else 'ink_B.npy'))[::-1]          # DFM raster: row 0 = top edge, cell centres
    sk = g.empty()
    sk[:ink.shape[0], :ink.shape[1]] = ink
    if L == T and A7_NEW != A7_OLD:                               # the free text 'A7' (1.2 high, ink box 41.00-43.18 x 8.16-9.52) moves
        from scipy import ndimage
        lab, n = ndimage.label(sk, structure=np.ones((3, 3)))
        box = g.win(41.00, 8.16, 43.18, 9.52)
        ids = [i for i in np.unique(lab[box][sk[box]]) if i]
        a7 = np.isin(lab, ids)
        ys, xs = np.nonzero(a7)
        assert xs.min() * fx.CELL > 40.95 and xs.max() * fx.CELL < 43.25 and ys.min() * fx.CELL > 8.1 and ys.max() * fx.CELL < 9.6, 'A7 ink is not alone'
        sk &= ~a7
        di, dj = int(round((A7_NEW[0] - A7_OLD[0]) / fx.CELL)), int(round((A7_NEW[1] - A7_OLD[1]) / fx.CELL))
        sk[ys + dj, xs + di] = True
    bd = g.empty()
    side = 'Top' if L == T else 'Bottom'
    P = json.load(open(SCR + '../facts/parts.json'))
    side_of = {p['ref']: p for p in P}
    for p in P:
        if p['side'] != side or p['ref'] == 'X2':
            continue
        pads = [q for q in M['pads'] if q['ref'] == p['ref'] and (not q['drill'] or q['plated'])]
        if not pads:
            continue
        x0 = min(q['x'] - q['w'] / 2 for q in pads); x1 = max(q['x'] + q['w'] / 2 for q in pads)
        y0 = min(q['y'] - q['h'] / 2 for q in pads); y1 = max(q['y'] + q['h'] / 2 for q in pads)
        if p['ref'] in BODY:
            bw, bh = BODY[p['ref']]
            if p['rot'] in (90, 270):
                bw, bh = bh, bw
            x0, x1, y0, y1 = min(x0, p['x'] - bw / 2), max(x1, p['x'] + bw / 2), min(y0, p['y'] - bh / 2), max(y1, p['y'] + bh / 2)
        bd[g.win(x0, y0, x1, y1)] = True
    if L == T:                                                    # C38 now sits on the Top: its pad boxes as its body
        c = [q for q in M['pads'] if q['ref'] == 'C38']
        bd[g.win(min(q['x'] for q in c) - .15, 16.65, max(q['x'] for q in c) + .15, 16.95)] = True
    for pp in json.load(open(HERE + '/../../picture_dump.json'))['parts']:
        if pp['side'] == side.lower() and pp['body'] and pp['ref'] not in ('X2', 'C38'):
            x0, x1, y0, y1 = pp['body']
            bd[g.win(x0, y0, x1, y1)] = True
    return cu, op, sk, bd


def fields(M, ROPEN=None):
    g = fx.Grid(M)
    out = {}
    for L in (T, B):
        cu, op, sk, bd = rasters(M, g, L)
        R = (ROPEN or OPEN)[L]
        bad = g.board(0) == 0
        hole = np.min([np.hypot(g.X - x, g.Y - y) for x, y, d in fx.HOLES], axis=0)
        ko = g.empty()
        for z in TABS:
            ko |= (g.X > z[0]) & (g.X < z[2]) & (g.Y > z[1]) & (g.Y < z[3])
        if L == B:
            for z in fx.KO_X3:
                ko |= (g.X > z[0] - .2) & (g.X < z[2] + .2) & (g.Y > z[1] - .2) & (g.Y < z[3] + .2)
        out[L] = dict(g=g, cu=fx.edt(cu) - (R + .05), op=fx.edt(op) - (R + .10), sk=fx.edt(sk) - (R + .254), bd=fx.edt(bd) - (R + .10),
                      edge=np.minimum(fx.edt(bad), np.minimum.reduce([g.X, g.W - g.X, g.Y, g.H - g.Y])) - 1.5, hole=hole - 3.5, ko=fx.edt(ko) - R)
    return out


def margins(F, L, x, y):
    f = F[L]
    j, i = int(round(y / fx.CELL)), int(round(x / fx.CELL))
    return {k: round(float(f[k][j, i]), 3) for k in ('cu', 'op', 'sk', 'bd', 'edge', 'hole', 'ko')}


def best(F, L, n=12, box=None):
    f = F[L]
    m = np.minimum.reduce([f[k] for k in ('cu', 'op', 'sk', 'bd', 'edge', 'hole', 'ko')])
    g = f['g']
    if box:
        m = np.where((g.X >= box[0]) & (g.X <= box[2]) & (g.Y >= box[1]) & (g.Y <= box[3]), m, -9)
    from scipy import ndimage
    lab, k = ndimage.label(m >= 0)
    res = []
    for q in range(1, k + 1):
        w = lab == q
        jj, ii = np.unravel_index(np.argmax(np.where(w, m, -9)), m.shape)
        res.append((round(float(m[jj, ii]), 3), round(float(g.X[jj, ii]), 2), round(float(g.Y[jj, ii]), 2), round(float(w.sum()) * fx.CELL ** 2, 3)))
    return sorted(res, reverse=True)[:n]


if __name__ == '__main__':
    M = fx.load([HERE + '/parts/a_copper.json'])
    F = fields(M)
    FR = {}
    pts = PLAN if len(sys.argv) < 2 else [('P%d' % i, T if a.split(',')[2][0] in 'Tt' else B, float(a.split(',')[0]), float(a.split(',')[1]), OPEN[T])
                                          for i, a in enumerate(sys.argv[1:])]
    for n, L, x, y, R in pts:
        if R not in FR:
            FR[R] = fields(M, {T: R, B: R})
        mg = margins(FR[R], L, x, y)
        print('%-4s %-6s (%6.2f, %6.2f) opening %.1f  worst %+.3f  %s' % (n, L.split()[0], x, y, 2 * R, min(mg.values()), mg))
    if len(sys.argv) < 2:
        for L in (T, B):
            print(L, 'free sites (margin, x, y, area mm2):')
            for r in best(F, L):
                print('   ', r)
