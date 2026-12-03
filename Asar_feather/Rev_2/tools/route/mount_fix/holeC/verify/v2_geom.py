"""Verifier step 2: Level 1 keepout (copper), clearances of all changed copper, NPTH, edge, via types, NO-PLUG,
hole-to-hole. Own code on the PcbDoc decode + the delta (vgeo.load_state)."""
from vgeo import *
st = load_state()
b = st['b']
after = st['after']
new = st['new']
out = []
fails = []
warns = []


def P(*a):
    s = ' '.join(str(x) for x in a)
    print(s)
    out.append(s)


# ---------------- Level 1 keepout (copper), both outer layers, before and after
for tag, objs in (('BEFORE', st['base']), ('AFTER', after)):
    hx, hy = HOLES['C']
    H = Cap(hx, hy, hx, hy, 0)
    for L in (1, 32):
        res = sorted((dist(H, o, R=6), o.desc) for o in objs if o.layer == L and o.kind != 'pour' and
                     not (o.kind == 'pad' and getattr(o, 'ref', '') == 'X2' and getattr(o, 'pad', '') == ''))
        near = [(round(d, 4), s) for d, s in res if d < 2.9]
        P('%s hole C %s: nearest copper %.4f (%s); within 2.9: %d' % (tag, NAME[L], res[0][0], res[0][1], len(near)))
        for d, s in near:
            P('     %.4f %s' % (d, s))
        if tag == 'AFTER' and res[0][0] < 2.50:
            fails.append('Level 1 copper %s %.4f %s' % (NAME[L], res[0][0], res[0][1]))
for p in b['pads']:
    if p['ref'] == 'X2' and not p['plated']:
        P('NPTH pad', round(p['x'], 3), round(p['y'], 3), 'hole %.3f top %s bot %s mid %s' % (p['hole'], p['sizes'][1], p['sizes'][32], p['sizes']['mid']))

# ---------------- net classes (SDRAM inner rule 0.1, SDRAM-CLK inner 0.2)
d = b['d']
cls = collections.defaultdict(set)
for r in split_ascii(d['Classes6/Data']):
    k = kv(r)
    for kk, v in k.items():
        if kk.startswith('M') and kk[1:].isdigit():
            cls[k.get('NAME')].add(v)
sd = cls.get('SDRAM_DATA', set()) | cls.get('SDRAM_ADDR', set()) | cls.get('SDRAM_CTRL', set())
P('SDRAM class nets:', len(sd))


def rule(a, o):
    r = 0.0762
    for x in (a, o):
        if x.layer in (2, 3):
            if x.net == 'SDRAM-CLK':
                r = max(r, 0.2)
            elif x.net in sd:
                r = max(r, 0.1)
    return r


# ---------------- clearance of every changed object to every other-net object on its layer (pours excluded: repoured)
G = Grid([o for o in after if o.kind != 'pour'])
tight = []
for a in new:
    for o in G.near(a.bb, 0.6):
        if o is a or o.layer != a.layer:
            continue
        dd = dist(a, o)
        if o.net == a.net:
            if 0 < dd < 0.0762:
                warns.append('same-net near-miss %.4f %s | %s' % (dd, a.desc, o.desc))
            continue
        if dd < 0.6:
            tight.append((round(dd, 4), NAME[a.layer], a.desc, o.desc, rule(a, o)))
tight.sort()
P('changed-object clearances < 0.6 to other-net objects:')
seen = set()
for dd, L, x, y, r in tight:
    if (x, y) in seen:
        continue
    seen.add((x, y))
    P('   %.4f  %-12s %s  |  %s %s' % (dd, L, x, y, '<-- VIOLATION' if dd < r - 1e-6 else ''))
    if dd < r - 1e-6:
        fails.append('clearance %.4f < %.4f: %s | %s' % (dd, r, x, y))

