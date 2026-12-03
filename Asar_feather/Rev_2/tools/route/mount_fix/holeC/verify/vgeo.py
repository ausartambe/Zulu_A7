"""Verifier geometry core: the saved PcbDoc decoded directly (exact pad shapes, pours), with the hole C delta applied
by this file from plan.json / parts.json. Own code (decoders from the study's checker are used only as stream parsers,
cross-checked against a fresh route_model read in crosscheck_decode.py)."""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
_MOUNT_CHECKER = _os.environ.get('MOUNT_CHECKER', '')   # the mount checker's folder (geom.py ...): session scratch, not in git
if not _MOUNT_CHECKER:
    raise SystemExit('set MOUNT_CHECKER to the folder of the mount checker (geom.py); it is not in the repository')
import sys, json, math, struct, collections
sys.path.insert(0, _MOUNT_CHECKER)
from geom import *
PCB = _ASAR + 'Rev_2/Asar_feather.PrjPcb/asar_feather.PcbDoc'
HERE = _ASAR + 'Rev_2/tools/route/mount_fix/holeC'
NAME = {1: 'Top Layer', 4: 'L2-GND', 2: 'L3-SIG', 3: 'L4-SIG', 5: 'L5-VCC3V3', 32: 'Bottom Layer'}
LID = {v: k for k, v in NAME.items()}
HOLES = {'A': (2.54, 2.54), 'B': (2.54, 20.32), 'C': (48.26, 2.54), 'D': (48.26, 20.32)}


def load_state():
    b = board(PCB)
    PL = json.load(open(HERE + '/plan.json'))
    PA = json.load(open(HERE + '/parts.json'))
    objs = b['objs']
    base = list(objs)
    rm = []

    def teq(o, t):
        if o.kind != 'track' or o.net != t['net'] or NAME[o.layer] != t['layer']:
            return False
        A = (t['x1'], t['y1'])
        B = (t['x2'], t['y2'])
        e = 1e-3
        f = lambda p, q: abs(p[0] - q[0]) < e and abs(p[1] - q[1]) < e
        return ((f(o.a, A) and f(o.b, B)) or (f(o.a, B) and f(o.b, A))) and abs(2 * o.r - t['w']) < 1e-3
    for t in PL['remove']:
        h = [o for o in objs if teq(o, t)]
        assert len(h) == 1, (t, len(h))
        rm.append(h[0])
    for v in PL['remove_vias']:
        sp = (LID[v['span'][0]], LID[v['span'][-1]])
        h = [o for o in objs if o.kind == 'via' and o.net == v['net'] and abs(o.a[0] - v['x']) < 1e-3 and
             abs(o.a[1] - v['y']) < 1e-3 and o.span == sp and abs(2 * o.r - v['size']) < 1e-3]
        assert len(h) == len(v['span']), (v, len(h))
        rm += h
    moved_refs = {r['ref'] for r in PA}
    rm_pads = [o for o in objs if o.kind == 'pad' and o.ref in moved_refs]
    rmids = set(map(id, rm + rm_pads))
    after = [o for o in objs if id(o) not in rmids]
    new = []
    pinfo = {(p['ref'], p['pad']): p for p in b['pads']}
    for rec in PA:
        L = LID[rec['to']['layer'] + ' Layer']
        for pn, (x, y) in rec['to']['pads'].items():
            p = pinfo[(rec['ref'], pn)]
            w, h, sh = p['sizes'][1]
            o = pad_shape(x, y, w, h, sh, rec['to']['rot'], layer=L, net=p['net'], kind='pad', ref=rec['ref'], pad=pn,
                          desc='pad %s-%s %s %s (moved)' % (rec['ref'], pn, p['net'], NAME[L]), new=True)
            new.append(o)
    for t in PL['tracks']:
        o = Cap(t['x1'], t['y1'], t['x2'], t['y2'], t['w'] / 2, layer=LID[t['layer']], net=t['net'], kind='track',
                new=True, desc='NEW track %s %s (%.3f,%.3f)-(%.3f,%.3f)' % (t['net'], t['layer'], t['x1'], t['y1'],
                                                                           t['x2'], t['y2']))
        new.append(o)
    for v in PL['vias']:
        i0, i1 = sorted((STACK.index(LID[v['from']]), STACK.index(LID[v['to']])))
        for L in STACK[i0:i1 + 1]:
            o = Cap(v['x'], v['y'], v['x'], v['y'], v['size'] / 2, layer=L, net=v['net'], kind='via',
                    span=(STACK[i0], STACK[i1]), hole=v['hole'], new=True,
                    desc='NEW via %s (%.3f,%.3f) %.2f/%.2f %s-%s' % (v['net'], v['x'], v['y'], v['size'], v['hole'],
                                                                   NAME[STACK[i0]], NAME[STACK[i1]]))
            new.append(o)
    after += new
    return dict(b=b, base=base, after=after, new=new, removed=rm, removed_pads=rm_pads, PL=PL, PA=PA)


class Grid:
    def __init__(s, objs, cell=1.0):
        s.c = cell
        s.G = collections.defaultdict(list)
        for o in objs:
            if o.kind == 'pour':
                continue
            x0, y0, x1, y1 = o.bb
            for i in range(int(math.floor(x0 / cell)), int(math.floor(x1 / cell)) + 1):
                for j in range(int(math.floor(y0 / cell)), int(math.floor(y1 / cell)) + 1):
                    s.G[(i, j)].append(o)

    def near(s, bb, m=0.5):
        out = {}
        c = s.c
        for i in range(int(math.floor((bb[0] - m) / c)), int(math.floor((bb[2] + m) / c)) + 1):
            for j in range(int(math.floor((bb[1] - m) / c)), int(math.floor((bb[3] + m) / c)) + 1):
                for o in s.G.get((i, j), ()):
                    out[id(o)] = o
        return list(out.values())
