"""Fab B Rev 2 copy (2026-11-28) of the Asar LED port check. Saved board == planned board?  python compare_saved.py <model_placed.json> <plan.json> <model_saved.json>
Multiset compare of pads (ref, pad, net, x, y, w, h, layers, drill), tracks (net, layer, w, ends either way) and vias
(net, x, y, size, hole, span) at 0.001 mm. Opens are judged by Altium's DRC (Un-Routed 0)."""
import collections
import json
import os
import sys


STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
r = lambda v: round(v + 0.0, 3)  # noqa: E731


def pk(p):
    return (p['ref'], p['pad'], p['net'], r(p['x']), r(p['y']), r(p['w']), r(p['h']), tuple(p['layers']), r(p['drill']))


def tk(t):
    a, b = (r(t['x1']), r(t['y1'])), (r(t['x2']), r(t['y2']))
    return (t['net'], t['layer'], r(t['w'])) + tuple(sorted([a, b]))


def vk(v):
    s = v.get('span') or STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]
    return (v['net'], r(v['x']), r(v['y']), r(v['size']), r(v['hole']), s[0], s[-1])


def main():
    A, P, S = (json.load(open(f)) for f in sys.argv[1:4])
    exp = {'pads': [pk(p) for p in A['pads']], 'tracks': [tk(t) for t in A['tracks'] + P['tracks']],
           'vias': [vk(v) for v in A['vias'] + P['vias']]}
    # Fab B: the plan also deletes copper (the ripped N$LD2A feed); take it out of the expectation, every one must exist
    for k, rem, key in (('tracks', P.get('remove', []), tk), ('vias', P.get('remove_vias', []), vk)):
        c = collections.Counter(exp[k])
        for r in rem:
            assert c[key(r)] > 0, ('plan removes copper the placed model does not have', r)
            c[key(r)] -= 1
        exp[k] = list(c.elements())
    got = {'pads': [pk(p) for p in S['pads']], 'tracks': [tk(t) for t in S['tracks']], 'vias': [vk(v) for v in S['vias']]}
    bad = 0
    for k in ('pads', 'tracks', 'vias'):
        e, g = collections.Counter(exp[k]), collections.Counter(got[k])
        miss, extra = e - g, g - e
        print('%-6s expected %d saved %d  missing %d  extra %d' % (k, sum(e.values()), sum(g.values()), sum(miss.values()), sum(extra.values())))
        for x in list(miss.elements())[:8]:
            print('   missing', x)
        for x in list(extra.elements())[:8]:
            print('   extra  ', x)
        bad += sum(miss.values()) + sum(extra.values())
    print('MATCH' if bad == 0 else 'DIFFER')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
