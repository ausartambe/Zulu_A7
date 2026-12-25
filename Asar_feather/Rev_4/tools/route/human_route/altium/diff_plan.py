"""Whole-board copper diff, board model -> cleaned model, as one plan for tools/route/gloss/emit_bulk.py.

    python tools/route/gloss/diff_plan.py <board_model.json> <final_model.json> <out_plan.json>

Tracks are keyed by (net, layer, width, end points either way round) at 0.001 mm, vias by (net, x, y, hole, span).
The board holds some exact duplicates (two identical track objects): a key cannot tell copies apart, so a key whose
count drops is removed in full and re-added as many times as the final model keeps it. Output:
{remove: [...], remove_vias: [...], tracks: [...], vias: [...]} with multiplicities (a key listed k times = k board
objects).
"""
import collections
import json
import sys

STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']


def span(v):
    return v['span'] if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def tkey(t):
    a, b = (round(t['x1'], 3), round(t['y1'], 3)), (round(t['x2'], 3), round(t['y2'], 3))
    return (t['net'], t['layer'], round(t['w'], 3)) + tuple(sorted([a, b]))


def vkey(v):
    s = span(v)
    return (v['net'], round(v['x'], 3), round(v['y'], 3), round(v['hole'], 3), s[0], s[-1])


def main():
    A, B, out = sys.argv[1:4]
    M0, M1 = json.load(open(A)), json.load(open(B))
    plan = {'remove': [], 'remove_vias': [], 'tracks': [], 'vias': []}
    for kind, key, add_key, rem_key in (('t', tkey, 'tracks', 'remove'), ('v', vkey, 'vias', 'remove_vias')):
        src = M0['tracks'] if kind == 't' else M0['vias']
        dst = M1['tracks'] if kind == 't' else M1['vias']
        c0, c1 = collections.Counter(key(o) for o in src), collections.Counter(key(o) for o in dst)
        first0, first1 = {}, {}
        for o in src:
            first0.setdefault(key(o), o)
        for o in dst:
            first1.setdefault(key(o), o)
        for k in set(c0) | set(c1):
            b, f = c0[k], c1[k]
            if f >= b:
                plan[add_key] += [first1[k]] * (f - b)
            else:
                plan[rem_key] += [first0[k]] * b
                if f:
                    plan[add_key] += [first1[k]] * f
    for v in plan['vias'] + plan['remove_vias']:
        s = span(v)
        v['from'], v['to'] = s[0], s[-1]
    json.dump(plan, open(out, 'w'), indent=0)
    print('remove %d tracks, %d vias; add %d tracks, %d vias' % (len(plan['remove']), len(plan['remove_vias']),
                                                                len(plan['tracks']), len(plan['vias'])))


if __name__ == '__main__':
    main()
