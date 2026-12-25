"""elec_check.py [a b c d e f g | all] -- electrical spot checks of the saved Asar Rev 4 board after the finishing pass (read-only).

    python -B elec_check.py all          every section; the report also goes to SCRATCH/elec_check.txt, teardrops to SCRATCH/teardrops.csv

  a  GNDADC: copper identical before / after, no GND copper (fill, new via / track, teardrop) touches it, one tie (L6) unchanged
  b  C38 beside Q1: pads, tracks, shortest copper paths C38 -> Q1 VDD / GND, the via to L2, loop; the old Bottom site
  c  U8 exposed pad and C113-2: GND vias in the pad before / after, stacks, drills, in-pad position, fab via-in-pad table coverage
  d  the L4 VCC1V0 jumper by U2: width, clearance to L4 neighbours, vias it meets, resistance
  e  hole to hole for every new via (>= 0.24 edge to edge in a shared dielectric; drilled pads any net), and every new via's joints
  f  teardrops: every one listed; board edge (0.40), panel tab windows, anchors (via / TH pad), SMD pads, track joints
  g  microvia marking: tools/mark_microvias.py --verify, and an independent scan of Vias6 byte 312 before / after
Boards: elec_lib.AFTER (saved) and elec_lib.BEFORE (backups/pre-finish_2026-12-24).  Nothing is written outside SCRATCH.
"""
import collections
import heapq
import math
import os
import re
import struct
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
sys.path.insert(0, HERE)
import elec_lib as E  # noqa: E402

FF = E.FF
OUT = []
T, B2 = 'Top', 'Bottom'


def P(*a):
    s = ' '.join(str(x) for x in a)
    print(s)
    OUT.append(s)


def hdr(s):
    P('')
    P('=' * 110)
    P(s)
    P('=' * 110)


# ------------------------------------------------------------------------------------------------ shared helpers
def objs_net(B, net, layers=E.STACK):
    return [(L, o) for L in layers for o in B.obj[L] if o['net'] == net]


def closest(B, L, o, pred, lim=1.0):
    """[(gap, obj)] of objects on layer L that satisfy pred, sorted by copper gap to o"""
    r = []
    for q in B.near(L, o['g'].bb, lim):
        if q is o or not pred(q):
            continue
        d = E.dist(o['g'], q['g'], lim)
        if d < 99:
            r.append((d, q))
    return sorted(r, key=lambda z: z[0])


def board_rule(L, a, b):
    """the board's clearance rule for two nets on a layer: Rules6 'Clearance' All/All 3 mil (asar_facts rule_generic 0.0762), SDRAM nets
    0.10 and SDRAM-CLK 0.20 on L3/L4 (Clearance_SDRAM_INNER / Clearance_SDRAM_CLK).  The routers' own design target is 0.09."""
    c = E.FACTS['clearance']
    g = c['rule_generic']
    if L in c['inner_layers']:
        if 'SDRAM-CLK' in (a, b):
            g = max(g, c['sdram_clk_inner'])
        elif a in c['sdram_nets'] or b in c['sdram_nets']:
            g = max(g, c['sdram_inner'])
    return g


def board_param(B, key):
    m = re.search(r'\|' + key + r'=([^|]*)', B.raw['board'])
    return m.group(1) if m else None


def mil(s):
    return float(s.replace('mil', '')) * 0.0254


# ------------------------------------------------------------------------------------------------ a) GNDADC
def sec_a(Bb, Ba):
    hdr('a) GNDADC (XADC analog ground): copper unchanged, no GND copper touches it, single tie unchanged')
    res = {}
    for name, B in (('before', Bb), ('after', Ba)):
        ga = objs_net(B, 'GNDADC')
        kinds = collections.Counter((L, o['k'] if o['k'] != 'r' else ('teardrop' if o['src']['teardrop'] else 'region')) for L, o in ga)
        P('%-6s GNDADC copper objects: %s' % (name, dict(sorted(kinds.items()))))
        per = {}
        touch_gnd, touch_foreign = [], []
        near30 = []
        for L, o in ga:
            for d, q in closest(B, L, o, lambda q: q['net'] != 'GNDADC', 0.6):
                key = L
                if q['net'] == 'GND':
                    if d < per.get(key, (99,))[0]:
                        per[key] = (d, E.desc(o), E.desc(q))
                    if d <= 1e-6:
                        touch_gnd.append((L, d, E.desc(o), E.desc(q)))
                    if d < 0.30 - 0.002 and q['k'] == 'r' and (q['src']['poly'] or '').startswith('GND_'):
                        near30.append((L, d, E.desc(o), E.desc(q)))
                elif d <= 1e-6:
                    touch_foreign.append((L, d, E.desc(o), E.desc(q)))
        for L in E.STACK:
            if L in per:
                P('   %-10s nearest GND copper %.4f mm: %s  <->  %s' % (L, per[L][0], per[L][1], per[L][2]))
        P('   GND copper touching GNDADC copper: %d %s' % (len(touch_gnd), touch_gnd[:5]))
        P('   other-net copper touching GNDADC copper: %d %s' % (len(touch_foreign), touch_foreign[:5]))
        if name == 'after':
            P('   GND fill (GND_TOP / GND_BOTTOM) within 0.30 mm of GNDADC copper (rule Clearance_GND_FILL_SENS 0.30): %d %s' % (len(near30), near30[:5]))
        # islands of GNDADC copper (touch on a layer; one via is one object across its layers)
        uf = E.UF()
        for L, o in ga:
            uf.f((o['k'], o['i']))
        for L in E.STACK:
            g = [o for LL, o in ga if LL == L]
            for i, a in enumerate(g):
                for b in g[:i]:
                    if E.dist(a['g'], b['g'], 0.05) <= 1e-6:
                        uf.u((a['k'], a['i']), (b['k'], b['i']))
        roots = collections.Counter(uf.f((o['k'], o['i'])) for L, o in ga)
        P('   GNDADC copper pieces (all layers, vias joined across layers): %d' % len(roots))
        # the tie: parts with pads on both GND and GNDADC
        refs = collections.defaultdict(set)
        for p in B.pads:
            if p['ref']:
                refs[p['ref']].add(p['net'])
        both = sorted(r for r, n in refs.items() if 'GND' in n and 'GNDADC' in n)
        ties = [r for r in both if r != 'U1']                # U1 is the FPGA whose XADC GNDADC balls this net serves, not a tie
        tp = sorted(E.pkey(p) for p in B.pads if p['ref'] in ties)
        P('   parts with a GND pad and a GNDADC pad: %s (U1 = the FPGA itself: GNDADC balls %s); tie parts %s, pads %s' % (
            both, sorted(p['pad'] for p in B.pads if p['ref'] == 'U1' and p['net'] == 'GNDADC'), ties, tp))
        res[name] = dict(pads=sorted(E.pkey(p) for p in B.pads if p['net'] == 'GNDADC'),
                         vias=sorted(E.vkey(v) for v in B.vias if v['net'] == 'GNDADC'),
                         tracks=sorted(E.tkey(t) for t in B.tracks if t['net'] == 'GNDADC'),
                         ties=ties, tiepads=tp, touch=len(touch_gnd) + len(touch_foreign), pieces=len(roots))
    b, a = res['before'], res['after']
    P('GNDADC pads identical: %s (%d); vias identical: %s (%d); tracks identical: %s (%d)' % (
        b['pads'] == a['pads'], len(a['pads']), b['vias'] == a['vias'], len(a['vias']), b['tracks'] == a['tracks'], len(a['tracks'])))
    P('tie parts identical: %s %s; tie pads identical: %s' % (b['ties'] == a['ties'], a['ties'], b['tiepads'] == a['tiepads']))
    # new GND copper nearest GNDADC (new vias / tracks by key, the fills, GND teardrops)
    nv = {E.vkey(v) for v in Ba.vias} - {E.vkey(v) for v in Bb.vias}
    nt = {E.tkey(t) for t in Ba.tracks} - {E.tkey(t) for t in Bb.tracks}

    def is_new(q):
        if q['net'] != 'GND':
            return False
        if q['k'] == 'v':
            return E.vkey(q['src']) in nv
        if q['k'] == 't':
            return E.tkey(q['src']) in nt
        if q['k'] == 'r':
            return q['src']['teardrop'] or (q['src']['poly'] or '').startswith('GND_')
        return False
    best = (99, '', '')
    for L, o in objs_net(Ba, 'GNDADC'):
        for d, q in closest(Ba, L, o, is_new, 1.0):
            if d < best[0]:
                best = (d, '%s %s' % (L, E.desc(o)), E.desc(q))
    P('nearest NEW GND copper (new via / track, GND fill, GND teardrop) to GNDADC copper: %.4f mm  %s  <->  %s' % best)
    for L in ('Top', 'Bottom'):
        fl = [q for q in Ba.obj[L] if q['k'] == 'r' and (q['src']['poly'] or '').startswith('GND_')]
        g = min(((E.dist(o['g'], q['g'], 2.0), E.desc(o)) for LL, o in objs_net(Ba, 'GNDADC') if LL == L for q in fl), default=(99, ''))
        P('   nearest %s GND fill to GNDADC copper: %.4f mm (%s); rule Clearance_GND_FILL_SENS 0.30' % (L, g[0], g[1]))
    # L6 joints on both sides
    for name, B in (('before', Bb), ('after', Ba)):
        for p in [p for p in B.pads if p['ref'] == 'L6']:
            o = next(o for o in B.obj[p['layer'] if p['layer'] != 'Multi' else T] if o['k'] == 'p' and o['src'] is p)
            j = [E.desc(q) for d, q in closest(B, p['layer'], o, lambda q: q['net'] == p['net'], 0.1) if d <= 1e-6]
            P('   %-6s L6-%s [%s] joined on %s by: %s' % (name, p['pad'], p['net'], p['layer'], j))
    ok = (b['pads'] == a['pads'] and b['vias'] == a['vias'] and b['tracks'] == a['tracks'] and a['ties'] == ['L6'] and b['ties'] == ['L6']
          and a['tiepads'] == b['tiepads'] and a['touch'] == 0 and a['pieces'] == b['pieces'])
    P('a) %s' % ('PASS' if ok else 'FAIL'))
    return ok


