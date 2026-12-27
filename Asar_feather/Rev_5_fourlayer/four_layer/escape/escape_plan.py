"""Escape study, step 2: ring-by-ring U1 escape on A4, C4 and a non-HDI four-layer board.

    python -B escape_plan.py           (needs u1_balls.json from u1_map.py and ../rev4_model.json)

All geometry is exact (centres from the board, U1 lands 0.25 mm round, 0.5 mm pitch). Tracks 0.0762 mm.
Clearance is judged at 0.0762 (Rev 4's board rule, docs/drc_rev4.drc line 18) and, where it matters, at 0.09.
"""
import json, math, collections, os

HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(HERE, 'u1_balls.json')))
M = json.load(open(os.path.join(HERE, '..', 'rev4_model.json')))
B = D['balls']; X0, Y0, P = D['x0'], D['y0'], D['pitch']
G = {(b['i'], b['j']): b for b in B}
PAD = 0.25; W = 0.0762; C3 = 0.0762
xy = lambda i, j: (X0 + i * P, Y0 + j * P)
ring = lambda i, j: min(i, j, 18 - i, 18 - j) + 1


def loc(s, a, d):
    """side-local (along a, depth d: 0 = ring 1) -> grid (i, j)"""
    return {'N': (a, 18 - d), 'S': (a, d), 'W': (d, a), 'E': (18 - d, a)}[s]


def out_dir(s):
    return {'N': (0, 1), 'S': (0, -1), 'W': (-1, 0), 'E': (1, 0)}[s]


def rect_seg_clear(rx, ry, hw, hh, x1, y1, x2, y2):
    """min distance from segment to an axis-aligned rectangle (sampled every 5 um)"""
    n = max(2, int(math.hypot(x2 - x1, y2 - y1) / 0.005))
    best = 9
    for k in range(n + 1):
        u = k / n; x = x1 + u * (x2 - x1); y = y1 + u * (y2 - y1)
        best = min(best, math.hypot(max(abs(x - rx) - hw, 0), max(abs(y - ry) - hh, 0)))
    return best


def sig(b):
    """needs its own escape: signals + the routed supplies (VCCADC, VCC1V8 outside the core)"""
    return b['cls'] == 'S' or (b['cls'] == 'P' and b['net'] in ('VCCADC', 'VCC1V8'))


out = []
pr = lambda *a: out.append(' '.join(str(x) for x in a))

# ---------------------------------------------------------------- 1. land / site arithmetic
pr('== 1. Via sites around U1 (0.25 round lands, 0.5 mm pitch): copper clearance land-edge to pad-edge')
pr('   land  hole  kind                      moat site(0.5)  interstitial(0.354)  gap adj sites  3mil track between adj sites')
for land, hole, kind in ((0.25, 0.10, 'laser small'), (0.27, 0.15, 'buried (Rev 4)'), (0.30, 0.15, 'laser / PCBWay min mech.'),
                         (0.35, 0.20, 'through 0.20/0.35'), (0.50, 0.20, 'through, PCBWay std 6 mil ring')):
    ms = P - PAD / 2 - land / 2
    it = P * math.sqrt(2) / 2 - PAD / 2 - land / 2
    gap = P - land
    pr('   %.2f  %.2f  %-24s  %.3f %-4s       %.3f %-10s      %.3f          %s' % (
        land, hole, kind, ms, 'ok' if ms >= C3 else 'NO', it,
        'ok(0.09)' if it >= 0.09 else ('ok(3mil)' if it >= C3 else 'NO'), gap,
        'yes (%.4f)' % ((gap - W) / 2) if (gap - W) / 2 >= C3 else 'no (%.4f)' % ((gap - W) / 2)))
pr('   aspect ratio of a through hole: 1.6 mm / 0.20 = %.1f:1, 1.6/0.15 = %.1f:1, 1.2/0.15 = %.1f:1 (PCBWay normal <= 8, 8-10 medium, >12 refused)'
   % (1.6 / 0.2, 1.6 / 0.15, 1.2 / 0.15))
