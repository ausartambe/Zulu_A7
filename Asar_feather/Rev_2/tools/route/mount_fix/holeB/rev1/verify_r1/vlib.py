# Rev 1 copy of the round-1 verifier script (holeB/verify/vlib.py), paths re-pointed to the Rev 1 board / model
# and to holeB/rev1/; logic unchanged. Generated 2026-12-02.
"""Shared loader for the verifier: the saved Rev 2 PcbDoc decoded with the study's independent decoders, with the
hole-B delta (parts.json + plan.json) applied in true pad shapes."""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
_MOUNT_CHECKER = _os.environ.get('MOUNT_CHECKER', '')   # the mount checker's folder (geom.py ...): session scratch, not in git
if not _MOUNT_CHECKER:
    raise SystemExit('set MOUNT_CHECKER to the folder of the mount checker (geom.py); it is not in the repository')
import sys, json, math, struct, copy
sys.path.insert(0, _MOUNT_CHECKER)
from geom import *
PCB = _ASAR + 'Rev_1/Asar_feather.PrjPcb/asar_feather.PcbDoc'
H = _ASAR + 'Rev_2/tools/route/mount_fix/'
LC = {'Top Layer': 1, 'L2-GND': 4, 'L3-SIG': 2, 'L4-SIG': 3, 'L5-VCC3V3': 5, 'Bottom Layer': 32}
SN = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
HOLE_B = (2.54, 20.32)


def xform_pt(p, P):
    """parts.json transform: rotate about from-centre by drot, then translate to the to-centre."""
    (ox, oy), (nx, ny) = P['origin_from'], P['origin_to']
    a = math.radians(P['to']['rot'] - P['from']['rot'])
    c, s = round(math.cos(a), 12), round(math.sin(a), 12)
    dx, dy = p[0] - ox, p[1] - oy
    return (nx + dx * c - dy * s, ny + dx * s + dy * c)


def _kw(o, drop):
    return {k: v for k, v in o.__dict__.items() if k not in drop}


def load_after(apply=True):
    b = board(PCB)
    objs = b['objs']
    if not apply:
        return b
    import os
    plan = json.load(open(os.environ.get('VPLAN', _ASAR + 'Rev_2/tools/route/mount_fix/holeB/rev1/plan.json')))
    parts = json.load(open(os.environ.get('VPARTS', _ASAR + 'Rev_2/tools/route/mount_fix/holeB/rev1/parts.json')))
    mv = {P['ref']: P for P in parts}
    out = []
    used_t = [0] * len(plan['remove'])
    used_v = [0] * len(plan['remove_vias'])
    for o in objs:
        if o.kind == 'track':
            hit = None
            for i, t in enumerate(plan['remove']):
                if LC[t['layer']] != o.layer or t['net'] != o.net or abs(t['w'] / 2 - o.r) > 1e-3:
                    continue
                e1 = abs(t['x1'] - o.a[0]) + abs(t['y1'] - o.a[1]) + abs(t['x2'] - o.b[0]) + abs(t['y2'] - o.b[1])
                e2 = abs(t['x1'] - o.b[0]) + abs(t['y1'] - o.b[1]) + abs(t['x2'] - o.a[0]) + abs(t['y2'] - o.a[1])
                if min(e1, e2) < 2e-3:
                    hit = i
            if hit is not None:
                used_t[hit] += 1
                continue
        if o.kind == 'via':
            hit = None
            for i, v in enumerate(plan['remove_vias']):
                sp = (LC[v['span'][0]], LC[v['span'][-1]])
                if v['net'] != o.net or abs(v['x'] - o.a[0]) > 2e-3 or abs(v['y'] - o.a[1]) > 2e-3:
                    continue
                if abs(v['size'] / 2 - o.r) > 1e-3 or sp != o.span:
                    continue
                hit = i
            if hit is not None:
                used_v[hit] += 1
                continue
        if o.kind == 'pad' and o.ref in mv:
            P = mv[o.ref]
            if isinstance(o, Cap):
                a = xform_pt(o.a, P)
                bb = xform_pt(o.b, P)
                n = Cap(a[0], a[1], bb[0], bb[1], o.r, **_kw(o, ('a', 'b', 'r', 'bb')))
            else:
                rings = [[xform_pt(p, P) for p in g] for g in o.rings]
                n = Poly(rings, o.r, **_kw(o, ('rings', 'r', 'bb', '_e', 'grid')))
            n.moved = True
            out.append(n)
            continue
        out.append(o)
    for i, v in enumerate(plan['remove_vias']):
        nl = SN.index(v['span'][-1]) - SN.index(v['span'][0]) + 1
        assert used_v[i] == nl, ('via removal matched %d of %d layers' % (used_v[i], nl), v)
    for i, t in enumerate(plan['remove']):
        assert used_t[i] == 1, ('track removal matched %d' % used_t[i], t)
    for t in plan['tracks']:
        out.append(Cap(t['x1'], t['y1'], t['x2'], t['y2'], t['w'] / 2, layer=LC[t['layer']], net=t['net'], kind='track',
                       new=True, desc='NEW track %s %s (%.3f,%.3f)-(%.3f,%.3f) w%.4f' % (
                           t['net'], t['layer'], t['x1'], t['y1'], t['x2'], t['y2'], t['w'])))
    for v in plan['vias']:
        a, z = sorted((SN.index(v['from']), SN.index(v['to'])))
        for L in SN[a:z + 1]:
            out.append(Cap(v['x'], v['y'], v['x'], v['y'], v['size'] / 2, layer=LC[L], net=v['net'], kind='via', new=True,
                           span=(LC[SN[a]], LC[SN[z]]), hole=v['hole'],
                           desc='NEW via %s (%.3f,%.3f) %.2f/%.2f %s-%s' % (
                               v['net'], v['x'], v['y'], v['size'], v['hole'], SN[a], SN[z])))
    b2 = dict(b)
    b2['objs'] = out
    pads2 = []
    for q in b['pads']:
        q = dict(q)
        if q['ref'] in mv:
            P = mv[q['ref']]
            q['x'], q['y'] = xform_pt((q['x'], q['y']), P)
            q['rot'] = (q['rot'] + P['to']['rot'] - P['from']['rot']) % 360
            q['moved'] = True
        pads2.append(q)
    b2['pads'] = pads2
    return b2
