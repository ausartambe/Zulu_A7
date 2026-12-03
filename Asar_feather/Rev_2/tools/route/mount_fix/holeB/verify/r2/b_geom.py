"""Check 2 (geometry), own code, on my own placed model (a_apply.py output) for Rev 2 and Rev 1:
  K  Level-1 keep-out: outer copper (pads, via lands, tracks) and r from hole B, Top and Bottom (r >= 2.50, prefer 2.60)
  N  NPTH: every copper object on every layer >= 0.25 from every NPTH wall (whole board, base vs after)
  C  clearance of changed copper (new tracks / vias, moved pads) to every other-net object on every layer
     (Rules6: 0.0762 default; SDRAM classes on L3/L4 0.1, SDRAM-CLK on L3/L4 0.2); same-net overlaps listed
  W  whole-board different-net clearance, base vs after (new violations only)
  E  board-edge distance of changed copper (no outline-clearance rule in Rules6; compare with the board's own minimum)
  P  pour necks on L2 / L5 around the new other-net vias (repour antipads: thru via 0.175, else 0.0762)
"""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
import collections
import math
import sys

from g import HOLES, HOLE_B, REV, SH, STACK, Grid, S, dist, jl, key_t, key_v, pt_dist, shapes, track_shape, via_shapes, pad_shapes

HERE = _ASAR + 'Rev_2/tools/route/mount_fix/holeB/verify/r2'
SDRAM = set()
cls = {}
for line in open(HERE + '/classes.txt'):
    name, rest = line.split(' ', 1)
    cls[name] = eval(rest.split(' ', 1)[1])
for k in ('SDRAM_DATA', 'SDRAM_ADDR', 'SDRAM_CTRL'):
    SDRAM |= set(cls[k])


def rule(a, b, L):
    g = 0.0762
    for o in (a, b):
        if L in ('L3-SIG', 'L4-SIG'):
            if o.net == 'SDRAM-CLK':
                g = max(g, 0.2)
            elif o.net in SDRAM:
                g = max(g, 0.1)
    return g


def outline_dist(x, y):
    """distance from a point inside the board to the outline (rect 50.8 x 22.86, r 2.54 corners at the holes)."""
    for hx, hy in HOLES:
        if (x < 2.54 or x > 48.26) and (y < 2.54 or y > 20.32):
            if abs(x - hx) <= 2.54 + 1e-9 and abs(y - hy) <= 2.54 + 1e-9:
                return 2.54 - math.hypot(x - hx, y - hy)
    return min(x, 50.8 - x, y, 22.86 - y)


def obj_edge(o):
    """min distance of an object's copper to the outline (sampled along segments / polygon edges)."""
    best = 9
    for a, b in o.edges():
        n = max(2, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 0.01))
        for i in range(n + 1):
            x, y = a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n
            best = min(best, outline_dist(x, y))
    return best - o.r


rev = int(sys.argv[1]) if len(sys.argv) > 1 else 2
R = REV[rev]
B = jl(R['base'])
A = jl('%s/placed_rev%d.json' % (HERE, rev))
plan = jl(R['d'] + '/plan.json')
parts = jl(R['d'] + '/parts.json')
moved = {p['ref'] for p in parts}
print('=' * 20, 'Rev', rev)

SA, SB = shapes(A), shapes(B)
bt = collections.Counter(key_t(t) for t in B['tracks'])
bv = collections.Counter(key_v(v) for v in B['vias'])
new_t = [t for t in A['tracks'] if bt[key_t(t)] == 0]
new_v = [v for v in A['vias'] if bv[key_v(v)] == 0]
assert len(new_t) == len(plan['tracks']) and len(new_v) == len(plan['vias']), (len(new_t), len(new_v))
changed = []
for t in new_t:
    s = track_shape(t); s.meta['desc'] = 'NEW ' + s.desc; changed.append(s)
for v in new_v:
    for s in via_shapes(v):
        s.meta['desc'] = 'NEW ' + s.desc; changed.append(s)