# ------------------------------------------------------------------------------------------------ b) C38
def graph(B, net, layer):
    """shortest-path graph of one net on one layer: track ends, pad centres, via centres"""
    adj = collections.defaultdict(list)
    pos = {}
    ends = []
    for o in B.obj[layer]:
        if o['net'] != net:
            continue
        s = o['src']
        if o['k'] == 't':
            a, b = ('e', round(s['x1'], 4), round(s['y1'], 4)), ('e', round(s['x2'], 4), round(s['y2'], 4))
            pos[a], pos[b] = (s['x1'], s['y1']), (s['x2'], s['y2'])
            w = math.hypot(s['x2'] - s['x1'], s['y2'] - s['y1'])
            adj[a].append((b, w))
            adj[b].append((a, w))
            ends += [a, b]
        elif o['k'] == 'p':
            pos[('p', o['i'])] = (s['x'], s['y'])
        elif o['k'] == 'v':
            pos[('v', o['i'])] = (s['x'], s['y'])
    ends = sorted(set(ends))
    pads = [o for o in B.obj[layer] if o['net'] == net and o['k'] == 'p']
    vias = [o for o in B.obj[layer] if o['net'] == net and o['k'] == 'v']
    for o in pads + vias:
        n = (o['k'], o['i'])
        inside = [e for e in ends if E.dist(E.Cap(pos[e][0], pos[e][1], pos[e][0], pos[e][1], 0), o['g'], 0.01) <= 1e-6]
        for e in inside:
            w = math.dist(pos[e], pos[n])
            adj[n].append((e, w))
            adj[e].append((n, w))
        for i, e in enumerate(inside):
            for f in inside[:i]:
                w = math.dist(pos[e], pos[f])
                adj[e].append((f, w))
                adj[f].append((e, w))
    for v in vias:
        for p in pads:
            if E.dist(v['g'], p['g'], 0.01) <= 1e-6:
                w = math.dist(pos[('v', v['i'])], pos[('p', p['i'])])
                adj[('v', v['i'])].append((('p', p['i']), w))
                adj[('p', p['i'])].append((('v', v['i']), w))
    return adj, pos


def dijkstra(adj, src):
    D, prev, h = {src: 0.0}, {}, [(0.0, src)]
    while h:
        d, n = heapq.heappop(h)
        if d > D.get(n, 1e9):
            continue
        for m, w in adj[n]:
            if d + w < D.get(m, 1e9) - 1e-12:
                D[m], prev[m] = d + w, n
                heapq.heappush(h, (d + w, m))
    return D, prev


def path_to(prev, n):
    r = [n]
    while r[-1] in prev:
        r.append(prev[r[-1]])
    return r[::-1]


def node_txt(B, n, pos):
    if n[0] == 'p':
        p = B.pads[n[1]]
        return '%s-%s(%.3f,%.3f)' % (p['ref'], p['pad'], p['x'], p['y'])
    if n[0] == 'v':
        v = B.vias[n[1]]
        return 'via[%s %.2f/%.2f](%.3f,%.3f)' % (E.fab_span(v), v['size'], v['hole'], v['x'], v['y'])
    return '(%.3f,%.3f)' % pos[n]


def pad_idx(B, ref, pad):
    r = [i for i, p in enumerate(B.pads) if p['ref'] == ref and p['pad'] == pad]
    assert len(r) == 1, (ref, pad, r)
    return r[0]


def microstrip_nh_per_mm(w, h):
    """partial inductance per mm of a track over its plane (Hammerstad, w/h >= 1; independent of er): mu0*c*... = 120*pi/(c*F)"""
    u = w / h
    F = u + 1.393 + 0.667 * math.log(u + 1.444)
    return 120 * math.pi / (2.99792458e8 * F) * 1e9 * 1e-3