# ---------------- NPTH: tracks/vias/pads 0.25 from the wall; pours 0.40
mins = []
for hn, (hx, hy) in HOLES.items():
    H = Cap(hx, hy, hx, hy, 1.25)
    for o in after:
        if o.kind == 'pour' or (getattr(o, 'ref', '') == 'X2' and getattr(o, 'pad', '') == ''):
            continue
        if abs(o.bb[0] - hx) > 6 or abs(o.bb[1] - hy) > 6:
            continue
        mins.append((round(dist(H, o, R=6), 4), hn, NAME[o.layer], o.desc))
mins.sort()
P('NPTH wall minimum (after):', mins[:3])
for m in mins:
    if m[0] < 0.25:
        fails.append('NPTH %s' % (m,))
for p in b['pours']:
    for hn, (hx, hy) in HOLES.items():
        dd = dist(Cap(hx, hy, hx, hy, 1.25), p)
        if dd < 0.40 - 1e-4:
            fails.append('pour NPTH %.4f %s %s' % (dd, hn, p.desc))


# ---------------- board edge: 50.8 x 22.86 with r 2.54 corner arcs centred on the holes
def edge_dist(x, y):
    for hn, (hx, hy) in HOLES.items():
        if (x < hx if hx < 25 else x > hx) and (y < hy if hy < 11 else y > hy):
            return 2.54 - math.hypot(x - hx, y - hy)
    return min(x, 50.8 - x, y, 22.86 - y)


emin = []
for a in new:
    pts, r = ([a.a, a.b], a.r) if isinstance(a, Cap) else (a.rings[0], 0)
    emin.append((round(min(edge_dist(*p) for p in pts) - r, 4), a.desc))
emin.sort()
P('board-edge clearance of changed copper (min):', emin[:2])

# ---------------- via inventory / types
inv = collections.Counter()
for r in records(d, 'Vias6/Data'):
    s = r[1][0]
    x, y, dia, hole = [v * U for v in struct.unpack_from('<4i', s, 13)]
    i0, i1 = sorted((STACK.index(s[29]), STACK.index(s[30])))
    inv[(round(dia, 3), round(hole, 3), NAME[STACK[i0]], NAME[STACK[i1]])] += 1
P('via types on the saved board:')
for k, v in sorted(inv.items(), key=lambda kv: -kv[1]):
    P('   ', k, v)
for v in st['PL']['vias']:
    i0, i1 = sorted((STACK.index(LID[v['from']]), STACK.index(LID[v['to']])))
    k = (round(v['size'], 3), round(v['hole'], 3), NAME[STACK[i0]], NAME[STACK[i1]])
    P('new via type', k, 'exists x%d' % inv[k])
    if not inv[k]:
        fails.append('via type not on board %s' % (k,))
smd_bot = [o for o in st['base'] if o.kind == 'pad' and o.layer == 32]
prec = []
for o in st['base']:
    if o.kind == 'via' and o.layer == 32 and o.span == (5, 32):
        for p in smd_bot:
            if p.net == o.net and abs(p.bb[0] - o.a[0]) < 3 and dist(Cap(o.a[0], o.a[1], o.a[0], o.a[1], 0), p) < 0:
                prec.append((p.desc, round(o.a[0], 3), round(o.a[1], 3)))
P('saved-board L5-Bottom lasers centred inside a Bottom pad: %d, e.g. %s' % (len(prec), prec[:3]))