for p in A['pads']:
    if p['ref'] in moved:
        for s in pad_shapes(p):
            s.meta['desc'] = 'MOVED ' + s.desc; changed.append(s)
chg_ids = set()
for s in changed:
    chg_ids.add((s.kind if hasattr(s, 'kind') else '', s.desc.replace('NEW ', '').replace('MOVED ', ''), s.layer))

# ---------------------------------------------------------------- K
print('\n== K: keep-out at hole B (2.54, 20.32): outer copper, edge distance from the centre')
H = S([HOLE_B], 0.0)
for M, SS, tag in ((B, SB, 'base'), (A, SA, 'after')):
    for L in ('Top Layer', 'Bottom Layer'):
        near = sorted((round(dist(H, s), 4), s.desc) for s in SS if s.layer == L and s.desc[:6] != 'pad X2' and math.hypot((s.bb[0] + s.bb[2]) / 2 - HOLE_B[0], (s.bb[1] + s.bb[3]) / 2 - HOLE_B[1]) < 6)
        inside = [n for n in near if n[0] < 2.50]
        print(' %-5s %-6s min %s | inside 2.50: %d | inside 2.60: %s' % (tag, SH[L], near[0], len(inside), [n for n in near if n[0] < 2.60]))
        if tag == 'after':
            for n in near[:6]:
                print('        ', n)
print(' inner layers, after, nearest per layer (edge from centre; wall at 1.25, pours keep 1.65):')
for L in STACK[1:5]:
    near = sorted((round(dist(H, s), 4), s.desc) for s in SA if s.layer == L and s.desc[:6] != 'pad X2' and abs(s.bb[0] - HOLE_B[0]) < 6 and abs(s.bb[1] - HOLE_B[1]) < 6)
    newn = sorted((round(dist(H, s), 4), s.desc) for s in changed if s.layer == L)
    print('   %s nearest %s | nearest changed %s' % (SH[L], near[:1], newn[:1]))

# ---------------------------------------------------------------- N
print('\n== N: NPTH walls (all copper, every layer, whole board) >= 0.25')
npth = [(p['x'], p['y'], p['drill'] / 2, '%s-%s' % (p['ref'], p['pad'])) for p in A['pads'] if p['drill'] > 0 and not p['plated']]
print(' NPTH holes:', npth)
for SS, tag in ((SB, 'base'), (SA, 'after')):
    worst = []
    for (hx, hy, hr, nm) in npth:
        Hh = S([(hx, hy)], hr)
        for s in SS:
            if s.desc.startswith('pad ' + nm.split('-')[0] + '-' + nm.split('-')[1] + ' '):
                continue
            if abs(s.bb[0] - hx) > 6 and abs(s.bb[2] - hx) > 6:
                continue
            d = dist(Hh, s)
            if d < 0.5:
                worst.append((round(d, 4), nm, s.desc))
    worst.sort()
    print(' %-5s min %s ; < 0.25: %s' % (tag, worst[:2], [w for w in worst if w[0] < 0.25]))

# ---------------------------------------------------------------- C
print('\n== C: changed copper vs every other object on the same layer')
G = Grid(SA, 0.5)
fails, tight, same = [], [], []
seen = set()
for c in changed:
    for o in G.near(c, 0.6):
        if o is c or o.layer != c.layer:
            continue
        if o.desc == c.desc.replace('NEW ', '').replace('MOVED ', ''):
            if o.kind == c.kind and (o.kind != 'pad' or o.o is c.o) and (o.kind != 'track' or o.o is c.o) and (o.kind != 'via' or o.o is c.o):
                continue
        d = dist(c, o)
        k = tuple(sorted([c.desc, o.desc])) + (c.layer,)
        if k in seen:
            continue
        seen.add(k)
        if o.net != c.net or not c.net:
            g = rule(c, o, c.layer)
            if not c.net and not o.net and c.kind == 'pad' and o.kind == 'pad' and getattr(c, 'ref', 1) == getattr(o, 'ref', 2):
                continue
            if d < g - 1e-6:
                fails.append((round(d, 4), g, SH[c.layer], c.desc, o.desc))
            elif d < 0.15:
                tight.append((round(d, 4), SH[c.layer], c.desc, o.desc))
        else:
            if d < 0 and c.kind == 'pad' and o.kind == 'pad' and getattr(c, 'ref', None) != getattr(o, 'ref', None):
                same.append((round(d, 4), SH[c.layer], c.desc, o.desc))