def sec_b(Bb, Ba):
    hdr('b) C38 (10 nF 0201, VCC3V3 bypass of oscillator Q1) moved to the Top beside Q1')
    ok = True
    c1, c2 = Ba.pads[pad_idx(Ba, 'C38', '1')], Ba.pads[pad_idx(Ba, 'C38', '2')]
    for p, want in ((c1, ('Top', 'GND', 16.71, 16.80)), (c2, ('Top', 'VCC3V3', 16.11, 16.80))):
        got = (p['layer'], p['net'], round(p['x'], 3), round(p['y'], 3))
        good = got[:2] == want[:2] and abs(got[2] - want[2]) < 0.002 and abs(got[3] - want[3]) < 0.002
        ok &= good
        P('C38-%s %s at (%.4f, %.4f) %.3f x %.3f rot %.0f  planned %s %s' % (p['pad'], got[:2], p['x'], p['y'], p['sx'], p['sy'], p['rot'], want, 'OK' if good else 'DIFFERENT'))
    for p in sorted((p for p in Ba.pads if p['ref'] == 'Q1'), key=lambda p: p['pad']):
        P('Q1-%s [%s] (%.3f, %.3f) %.2f x %.2f %s' % (p['pad'], p['net'], p['x'], p['y'], p['sx'], p['sy'], p['layer']))
    P('(ECS-3225SMV pinout from its data sheet, not from these files: 1 tri-state / OE, 2 GND, 3 output, 4 VDD; the board nets 1 and 4 to VCC3V3)')
    # every Top track that touches a C38 pad
    for p in (c1, c2):
        o = next(o for o in Ba.obj[T] if o['k'] == 'p' and o['src'] is p)
        j = closest(Ba, T, o, lambda q: True, 0.6)
        P('C38-%s joined by: %s' % (p['pad'], [E.desc(q) for d, q in j if d <= 1e-6 and q['net'] == p['net']]))
        f = [(round(d, 4), E.desc(q)) for d, q in j if q['net'] != p['net']][:3]
        P('       nearest other-net copper: %s' % f)
        if f and f[0][0] < 0.09:
            ok = False
    # supply path C38-2 -> Q1-4 (VDD) and -> Q1-1 on Top
    adj, pos = graph(Ba, 'VCC3V3', T)
    D, prev = dijkstra(adj, ('p', pad_idx(Ba, 'C38', '2')))
    loop_pts = []
    for tgt in ('4', '1'):
        n = ('p', pad_idx(Ba, 'Q1', tgt))
        pth = path_to(prev, n) if n in D else []
        P('Top copper path C38-2 -> Q1-%s: %s mm centre to centre via %s' % (tgt, '%.3f' % D[n] if n in D else 'NONE', ' -> '.join(node_txt(Ba, m, pos) for m in pth)))
        if tgt == '4':
            loop_pts = [pos[m] for m in pth]
            ok &= n in D and D[n] < 3.5
    # how much of it is track (outside both pads)
    q14 = [t for t in Ba.tracks if t['net'] == 'VCC3V3' and t['layer'] == T and min(t['y1'], t['y2']) > 15.0 and max(t['y1'], t['y2']) < 17.0
           and 15.0 < min(t['x1'], t['x2']) and max(t['x1'], t['x2']) < 17.5]
    for t in q14:
        P('   VCC3V3 Top track w%.2f (%.3f,%.3f)-(%.3f,%.3f) length %.3f  L~%.3f nH (microstrip over L2)' % (
            t['width'], t['x1'], t['y1'], t['x2'], t['y2'], math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']),
            math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) * microstrip_nh_per_mm(t['width'], mil(board_param(Ba, 'LAYER1DIELHEIGHT')))))
    # GND: C38-1 -> nearest GND via that reaches L2, Q1-2 -> nearest such via
    h12 = mil(board_param(Ba, 'LAYER1DIELHEIGHT'))
    P('Top -> L2 dielectric (Board6 LAYER1DIELHEIGHT): %.4f mm, er %s' % (h12, board_param(Ba, 'LAYER1DIELCONST')))
    adj, pos = graph(Ba, 'GND', T)
    l2 = {('v', i) for i, v in enumerate(Ba.vias) if v['net'] == 'GND' and 'L2-GND' in E.vspan(v) and 'Top' in E.vspan(v)}
    plane = [o for o in Ba.obj['L2-GND'] if o['k'] == 'r' and o['net'] == 'GND' and o['src']['poly']]
    gv = {}
    for ref, pad in (('C38', '1'), ('Q1', '2')):
        D, prev = dijkstra(adj, ('p', pad_idx(Ba, ref, pad)))
        hits = sorted((D[n], n) for n in l2 if n in D)
        if hits:
            d, n = hits[0]
            v = Ba.vias[n[1]]
            vo = next(o for o in Ba.obj['L2-GND'] if o['k'] == 'v' and o['i'] == n[1])
            on_plane = any(E.dist(vo['g'], pl['g'], 0.05) <= 1e-6 for pl in plane)
            gv[ref] = (d, v, path_to(prev, n), pos)
            P('Top copper path %s-%s -> nearest GND via into L2: %.3f mm via %s; via on the L2 plane: %s; %d such vias reachable by tracks' % (
                ref, pad, d, ' -> '.join(node_txt(Ba, m, pos) for m in path_to(prev, n)), on_plane, len(hits)))
        else:
            P('Top copper path %s-%s -> GND via into L2: NONE by tracks' % (ref, pad))
    # the Top GND fill at C38-1, Q1-2 and the GND via (16.94, 16.365)
    fills = [o for o in Ba.obj[T] if o['k'] == 'r' and (o['src']['poly'] or '') == 'GND_TOP']
    for lab, g in (('C38-1', next(o for o in Ba.obj[T] if o['k'] == 'p' and o['src'] is c1)['g']),
                   ('Q1-2', next(o for o in Ba.obj[T] if o['k'] == 'p' and o['src'] is Ba.pads[pad_idx(Ba, 'Q1', '2')])['g']),
                   ('GND via (16.94,16.365)', E.Cap(16.94, 16.365, 16.94, 16.365, 0.175))):
        t = [(round(E.dist(g, f['g'], 2.0), 4), round(f['src'] and f['g'].area(), 2)) for f in fills]
        t = sorted(x for x in t if x[0] < 99)
        P('   GND_TOP fill piece nearest %-24s gap %s mm (piece area mm2)%s' % (lab, t[:2], '  <- joined' if t and t[0][0] <= 1e-6 else ''))
    # the loop
    if 'C38' in gv and 'Q1' in gv:
        dC, vC, pC, posC = gv['C38']
        dQ, vQ, pQ, posQ = gv['Q1']
        l2run = math.hypot(vC['x'] - vQ['x'], vC['y'] - vQ['y'])
        sup = next(iter([0]))
        adjv, posv = graph(Ba, 'VCC3V3', T)
        Dv, _ = dijkstra(adjv, ('p', pad_idx(Ba, 'C38', '2')))
        sup = Dv[('p', pad_idx(Ba, 'Q1', '4'))]
        q4, q2 = Ba.pads[pad_idx(Ba, 'Q1', '4')], Ba.pads[pad_idx(Ba, 'Q1', '2')]
        body = math.hypot(q4['x'] - q2['x'], q4['y'] - q2['y'])
        P('loop C38-2 -> Q1-4 (VDD) %.3f | Q1-4 -> Q1-2 inside the part %.3f | Q1-2 -> GND via %.3f | L2 between the two vias %.3f | via -> C38-1 %.3f mm'
          % (sup, body, dQ, l2run, dC))
        # copper actually carrying the supply current outside the pads: C38-2's pad edge down the 0.30 track to Q1-1's pad edge, across
        # Q1-1's corner to the 0.60 link and along it to Q1-4's pad edge (edges read from the pads and tracks above)
        t03 = next(t for t in q14 if abs(t['width'] - 0.30) < 1e-3)
        t06 = next(t for t in q14 if abs(t['width'] - 0.60) < 1e-3)
        q1 = Ba.pads[pad_idx(Ba, 'Q1', '1')]
        leg1 = (c2['y'] - c2['sy'] / 2) - (q1['y'] + q1['sy'] / 2)                       # 0.30 track between the two pads
        corner = (q1['x'] + q1['sx'] / 2, t06['y1'] + t06['width'] / 2)                  # Q1-1's east edge at the link's top edge
        leg2 = math.hypot(corner[0] - t03['x1'], corner[1] - (q1['y'] + q1['sy'] / 2))   # through Q1-1's copper to that corner
        leg3 = (q4['x'] - q4['sx'] / 2) - corner[0]                                      # the bare 0.60 link between the pads
        h = h12
        Lnh = leg1 * microstrip_nh_per_mm(0.30, h) + leg3 * microstrip_nh_per_mm(0.60, h)
        P('supply copper between pad edges: 0.30 track %.3f + across Q1-1 to the link %.3f + bare 0.60 link %.3f = %.3f mm; track inductance ~%.2f nH'
          % (leg1, leg2, leg3, leg1 + leg2 + leg3, Lnh))
        P('return: C38-1 strap %.3f mm (~%.2f nH) to a %s via whose L2 end is %.3f mm below the Top copper' % (
            dC, dC * microstrip_nh_per_mm(0.30, h), E.fab_span(vC), h))
        P('the bypass current returns on L2 directly under the Top copper (0.071 mm), so the loop is a microstrip pair: about %.2f nH of track in all'
          % (Lnh + dC * microstrip_nh_per_mm(0.30, h)))
        pl = plane[0]['g']
        def solid(a, b, n=200):
            return sum(pl.inside(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n + 1)) / (n + 1.0)
        segs = [((t['x1'], t['y1']), (t['x2'], t['y2'])) for t in q14] + [((16.71, 16.80), (16.71, 16.595)), ((16.71, 16.595), (16.94, 16.365))]
        P('L2 plane copper under the Top supply tracks and the GND strap (centre lines, 201 samples each): %s' % ['%.0f%%' % (100 * solid(a, b)) for a, b in segs])
        P('L2 plane copper on the straight line between the two GND vias (%.3f,%.3f)-(%.3f,%.3f): %.0f%% of 201 samples' % (
            vQ['x'], vQ['y'], vC['x'], vC['y'], 100 * solid((vQ['x'], vQ['y']), (vC['x'], vC['y']))))
        P('vias in the loop: C38 GND via %s %.2f/%.2f at (%.3f, %.3f); Q1-2 GND via %s %.2f/%.2f at (%.3f, %.3f)' % (
            E.fab_span(vC), vC['size'], vC['hole'], vC['x'], vC['y'], E.fab_span(vQ), vQ['size'], vQ['hole'], vQ['x'], vQ['y']))
    # before: where C38 was
    b1, b2 = Bb.pads[pad_idx(Bb, 'C38', '1')], Bb.pads[pad_idx(Bb, 'C38', '2')]
    q4 = Ba.pads[pad_idx(Ba, 'Q1', '4')]
    P('before: C38-1 [%s] (%.3f, %.3f) %s, C38-2 [%s] (%.3f, %.3f) %s; straight line C38-2 -> Q1-4 before %.2f mm, after %.2f mm' % (
        b1['net'], b1['x'], b1['y'], b1['layer'], b2['net'], b2['x'], b2['y'], b2['layer'],
        math.hypot(b2['x'] - q4['x'], b2['y'] - q4['y']), math.hypot(c2['x'] - q4['x'], c2['y'] - q4['y'])))
    # old Bottom site: everything within 1.0 mm of the old pads, before and after, every layer
    box = (min(b1['x'], b2['x']) - 1.0, b1['y'] - 1.0, max(b1['x'], b2['x']) + 1.0, b1['y'] + 1.0)
    inb = lambda g: E.bb_gap(g.bb, box) <= 0  # noqa: E731
    for name, B in (('before', Bb), ('after', Ba)):
        lst = sorted(set('%-10s %s' % (L, E.desc(o)) for L in E.STACK for o in B.obj[L]
                         if o['net'] in ('GND', 'VCC3V3') and o['k'] in 'ptv' and inb(o['g']) and not (o['k'] == 'v' and L not in (o['src']['span'][0], o['src']['span'][1]))))
        P('old C38 site +-1.0 mm, %s: %d GND / VCC3V3 pads, tracks, via ends' % (name, len(lst)))
        for x in lst:
            P('     ', x)
    # what is left there: does every remaining via / track join copper at both ends?
    left_v = [(i, v) for i, v in enumerate(Ba.vias) if inb(E.Cap(v['x'], v['y'], v['x'], v['y'], v['size'] / 2)) and v['net'] in ('GND', 'VCC3V3')]
    for i, v in left_v:
        j = via_joints(Ba, i)
        P('   remaining via %s: joins %s' % (E.desc(dict(k='v', src=v)), j))
        ok &= len(j) >= 2
    tr = [t for t in Ba.tracks if t['net'] in ('GND', 'VCC3V3') and inb(E.Cap(t['x1'], t['y1'], t['x2'], t['y2'], t['width'] / 2))]
    stub_pts = [(t['x1'], t['y1']) for t in tr] + [(t['x2'], t['y2']) for t in tr]
    for x, y in [(b1['x'], b1['y']), (b2['x'], b2['y'])]:
        hit = [pt for pt in stub_pts if abs(pt[0] - x) <= 0.15 and abs(pt[1] - y) <= 0.15]
        P('   track ends left on the old C38 pad %.3f,%.3f: %d' % (x, y, len(hit)))
        ok &= not hit
    P('b) %s' % ('PASS' if ok else 'CHECK'))
    return ok