pr('   plane webs between two lands at 0.5 mm with plane clearance pc: web = 0.5 - land - 2 pc')
for land in (0.25, 0.27, 0.35):
    pr('     land %.2f: pc 0.0762 -> %.3f   pc 0.10 -> %.3f   pc 0.175 -> %.3f   (diagonal 0.707: %.3f / %.3f / %.3f)' % (
        land, 0.5 - land - 2 * 0.0762, 0.5 - land - 0.2, 0.5 - land - 0.35, 0.7071 - land - 2 * 0.0762, 0.7071 - land - 0.2, 0.7071 - land - 0.35))

# ---------------------------------------------------------------- 2. Top channels between ring-1 balls
pr('\n== 2. Top channels: one 0.0762 track between two ring-1 lands has 0.0869 clearance -> open at 3 mil, CLOSED at 0.09')
pr('   18 half-column channels per side; a ring-2 ball at along a may take channel a-0.5 or a+0.5; a ring-3 ball the same,')
pr('   through the ring-2 row as well; each channel carries one track. Maximum matching per side:')


def side_balls(s, d, pred):
    r = []
    for a in range(19):
        ij = loc(s, a, d)
        b = G.get(ij)
        if b and b['ring'] == d + 1 and b['side'] == s and pred(b): r.append((a, b))
    return r


def match(cands):
    """cands: list of (key, [channels]) -> dict key->channel, maximum bipartite matching (augmenting paths)"""
    own = {}; got = {}

    def aug(k, seen):
        for c in cands_d[k]:
            if c in seen: continue
            seen.add(c)
            if c not in own or aug(own[c], seen):
                own[c] = k; got[k] = c; return True
        return False
    cands_d = dict(cands)
    for k, _ in cands: aug(k, set())
    return got


top = {}
pr('   side  r2 sig  r2 on Top   r3 sig  r2+r3 on Top (r2 first)   ring-2 sig that cannot reach a Top channel')
for s in 'NSWE':
    r2 = side_balls(s, 1, sig); r3 = side_balls(s, 2, sig)
    ch = lambda a: [c for c in (a - 1, a) if 0 <= c <= 17]          # channel c sits between ring-1 balls c and c+1
    m2 = match([(('r2', a), ch(a)) for a, b in r2])
    m23 = match([(('r2', a), ch(a)) for a, b in r2] + [(('r3', a), ch(a)) for a, b in r3])
    miss = [b['net'] for a, b in r2 if ('r2', a) not in m2]
    top[s] = dict(r2=r2, r3=r3, m2=m2, m23=m23)
    pr('   %-4s  %6d  %9d   %6d  %6d of %-3d (%d r3)         %s' % (s, len(r2), len(m2), len(r3), len(m23), len(r2) + len(r3),
                                                            sum(1 for k in m23 if k[0] == 'r3'), miss or '-'))

# ---------------------------------------------------------------- 3. Bottom obstacles in the ring band
caps = collections.defaultdict(list)
for p in M['pads']:
    if p['layers'] == ['Bottom Layer'] and X0 - 1.0 < p['x'] < X0 + 10.0 and Y0 - 1.0 < p['y'] < Y0 + 10.0:
        caps[p['ref']].append(p)
botpads = [p for ps in caps.values() for p in ps]


def lane_free(x1, y1, x2, y2, net, extra=(), clr=C3):
    """is a 0.0762 Bottom track from (x1,y1) to (x2,y2) clear (3 mil) of every bottom pad and extra land?"""
    hit = []
    for p in botpads:
        if p['net'] == net: continue
        if rect_seg_clear(p['x'], p['y'], p['w'] / 2, p['h'] / 2, x1, y1, x2, y2) < W / 2 + clr - 1e-6: hit.append(p['ref'])
    for (lx, ly, land, ln) in extra:
        if ln == net: continue
        dx, dy = x2 - x1, y2 - y1; L = dx * dx + dy * dy
        t = max(0, min(1, ((lx - x1) * dx + (ly - y1) * dy) / L)) if L else 0
        if math.hypot(x1 + t * dx - lx, y1 + t * dy - ly) < land / 2 + W / 2 + clr - 1e-6: hit.append('land')
    return sorted(set(hit))


