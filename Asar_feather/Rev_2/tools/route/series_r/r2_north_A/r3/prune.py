"""Remove dead copper left on the listed nets after routing: a track with an end that touches nothing of its net
(the kept U1-side fan-out pieces the router did not reuse) and a via stack that joins fewer than two layers.
Base copper is added to the plan's remove lists, plan copper is dropped from the plan.  Iterates to a fixpoint.

    python prune.py <model_parts.json> <plan_in.json> <plan_out.json> [--nets D0,...]   (default D0-D7, SDRAM-D0-7
                                                                                      and every net in the plan)
"""
import argparse
import json
import math
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
sys.path.insert(0, TOOLS)
sys.path.insert(0, HERE)
import route_conn as C  # noqa: E402
from gates import apply, span, STACK  # noqa: E402


def dead(M, net):
    T = [t for t in M['tracks'] if t['net'] == net]
    V = [v for v in M['vias'] if v['net'] == net]
    Pd = [p for p in M['pads'] if p['net'] == net]
    out_t, out_v = [], []
    for i, t in enumerate(T):
        for x, y in ((t['x1'], t['y1']), (t['x2'], t['y2'])):
            hit = any(j != i and u['layer'] == t['layer'] and
                      C.seg_dist(u['x1'], u['y1'], u['x2'], u['y2'], x, y) <= (u['w'] + t['w']) / 2 * 0.5 + 1e-3
                      for j, u in enumerate(T))
            hit = hit or any(t['layer'] in span(v) and math.hypot(v['x'] - x, v['y'] - y) <= v['size'] / 2 + 1e-3 for v in V)
            hit = hit or any((t['layer'] in p['layers'] or p['drill']) and C.pad_point(p, x, y) <= 1e-3 for p in Pd)
            if not hit:
                out_t.append(t)
                break
    stacks = defaultdict(list)
    for v in V:
        stacks[(round(v['x'], 3), round(v['y'], 3))].append(v)
    for (x, y), vs in stacks.items():
        layers = set()
        for v in vs:
            for l in span(v):
                if any(t['layer'] == l and C.seg_dist(t['x1'], t['y1'], t['x2'], t['y2'], x, y) <= v['size'] / 2 + t['w'] / 2
                       for t in T):
                    layers.add(l)
                if any(l in (p['layers'] or STACK) and C.pad_point(p, x, y) <= v['size'] / 2 for p in Pd):
                    layers.add(l)
        plane = {'GND': 'L2-GND', 'VCC3V3': 'L5-VCC3V3'}.get(net)
        if plane and any(plane in span(v) for v in vs):
            layers.add(plane)
        if len(layers) < 2:
            out_v += vs
    return out_t, out_v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('model')
    ap.add_argument('plan_in')
    ap.add_argument('plan_out')
    ap.add_argument('--nets', default='')
    a = ap.parse_args()
    M = json.load(open(a.model))
    P = json.load(open(a.plan_in))
    nets = set(n for n in a.nets.split(',') if n) or (
        {'D%d' % i for i in range(8)} | {'SDRAM-D%d' % i for i in range(8)} | {t['net'] for t in P['tracks']} |
        {v['net'] for v in P['vias']} | {t['net'] for t in P.get('remove', [])})
    P.setdefault('remove_vias', [])
    n_t = n_v = 0
    while True:
        Mx, _, _ = apply(M, P)
        changed = False
        for net in sorted(nets):
            dt, dv = dead(Mx, net)
            for t in dt:
                key = (t['net'], t['layer'], t['x1'], t['y1'], t['x2'], t['y2'])
                k2 = [i for i, u in enumerate(P['tracks']) if (u['net'], u['layer'], u['x1'], u['y1'], u['x2'], u['y2']) == key]
                if k2:
                    del P['tracks'][k2[0]]
                else:
                    P['remove'].append(dict(t))
                n_t += 1
                changed = True
            for v in dv:
                k2 = [i for i, u in enumerate(P['vias']) if u['net'] == v['net'] and abs(u['x'] - v['x']) < 1e-4 and
                      abs(u['y'] - v['y']) < 1e-4 and span(u) == span(v)]
                if k2:
                    del P['vias'][k2[0]]
                else:
                    P['remove_vias'].append(dict(net=v['net'], x=v['x'], y=v['y'], size=v['size'], hole=v['hole'],
                                                 **{'from': span(v)[0]}, to=span(v)[-1]))
                n_v += 1
                changed = True
            if changed:
                break
        if not changed:
            break
    json.dump(P, open(a.plan_out, 'w'), indent=0)
    print('pruned %d tracks, %d vias -> %s' % (n_t, n_v, a.plan_out))


if __name__ == '__main__':
    main()
