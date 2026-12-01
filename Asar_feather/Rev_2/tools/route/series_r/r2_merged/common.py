"""Shared helpers for r2_merged (round-2 merge: north none + r2_south_B; copied from r2_south_B)."""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SR = os.path.normpath(os.path.join(HERE, '..'))
TOOLS = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, TOOLS)
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
T = 'Top Layer'
W = 0.0762


def r3(v):
    return round(v, 4)


def tk(t):
    return (t['net'], t['layer'], frozenset([(round(t['x1'], 3), round(t['y1'], 3)), (round(t['x2'], 3), round(t['y2'], 3))]))


def vspan(v):
    return v.get('span') or STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def vk(v):
    sp = vspan(v)
    return (v['net'], round(v['x'], 3), round(v['y'], 3), sp[0], sp[-1])


def apply(M, plan):
    rm = {tk(t) for t in plan.get('remove', [])}
    M['tracks'] = [t for t in M['tracks'] if tk(t) not in rm]
    rv = {vk(v) for v in plan.get('remove_vias', [])}
    M['vias'] = [v for v in M['vias'] if vk(v) not in rv]
    M['tracks'] = M['tracks'] + [dict(t) for t in plan.get('tracks', [])]
    M['vias'] = M['vias'] + [dict(v, span=vspan(v)) for v in plan.get('vias', [])]
    return M


def diff_plan(M, F):
    """plan that turns model M into final F (tracks and vias)"""
    mk = {tk(t): t for t in M['tracks']}
    fk = {tk(t): t for t in F['tracks']}
    mv = {vk(v): v for v in M['vias']}
    fv = {vk(v): v for v in F['vias']}
    plan = {'remove': [mk[k] for k in mk if k not in fk],
            'remove_vias': [dict(mv[k], **{'from': vspan(mv[k])[0], 'to': vspan(mv[k])[-1]}) for k in mv if k not in fv],
            'tracks': [fk[k] for k in fk if k not in mk],
            'vias': []}
    for k in fv:
        if k not in mv:
            v = dict(fv[k]); sp = vspan(v)
            v['from'], v['to'] = sp[0], sp[-1]
            v.pop('span', None)
            plan['vias'].append(v)
    return plan


def trk(net, a, b, layer=T, w=W):
    return dict(net=net, layer=layer, w=w, x1=r3(a[0]), y1=r3(a[1]), x2=r3(b[0]), y2=r3(b[1]))


def path(net, pts, layer=T, w=W):
    return [trk(net, pts[i], pts[i + 1], layer, w) for i in range(len(pts) - 1)]


def load(p):
    return json.load(open(p))


def save(o, p, indent=None):
    json.dump(o, open(p, 'w'), indent=indent)