def land_free(x, y, land, net):
    return sorted(set(p['ref'] for p in botpads if p['net'] != net and
                      math.hypot(max(abs(x - p['x']) - p['w'] / 2, 0), max(abs(y - p['y']) - p['h'] / 2, 0)) < land / 2 + C3))


def bottom_escape(assign, label, clr=C3, quiet=False):
    """assign: {(i,j): 'B'} balls whose stack lands on Bottom at the ball (0.25 laser land). Each leaves outward on
    Bottom in its own column (lane offset 0) or, if blocked, a half-column (+-0.25); returns per-ball result"""
    res = {}
    lands = [(xy(i, j)[0], xy(i, j)[1], 0.25, G[(i, j)]['net']) for (i, j) in assign]
    used = collections.defaultdict(set)
    for (i, j) in sorted(assign, key=lambda ij: ring(*ij)):           # ring 2 first, then ring 3
        b = G[(i, j)]; s = b['side']; dx, dy = out_dir(s); x, y = xy(i, j)
        lf = land_free(x, y, 0.25, b['net'])
        if lf: res[(i, j)] = ('land collides', lf); continue
        ok = None
        for off in (0, -0.25, 0.25):
            px, py = (-dy * off, dx * off) if s in 'NS' else (dy * off, -dx * off)
            key = round(((x + px) if s in 'NS' else (y + py)), 3)
            if key in used[s]: continue
            depth = b['ring'] - 1
            x1, y1 = x + px + dx * (0.25 if off else 0), y + py + dy * (0.25 if off else 0)
            x2, y2 = x + px + dx * (depth * P + 0.9), y + py + dy * (depth * P + 0.9)
            others = [l for l in lands if (l[0], l[1]) != (x, y)]
            h = lane_free(x1, y1, x2, y2, b['net'], others, clr)
            if not h: ok = off; used[s].add(key); break
        res[(i, j)] = ('ok lane %+.2f' % ok, []) if ok is not None else ('blocked', lane_free(x, y, x + dx * (b['ring'] * P + 0.4), y + dy * (b['ring'] * P + 0.4), b['net']))
    n_ok = sum(1 for v in res.values() if v[0].startswith('ok'))
    if quiet: return res, None
    pr('   %s: %d balls land on Bottom; %d leave outward on Bottom, %d do not' % (label, len(assign), n_ok, len(assign) - n_ok))
    bad = collections.Counter()
    for ij, (st, why) in sorted(res.items()):
        if not st.startswith('ok'):
            for r in why or ['?']: bad[r] += 1
            pr('     %-14s ring %d %s (%d,%d): %s %s' % (G[ij]['net'], G[ij]['ring'], G[ij]['side'], ij[0], ij[1], st, ','.join(why)))
    return res, bad


pr('\n== 3. Bottom parts within 1 mm of the U1 field (all 0201, 0.30 x 0.30 lands at 0.6 mm):')
for r, ps in sorted(caps.items()):
    gi = [((p['x'] - X0) / P, (p['y'] - Y0) / P) for p in ps]
    band = ['ring %d' % ring(min(18, max(0, round(a))), min(18, max(0, round(c)))) for a, c in gi]
    pr('   %-5s %s  grid %s  -> %s' % (r, '/'.join(p['net'] for p in ps), ' '.join('(%.1f,%.1f)' % g for g in gi), ','.join(sorted(set(band)))))