def via_joints(B, i):
    """same-net copper a via (and the vias stacked on it at the same XY) touches, by layer: tracks, pads, regions, other vias"""
    v = B.vias[i]
    stack = {j for j, w in enumerate(B.vias) if w['net'] == v['net'] and abs(w['x'] - v['x']) < 1e-4 and abs(w['y'] - v['y']) < 1e-4}
    out = collections.Counter()
    for j in stack:
        w = B.vias[j]
        for L in E.vspan(w):
            o = next(o for o in B.obj[L] if o['k'] == 'v' and o['i'] == j)
            for d, q in closest(B, L, o, lambda q: q['net'] == v['net'], 0.05):
                if d > 1e-6 or (q['k'] == 'v' and q['i'] in stack):
                    continue
                kind = q['k'] if q['k'] != 'r' else (q['src']['poly'] or ('teardrop' if q['src']['teardrop'] else 'region'))
                if kind == 'teardrop':
                    continue                                    # a teardrop is not a joint by itself
                out[(L, kind)] += 1
    return dict(out)


# ------------------------------------------------------------------------------------------------ c) U8 exposed pad, C113-2
def vip_table(B):
    """fab_facts.measure()'s via-in-pad loop, verbatim logic (every via whose land overlaps an SMD pad on Top or Bottom)"""
    vip = []
    for v in B.vias:
        r = v['size'] / 2
        for L in sorted({v['span'][0], v['span'][1]} & {'Top', 'Bottom'}):
            for p in B.pads:
                if p['layer'] != L or p['hole'] > 0 or p['sx'] <= 0:
                    continue
                if abs(p['x'] - v['x']) > 3 or abs(p['y'] - v['y']) > 3:
                    continue
                q = FF.pad_view(p, L)
                d = FF.pad_point_dist(q, v['x'], v['y'])
                if d < r - 1e-4:
                    depth = FF.pad_inner_depth(q, v['x'], v['y'])
                    centred = math.hypot(q['x'] - v['x'], q['y'] - v['y']) <= FF.CENTRE_TOL
                    vip.append(dict(ref=q['ref'], pad=q['pad'], pad_net=q['net'], via_net=v['net'], side=L, span=FF.SPAN_SHORT[v['span']],
                                    via_x=round(v['x'], 4), via_y=round(v['y'], 4), land=round(v['size'], 4), hole=round(v['hole'], 4),
                                    position=('centred' if centred else 'hole in pad' if depth >= v['hole'] / 2 - 1e-4
                                              else 'hole on pad edge' if d < v['hole'] / 2 - 1e-4 else 'land only')))
    return vip


def stack_at(B, x, y, net):
    return sorted((v for v in B.vias if v['net'] == net and abs(v['x'] - x) < 1e-4 and abs(v['y'] - y) < 1e-4), key=lambda v: E.STACK.index(v['span'][0]))


def column_txt(st):
    return ' + '.join('%s %.2f/%.2f' % (E.fab_span(v), v['size'], v['hole']) for v in st)


def contiguous(st):
    L = set()
    for v in st:
        sp = E.vspan(v)
        L |= {(sp[k], sp[k + 1]) for k in range(len(sp) - 1)}
    covered = [k for k in range(5) if (E.STACK[k], E.STACK[k + 1]) in L]
    return covered


