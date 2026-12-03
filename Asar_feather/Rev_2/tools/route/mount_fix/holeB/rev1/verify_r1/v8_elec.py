# Rev 1 copy of the round-1 verifier script (holeB/verify/v8_elec.py), paths re-pointed to the Rev 1 board / model
# and to holeB/rev1/; logic unchanged. Generated 2026-12-02.
"""Verifier step 5: electrical lens. Pads per net unchanged; FB1/FB3/VU/CLPROG/EE route facts; neighbours of the
sensitive new copper (switch nodes, VCC1V0, crossings on adjacent layers); route lengths pad-to-pad."""
from vlib import *
import collections, heapq
b0 = load_after(False)
b1 = load_after(True)
LN = {1: 'Top', 4: 'L2', 2: 'L3', 3: 'L4', 5: 'L5', 32: 'Bot'}
# pads per net unchanged
n0 = collections.Counter((q['ref'], q['pad'], q['net']) for q in b0['pads'])
n1 = collections.Counter((q['ref'], q['pad'], q['net']) for q in b1['pads'])
print('pad->net map unchanged:', n0 == n1)
for net in ('PWR_FB1', 'PWR_FB3', 'PWR_CLPROG', 'VU', 'PWR_VC3', 'EN', 'PWR_SW1'):
    print('  %-10s pads:' % net, sorted('%s-%s' % (q['ref'], q['pad']) for q in b1['pads'] if q['net'] == net))
SW = ('PWR_SW', 'PWR_SW1', 'PWR_SW2', 'PWR_SWAB3', 'PWR_SWCD3', 'NetL3_1')
new = [o for o in b1['objs'] if getattr(o, 'new', 0) or getattr(o, 'moved', 0)]
print('\n== nearest switch-node copper (same layer) to each new/moved FB1/FB3/CLPROG/VC3/EE object')
for o in new:
    if o.net not in ('PWR_FB1', 'PWR_FB3', 'PWR_CLPROG') and not o.net.startswith('EE'): continue
    best = (9, '')
    for p in b1['objs']:
        if p.layer != o.layer or p.net not in SW or p.kind == 'pour': continue
        dd = dist(o, p, R=3)
        if dd < best[0]: best = (round(dd, 4), p.desc)
    print('  %-70s %s' % (o.desc, best))
print('\n== VU new copper: neighbours under 0.2 mm (any net)')
for o in new:
    if o.net != 'VU': continue
    for p in b1['objs']:
        if p.layer != o.layer or p.net == 'VU' or p.kind == 'pour': continue
        if p.bb[0] > o.bb[2] + 0.3 or p.bb[2] < o.bb[0] - 0.3 or p.bb[1] > o.bb[3] + 0.3 or p.bb[3] < o.bb[1] - 0.3: continue
        dd = dist(o, p, R=1)
        if dd < 0.2: print('  %.4f %s | %s' % (dd, o.desc, p.desc))
# VU on base: minimum spacing VU <-> VCC1V0 anywhere (precedent)
def minpair(b, n1_, n2_):
    A = [o for o in b['objs'] if o.net == n1_ and o.kind != 'pour']
    Bq = [o for o in b['objs'] if o.net == n2_ and o.kind != 'pour']
    best = (9, '', '')
    for a in A:
        for c in Bq:
            if a.layer != c.layer: continue
            if c.bb[0] > a.bb[2] + 0.5 or c.bb[2] < a.bb[0] - 0.5 or c.bb[1] > a.bb[3] + 0.5 or c.bb[3] < a.bb[1] - 0.5: continue
            dd = dist(a, c, R=1)
            if dd < best[0]: best = (round(dd, 4), a.desc, c.desc)
    return best