# ---------------------------------------------------------------- 4. A4: Top + Bottom only
pr('\n== 4. A4 (Top / L2 GND / L3 VCC3V3 / Bottom), 1+2+1: per ball')
pr('   ring 1 sig -> Top, own column.  GND anywhere -> laser Top>L2 in pad.  VCC3V3 -> laser + buried to L3 in pad.')
pr('   ring 2/3 sig -> Top channel (3 mil) or full stack in pad (laser Top>L2 + buried L2>L3 + laser L3>Bot) -> Bottom.')
# (a) everything ring 2/3 down to Bottom (the 0.09-rule case: no Top channel exists)
allB = {(b['i'], b['j']) for b in B if b['ring'] in (2, 3) and sig(b)}
rA, badA = bottom_escape(allB, 'A4 at 0.09 (no Top channels, no Bottom half-columns): all %d ring-2/3 signals to Bottom' % len(allB), clr=0.09)
rA0, _ = bottom_escape(allB, 'A4, everything to Bottom, at 3 mil', quiet=False)
botblk = {ij for ij, v in rA0.items() if not v[0].startswith('ok')}
# (b) 3 mil: Top channels first (ring 2 then ring 3), the rest to Bottom
onTop = set()
for s in 'NSWE':
    ch = lambda a: [c for c in (a - 1, a) if 0 <= c <= 17]
    cl = [(('r2', a), ch(a)) for a, b in top[s]['r2']] + [(('r3', a), ch(a)) for a, b in top[s]['r3']]
    cl.sort(key=lambda kc: (loc(s, kc[0][1], 1 if kc[0][0] == 'r2' else 2) not in botblk, kc[0][0]))
    for k in match(cl):
        onTop.add(loc(s, k[1], 1 if k[0] == 'r2' else 2))
    pr('   %s: Top tracks leaving the edge = %d ring-1 + %d channel = %d' % (s, len(side_balls(s, 0, sig)),
       sum(1 for ij in onTop if G[ij]['side'] == s), len(side_balls(s, 0, sig)) + sum(1 for ij in onTop if G[ij]['side'] == s)))
restB = allB - onTop
rA3, badA3 = bottom_escape(restB, 'A4 at 3 mil: %d on Top channels, the other %d to Bottom' % (len(onTop & allB), len(restB)))

# ---------------------------------------------------------------- 5. C4: Top + L3 + Bottom
pr('\n== 5. C4 (Top / L2 GND / L3 SIG / Bottom), 1+2+1')
pr('   ring 2 sig -> laser + buried in pad -> L3, own column under ring 1 (ring 1 has no L3 copper): always free.')
pr('   ring 3 sig on L3 would pass between two ring-2 buried lands 0.27: gap 0.23, clearance %.4f (0.7 um over 3 mil): not usable.'
   % ((0.5 - 0.27 - W) / 2))
r3 = {(b['i'], b['j']) for b in B if b['ring'] == 3 and sig(b)}
r2sig_cols = {}
freeL3 = 0
for (i, j) in r3:
    b = G[(i, j)]; s = b['side']; dx, dy = out_dir(s)
    i2, j2 = i + dx, j + dy                                          # the ring-2 ball in the same column
    b2 = G.get((i2, j2))
    if b2 and not sig(b2) and not (b2['cls'] == 'P' and b2['net'] == 'VCC3V3'): freeL3 += 1
pr('   ring-3 signals whose ring-2 neighbour (same column) has no L3 land (GND / unused) -> could leave on L3 straight: %d of %d' % (freeL3, len(r3)))
rC, badC = bottom_escape(r3, 'C4: ring-3 signals by full stack to Bottom (ring 2 has no Bottom land)')
rC9, _ = bottom_escape(r3, 'C4 at 0.09 clearance (own columns only)', clr=0.09)
# VIPPO through vias in ring 2 (non-HDI variant): ring-3 moat-via exits need a ring-2 column without a via
pr('   (non-HDI variant, ring 2 with plated-over through vias 0.15/0.30): ring-3 signals per side vs ring-2 columns without a via:')
for s_ in 'NSWE':
    n3 = len(side_balls(s_, 2, sig)); n2 = len(side_balls(s_, 1, lambda b: not sig(b) and b['net'] != 'VCC3V3'))
    pr('     %s: ring-3 signals %d, ring-2 positions with no via needed (GND joined / unused) %d -> %s' % (s_, n3, n2, 'ok' if n2 >= n3 else 'short by %d' % (n3 - n2)))