def sec_c(Bb, Ba):
    hdr('c) U8 (LTC3556) exposed pad and C113-2: GND via columns')
    ok = True
    for name, B in (('before', Bb), ('after', Ba)):
        ep = B.pads[pad_idx(B, 'U8', '29')]
        q = FF.pad_view(ep, ep['layer'])
        sites = sorted({(round(v['x'], 4), round(v['y'], 4)) for v in B.vias if v['net'] == 'GND' and ep['layer'] in v['span']
                        and FF.pad_point_dist(q, v['x'], v['y']) < v['size'] / 2 - 1e-4})
        if name == 'before':
            old_sites = set(sites)
        P('%-6s U8-29 [%s] %s (%.3f, %.3f) %.2f x %.2f: %d GND via sites with a land in the pad' % (name, ep['net'], ep['layer'], ep['x'], ep['y'], ep['sx'], ep['sy'], len(sites)))
        for x, y in sites:
            st = stack_at(B, x, y, 'GND')
            cov = contiguous(st)
            depth = FF.pad_inner_depth(q, x, y)
            full = cov == [0, 1, 2, 3, 4] or cov == [1, 2, 3, 4]
            P('   (%.3f, %.3f)%s hole edge %.3f mm inside the pad edge  stack: %s  -> dielectrics %s %s' % (
                x, y, ' NEW' if name == 'after' and (x, y) not in old_sites else ' old', depth - st[-1]['hole'] / 2, column_txt(st), cov,
                'Bottom..L2 full' if full else 'NOT a full column'))
            if name == 'after' and (x, y) not in old_sites:
                ok &= full and depth - st[-1]['hole'] / 2 > 0
                # the L2 end: on the GND plane; the L5 lands: clear of the VCC3V3 plane; L3 / L4 lands: clear of foreign copper
                for L in ('L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3'):
                    lands = [o for o in B.obj[L] if o['k'] == 'v' and abs(o['src']['x'] - x) < 1e-4 and abs(o['src']['y'] - y) < 1e-4]
                    for o in lands[:1]:
                        c = closest(B, L, o, lambda q: q['net'] != 'GND', 0.6)
                        g = closest(B, L, o, lambda q: q['net'] == 'GND' and q['k'] == 'r' and bool(q['src']['poly']), 0.1)
                        P('        %-10s nearest other-net copper %s%s' % (L, '%.4f %s' % (c[0][0], E.desc(c[0][1])) if c else '> 0.6',
                                                                     '; on the GND plane' if L == 'L2-GND' and g and g[0][0] <= 1e-6 else ''))
                        if c and c[0][0] < board_rule(L, 'GND', c[0][1]['net']) - 1e-4:
                            ok = False
                        if L == 'L2-GND' and not (g and g[0][0] <= 1e-6):
                            ok = False
    # C113-2 column
    P('C113-2 column (planned at (27.60, 15.08)):')
    for name, B in (('before', Bb), ('after', Ba)):
        st = stack_at(B, 27.60, 15.08, 'GND')
        c = B.pads[pad_idx(B, 'C113', '2')]
        P('   %-6s C113-2 [%s] %s (%.3f, %.3f); stack at (27.60, 15.08): %s dielectrics %s; centre %.3f mm from the pad centre' % (
            name, c['net'], c['layer'], c['x'], c['y'], column_txt(st) or 'none', contiguous(st), math.hypot(c['x'] - 27.60, c['y'] - 15.08)))
        if name == 'after' and st:
            P('          joints: %s' % via_joints(B, B.vias.index(st[0])))
            tr = [t for t in B.tracks if t['net'] == 'GND' and t['layer'] == 'Bottom' and E.seg_pt(t['x1'], t['y1'], t['x2'], t['y2'], 27.60, 15.08) < t['width'] / 2]
            P('          Bottom GND track under the via: %s' % ['w%.2f (%.3f,%.3f)-(%.3f,%.3f)' % (t['width'], t['x1'], t['y1'], t['x2'], t['y2']) for t in tr])
            ok &= contiguous(st) == [1, 2, 3, 4]
    # fab via-in-pad table (fab_facts logic) before / after
    vb, va = vip_table(Bb), vip_table(Ba)
    kb = {(e['ref'], e['pad'], e['side'], e['span'], e['via_x'], e['via_y']) for e in vb}
    new = [e for e in va if (e['ref'], e['pad'], e['side'], e['span'], e['via_x'], e['via_y']) not in kb]
    gone = len(kb - {(e['ref'], e['pad'], e['side'], e['span'], e['via_x'], e['via_y']) for e in va})
    ka_ = {(e['ref'], e['pad'], e['side'], e['span'], e['via_x'], e['via_y']) for e in va}
    P('fab_facts via-in-pad table: before %d entries, after %d; new %d, gone %d %s' % (len(vb), len(va), len(new), gone,
                                                                                      sorted(k for k in kb if k not in ka_)))
    for e in new:
        P('   new: %s-%s %s %s %.2f/%.2f (%.3f, %.3f) %s, pad %s via %s -> CSV method: %s' % (
            e['ref'], e['pad'], e['side'], e['span'], e['land'], e['hole'], e['via_x'], e['via_y'], e['position'], e['pad_net'], e['via_net'],
            'resin plug + plate over (VIPPO)' if e['span'] == 'Top-Bot' else 'copper fill + cap flat'))
    thru_new = [e for e in new if e['span'] == 'Top-Bot']
    P('new THROUGH vias in SMD pads (the notes say NONE, Q8): %d' % len(thru_new))
    ok &= not thru_new
    P('c) %s' % ('PASS' if ok else 'CHECK'))
    return ok