print(' FAILS (< rule):', len(fails))
for f in sorted(fails):
    print('   ', f)
print(' tight (< 0.15):')
for f in sorted(tight):
    print('   ', f)
print(' same-net pad-pad overlaps between different parts:', same)

# ---------------------------------------------------------------- W
print('\n== W: whole board, different-net clearance, base vs after')


def viol(SS):
    G = Grid(SS, 0.5)
    out = set()
    for a in SS:
        for b in G.near(a, 0.25):
            if id(b) <= id(a) or a.layer != b.layer or a.net == b.net:
                continue
            if not a.net and not b.net and getattr(a, 'ref', 1) == getattr(b, 'ref', 2):
                continue
            g = rule(a, b, a.layer)
            d = dist(a, b)
            if d < g - 1e-6:
                out.add((round(d, 4), g, SH[a.layer]) + tuple(sorted([a.desc, b.desc])))
    return out


vb, va = viol(SB), viol(SA)
print(' base %d, after %d; new in after: %s; gone: %s' % (len(vb), len(va), sorted(va - vb), sorted(vb - va)[:10]))

# ---------------------------------------------------------------- E
print('\n== E: board edge (no BoardOutlineClearance rule in Rules6)')
bmin = sorted((round(obj_edge(s), 4), s.desc) for s in SB if s.kind in ('track', 'via', 'pad') and s.desc[:6] != 'pad X2' and min(s.bb[0], s.bb[1], 50.8 - s.bb[2], 22.86 - s.bb[3]) < 1.2)
print(' board minimum (base), smallest 6 objects:', bmin[:6])
amin = sorted((round(obj_edge(s), 4), s.desc) for s in changed if min(s.bb[0], s.bb[1], 50.8 - s.bb[2], 22.86 - s.bb[3]) < 3)
print(' changed copper nearest the edge:', amin[:8])

# ---------------------------------------------------------------- P
print('\n== P: L2 / L5 pour necks next to new copper of other nets (antipad: thru via 0.175, other 0.0762)')
planes = A['planes']
for L, pn in planes.items():
    obst = []
    for s in SA:
        if s.layer != L or s.net == pn:
            continue
        o = s.o if hasattr(s, 'o') else None
        thru = s.kind == 'via' and o['span'][0] == 'Top Layer' and o['span'][-1] == 'Bottom Layer'
        obst.append((s, 0.175 if thru else 0.0762))
    newo = [(s, c) for s, c in obst if s.desc.startswith('NEW') or any(s.o is x.o for x in changed if x.layer == L)]
    res = []
    for s, c in newo:
        for t, c2 in obst:
            if t is s or (hasattr(t, 'o') and t.o is s.o):
                continue
            if abs(s.bb[0] - t.bb[0]) > 1.5 or abs(s.bb[1] - t.bb[1]) > 1.5:
                continue
            neck = dist(s, t) - c - c2
            if neck < 0.25:
                res.append((round(neck, 4), s.desc, t.desc))
    # edge of the pour (outline pulled back 0.25 from the board edge) next to new vias
    for s, c in newo:
        e = obj_edge(s) - 0.25 - c
        if e < 0.25:
            res.append((round(e, 4), s.desc, 'pour outline (edge - 0.25)'))
    print(' %s (%s): necks < 0.25 (negative = antipads merge):' % (SH[L], pn))
    for r in sorted(set(res)):
        print('    ', r)
    # new same-net vias of the plane net: inside the pour?
    for v in new_v:
        if v['net'] == pn and L in v['span']:
            print('    plane-net via', v['net'], v['x'], v['y'], v['span'][0], v['span'][-1], 'edge distance', round(obj_edge(S([(v['x'], v['y'])], v['size'] / 2)), 4))
