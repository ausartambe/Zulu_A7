"""bgeo.py: shared helpers for the Rev 3 strategy-B routing (hand-first).

Exact checks for hand copper = tools/route/sync/prep/scripts/geo.py (TARGET router / route_conn / rev2 judge with the
SDRAM-D0..15 DQ nets in the SDRAM rule set), router EDGE 0.40, the prep KO pads (USB pair keepouts) when the model is
prep/after_rip.json, and the owner rule "no through via whose land overlaps an SMD pad".
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.dirname(HERE)
WORK = os.path.join(B, 'work')
TOOLS = os.path.abspath(os.path.join(B, '..', '..', '..'))
PREP = os.path.join(TOOLS, 'route', 'rev3', 'prep')
sys.path.insert(0, os.path.join(TOOLS, 'route', 'sync', 'prep', 'scripts'))
sys.path.insert(0, TOOLS)
import geo  # noqa: E402  (SDRAM-D0..15 patched into router.SDRAM)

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


def path(net, layer, w, pts):
    return [T(net, layer, w, a[0], a[1], b[0], b[1]) for a, b in zip(pts, pts[1:])]


def tk(t):
    a, b = (round(t['x1'], 4), round(t['y1'], 4)), (round(t['x2'], 4), round(t['y2'], 4))
    return (t['net'], t['layer'], round(t['w'], 4)) + tuple(sorted((a, b)))


def vk(v):
    sp = v['span'] if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]
    return (v['net'], round(v['x'], 4), round(v['y'], 4), sp[0], sp[-1])


def load(path_):
    M = json.load(open(path_))
    for v in M['vias']:
        v['span'] = list(v['span']) if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]
    return M


def load_model(path_=None, remove=None, add=None):
    M = load(path_ or os.path.join(PREP, 'after_rip.json'))
    if remove:
        rt = {tk(t) for t in remove.get('remove', [])}
        rv = {vk(v) for v in remove.get('remove_vias', [])}
        M['tracks'] = [t for t in M['tracks'] if tk(t) not in rt]
        M['vias'] = [v for v in M['vias'] if vk(v) not in rv]
    if add:
        M['tracks'] = M['tracks'] + [dict(t) for t in add.get('tracks', [])]
        M['vias'] = M['vias'] + [dict(v, span=(v['span'] if 'span' in v else
                                               STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]))
                                 for v in add.get('vias', [])]
    return M


def check(M, tracks, vias, skip_ko=False):
    """problems of the new objects against M + each other (clearance, hole-hole, hole-pad, edge 0.40, width,
    through-via-in-SMD-pad)"""
    idx = geo.Index()
    for p in M['pads']:
        if skip_ko and p.get('ref') == 'KO':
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
    out = []
    smd = [p for p in M['pads'] if not p['drill'] and p['layers'] and p.get('ref') != 'KO']
    for t in tracks:
        for pr in geo.problems('t', t, idx, M['board']):
            out.append(('T', J.desc('t', t), pr[0], pr[1], pr[2], pr[3], pr[4],
                        (J.desc(pr[4], pr[5]) if pr[5] is not None else '')))
    for v in vias:
        for pr in geo.problems('v', v, idx, M['board']):
            out.append(('V', J.desc('v', v), pr[0], pr[1], pr[2], pr[3], pr[4],
                        (J.desc(pr[4], pr[5]) if pr[5] is not None else '')))
        if v['span'][0] == TOP and v['span'][-1] == BOT:
            h = J.via_pad_hits(v, smd)
            if h:
                out.append(('V', J.desc('v', v), 'through-in-smd-pad', h))
    return out


def gaps(M, o, kind='t', layers=None, n=6, other_net_only=True):
    """the n nearest other-net objects to o (exact gap), per layer"""
    res = []
    ls = layers or ([o['layer']] if kind == 't' else o['span'])
    for l in ls:
        for k, lst in (('p', M['pads']), ('t', M['tracks']), ('v', M['vias'])):
            for q in lst:
                if other_net_only and q.get('net') and q['net'] == o['net']:
                    continue
                if k == 'p' and l not in J.pad_layers(q):
                    continue
                if k == 't' and q['layer'] != l:
                    continue
                if k == 'v' and l not in q['span']:
                    continue
                g = J.gap(kind, o, k, q)
                res.append((round(g, 4), l, J.desc(k, q)))
    res.sort()
    return res[:n]


def tlen(t):
    return math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1'])