pr('   VCC3V3 is not a plane on C4: %d VCC3V3 balls in rings 1-3 and %d in the core need routed copper' % (
    sum(1 for b in B if b['net'] == 'VCC3V3' and b['ring'] <= 3), sum(1 for b in B if b['net'] == 'VCC3V3' and b['ring'] >= 7)))

# ---------------------------------------------------------------- 6. core
pr('\n== 6. Core (rings 7-9): same-net clusters (8-connected; a diagonal join passes two foreign lands at 0.19 mm)')
core = {ij: b for ij, b in G.items() if b['ring'] >= 7}
seen = set(); clusters = []
for ij, b in core.items():
    if ij in seen: continue
    comp = []; q = [ij]; seen.add(ij)
    while q:
        c = q.pop(); comp.append(c)
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                n = (c[0] + di, c[1] + dj)
                if n in core and n not in seen and core[n]['net'] == b['net']: seen.add(n); q.append(n)
    clusters.append((b['net'], sorted(comp)))
for net, comp in sorted(clusters):
    edge = sum(1 for c in comp if ring(*c) == 7)
    pr('   %-7s %2d balls, %d on ring 7 (can dog-bone into the moat): %s' % (net, len(comp), edge, ' '.join('(%d,%d)' % c for c in comp)))
empt = [(i, j) for i in range(6, 13) for j in range(6, 13) if (i, j) not in G]
pr('   empty core sites (via sites, 0.20 mm land-to-pad at 0.35 land):', empt)

# ---------------------------------------------------------------- 7. non-HDI
pr('\n== 7. Non-HDI 4L (through vias only)')
pr('   ring 1 sig -> Top own column; ring 1 GND/PWR -> Top stub outward to a via outside U1.')
pr('   ring 2 -> must use a Top channel (3 mil) or a Top neck inward between ring-3 balls to a moat via.')
pr('   ring 3 -> dog-bone inward (0.5 mm) to a ring-4 moat site via; leaves on Bottom/L3 outward in its own column.')
# ring-2 GND/PWR: same-net neighbour in ring 1 or 3?
lone = []
for b in B:
    if b['ring'] == 2 and b['cls'] in 'GP' and not sig(b):
        nb = [G[(b['i'] + di, b['j'] + dj)] for di in (-1, 0, 1) for dj in (-1, 0, 1)
              if (di or dj) and (b['i'] + di, b['j'] + dj) in G and G[(b['i'] + di, b['j'] + dj)]['net'] == b['net']]
        if not any(n['ring'] in (1, 3) for n in nb): lone.append((b['net'], b['side'], b['i'], b['j'], [n['ring'] for n in nb]))
pr('   ring-2 GND/PWR balls with no same-net neighbour in ring 1 or 3 (each then needs a channel): %d %s' % (len(lone), lone))
loneij = [(l[2], l[3]) for l in lone]
pr('   Top channels for ring 2 on a non-HDI board (ring-2 signals + the lone ring-2 GND/PWR), per side:')
for s_ in 'NSWE':
    ch = lambda a: [c for c in (a - 1, a) if 0 <= c <= 17]
    r2 = side_balls(s_, 1, lambda b: sig(b) or (b['i'], b['j']) in loneij)
    mm = match([(a, ch(a)) for a, b in r2])
    pr('     %s: %d need a channel, %d get one, left over %s; channels free for ring-3 / fan-out: %d' % (
        s_, len(r2), len(mm), [b['net'] for a, b in r2 if a not in mm] or '-', 18 - len(mm)))
