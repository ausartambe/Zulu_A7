"""Verifier step 2: whole-board copper on base and placed (my own rebuild, my_placed.json).
  * connectivity (union-find; planes L2-GND / L5-VCC3V3 join their net's objects on that layer): opens, shorts,
    floating groups, dangling track ends (NetAntennae tolerance 0 in Rules6)
  * clearance, every layer, every different-net pair, with the Rules6 gaps: generic 0.0762, SDRAM nets on L3/L4 0.1016,
    SDRAM-CLK on L3/L4 0.2, NPTH 0.25 (copper) -- new or tighter pairs vs base are the finding
  * hole-to-hole 0.24 (Rules6), new pairs
  * changed objects: nearest other-net neighbours per layer; board-edge distance
"""
import collections
import json
import math
import os
import sys

from vgeom import STACK, Grid, dist, objects, point_dist, bbox, pseg

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.dirname(HERE)
base = json.load(open(os.path.join(D, '..', 'model_base.json')))
placed = json.load(open(os.path.join(HERE, 'my_placed.json')))
plan = json.load(open(os.path.join(D, 'plan.json')))
parts = json.load(open(os.path.join(D, 'parts.json')))
MOVED = {p['ref'] for p in parts}
SDRAM = set('CAS# RAS# WE# CKE LDQM UDQM SDRAM-CS# SDRAM-CLK'.split()) | {'D%d' % i for i in range(16)} | \
    {'SDRAM-D%d' % i for i in range(16)} | {'A%d' % i for i in range(13)} | {'BS0', 'BS1'}
HOLES = [(2.54, 2.54), (2.54, 20.32), (48.26, 2.54), (48.26, 20.32)]


def need(a, b, layer):
    g = 0.0762
    if layer in ('L3-SIG', 'L4-SIG'):
        if a['net'] in SDRAM or b['net'] in SDRAM:
            g = 0.1016
        if a['net'] == 'SDRAM-CLK' or b['net'] == 'SDRAM-CLK':
            g = 0.2
    return g


def analyse(M, tag):
    O = objects(M)
    G = Grid(O)
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    viol = {}
    for k, o in enumerate(O):
        find(o['id'])
        if (o['layer'], o['net']) in (('L2-GND', 'GND'), ('L5-VCC3V3', 'VCC3V3')):
            union(o['id'], ('plane', o['layer']))
        for j in G.near(o['layer'], bbox(o['shape']), 0.25):
            if j <= k:
                continue
            q = O[j]
            if q['id'] == o['id']:
                continue
            d = dist(o['shape'], q['shape'])
            same = o['net'] == q['net'] and o['net'] != ''
            if same:
                if d <= 1e-6:
                    union(o['id'], q['id'])
            else:
                g = need(o, q, o['layer'])
                if d < g - 1e-6:
                    key = tuple(sorted([o['desc'], q['desc']]))
                    viol[key] = (round(d, 4), g)
    # opens
    pads_by_net = collections.defaultdict(set)
    for i, p in enumerate(M['pads']):
        if p['net'] and p['layers']:
            pads_by_net[p['net']].add(find(('pad', i)))
    planes = {'GND': find(('plane', 'L2-GND')), 'VCC3V3': find(('plane', 'L5-VCC3V3'))}
    opens = {n: len(r) - 1 for n, r in pads_by_net.items() if len(r) > 1}
    # floating groups (no pad, no plane)
    roots_with_anchor = set()
    for i, p in enumerate(M['pads']):
        if p['layers']:
            roots_with_anchor.add(find(('pad', i)))
    roots_with_anchor |= set(planes.values())
    floating = collections.defaultdict(list)
    for o in O:
        r = find(o['id'])
        if r not in roots_with_anchor:
            floating[r].append(o['desc'])
    # dangling track ends
    dang = []
    for k, o in enumerate(O):
        if o['kind'] != 'track':
            continue
        S = o['shape']
        for ex, ey in ((S[1], S[2]), (S[3], S[4])):
            ok = False
            for j in G.near(o['layer'], (ex, ey, ex, ey), 0.6):
                q = O[j]
                if j == k or q['net'] != o['net']:
                    continue
                if point_dist(ex, ey, q['shape']) <= 1e-4:
                    ok = True
                    break
            if not ok:
                dang.append('%s end (%.4f,%.4f)' % (o['desc'], ex, ey))
    # NPTH distances (copper object to hole edge, r 1.25)
    npth = []
    for o in O:
        for hx, hy in HOLES:
            S = o['shape']
            b = bbox(S)
            if b[0] > hx + 2 or b[2] < hx - 2 or b[1] > hy + 2 or b[3] < hy - 2:
                continue
            d = point_dist(hx, hy, S) - 1.25
            if d < 0.25:
                npth.append((round(d, 4), o['desc']))
    return dict(O=O, viol=viol, opens=opens, floating=dict(floating), dang=dang, npth=npth, find=find, planes=planes)


A = analyse(base, 'base')
B = analyse(placed, 'placed')
fails = []
print('== 2a connectivity')
for tag, R in (('base', A), ('placed', B)):
    print('  %-6s opens %d on %d nets %s; floating groups %d; dangling track ends %d; clearance pairs under rule %d; NPTH < 0.25: %d' % (
        tag, sum(R['opens'].values()), len(R['opens']), sorted(R['opens'].items())[:8], len(R['floating']), len(R['dang']),
        len(R['viol']), len(R['npth'])))