# ---------------- NO-PLUG through-via rules and via-in-pad
MASKX = {'X3': 0.04, 'U2': 0.035, 'C3': 0.02, 'R130': 0.035, 'R133': 0.035, 'U1': 0.0}
pads_after = [o for o in after if o.kind == 'pad']
for v in st['PL']['vias']:
    thru = v['from'] == 'Top Layer' and v['to'] == 'Bottom Layer'
    layers = [1, 32] if thru else [LID[x] for x in (v['from'], v['to']) if x in ('Top Layer', 'Bottom Layer')]
    for L in layers:
        land = Cap(v['x'], v['y'], v['x'], v['y'], v['size'] / 2)
        hole = Cap(v['x'], v['y'], v['x'], v['y'], v['hole'] / 2)
        best_land = (9, None)
        best_mask = (9, None)
        inpad = []
        for p in pads_after:
            if p.layer != L or abs(p.bb[0] - v['x']) > 3 or abs(p.bb[1] - v['y']) > 3:
                continue
            dl = dist(land, p)
            if dl <= 0:
                inpad.append(p.desc)
            if dl < best_land[0]:
                best_land = (dl, p.desc)
            mx = MASKX.get(getattr(p, 'ref', ''), 0.05)
            dm = dist(hole, p) - mx
            if dm < best_mask[0]:
                best_mask = (dm, p.desc)
        P('via %s (%.3f,%.3f) on %s: in pads %s; land gap %.4f (%s); hole-to-mask %.4f (%s)' % (
            v['net'], v['x'], v['y'], NAME[L], inpad, best_land[0], best_land[1], best_mask[0], best_mask[1]))
        if thru:
            if inpad:
                fails.append('through via in pad %s' % inpad)
            if best_land[0] < 0.0762:
                fails.append('NO-PLUG land gap %.4f' % best_land[0])
            if best_mask[0] < 0.10:
                fails.append('NO-PLUG hole-to-mask %.4f' % best_mask[0])
        elif len(inpad) != 1:
            warns.append('laser not in exactly one pad: %s' % inpad)

# ---------------- hole to hole (9.4488 mil = 0.24), new drills vs every drill
drills = []
for r in records(d, 'Vias6/Data'):
    s = r[1][0]
    x, y, dia, hole = [v * U for v in struct.unpack_from('<4i', s, 13)]
    i0, i1 = sorted((STACK.index(s[29]), STACK.index(s[30])))
    drills.append((x, y, hole / 2, (i0, i1), 'via %s' % b['N'][struct.unpack_from('<H', s, 3)[0]]))
for p in b['pads']:
    if p['hole'] > 0:
        drills.append((p['x'], p['y'], p['hole'] / 2, (0, 5), 'pad %s-%s' % (p['ref'], p['pad'])))
remv = [(o.a[0], o.a[1]) for o in st['removed'] if o.kind == 'via']
drills = [q for q in drills if not (q[4].startswith('via') and any(abs(q[0] - x) < 1e-3 and abs(q[1] - y) < 1e-3 for x, y in remv))]
hh = []
for v in st['PL']['vias']:
    i0, i1 = sorted((STACK.index(LID[v['from']]), STACK.index(LID[v['to']])))
    for q in drills:
        g = math.hypot(q[0] - v['x'], q[1] - v['y']) - q[2] - v['hole'] / 2
        ov = not (q[3][1] < i0 or q[3][0] > i1)
        if g < 0.6:
            hh.append((round(g, 4), 'overlapping span' if ov else 'disjoint span', v['net'], (v['x'], v['y']), q[4],
                       (round(q[0], 3), round(q[1], 3))))
for i, v1 in enumerate(st['PL']['vias']):
    for v2 in st['PL']['vias'][i + 1:]:
        g = math.hypot(v1['x'] - v2['x'], v1['y'] - v2['y']) - v1['hole'] / 2 - v2['hole'] / 2
        if g < 0.6:
            hh.append((round(g, 4), 'new-new', v1['net'], (v1['x'], v1['y']), v2['net'], (v2['x'], v2['y'])))
hh.sort()
P('hole-to-hole < 0.6 for new drills:')
for h in hh[:12]:
    P('   ', h)
for h in hh:
    if h[0] < 0.24 and h[1] != 'disjoint span':
        fails.append('hole-to-hole %s' % (h,))
    elif h[0] < 0.24:
        warns.append('hole-to-hole (disjoint spans) %s' % (h,))
json.dump(dict(fails=fails, warns=warns), open('v2_result.json', 'w'), indent=1)
P('WARNS:')
for w in warns:
    P('  ', w)
P('FAILS:' if fails else 'STEP2 PASS')
for f in fails:
    P('  ', f)
open('v2_geom.txt', 'w').write('\n'.join(out))