# moat: ring-3 balls needing a via (sig + PWR; GND may join a GND neighbour) vs ring-4 sites
need = [(b['i'], b['j']) for b in B if b['ring'] == 3 and (sig(b) or b['cls'] == 'P')]
needG = [(b['i'], b['j']) for b in B if b['ring'] == 3 and b['cls'] == 'G']
sites4 = [(i, j) for i in range(3, 16) for j in range(3, 16) if ring(i, j) == 4]


def cand(ij):
    return [s for s in sites4 if abs(s[0] - ij[0]) <= 1 and abs(s[1] - ij[1]) <= 1]


m = match([(ij, cand(ij)) for ij in need])
pr('   ring-3 balls needing their own via (sig + PWR): %d; ring-4 sites: %d; matched straight/diagonal: %d' % (len(need), len(sites4), len(m)))
pr('   unmatched:', [(G[ij]['net'], ij) for ij in need if ij not in m])
free4 = len(sites4) - len(m)
pr('   ring-4 sites left for %d ring-3 GND balls: %d (GND balls can also join a GND neighbour on Top)' % (len(needG), free4))
# Bottom exits of the moat vias (signals only): from the site outward in the site column to past the field
ext = {ij for ij in m if sig(G[ij])}
resN = {}
blocked = collections.Counter()
for ij in ext:
    s4 = m[ij]; b = G[ij]; s = b['side']; dx, dy = out_dir(s); x, y = xy(*s4)
    lf = land_free(x, y, 0.35, b['net'])
    h = lane_free(x, y, x + dx * (3 * P + 1.0), y + dy * (3 * P + 1.0), b['net'])
    if lf or h:
        for r in set(lf + h): blocked[r] += 1
        resN[ij] = lf + h
pr('   moat-via Bottom exits blocked by the Bottom caps (0.35 land / own column, 3 mil): %d of %d; by part: %s' % (len(resN), len(ext), dict(blocked)))
# plane continuity: antipad ring
pr('   plane web: moat vias at adjacent 0.5 mm sites with 0.35 lands leave %.3f (pc 0.10) / %.3f (Rev 4 thru-via plane rule 0.175) mm;'
   % (0.5 - 0.35 - 0.2, 0.5 - 0.35 - 0.35) + ' negative = merged antipads')

# ---------------------------------------------------------------- 8. Top fan-out band just outside U1
pr('\n== 8. Top parts within 1.5 mm outside each U1 edge (they sit in the Top fan-out of rings 1-3)')
for s in 'NSWE':
    if s == 'N': sel = lambda p: Y0 + 18 * P < p['y'] < Y0 + 18 * P + 1.5 and X0 - 1 < p['x'] < X0 + 10
    if s == 'S': sel = lambda p: Y0 - 1.5 < p['y'] < Y0 and X0 - 1 < p['x'] < X0 + 10
    if s == 'W': sel = lambda p: X0 - 1.5 < p['x'] < X0 and Y0 - 1 < p['y'] < Y0 + 10
    if s == 'E': sel = lambda p: X0 + 18 * P < p['x'] < X0 + 18 * P + 1.5 and Y0 - 1 < p['y'] < Y0 + 10
    near = sorted(set(p['ref'] for p in M['pads'] if p['ref'] != 'U1' and 'Top Layer' in p['layers'] and sel(p)))
    dmin = min([abs(p['y'] - (Y0 + 18 * P)) if s == 'N' else abs(Y0 - p['y']) if s == 'S' else abs(X0 - p['x']) if s == 'W'
                else abs(p['x'] - X0 - 18 * P) for p in M['pads'] if p['ref'] != 'U1' and 'Top Layer' in p['layers'] and sel(p)] or [9])
    pr('   %s: nearest Top pad centre %.2f mm beyond the outer ball row; parts %s' % (s, dmin, near))

open(os.path.join(HERE, 'escape_plan.txt'), 'w').write('\n'.join(out) + '\n')
print('\n'.join(out))