print('\n== VU<->VCC1V0 minimum spacing, base vs after:', minpair(b0, 'VU', 'VCC1V0'), '->', minpair(b1, 'VU', 'VCC1V0'))
print('== VU<->EN minimum spacing, base vs after:', minpair(b0, 'VU', 'EN'), '->', minpair(b1, 'VU', 'EN'))
print('== VU<->PWR_CLPROG minimum spacing, base vs after:', minpair(b0, 'VU', 'PWR_CLPROG'), '->', minpair(b1, 'VU', 'PWR_CLPROG'))
print('== PWR_FB1<->PWR_SW1, base vs after:', minpair(b0, 'PWR_FB1', 'PWR_SW1'), '->', minpair(b1, 'PWR_FB1', 'PWR_SW1'))
print('== PWR_FB3<->PWR_VC3, base vs after:', minpair(b0, 'PWR_FB3', 'PWR_VC3'), '->', minpair(b1, 'PWR_FB3', 'PWR_VC3'))
print('== PWR_FB3<->any switch node, after:', min(minpair(b1, 'PWR_FB3', s) for s in SW))
# FB3 L4 run: L3/L5 copper directly above/below within 0.25 (crossings)
print('\n== nets on L3 crossing within 0.25 of the new FB3 L4 run (broadside coupling)')
fb3 = [o for o in new if o.net == 'PWR_FB3' and o.layer == 3 and o.kind == 'track']
seen = collections.defaultdict(lambda: 9)
for o in fb3:
    for p in b1['objs']:
        if p.layer != 2 or p.kind == 'pour': continue
        dd = dist(Cap(o.a[0], o.a[1], o.b[0], o.b[1], 0), Cap(*p.a, *p.b, 0) if isinstance(p, Cap) else p, R=1)
        if dd < 0.25: seen[p.net] = min(seen[p.net], round(dd, 3))
print('  ', dict(seen))
# path lengths along copper (centreline graph) between pads
def length(b, net, src, dst):
    objs = [o for o in b['objs'] if o.net == net and o.kind in ('track', 'via')]
    pads = {('%s-%s' % (o.ref, o.pad)): o for o in b['objs'] if o.kind == 'pad' and o.net == net}
    nodes = {}
    def node(p, L):
        k = (round(p[0], 3), round(p[1], 3), L)
        nodes.setdefault(k, len(nodes)); return nodes[k]
    adj = collections.defaultdict(list)
    vias = collections.defaultdict(list)
    for o in objs:
        if o.kind == 'track':
            a, c = node(o.a, o.layer), node(o.b, o.layer)
            w = math.hypot(o.a[0] - o.b[0], o.a[1] - o.b[1])
            adj[a].append((c, w)); adj[c].append((a, w))
        else:
            vias[(round(o.a[0], 3), round(o.a[1], 3), o.span)].append(o.layer)
    for (x, y, sp), Ls in vias.items():
        ids = [node((x, y), L) for L in Ls]
        for i in ids:
            for j in ids:
                if i != j: adj[i].append((j, 0.1))
    # join coincident points across tracks / vias on same layer; and pad membership
    keys = list(nodes)
    for k in keys:
        for k2 in keys:
            if k != k2 and k[2] == k2[2] and abs(k[0] - k2[0]) < 2e-3 and abs(k[1] - k2[1]) < 2e-3:
                adj[nodes[k]].append((nodes[k2], 0))
    # mid-segment T junctions are ignored (none expected in these nets)
    def padnodes(pn):
        P = pads[pn]
        return [nodes[k] for k in keys if k[2] == P.layer and dist(Cap(k[0], k[1], k[0], k[1], 0), P, R=1) <= 1e-6] + \
               [nodes[k] for k in keys if P.layer == 74]
    S, T = padnodes(src), set(padnodes(dst))
    dd = {s: 0 for s in S}; q = [(0, s) for s in S]
    while q:
        c, u = heapq.heappop(q)
        if u in T: return round(c, 3)
        if c > dd.get(u, 1e9): continue
        for v, w in adj[u]:
            if c + w < dd.get(v, 1e9):
                dd[v] = c + w; heapq.heappush(q, (c + w, v))
    return None
print('\n== centreline lengths (mm), base -> after')
for net, s, t in (('PWR_FB3', 'R115-2', 'C164-1'), ('PWR_FB1', 'C168-2', 'L9-2'), ('VU', 'C149-2', 'U8-1'),
                  ('PWR_CLPROG', 'C161-2', 'R103-1'), ('EE-CS', 'U10-1', None), ('GND', 'C168-1', None)):
    if t is None: continue
    print('  %-10s %s -> %s: %s -> %s' % (net, s, t, length(b0, net, s, t), length(b1, net, s, t)))
for q in b1['pads']:
    if q['net'] in ('PWR_FB3',): print('  FB3 pad', q['ref'], q['pad'], round(q['x'], 3), round(q['y'], 3))