new_open = {n: v for n, v in B['opens'].items() if v > A['opens'].get(n, 0)}
new_dang = sorted(set(B['dang']) - set(A['dang']))
gone_dang = sorted(set(A['dang']) - set(B['dang']))
print('  new opens:', new_open or 'none')
print('  new floating groups:', [v for k, v in B['floating'].items()][:5] if len(B['floating']) > len(A['floating']) else 'none')
print('  dangling ends only in placed:', new_dang or 'none')
print('  dangling ends only in base  :', gone_dang or 'none')
if new_open or new_dang or len(B['floating']) > len(A['floating']):
    fails.append('connectivity')
print('== 2b clearance (Rules6 gaps), placed vs base')
newv = {k: v for k, v in B['viol'].items() if k not in A['viol'] or v[0] < A['viol'][k][0] - 1e-6}
for k, v in sorted(newv.items(), key=lambda kv: kv[1][0]):
    print('  NEW %.4f (need %.4f)  %s  |  %s' % (v[0], v[1], k[0], k[1]))
print('  new/tighter violations: %d; base-only pairs that went away: %d' % (len(newv), len(set(A['viol']) - set(B['viol']))))
for k in sorted(set(A['viol']) - set(B['viol'])):
    print('  gone %.4f  %s | %s' % (A['viol'][k][0], k[0], k[1]))
if newv:
    fails.append('clearance')
print('  base pairs under rule (pre-existing, for the record):')
for k, v in sorted(A['viol'].items(), key=lambda kv: kv[1][0])[:10]:
    print('    %.4f (need %.4f) %s | %s' % (v[0], v[1], k[0], k[1]))
print('== 2c NPTH: copper within 0.25 of a hole wall: base %s / placed %s' % (A['npth'], B['npth']))

# ---- changed objects: nearest other-net and same-net neighbours, per layer
print('== 2d changed objects (new tracks, new vias, moved pads): nearest other-net copper per layer')
O = B['O']
G = Grid(O)
newt = [(t['net'], t['layer'], t['w'], t['x1'], t['y1'], t['x2'], t['y2']) for t in plan['tracks']]
newv_ = [(v['net'], v['x'], v['y']) for v in plan['vias']]


def is_changed(o):
    if o['kind'] == 'pad':
        return o['ref'] in MOVED
    if o['kind'] == 'track':
        t = placed['tracks'][o['id'][1]]
        return (t['net'], t['layer'], t['w'], t['x1'], t['y1'], t['x2'], t['y2']) in newt
    v = placed['vias'][o['id'][1]]
    return (v['net'], v['x'], v['y']) in newv_


worst = []
for k, o in enumerate(O):
    if not is_changed(o):
        continue
    near = []
    for j in G.near(o['layer'], bbox(o['shape']), 0.6):
        q = O[j]
        if q['id'] == o['id'] or (q['net'] == o['net'] and q['net']):
            continue
        near.append((round(dist(o['shape'], q['shape']), 4), q['desc']))
    near.sort()
    worst.append((near[0][0] if near else 9, o['desc'], near[:3]))
worst.sort()
for d, desc, near in worst:
    print('  %.4f  %s\n           %s' % (d, desc, '\n           '.join('%.4f %s' % n for n in near)))


# ---- board edge
def edge_dist(S):
    b = bbox(S)
    # rectangle with r 2.54 corner arcs centred on the four holes
    best = 9.0
    for px, py in ((S[1], S[2]), (S[3], S[4])) if S[0] == 'cap' else ((b[0], b[1]), (b[2], b[1]), (b[0], b[3]), (b[2], b[3])):
        r = S[5] if S[0] == 'cap' else 0.0
        dd = min(px, 50.8 - px, py, 22.86 - py) - r
        for hx, hy in HOLES:
            inx = (px < hx) if hx < 25 else (px > hx)
            iny = (py < hy) if hy < 11 else (py > hy)
            if inx and iny:
                dd = min(dd, 2.54 - math.hypot(px - hx, py - hy) - r)
        best = min(best, dd)
    return best


ed = sorted((round(edge_dist(o['shape']), 4), o['desc']) for o in O if is_changed(o))
print('== 2e board edge, changed objects: nearest %s' % (ed[:3],))

# ---- hole to hole (0.24), new vias vs every drill
print('== 2f hole-to-hole (edge to edge, Rules6 0.24): new vias vs every via / drilled pad')
drills = [(v['x'], v['y'], v['hole'], v['span'], 'via [%s] (%.3f,%.3f) %s..%s' % (v['net'], v['x'], v['y'], v['span'][0], v['span'][-1]))
          for v in placed['vias']]
drills += [(p['x'], p['y'], p['drill'], STACK, 'pad %s-%s drill %.2f' % (p['ref'], p['pad'], p['drill'])) for p in placed['pads'] if p['drill'] > 0]


def dielectrics(span):
    i, j = STACK.index(span[0]), STACK.index(span[-1])
    return set(range(i, j))


for v in plan['vias']:
    span = STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]
    res = []
    for x, y, h, sp, desc in drills:
        if abs(x - v['x']) < 1e-6 and abs(y - v['y']) < 1e-6:
            continue
        e = math.hypot(x - v['x'], y - v['y']) - h / 2 - v['hole'] / 2
        if e < 0.6:
            res.append((round(e, 4), bool(dielectrics(span) & dielectrics(sp)), desc))
    res.sort()
    bad = [r for r in res if r[0] < 0.24]
    print('  %s new via [%s] (%.3f,%.3f) %s..%s: nearest %s' % ('BAD' if bad else 'OK ', v['net'], v['x'], v['y'], v['from'], v['to'], res[:3]))
    if bad:
        fails.append(('h2h', v))
print('STEP 2 %s %s' % ('PASS' if not fails else 'FAIL', fails))
