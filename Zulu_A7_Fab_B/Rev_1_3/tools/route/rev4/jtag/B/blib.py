"""blib.py -- planner B helpers (Fab B Rev 4 JTAG row, transplant strategy).  Read-only on the project.

Paths, model loading, plan application (compose_plan.apply), quick checks (opens, exact DRC vs CURRENT, dead copper,
through-via-over-SMD, hole-hole, keep-outs) used while building the plan; the official verdict is gate_jtag.py.
"""
import json
import math
import os
import sys
from collections import Counter

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
JTAG = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(JTAG, 'harness'))
import jtaglib as L  # noqa: E402

sys.path.insert(1, L.TOOLS)
import judge as J  # noqa: E402
import route_conn as C  # noqa: E402
import prune_stubs as PS  # noqa: E402
import compose_plan as CP  # noqa: E402
import router as R  # noqa: E402

STACK = L.STACK
BASE_MOVED = os.path.join(HERE, 'place', 'base_moved.json')
ROUTER_MODEL = os.path.join(HERE, 'place', 'model.json')
NP_MODEL = os.path.join(HERE, 'np', 'np_model.json')


def load(p):
    M = json.load(open(p))
    for v in M['vias']:
        v['span'] = L.span(v)
    return M


def tk(t):
    return L.tk(t)


def vk(v):
    return L.vk(v)


def plan_obj(t):
    return {k: t[k] for k in ('net', 'layer', 'w', 'x1', 'y1', 'x2', 'y2')}


def plan_via(v, as_span=False):
    s = L.span(v)
    if as_span:
        return {'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole'], 'span': list(s)}
    return {'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole'], 'from': s[0], 'to': s[-1]}


def apply(B, P):
    M = CP.apply(B, P)
    for v in M['vias']:
        v['span'] = L.span(v)
    return M


_DRC_CUR = {}


def drc_current():
    if 'v' not in _DRC_CUR:
        Bc = load(L.CURRENT)
        R.SDRAM |= set(L.sdram_nets(Bc)[0])
        _DRC_CUR['v'] = J.drc(Bc)
    return _DRC_CUR['v']


def through_over_smd(M):
    smd = [p for p in M['pads'] if not p['drill'] and p['layers']]
    out = []
    for v in M['vias']:
        if L.span(v) != STACK:
            continue
        for p in smd:
            if abs(p['x'] - v['x']) > 2.5 or abs(p['y'] - v['y']) > 2.5:
                continue
            r = v['size'] / 2
            if C.pad_round(p):
                d = math.hypot(v['x'] - p['x'], v['y'] - p['y']) - min(p['w'], p['h']) / 2
            else:
                d = math.hypot(max(abs(v['x'] - p['x']) - p['w'] / 2, 0), max(abs(v['y'] - p['y']) - p['h'] / 2, 0))
            if r - d > -0.001:
                out.append((J.desc('v', v), '%s-%s' % (p['ref'], p['pad']), round(r - d, 4)))
    return out


def hole_hole_new(M, new_vias):
    """new vias vs every hole sharing a layer (TH pad holes on every layer, any net)"""
    out = []
    holes = [('v', v) for v in M['vias']] + [('p', p) for p in M['pads'] if p['drill'] > 0]
    for v in new_vias:
        sv = set(L.span(v))
        for k, o in holes:
            if o is v or abs(o['x'] - v['x']) > 2 or abs(o['y'] - v['y']) > 2:
                continue
            if k == 'v' and abs(o['x'] - v['x']) < 1e-6 and abs(o['y'] - v['y']) < 1e-6:
                continue
            so = set(o['span']) if k == 'v' else set(STACK)
            if not so & sv:
                continue
            h = o['hole'] if k == 'v' else o['drill']
            g = math.hypot(o['x'] - v['x'], o['y'] - v['y']) - h / 2 - v['hole'] / 2
            if g < 0.24 - 1e-4:
                out.append((J.desc('v', v), J.desc(k, o), round(g, 4)))
    return out


def quick(B, P, label='', show=12):
    """quick numbers for a plan on base_moved"""
    M = apply(B, P)
    oc = C.open_count(C.islands(M))
    dt, dv, _, _ = PS.analyse(M)
    vr = J.drc(M)
    vc = drc_current()
    newd = sorted(s for k, s in vr.items() if k not in vc)
    tos = through_over_smd(M)
    print('%s: opens %d %s; dead %d/%d; drc_new %d; through-over-smd(incl tangent) %d' % (
        label, sum(oc.values()), dict(oc), len(dt), len(dv), len(newd), len(tos)))
    for s in newd[:show]:
        print('   DRC ' + s)
    for t in dt[:show]:
        print('   DEAD ' + J.desc('t', t))
    for v in dv[:show]:
        print('   DEAD ' + J.desc('v', v))
    for r in tos:
        if 'C11' in r[1] or 'C12' in r[1] or 'C13' in r[1] or 'R3' in r[1]:
            print('   TOS', r)
    return M, oc, (dt, dv), newd
