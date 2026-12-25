"""Review helpers (R3 review agent).  Loads models the way judge.py does (emitted copper), spatial grid, chains."""
import collections
import json
import math
import os
import sys

sys.dont_write_bytecode = True
H = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))).replace(chr(92), '/')
sys.path.insert(0, H)
import judge as J  # noqa: E402

G, C, R = J.G, J.C, J.R
ROUTE = ['Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer']
SHORT = {'Top Layer': 'top', 'L3-SIG': 'l3', 'L4-SIG': 'l4', 'Bottom Layer': 'bot'}


def load_pair(cand=H + '/R3/candidate.json'):
    B = J.load(H + '/model_base.json')
    N, prob = J.prepare(B, cand)
    return B, N


def key(x, y):
    return (round(x, 3), round(y, 3))


class Grid:
    def __init__(self, objs, cell=0.5):
        self.c = cell
        self.g = collections.defaultdict(list)
        for k, o in objs:
            x0, y0, x1, y1 = G.bbox(k, o)
            for gx in range(int(math.floor(x0 / cell)), int(math.floor(x1 / cell)) + 1):
                for gy in range(int(math.floor(y0 / cell)), int(math.floor(y1 / cell)) + 1):
                    self.g[(gx, gy)].append((k, o))

    def near(self, x0, y0, x1, y1):
        seen = set()
        c = self.c
        for gx in range(int(math.floor(x0 / c)), int(math.floor(x1 / c)) + 1):
            for gy in range(int(math.floor(y0 / c)), int(math.floor(y1 / c)) + 1):
                for k, o in self.g.get((gx, gy), ()):
                    if id(o) not in seen:
                        seen.add(id(o))
                        yield k, o


def layer_objs(M, L):
    return ([('p', p) for p in M['pads'] if L in G.pad_layers(p)] + [('t', t) for t in M['tracks'] if t['layer'] == L] +
            [('v', v) for v in M['vias'] if L in v['span']])


def gap_pt(k, o, x, y):
    """edge distance from point to object copper"""
    if k == 'p':
        return C.pad_point(o, x, y)
    if k == 't':
        return C.seg_dist(*G.seg(o), x, y) - o['w'] / 2
    return math.hypot(o['x'] - x, o['y'] - y) - o['size'] / 2


def covered(M, L, net, x, y):
    for p in M['pads']:
        if p['net'] == net and L in G.pad_layers(p) and C.pad_point(p, x, y) <= 1e-4:
            return ('p', p)
    for v in M['vias']:
        if v['net'] == net and L in v['span'] and math.hypot(v['x'] - x, v['y'] - y) <= v['size'] / 2 + 1e-4:
            return ('v', v)
    return None


def chains(M, L):
    """free chains of joined same-net segments on a layer, broken at pads, vias and junctions -> list of (net, [segments in order], [points])"""
    tr = [t for t in M['tracks'] if t['layer'] == L and G.tlen(t) > 1e-6]
    ends = collections.defaultdict(list)
    for i, t in enumerate(tr):
        ends[(t['net'], key(t['x1'], t['y1']))].append(i)
        ends[(t['net'], key(t['x2'], t['y2']))].append(i)
    cov = {}
    term = {}
    for (net, q), ii in ends.items():
        cov[(net, q)] = covered(M, L, net, *q) is not None
        term[(net, q)] = cov[(net, q)] or len(ii) != 2
    used = set()
    out = []
    for i0, t in enumerate(tr):
        if i0 in used:
            continue
        used.add(i0)
        segs = [i0]
        pts = [key(t['x1'], t['y1']), key(t['x2'], t['y2'])]
        for side in (1, 0):
            cur = i0
            while True:
                q = pts[-1] if side else pts[0]
                if term[(t['net'], q)]:
                    break
                ii = ends[(t['net'], q)]
                nx = ii[0] if ii[1] == cur else ii[1]
                if nx in used:
                    break
                used.add(nx)
                u = tr[nx]
                a, b = key(u['x1'], u['y1']), key(u['x2'], u['y2'])
                f = b if a == q else a
                if side:
                    pts.append(f)
                    segs.append(nx)
                else:
                    pts.insert(0, f)
                    segs.insert(0, nx)
                cur = nx
        out.append((t['net'], [tr[i] for i in segs], pts))
    return out


def sdesc(t):
    return '%s %s w%.4g (%.3f,%.3f)-(%.3f,%.3f)' % (t['net'], SHORT.get(t['layer'], t['layer']), t['w'], t['x1'], t['y1'], t['x2'], t['y2'])
