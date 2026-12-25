"""Floating-copper gate (2026-11-30, review2 gate audit item F).

Copper that touches no pad and no plane (a closed same-net loop, an orphan via stack, a track island left by a rip-up)
is invisible to the other gates: route_conn counts opens between pad islands, the leaf-pruning stub checks only remove
dead ENDS (a closed loop has none), and the dangling-end checks look for free track ends. Fabricated, such an island is
an antenna on the net's name only, and Altium flags none of it unless 'Un-Routed Net' / 'Net Antennae' happen to catch it.

route_conn.islands() returns only groups that hold a pad or reach the net's pour, so every track and via it does NOT
return is floating. This gate lists those groups (net, layers, objects, a point, and whether the group contains a closed
loop).

    python tools/float_gate.py <model.json> [base_model.json]

With a base model, only floating groups that are not already in the base fail (matched by their object coordinates);
without one, any floating group fails. Exit 1 on failure."""
import json
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import route_conn as C  # noqa: E402


def key_t(t):
    a, b = (round(t['x1'], 3), round(t['y1'], 3)), (round(t['x2'], 3), round(t['y2'], 3))
    return ('t', t['net'], t['layer']) + tuple(sorted((a, b)))


def key_v(v):
    return ('v', v['net'], round(v['x'], 3), round(v['y'], 3), tuple(v['span']))


def floating(M):
    """[(net, frozenset of object keys, n_tracks, n_vias, layers, point, has_loop)] of copper groups with no pad/plane"""
    I = C.islands(M)
    seen_t = {i for isl in I.values() for g in isl for i in g['tracks']}
    seen_v = {i for isl in I.values() for g in isl for i in g['vias']}
    free_t = [i for i in range(len(M['tracks'])) if i not in seen_t]
    free_v = [i for i in range(len(M['vias'])) if i not in seen_v]
    if not free_t and not free_v:
        return []
    # group the free objects of each net by contact (same rule as route_conn), via a pad-less sub-model
    by = defaultdict(lambda: {'pads': [], 'tracks': [], 'vias': [], 'planes': {}})
    for i in free_t:
        by[M['tracks'][i]['net']]['tracks'].append(M['tracks'][i])
    for i in free_v:
        by[M['vias'][i]['net']]['vias'].append(M['vias'][i])
    out = []
    for net, sub in by.items():
        nodes = [('t', t) for t in sub['tracks']] + [('v', v) for v in sub['vias']]
        parent = list(range(len(nodes)))

        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a

        edges = defaultdict(int)
        for a in range(len(nodes)):
            for b in range(a + 1, len(nodes)):
                if touch(nodes[a], nodes[b]):
                    ra, rb = find(a), find(b)
                    if ra == rb:
                        edges[ra] += 1               # an extra contact inside one group = a closed loop
                    else:
                        parent[ra] = rb
                        edges[rb] += edges.pop(ra, 0)
        groups = defaultdict(list)
        for j, n in enumerate(nodes):
            groups[find(j)].append(n)
        for root, g in groups.items():
            keys = frozenset(key_t(o) if k == 't' else key_v(o) for k, o in g)
            lay = sorted({o['layer'] for k, o in g if k == 't'} | {l for k, o in g if k == 'v' for l in o['span']})
            k0, o0 = g[0]
            pt = (round(o0['x1'], 3), round(o0['y1'], 3)) if k0 == 't' else (round(o0['x'], 3), round(o0['y'], 3))
            out.append((net, keys, sum(1 for k, _ in g if k == 't'), sum(1 for k, _ in g if k == 'v'), lay, pt,
                        edges.get(root, 0) > 0))
    return sorted(out, key=lambda r: (r[0], r[5]))


def touch(a, b):
    (ka, oa), (kb, ob) = a, b
    if ka == 'v' and kb == 't':
        (ka, oa), (kb, ob) = (kb, ob), (ka, oa)
    if ka == 't' and kb == 't':
        return oa['layer'] == ob['layer'] and C.seg_seg((oa['x1'], oa['y1'], oa['x2'], oa['y2']),
                                                        (ob['x1'], ob['y1'], ob['x2'], ob['y2'])) <= (oa['w'] + ob['w']) / 2 + C.EPS
    if ka == 't':
        return oa['layer'] in ob['span'] and \
            C.seg_dist(oa['x1'], oa['y1'], oa['x2'], oa['y2'], ob['x'], ob['y']) <= (oa['w'] + ob['size']) / 2 + C.EPS
    return bool(set(oa['span']) & set(ob['span'])) and \
        ((oa['x'] - ob['x']) ** 2 + (oa['y'] - ob['y']) ** 2) ** 0.5 <= (oa['size'] + ob['size']) / 2 + C.EPS


def main():
    M = json.load(open(sys.argv[1]))
    fl = floating(M)
    base = floating(json.load(open(sys.argv[2]))) if len(sys.argv) > 2 else None
    base_keys = {r[1] for r in base} if base is not None else set()
    new = [r for r in fl if r[1] not in base_keys]
    print('floating copper groups (no pad, no plane): %d%s' % (
        len(fl), '' if base is None else '; base %d; new %d' % (len(base), len(new))))
    for r in fl[:20]:
        print('  %s %-12s %d tracks %d vias on %s at (%.3f, %.3f)%s' % (
            'NEW ' if r in new and base is not None else '    ', r[0], r[2], r[3], '/'.join(r[4]), r[5][0], r[5][1],
            '  closed loop' if r[6] else ''))
    print('PASS' if not new else 'FAIL')
    return 1 if new else 0


if __name__ == '__main__':
    sys.exit(main())
