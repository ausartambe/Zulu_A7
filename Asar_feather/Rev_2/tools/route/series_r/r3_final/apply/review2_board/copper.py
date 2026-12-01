"""Saved copper vs model_placed.json and the plan; saved-vs-backup copper delta vs plan.json; writes model_saved.json
(route_model format with true pad shapes) for vip_check."""
import collections
import json
import math
import pickle

import rd

R3 = '../../'
S, B = pickle.load(open('boards.pkl', 'rb'))
M = json.load(open(R3 + 'model_placed.json'))
P = json.load(open(R3 + 'plan.json'))
COPPER = set(rd.STACK)
Q = 3   # 0.001 mm


def r(v):
    return round(v, Q)


def tk(net, layer, w, x1, y1, x2, y2):
    a, b = (r(x1), r(y1)), (r(x2), r(y2))
    return (net, layer, r(w)) + tuple(sorted([a, b]))


def vk(net, x, y, size, hole, span):
    return (net, r(x), r(y), r(size), r(hole), tuple(span))


def span_of(v):
    if v.get('span'):
        return v['span']
    return rd.STACK[rd.STACK.index(v['from']):rd.STACK.index(v['to']) + 1]


def board_tracks(X):
    return [t for t in X['tracks'] if t['layer'] in COPPER and t['comp'] is None]


def comp_copper(X):
    return [t for t in X['tracks'] if t['layer'] in COPPER and t['comp'] is not None]


def _flat(k):
    for v in k:
        if isinstance(v, tuple):
            yield from _flat(v)
        else:
            yield v


def report(name, a, b):
    ca, cb = collections.Counter(a), collections.Counter(b)
    x, y = ca - cb, cb - ca
    # pair leftovers that agree within 0.002 mm (rounding at the 0.0005 boundary)
    xs, ys = list(x.elements()), list(y.elements())
    def num(k):
        return [v for v in _flat(k) if isinstance(v, float)]
    def lab(k):
        return [v for v in _flat(k) if not isinstance(v, float)]
    used = set()
    keep = []
    for a in xs:
        hit = None
        for j, b in enumerate(ys):
            if j in used or lab(a) != lab(b):
                continue
            na, nb = num(a), num(b)
            if len(na) == len(nb) and max([abs(p - q) for p, q in zip(na, nb)] + [0]) <= 0.002:
                hit = j
                break
        if hit is None:
            keep.append(a)
        else:
            used.add(hit)
    x = collections.Counter(keep)
    y = collections.Counter(b for j, b in enumerate(ys) if j not in used)
    print('%-44s saved-side %5d other %5d  only-saved %d only-other %d' % (name, len(a), len(b), sum(x.values()), sum(y.values())))
    for k in list(x.elements())[:6]:
        print('   only saved:', k)
    for k in list(y.elements())[:6]:
        print('   only other:', k)
    return x, y


