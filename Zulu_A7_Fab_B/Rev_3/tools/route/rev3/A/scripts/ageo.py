"""ageo.py: exact checks for hand-placed Rev 3 copper (strategy A). Same rules as tools/route/x3_3m/A/scripts/xgeo.py
(tools/route/sync/prep/scripts/geo.py: router clearance() with SDRAM-D0..15, hole-to-hole 0.24, EDGE 0.40, plus the
through-via-in-SMD-pad owner rule), pointed at tools/route/rev3/prep."""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
A = os.path.dirname(HERE)
PREP = os.path.join(os.path.dirname(A), 'prep')
TOOLS = os.path.abspath(os.path.join(A, '..', '..', '..'))
sys.path.insert(0, os.path.join(TOOLS, 'route', 'sync', 'prep', 'scripts'))
import geo  # noqa: E402  (SDRAM-D0..15 patched)
J, C, R = geo.J, geo.C, geo.R
R.EDGE = 0.40
STACK = R.STACK
TOP, L2, L3, L4, L5, BOT = STACK


def vias_of(kind, net, x, y):
    objs, occ, _ = R.VIAS[kind]
    return [{'net': net, 'x': round(x, 4), 'y': round(y, 4), 'size': s, 'hole': h, 'from': fr, 'to': to,
             'span': STACK[STACK.index(fr):STACK.index(to) + 1]} for fr, to, s, h in objs]


def T(net, layer, w, x1, y1, x2, y2):
    return {'net': net, 'layer': layer, 'w': w, 'x1': round(x1, 4), 'y1': round(y1, 4), 'x2': round(x2, 4),
            'y2': round(y2, 4)}


def tk(t):
    a, b = (round(t['x1'], 4), round(t['y1'], 4)), (round(t['x2'], 4), round(t['y2'], 4))
    return (t['net'], t['layer'], round(t['w'], 4)) + tuple(sorted((a, b)))


def vk(v):
    sp = v['span'] if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]
    return (v['net'], round(v['x'], 4), round(v['y'], 4), sp[0], sp[-1])


def load(path):
    M = json.load(open(path))
    for v in M['vias']:
        v['span'] = list(v['span']) if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]
    return M


def index(M, tracks=(), vias=(), skip_ko=False):
    idx = geo.Index()
    for p in M['pads']:
        if skip_ko and p['ref'] == 'KO':
            continue
        idx.add('p', p)
    for t in M['tracks']:
        idx.add('t', t)
    for v in M['vias']:
        idx.add('v', v)
    for t in tracks:
        idx.add('t', t, 'new')
    for v in vias:
        idx.add('v', v, 'new')
    return idx


def check(M, tracks, vias, skip=None):
    """problems of the new objects against M + each other (KO pads included unless skip says otherwise)"""
    idx = index(M, tracks, vias)
    out = []
    smd = [p for p in M['pads'] if not p['drill'] and p['layers'] and p['ref'] != 'KO']
    for t in tracks:
        for pr in geo.problems('t', t, idx, M['board'], skip=(lambda q, o=t: skip(o, q)) if skip else None):
            out.append(('T', J.desc('t', t), pr[0], pr[1], pr[2], pr[3], pr[4],
                        (J.desc(pr[4], pr[5]) if pr[5] is not None else '')))
    for v in vias:
        for pr in geo.problems('v', v, idx, M['board'], skip=(lambda q, o=v: skip(o, q)) if skip else None):
            out.append(('V', J.desc('v', v), pr[0], pr[1], pr[2], pr[3], pr[4],
                        (J.desc(pr[4], pr[5]) if pr[5] is not None else '')))
        if v['span'][0] == TOP and v['span'][-1] == BOT:
            h = J.via_pad_hits(v, smd)
            if h:
                out.append(('V', J.desc('v', v), 'through-in-smd-pad', h))
    return out


def slack(M, objs, idx=None, skip=None):
    """min (gap - clearance) of a group of new objects (one net) against M's other-net copper, and min hole-hole slack"""
    if idx is None:
        idx = index(M)
    best = 99.0
    hbest = 99.0
    for k, o in objs:
        net = o.get('net') or ''
        for l in geo.layers_of(k, o):
            for k2, q, tag in idx.near(k, o, l):
                if skip and skip(q):
                    continue
                n2 = q.get('net') or ''
                if net and n2 == net:
                    continue
                clr = max(R.clearance(net, l), R.clearance(n2, l))
                best = min(best, J.gap(k, o, k2, q) - clr)
        if k == 'v':
            for l in o['span']:
                for k2, q, tag in idx.near(k, o, l):
                    if k2 == 'v' and l in q['span']:
                        dd = math.hypot(q['x'] - o['x'], q['y'] - o['y'])
                        if dd > 1e-6:
                            hbest = min(hbest, dd - q['hole'] / 2 - o['hole'] / 2 - R.HOLE_HOLE)
                    elif k2 == 'p' and q['drill'] > 0 and not (q['net'] and q['net'] == o['net']):
                        hbest = min(hbest, math.hypot(q['x'] - o['x'], q['y'] - o['y']) - q['drill'] / 2 -
                                    o['hole'] / 2 - R.HOLE_HOLE)
    return best, hbest
