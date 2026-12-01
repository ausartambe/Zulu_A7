"""Dead-copper prune for router output: on the given nets, repeatedly drop a NEW track with a free end (an end that
touches no same-net pad, via or other track on its layer) and a NEW via stack (all vias at one point of one net) that
touches fewer than two same-net objects besides itself (pads count double: a stack in a pad that only serves the pad
is dead too unless something else uses it).
    python prune.py model.json plan.json out.json NET1,NET2,...
Only plan copper is pruned; the model's own copper is never touched."""
import json
import math
import os
import sys

TOOLS = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
sys.path.insert(0, TOOLS)
import route_conn as C  # noqa: E402

STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
E = 1e-3


def span(v):
    return v.get('span') or STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def main():
    M = json.load(open(sys.argv[1]))
    P = json.load(open(sys.argv[2]))
    nets = set(sys.argv[4].split(','))
    T = [dict(t, _new=False) for t in M['tracks'] if t['net'] in nets] + [dict(t, _new=True, _i=i) for i, t in enumerate(P['tracks']) if t['net'] in nets]
    V = [dict(v, _new=False, span=span(v)) for v in M['vias'] if v['net'] in nets] + \
        [dict(v, _new=True, _i=i, span=span(v)) for i, v in enumerate(P['vias']) if v['net'] in nets]
    pads = [p for p in M['pads'] if p['net'] in nets]
    dropped_t, dropped_v = set(), set()

    def pad_on(p, layer):
        return layer in (p['layers'] or (STACK if p['drill'] else []))

    changed = True
    while changed:
        changed = False
        live_t = [t for t in T if not (t['_new'] and t['_i'] in dropped_t)]
        live_v = [v for v in V if not (v['_new'] and v['_i'] in dropped_v)]
        for t in live_t:
            if not t['_new']:
                continue
            for (x, y) in ((t['x1'], t['y1']), (t['x2'], t['y2'])):
                ok = any(p['net'] == t['net'] and pad_on(p, t['layer']) and C.pad_point(p, x, y) <= t['w'] / 2 + E for p in pads) or \
                    any(v['net'] == t['net'] and t['layer'] in v['span'] and math.hypot(v['x'] - x, v['y'] - y) <= v['size'] / 2 + E for v in live_v) or \
                    any(u is not t and u['net'] == t['net'] and u['layer'] == t['layer'] and
                        C.seg_dist(u['x1'], u['y1'], u['x2'], u['y2'], x, y) <= (u['w'] + t['w']) / 2 * 0.5 + E for u in live_t)
                if not ok:
                    dropped_t.add(t['_i'])
                    changed = True
                    break
        if changed:
            continue
        pts = {}
        for v in live_v:
            pts.setdefault((v['net'], round(v['x'], 3), round(v['y'], 3)), []).append(v)
        for (net, x, y), st in pts.items():
            if not any(v['_new'] for v in st):
                continue
            layers = set(l for v in st for l in v['span'])
            n = 0
            for p in pads:
                if p['net'] == net and any(pad_on(p, l) for l in layers) and C.pad_point(p, x, y) <= 0.15:
                    n += 1
            for t in live_t:
                if t['net'] == net and t['layer'] in layers and C.seg_dist(t['x1'], t['y1'], t['x2'], t['y2'], x, y) <= max(v['size'] for v in st) / 2 + t['w'] / 2:
                    n += 1
            for v in live_v:
                if v['net'] == net and v not in st and set(v['span']) & layers and math.hypot(v['x'] - x, v['y'] - y) < (v['size'] + st[0]['size']) / 2:
                    n += 1
            if n < 2:
                for v in st:
                    if v['_new']:
                        dropped_v.add(v['_i'])
                changed = True
    out = dict(P)
    out['tracks'] = [t for i, t in enumerate(P['tracks']) if not (t['net'] in nets and i in dropped_t)]
    out['vias'] = [v for i, v in enumerate(P['vias']) if not (v['net'] in nets and i in dropped_v)]
    json.dump(out, open(sys.argv[3], 'w'), indent=0)
    print('pruned %d tracks, %d vias' % (len(dropped_t), len(dropped_v)))


if __name__ == '__main__':
    main()