# ------------------------------------------------------------------------------------------------ d) L4 jumper
def sec_d(Bb, Ba):
    hdr('d) L4 VCC1V0 jumper by U2: 0.40 -> 0.60 mm')
    ok = True
    box = (7.0, 7.5, 10.5, 9.3)
    inb = lambda t: E.bb_gap(E.Cap(t['x1'], t['y1'], t['x2'], t['y2'], t['width'] / 2).bb, box) <= 0  # noqa: E731
    for name, B in (('before', Bb), ('after', Ba)):
        tr = [t for t in B.tracks if t['net'] == 'VCC1V0' and t['layer'] == 'L4-SIG' and inb(t)]
        P('%-6s L4 VCC1V0 tracks in x 7.0-10.5, y 7.5-9.3: %s' % (name, ['w%.3f (%.3f,%.3f)-(%.3f,%.3f) %.3f mm' % (
            t['width'], t['x1'], t['y1'], t['x2'], t['y2'], math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1'])) for t in tr]))
    jump = [o for o in Ba.obj['L4-SIG'] if o['k'] == 't' and o['net'] == 'VCC1V0' and inb(o['src']) and abs(o['src']['width'] - 0.60) < 0.002]
    P('0.60 mm pieces: %d' % len(jump))
    ok &= len(jump) == 3
    worst = []
    for o in jump:
        c = closest(Ba, 'L4-SIG', o, lambda q: q['net'] != 'VCC1V0', 0.8)
        for d, q in c[:3]:
            rule = board_rule('L4-SIG', 'VCC1V0', q['net'])
            worst.append((d - rule, d, rule, E.desc(o), E.desc(q)))
    worst.sort()
    oldj = [o for o in Bb.obj['L4-SIG'] if o['k'] == 't' and o['net'] == 'VCC1V0' and inb(o['src']) and abs(o['src']['width'] - 0.40) < 0.002]
    P('nearest other-net copper on L4 (gap now, board rule, margin; gap of the same object to the old 0.40 jumper on the before board):')
    seen = set()
    for m, d, rule, a, b in worst:
        if b in seen:
            continue
        seen.add(b)
        twin = [q for q in Bb.obj['L4-SIG'] if E.desc(q) == b]
        g0 = min((E.dist(o['g'], q['g'], 1.0) for o in oldj for q in twin), default=99)
        P('   %.4f mm (rule %.4f, margin %+.4f; before %.4f)  %s' % (d, rule, m, g0, b))
        if len(seen) >= 6:
            break
    ok &= worst[0][0] >= -1e-4
    # every via the jumper meets on L4 (any net), and buried L3-L4 vias of other nets nearby
    met = set()
    for o in jump:
        for d, q in closest(Ba, 'L4-SIG', o, lambda q: q['k'] == 'v', 0.8):
            if d <= 1e-6:
                met.add(q['i'])
    for i in sorted(met):
        v = Ba.vias[i]
        P('   via met by the jumper: %s; stack at that XY: %s' % (E.desc(dict(k='v', src=v)), column_txt(stack_at(Ba, v['x'], v['y'], v['net']))))
        ok &= v['net'] == 'VCC1V0'
    bur = sorted((min(E.dist(o['g'], q['g'], 0.8) for o in jump), E.desc(q)) for q in Ba.obj['L4-SIG']
                 if q['k'] == 'v' and q['net'] != 'VCC1V0' and q['src']['span'] == ('L3-SIG', 'L4-SIG') and min(E.dist(o['g'], q['g'], 0.8) for o in jump) < 99)
    P('   nearest other-net buried L3-L4 vias: %s' % bur[:3])
    tds = [q for q in Ba.obj['L4-SIG'] if q['k'] == 'r' and q['src']['teardrop'] and q['net'] == 'VCC1V0' and any(E.dist(o['g'], q['g'], 0.1) <= 1e-6 for o in jump)]
    P('   L4 teardrops on the jumper: %d' % len(tds))
    t_cu = mil(board_param(Ba, 'LAYER3COPTHICK'))
    L = sum(math.hypot(o['src']['x2'] - o['src']['x1'], o['src']['y2'] - o['src']['y1']) for o in jump)
    old = [t for t in Bb.tracks if t['net'] == 'VCC1V0' and t['layer'] == 'L4-SIG' and inb(t) and abs(t['width'] - 0.40) < 0.002]
    L0 = sum(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) for t in old)
    rho = 1.72e-8
    P('resistance (rho 1.72e-8 ohm m, L4 copper %.4f mm from Board6 LAYER3COPTHICK, centre-line length, 20 C): before 0.40 x %.3f mm = %.2f mOhm, after 0.60 x %.3f mm = %.2f mOhm'
      % (t_cu, L0, rho * L0 * 1e-3 / (0.40e-3 * t_cu * 1e-3) * 1e3, L, rho * L * 1e-3 / (0.60e-3 * t_cu * 1e-3) * 1e3))
    P('d) %s' % ('PASS' if ok else 'CHECK'))
    return ok


# ------------------------------------------------------------------------------------------------ e) hole to hole, joints of new vias
def dielectrics(span):
    a, b = sorted((E.STACK.index(span[0]), E.STACK.index(span[1])))
    return set(range(a, b))


def hole_gap_pad(p, x, y, r):
    s = {(z['ref'], z['pad']): z for z in E.FACTS['slots']}.get((p['ref'], p['pad']))
    if s:
        h = (s['length'] - s['width']) / 2
        a = (p['x'] - h, p['y'], p['x'] + h, p['y']) if s['axis'] == 'x' else (p['x'], p['y'] - h, p['x'], p['y'] + h)
        return E.seg_pt(*a, x, y) - s['width'] / 2 - r
    return math.hypot(p['x'] - x, p['y'] - y) - p['hole'] / 2 - r


def sec_e(Bb, Ba):
    hdr('e) hole to hole for every new via (>= 0.24 edge to edge where two holes share a dielectric; drilled pads of any net)')
    kb, ka = {E.vkey(v) for v in Bb.vias}, {E.vkey(v) for v in Ba.vias}
    new = [v for v in Ba.vias if E.vkey(v) not in kb]
    gone = [v for v in Bb.vias if E.vkey(v) not in ka]
    P('vias: before %d, after %d; new %d, removed %d' % (len(Bb.vias), len(Ba.vias), len(new), len(gone)))
    P('   new by type: %s' % dict(collections.Counter('%s %.2f/%.2f %s' % (E.fab_span(v), v['size'], v['hole'], v['net']) for v in new)))
    for v in gone:
        P('   removed: %s' % E.desc(dict(k='v', src=v)))
    drilled = [p for p in Ba.pads if p['hole'] > 0]
    pairs = []
    for v in new:
        dv = dielectrics(v['span'])
        for w in Ba.vias:
            if w is v or not dv & dielectrics(w['span']):
                continue
            g = math.hypot(v['x'] - w['x'], v['y'] - w['y']) - (v['hole'] + w['hole']) / 2
            if g < 1.0:
                pairs.append((g, E.desc(dict(k='v', src=v)), E.desc(dict(k='v', src=w))))
        for p in drilled:
            g = hole_gap_pad(p, v['x'], v['y'], v['hole'] / 2)
            if g < 1.5:
                pairs.append((g, E.desc(dict(k='v', src=v)), 'drilled pad %s-%s drill %.2f (%.3f, %.3f)' % (p['ref'], p['pad'], p['hole'], p['x'], p['y'])))
    pairs = sorted(set(pairs))
    nb = [x for x in pairs if x[0] < 0.24 - 1e-4]
    P('pairs within 1.0 mm (via) / 1.5 mm (pad) that share a dielectric: %d; under 0.24: %d' % (len(pairs), len(nb)))
    for g, a, b in pairs[:8]:
        P('   %.4f  %s  |  %s' % (g, a, b))
    # cross-check with the board's own gate, tools/hole_gate.py pairs() (layer names as that tool spells them)
    import hole_gate
    nm = {'Top': 'Top Layer', 'Bottom': 'Bottom Layer'}
    cv = lambda v: dict(net=v['net'], x=v['x'], y=v['y'], hole=v['hole'], span=[nm.get(v['span'][0], v['span'][0]), nm.get(v['span'][1], v['span'][1])])  # noqa: E731
    rest = [cv(v) for v in Ba.vias if E.vkey(v) not in {E.vkey(n) for n in new}]
    pads = [dict(ref=p['ref'], pad=p['pad'], net=p['net'], x=p['x'], y=p['y'], drill=p['hole'], plated=True) for p in Ba.pads]
    hg = hole_gate.pairs({'vias': [cv(v) for v in new]}, {'vias': rest}, 0.24, pads)
    newset = {(round(v['x'], 4), round(v['y'], 4)) for v in new}
    hg_new = [b for b in hg if (round(b[1]['x'], 4), round(b[1]['y'], 4)) in newset or (round(b[2]['x'], 4), round(b[2]['y'], 4)) in newset]
    P('tools/hole_gate.py pairs() on the saved board, pairs with a new via under 0.24: %d (all pairs on the board: %d)' % (len(hg_new), len(hg)))
    for b in sorted(hg, key=lambda z: z[0])[:5]:
        P('   ', hole_gate.show(b))
    ok = not nb and not hg_new
    # Q8 of the fab notes: no through-via land may reach a solder-mask opening (the packager raises otherwise); hole edge >= 0.075 from it
    import pad_gate
    exp_rules = pad_gate.mask_rules(pad_gate.read_rules(E.AFTER))[0]
    man = E.pad_mask_manual(E.AFTER)
    for name, B in (('before', Bb), ('after', Ba)):
        worst = []
        for v in (v for v in B.vias if tuple(v['span']) == ('Top', 'Bottom')):
            for L in ('Top', 'Bottom'):
                c = E.Cap(v['x'], v['y'], v['x'], v['y'], 0)
                for q in B.near(L, c.bb, 1.2):
                    if q['k'] != 'p' or not q['smd']:
                        continue
                    sp = q['src']
                    e = man.get((sp['ref'] or '', sp['pad'], round(sp['x'], 3), round(sp['y'], 3)))
                    if e is None:
                        e = pad_gate.expansion(exp_rules, sp['ref']) if sp['ref'] else 0.05
                    dc = E.dist(c, q['g'], 1.5)                         # via centre to pad copper
                    worst.append((dc - v['size'] / 2 - e, dc - v['hole'] / 2 - e, L, E.desc(dict(k='v', src=v)), E.desc(q), e))
        worst.sort()
        new_k = {E.vkey(n) for n in new}
        P('%-6s through-via land to the nearest SMD mask opening (pad + its expansion; fiducials: their manual expansion): smallest %.4f mm '
          '(hole edge %.4f) %s %s | %s; lands reaching an opening: %d' % (name, worst[0][0], worst[0][1], worst[0][2], worst[0][3], worst[0][4],
                                                                         sum(1 for w in worst if w[0] < 0)))
        if name == 'after':
            ok &= worst[0][0] >= 0 and worst[0][1] >= 0.075
            nw = [w for w in worst if any(('(%.3f, %.3f)' % (n[1], n[2])) in w[3] for n in new_k)]
            if nw:
                P('       new through vias: smallest land to opening %.4f mm (%s | %s, expansion %.3f)' % (nw[0][0], nw[0][3], nw[0][4], nw[0][5]))
            c38 = [w for w in worst if 'C38-' in w[4]]
            if c38:
                P('       new C38 openings: nearest through-via land %.4f mm, hole edge %.4f (%s | %s)' % (c38[0][0], c38[0][1], c38[0][3], c38[0][4]))
    P('fiducial pads with a manual mask expansion: %s' % sorted((k[1], k[2], k[3], round(e, 3)) for k, e in man.items() if not k[0]))
    fd = [(k, e) for k, e in man.items() if not k[0]]
    near_fd = sorted((math.hypot(v['x'] - k[2], v['y'] - k[3]) - v['size'] / 2 - (0.5 + e), E.desc(dict(k='v', src=v)), k[1]) for v in new for k, e in fd)
    P('new via land to the nearest fiducial mask opening (dot 1.0 mm + expansion): %.3f mm (%s, %s)' % near_fd[0])
    # stacked drill sites (vias of one net at one XY), as fab_facts counts them for the notes (Q3)
    for name, B in (('before', Bb), ('after', Ba)):
        c = collections.Counter(collections.Counter((v['net'], round(v['x'], 4), round(v['y'], 4)) for v in B.vias).values())
        P('%-6s drill sites by stack depth (vias at one XY): %s' % (name, dict(sorted(c.items()))))
    # joints: each new via (with its stack) must meet same-net copper on two layers at least (no antenna)
    P('joints of every new via (with the vias stacked on it): same-net copper touched, by layer')
    seen = set()
    weak = []
    for v in new:
        k = (round(v['x'], 4), round(v['y'], 4))
        if k in seen:
            continue
        seen.add(k)
        j = via_joints(Ba, Ba.vias.index(v))
        layers = {L for L, _ in j}
        st = stack_at(Ba, v['x'], v['y'], v['net'])
        P('   %-26s %-46s %s' % ('(%.3f, %.3f) %s' % (v['x'], v['y'], v['net']), column_txt(st), dict(sorted(j.items()))))
        if len(layers) < 2:
            weak.append(k)
    P('new via sites joined on fewer than two layers: %d %s' % (len(weak), weak))
    ok &= not weak
    P('e) %s' % ('PASS' if ok else 'CHECK'))
    return ok


# ------------------------------------------------------------------------------------------------ f) teardrops
WINDOWS_PKG = {'bottom': ((2.6, 5.2), (45.6, 48.2)), 'top': ((2.6, 5.2), (45.6, 48.2)), 'left': ((2.6, 5.2),)}   # package_fabrication_release.py
TABS_PLAN = [[2.6, 0, 5.2, 1.0, 'tab S-W'], [45.6, 0, 48.2, 1.0, 'tab S-E'], [2.6, 21.86, 6.0, 22.86, 'tab N-W'],
             [45.6, 21.86, 48.2, 22.86, 'tab N-E'], [0, 2.6, 1.0, 5.2, 'tab W']]                                     # plan.py TABS


def windows():
    w = []
    for edge, spans in WINDOWS_PKG.items():
        for lo, hi in spans:
            w.append((lo, 0.0, hi, 1.0, 'pkg bottom') if edge == 'bottom' else (lo, E.H - 1.0, hi, E.H, 'pkg top') if edge == 'top'
                     else (0.0, lo, 1.0, hi, 'pkg left'))
    return w + [tuple(t) for t in TABS_PLAN]


def sec_f(Bb, Ba):
    hdr('f) teardrops (ShapeBasedRegions6, flags1 bit 0x10)')
    P('teardrop regions: before %d, after %d' % (sum(r['teardrop'] for r in Bb.regions), sum(r['teardrop'] for r in Ba.regions)))
    win = [(E.Poly([[(a, b), (c, b), (c, d), (a, d)]]), n) for a, b, c, d, n in windows()]
    rows = []
    ok = True
    stats = collections.Counter()
    exp = 0.05                                                     # board solder-mask expansion (pad_gate rule 'All' 0.05)
    for L in E.STACK:
        for o in B_obj_teardrops(Ba, L):
            g = o['g']
            eg = E.edge_gap_pts(g.rings[0])
            wh = [n for w, n in win if E.dist(g, w, 0.01) <= 1e-6]
            anch = [q for d, q in closest(Ba, L, o, lambda q: q['net'] == o['net'] and (q['k'] == 'v' or (q['k'] == 'p' and not q['smd'])), 0.05) if d <= 1e-6]
            smd = [(d, q) for d, q in closest(Ba, L, o, lambda q: q['k'] == 'p' and q['smd'], 0.2) if d <= exp]
            trk = [q for d, q in closest(Ba, L, o, lambda q: q['net'] == o['net'] and q['k'] == 't', 0.05) if d <= 1e-6]
            foreign = closest(Ba, L, o, lambda q: q['net'] != o['net'] and q['k'] != 'r' or (q['k'] == 'r' and q['net'] != o['net'] and not q['src']['teardrop']), 0.3)
            fg = foreign[0][0] if foreign else 99
            fr = board_rule(L, o['net'], foreign[0][1]['net']) if foreign else 0
            kinds = sorted({('via ' + E.fab_span(q['src'])) if q['k'] == 'v' else 'TH pad' for q in anch})
            stats[(L, 'anchor ' + ('+'.join(kinds) if kinds else 'NONE'))] += 1
            smd_txt = ';'.join('%s-%s %.3f%s' % (q['src']['ref'] or 'free', q['src']['pad'], d, ' (via in this pad)' if any(
                E.dist(a['g'], q['g'], 0.01) <= 1e-6 for a in anch if a['k'] == 'v') else '') for d, q in smd)
            rows.append(dict(layer=L, net=o['net'], x0=g.bb[0], y0=g.bb[1], x1=g.bb[2], y1=g.bb[3], area=g.area(), edge=eg, tabs='|'.join(wh),
                             anchor='|'.join(E.desc(q) for q in anch), tracks=len(trk), smd=smd_txt, foreign=fg, rule=fr))
    P('per layer and anchor: %s' % dict(sorted(stats.items())))
    n_none = sum(1 for r in rows if not r['anchor'])
    n_trk0 = sum(1 for r in rows if r['tracks'] == 0)
    n_edge = [r for r in rows if r['edge'] < 0.40 - 1e-4]
    n_tab = [r for r in rows if r['tabs']]
    n_smd = [r for r in rows if r['smd']]
    n_fg = [r for r in rows if r['foreign'] < r['rule'] - 1e-4]
    P('teardrops with no via / TH-pad anchor (track-joint teardrops): %d' % n_none)
    P('teardrops touching no track of their net: %d' % n_trk0)
    P('smallest board-edge distance: %.4f mm (%s); under 0.40: %d' % (min(r['edge'] for r in rows), min(rows, key=lambda r: r['edge'])['anchor'][:90], len(n_edge)))
    P('inside a panel tab window (package_fabrication_release.py windows, 1.0 mm deep; plan.py TABS): %d %s' % (len(n_tab), [(r['layer'], r['tabs'], r['anchor'][:60]) for r in n_tab[:6]]))
    P('within the 0.05 mm mask expansion of an SMD pad (copper of the teardrop could show in that pad opening): %d' % len(n_smd))
    for r in n_smd[:40]:
        P('   %-7s %-12s %s | anchor %s' % (r['layer'], r['net'], r['smd'], r['anchor'][:80]))
    rmin = min(rows, key=lambda r: r['foreign'])
    rmar = min(rows, key=lambda r: r['foreign'] - r['rule'])
    P('teardrop to other-net copper under the board rule: %d; smallest gap %.4f mm (%s %s, rule %.4f); smallest margin %+.4f (%s %s gap %.4f rule %.4f)' % (
        len(n_fg), rmin['foreign'], rmin['layer'], rmin['anchor'][:60], rmin['rule'], rmar['foreign'] - rmar['rule'], rmar['layer'],
        rmar['anchor'][:60], rmar['foreign'], rmar['rule']))
    # how much teardrop copper is bared by the pad's solder-mask opening beyond the pad (and beyond the track / via land already there)
    import pad_gate
    exp_rules = pad_gate.mask_rules(pad_gate.read_rules(E.AFTER))[0]
    P('teardrop copper inside an SMD pad mask opening (Rules6 SolderMaskExpansion per part) but outside the pad: raster 0.004 mm')
    worst = []
    for L in E.STACK:
        for o in B_obj_teardrops(Ba, L):
            for d, q in closest(Ba, L, o, lambda q: q['k'] == 'p' and q['smd'] and q['net'] == o['net'], 0.2):
                if d > 0.05 or not q['src']['ref']:
                    continue
                pd = FF.pad_view(q['src'], L)
                e = pad_gate.expansion(exp_rules, q['src']['ref'])
                hx, hy, rr = FF.pad_core(pd)
                same = [z for dz, z in closest(Ba, L, o, lambda z: z['net'] == o['net'] and z['k'] in 'tv', 0.05) if dz <= 1e-6]
                bb = o['g'].bb
                st = 0.004
                tot = add = 0
                y = bb[1] + st / 2
                while y < bb[3]:
                    x = bb[0] + st / 2
                    while x < bb[2]:
                        if o['g'].inside(x, y):
                            u, v = FF.pad_frame(pd, x, y)
                            dd = FF.point_rect_dist(u, v, hx, hy)
                            in_open = (abs(u) <= hx + rr + e and abs(v) <= hy + rr + e) if rr == 0 else dd <= rr + e
                            in_pad = dd <= rr if rr else (abs(u) <= hx and abs(v) <= hy)
                            if in_open and not in_pad:
                                tot += 1
                                pt = E.Cap(x, y, x, y, 0)
                                if not any(E.dist(pt, z['g'], 0.01) <= 0 for z in same):
                                    add += 1
                        x += st
                    y += st
                if tot:
                    worst.append((add * st * st, tot * st * st, e, L, '%s-%s' % (q['src']['ref'], q['src']['pad']), pd['sx'] * pd['sy'], E.desc(o)[:70]))
    worst.sort(reverse=True)
    for a, t, e, L, pn, pa, dsc in worst:
        P('   %-7s %-9s opening +%.3f: teardrop copper bared %.5f mm2, of it not already track / via land %.5f mm2 (pad %.4f mm2, +%.1f%%)  %s' % (
            L, pn, e, t, a, pa, 100 * a / pa, dsc))
    P('teardrops that bare extra copper in an SMD pad opening: %d; largest %.5f mm2' % (sum(1 for w in worst if w[0] > 0), worst[0][0] if worst else 0))
    with open(E.SCRATCH + '/teardrops.csv', 'w', newline='\n') as f:
        f.write('layer,net,x0,y0,x1,y1,area_mm2,edge_mm,tab_windows,anchor,tracks,smd_pads_within_0.05,foreign_gap,rule\n')
        for r in rows:
            f.write('%s,%s,%.4f,%.4f,%.4f,%.4f,%.5f,%.4f,%s,"%s",%d,"%s",%.4f,%.3f\n' % (
                r['layer'], r['net'], r['x0'], r['y0'], r['x1'], r['y1'], r['area'], r['edge'], r['tabs'], r['anchor'], r['tracks'], r['smd'], r['foreign'], r['rule']))
    P('every teardrop: %s/teardrops.csv (%d rows)' % (E.SCRATCH, len(rows)))
    ok = not n_none and not n_edge and not n_tab and not n_fg
    smd_on_smd = [r for r in n_smd if '(via in this pad)' not in r['smd']]
    P('f) %s  (SMD-opening proximity reported for judgement: %d near a pad whose via is not in it)' % ('PASS' if ok else 'CHECK', len(smd_on_smd)))
    return ok, rows


def B_obj_teardrops(B, L):
    return [o for o in B.obj[L] if o['k'] == 'r' and o['src']['teardrop']]


# ------------------------------------------------------------------------------------------------ g) microvias
def scan_vias6(path):
    import olefile
    d = olefile.OleFileIO(path).openstream('Vias6/Data').read()
    out = collections.Counter()
    i = 0
    while i + 5 <= len(d):
        t, n = d[i], struct.unpack('<I', d[i + 1:i + 5])[0]
        b = d[i + 5:i + 5 + n]
        i += 5 + n
        if t != 3:
            continue
        pair = (E.LAYID.get(b[29], b[29]), E.LAYID.get(b[30], b[30]))
        size, hole = struct.unpack('<i', b[21:25])[0] * E.U, struct.unpack('<i', b[25:29])[0] * E.U
        out[(pair, round(size, 3), round(hole, 3), b[312] if len(b) > 312 else None)] += 1
    return out


def sec_g(Bb, Ba):
    hdr('g) microvia marking')
    cmd = [sys.executable, '-B', E.TOOLS + '/mark_microvias.py', E.AFTER, '--expect', '1334', '--verify']
    r = subprocess.run(cmd, capture_output=True, text=True)
    P('$ python -B tools/mark_microvias.py <saved PcbDoc> --expect 1334 --verify   (exit %d)' % r.returncode)
    for line in (r.stdout + r.stderr).strip().splitlines():
        P('   ' + line)
    adj = {('Top', 'L2-GND'), ('L2-GND', 'L3-SIG'), ('L4-SIG', 'L5-VCC3V3'), ('L5-VCC3V3', 'Bottom')}
    res = {}
    for name, path in (('before', E.BEFORE), ('after', E.AFTER)):
        c = scan_vias6(path)
        P('%-6s Vias6 by layer pair, land/hole, byte 312 (0 regular, 1 microvia):' % name)
        for k, n in sorted(c.items(), key=lambda kv: (E.STACK.index(kv[0][0][0]), E.STACK.index(kv[0][0][1]), kv[0][1])):
            tag = ''
            pair = tuple(sorted(k[0], key=E.STACK.index))
            if pair in adj and k[3] != 1:
                tag = '  <- adjacent-layer laser NOT marked'
            if pair not in adj and k[3] == 1:
                tag = '  <- marked microvia but not an adjacent laser pair'
            P('   %-22s %.2f/%.2f  type %s  x%d%s' % ('%s-%s' % k[0], k[1], k[2], k[3], n, tag))
        res[name] = c
    lasers = lambda c: sum(n for k, n in c.items() if tuple(sorted(k[0], key=E.STACK.index)) in adj)  # noqa: E731
    unmarked = sum(n for k, n in res['after'].items() if tuple(sorted(k[0], key=E.STACK.index)) in adj and k[3] != 1)
    P('adjacent-layer lasers: before %d, after %d (+%d); after, not marked: %d' % (lasers(res['before']), lasers(res['after']),
                                                                              lasers(res['after']) - lasers(res['before']), unmarked))
    ok = r.returncode == 0 and unmarked == 0 and lasers(res['after']) == 1334
    P('g) %s' % ('PASS' if ok else 'CHECK'))
    return ok


def main():
    want = sys.argv[1:] or ['all']
    if 'all' in want:
        want = list('abcdefg')
    os.makedirs(E.SCRATCH, exist_ok=True)
    Bb, Ba = E.Board(E.BEFORE), E.Board(E.AFTER)
    P('saved board  %s md5 %s' % (E.AFTER, Ba.md5))
    P('before board %s md5 %s' % (E.BEFORE, Bb.md5))
    res = {}
    for s in want:
        f = {'a': sec_a, 'b': sec_b, 'c': sec_c, 'd': sec_d, 'e': sec_e, 'f': sec_f, 'g': sec_g}[s]
        r = f(Bb, Ba)
        res[s] = r[0] if isinstance(r, tuple) else r
    hdr('SUMMARY ' + ' '.join('%s=%s' % (k, 'PASS' if v else 'CHECK') for k, v in res.items()))
    with open(E.SCRATCH + '/elec_check_%s.txt' % ''.join(want), 'w', newline='\n') as f:
        f.write('\n'.join(OUT) + '\n')


if __name__ == '__main__':
    main()