def main():
    print('copper tracks owned by components (saved/backup):', len(comp_copper(S)), len(comp_copper(B)))
    print('copper arcs saved/backup:', sum(1 for a in S['arcs'] if a['layer'] in COPPER), sum(1 for a in B['arcs'] if a['layer'] in COPPER))
    print('copper fills:', sum(1 for f in S['fills'] if f['layer'] in COPPER))
    print('free copper regions (non-pour) saved:', sum(1 for st in S['regions'].values() for g in st if g['layer'] in COPPER and g['poly'] == 65535))
    st = [tk(t['net'], t['layer'], t['w'], t['x1'], t['y1'], t['x2'], t['y2']) for t in board_tracks(S)]
    sv = [vk(v['net'], v['x'], v['y'], v['size'], v['hole'], v['span']) for v in S['vias']]
    bt = [tk(t['net'], t['layer'], t['w'], t['x1'], t['y1'], t['x2'], t['y2']) for t in board_tracks(B)]
    bv = [vk(v['net'], v['x'], v['y'], v['size'], v['hole'], v['span']) for v in B['vias']]
    mt = [tk(t['net'], t['layer'], t['w'], t['x1'], t['y1'], t['x2'], t['y2']) for t in M['tracks']]
    mv = [vk(v['net'], v['x'], v['y'], v['size'], v['hole'], span_of(v)) for v in M['vias']]
    report('tracks saved vs model_placed', st, mt)
    report('vias saved vs model_placed', sv, mv)
    # pads vs model (centre + net + layers + drill)
    def lay(p):
        if p['layer'] == 'Multi':
            return tuple(rd.STACK)
        return (p['layer'],)
    sp = [(p['ref'], p['pad'], p['net'] or '', r(p['x']), r(p['y'])) for p in S['pads'] if p['layer'] in COPPER or p['layer'] == 'Multi']
    mp = [(p['ref'], p['pad'], p['net'] or '', r(p['x']), r(p['y'])) for p in M['pads']]
    report('pads (ref,pad,net,x,y) saved vs model_placed', sp, mp)
    # delta vs plan
    add_t, rem_t = collections.Counter(st) - collections.Counter(bt), collections.Counter(bt) - collections.Counter(st)
    add_v, rem_v = collections.Counter(sv) - collections.Counter(bv), collections.Counter(bv) - collections.Counter(sv)
    pt = [tk(t['net'], t['layer'], t['w'], t['x1'], t['y1'], t['x2'], t['y2']) for t in P['tracks']]
    pr = [tk(t['net'], t['layer'], t['w'], t['x1'], t['y1'], t['x2'], t['y2']) for t in P['remove']]
    pv = [vk(v['net'], v['x'], v['y'], v['size'], v['hole'], span_of(v)) for v in P['vias']]
    prv = [vk(v['net'], v['x'], v['y'], v['size'], v['hole'], span_of(v)) for v in P['remove_vias']]
    # removed tracks are on old nets (D0..15) as in the backup; plan 'remove' uses backup nets
    report('delta: added tracks vs plan.tracks', list(add_t.elements()), pt)
    report('delta: removed tracks vs plan.remove', list(rem_t.elements()), pr)
    report('delta: added vias vs plan.vias', list(add_v.elements()), pv)
    report('delta: removed vias vs plan.remove_vias', list(rem_v.elements()), prv)
    # model_saved.json in route_model format with true pad shapes
    pads = []
    for p in S['pads']:
        if p['layer'] == 'Multi':
            layers = list(rd.STACK)
        elif p['layer'] in COPPER:
            layers = [p['layer']]
        else:
            continue
        sx, sy = p['top']
        c, s = abs(math.cos(math.radians(p['rot']))), abs(math.sin(math.radians(p['rot'])))
        shape = 'circle' if p['shapes'][0] == 1 else 'rect'
        if p['ref'] in ('U1', 'U3') and p['layer'] != 'Multi':
            shape = 'circle'
        pads.append(dict(ref=p['ref'], pad=p['pad'], net=p['net'], x=p['x'], y=p['y'], shape=shape,
                         w=sx * c + sy * s, h=sx * s + sy * c, layers=layers, drill=p['hole'],
                         plated=bool(p['plated'])))
    tracks = [dict(net=t['net'], layer=t['layer'], w=t['w'], x1=t['x1'], y1=t['y1'], x2=t['x2'], y2=t['y2'])
              for t in S['tracks'] if t['layer'] in COPPER]
    vias = [dict(net=v['net'], x=v['x'], y=v['y'], size=v['size'], hole=v['hole'], span=v['span']) for v in S['vias']]
    json.dump(dict(board={'w': 50.8, 'h': 22.86}, planes={'L2-GND': 'GND', 'L5-VCC3V3': 'VCC3V3'}, pads=pads,
                   tracks=tracks, vias=vias), open('model_saved.json', 'w'))
    print('pad shapes (top shape byte) by ref R119-R134:',
          collections.Counter((p['shapes'], tuple(p.get('alt_shape', [])[:1]), tuple(p.get('corner', [])[:1]))
                              for p in S['pads'] if p['ref'] and p['ref'][1:].isdigit() and 119 <= int(p['ref'][1:]) <= 134 and p['ref'][0] == 'R'))


if __name__ == '__main__':
    main()
