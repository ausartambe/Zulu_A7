"""Escape study, step 1: U1 (CPG236) ball map, sides, channel arithmetic, and how Rev 4 escapes U1 today.

    python -B u1_map.py            (reads ../rev4_model.json, writes u1_balls.json + prints the tables)

Grid: i = column from the west (x), j = row from the south (y), 0..18 at 0.5 mm. Ring 1 = outermost.
Side of a ring-1..3 ball = the board edge it faces (N/S/E/W); a corner position belongs to both sides and is
listed under the side with the smaller distance, ties -> N/S.
"""
import json, math, collections, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
M = json.load(open(os.path.join(HERE, '..', 'rev4_model.json')))
P = 0.5
ps = [p for p in M['pads'] if p['ref'] == 'U1']
x0 = min(p['x'] for p in ps); y0 = min(p['y'] for p in ps)
grid = {}
for p in ps:
    grid[(round((p['x'] - x0) / P), round((p['y'] - y0) / P))] = p
N = 19
ring = lambda i, j: min(i, j, N - 1 - i, N - 1 - j) + 1


def cls(n):
    if n == 'GND': return 'G'
    if n.startswith('VCC') or n == 'VU': return 'P'
    if not n or n.startswith('NetU1') or n.startswith('unconnected'): return '.'
    return 'S'


def side(i, j):
    d = {'W': i, 'E': N - 1 - i, 'S': j, 'N': N - 1 - j}
    m = min(d.values())
    for s in ('N', 'S', 'W', 'E'):
        if d[s] == m: return s


def along(i, j, s):
    """position along the side, 0..18, west->east for N/S, south->north for E/W"""
    return i if s in 'NS' else j


# ---------- copper connectivity (per net) ----------
def seg_dist(ax, ay, bx, by, px, py):
    dx, dy = bx - ax, by - ay; L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(ax + t * dx - px, ay + t * dy - py)


def seg_seg(a, b):
    return min(seg_dist(a['x1'], a['y1'], a['x2'], a['y2'], b['x1'], b['y1']),
               seg_dist(a['x1'], a['y1'], a['x2'], a['y2'], b['x2'], b['y2']),
               seg_dist(b['x1'], b['y1'], b['x2'], b['y2'], a['x1'], a['y1']),
               seg_dist(b['x1'], b['y1'], b['x2'], b['y2'], a['x2'], a['y2']))


tracks_by_net = collections.defaultdict(list)
for t in M['tracks']: tracks_by_net[t['net']].append(t)
vias_by_net = collections.defaultdict(list)
for v in M['vias']: vias_by_net[v['net']].append(v)

FX0, FX1 = x0 - 0.25, x0 + 18 * P + 0.25       # field boundary: half a pitch outside the outer ball centres
FY0, FY1 = y0 - 0.25, y0 + 18 * P + 0.25
inside = lambda x, y: FX0 < x < FX1 and FY0 < y < FY1


def escape_of(pad):
    """BFS over the pad's net copper inside the field; returns (via spans touched in field, exit layers, vip span)"""
    net = pad['net']; T = tracks_by_net[net]; V = vias_by_net[net]
    items = [('t', k) for k in range(len(T))] + [('v', k) for k in range(len(V))]

    def layers(it):
        return {T[it[1]]['layer']} if it[0] == 't' else set(V[it[1]]['span'])

    def touch(a, b):
        la, lb = layers(a), layers(b)
        if not la & lb: return False
        if a[0] == 't' and b[0] == 't':
            return seg_seg(T[a[1]], T[b[1]]) <= (T[a[1]]['w'] + T[b[1]]['w']) / 2 + 1e-3
        if a[0] == 'v' and b[0] == 'v':
            va, vb = V[a[1]], V[b[1]]
            return math.hypot(va['x'] - vb['x'], va['y'] - vb['y']) <= 0.01
        t, v = (T[a[1]], V[b[1]]) if a[0] == 't' else (T[b[1]], V[a[1]])
        return seg_dist(t['x1'], t['y1'], t['x2'], t['y2'], v['x'], v['y']) <= v['size'] / 2 + t['w'] / 2

    def touch_pad(it):
        if 'Top Layer' not in layers(it): return False
        if it[0] == 'v':
            v = V[it[1]]; return abs(v['x'] - pad['x']) <= 0.125 + v['size'] / 2 and abs(v['y'] - pad['y']) <= 0.125 + v['size'] / 2
        t = T[it[1]]
        return seg_dist(t['x1'], t['y1'], t['x2'], t['y2'], pad['x'], pad['y']) <= 0.125 + t['w'] / 2

    def in_field(it):
        if it[0] == 'v': return inside(V[it[1]]['x'], V[it[1]]['y'])
        t = T[it[1]]; return inside(t['x1'], t['y1']) or inside(t['x2'], t['y2'])

    seen = set(); q = [it for it in items if touch_pad(it)]; seen.update(q)
    while q:
        a = q.pop()
        if not in_field(a): continue
        for b in items:
            if b not in seen and touch(a, b):
                seen.add(b); q.append(b)
    vip = None
    spans = collections.Counter(); exits = set()
    for it in seen:
        if it[0] == 'v':
            v = V[it[1]]
            if math.hypot(v['x'] - pad['x'], v['y'] - pad['y']) < 0.03: vip = '>'.join(s[:3] for s in v['span']) if vip is None else vip + '+' + '>'.join(s[:3] for s in v['span'])
            if inside(v['x'], v['y']): spans['>'.join(s[:3] for s in v['span'])] += 1
        else:
            t = T[it[1]]
            if inside(t['x1'], t['y1']) != inside(t['x2'], t['y2']): exits.add(t['layer'][:3] if t['layer'] != 'Bottom Layer' else 'Bot')
    return vip, dict(spans), sorted(exits)


balls = []
for (i, j), p in sorted(grid.items()):
    r = ring(i, j); c = cls(p['net']); s = side(i, j) if r <= 3 else '-'
    b = dict(i=i, j=j, x=p['x'], y=p['y'], net=p['net'], cls=c, ring=r, side=s, along=along(i, j, s) if r <= 3 else None)
    if c in 'SP' or c == 'G':
        b['vip'], b['field_vias'], b['exit'] = escape_of(p)
    balls.append(b)
json.dump(dict(x0=x0, y0=y0, pitch=P, balls=balls), open(os.path.join(HERE, 'u1_balls.json'), 'w'), indent=0)

print('U1 grid origin (%.3f, %.3f), pitch %.2f, pad %.3f square, %d balls' % (x0, y0, P, ps[0]['w'], len(ps)))
print('\n== channel arithmetic: one track between two 0.25 pads at 0.5 mm (orthogonal neighbours)')
for pad in (0.25, 0.24, 0.23, 0.225):
    for w in (0.0762, 0.0635):
        c = (P - pad - w) / 2
        print('  pad %.3f  track %.4f -> clearance %.4f   0.1 rule %s  0.09 rule %s  0.0762 rule %s' % (
            pad, w, c, 'OK' if c >= 0.1 - 1e-9 else 'no', 'OK' if c >= 0.09 - 1e-9 else 'no', 'OK' if c >= 0.0762 - 1e-9 else 'no'))
print('  two tracks need gap 2w+3c = %.3f (3 mil) / %.3f (0.09) vs 0.25 orthogonal, %.3f diagonal' % (
    2 * 0.0762 + 3 * 0.0762, 2 * 0.0762 + 3 * 0.09, P * math.sqrt(2) - 0.25))

print('\n== ring x side counts (S signal / P power / G GND / . unused-no-net)')
cnt = collections.Counter((b['ring'], b['side'], b['cls']) for b in balls if b['ring'] <= 3)
print('  ring side    S   P   G   .')
for r in (1, 2, 3):
    for s in 'NSWE':
        print('  %4d %4s  %3d %3d %3d %3d' % (r, s, cnt[(r, s, 'S')], cnt[(r, s, 'P')], cnt[(r, s, 'G')], cnt[(r, s, '.')]))

print('\n== Rev 4 escape of every U1 ball: via-in-pad span / exit layer of the copper leaving the field')
for r in (1, 2, 3):
    for c in ('S', 'P', 'G'):
        sel = [b for b in balls if b['ring'] == r and b['cls'] == c]
        vip = collections.Counter(b['vip'] or 'none' for b in sel)
        ex = collections.Counter('+'.join(b['exit']) or 'none' for b in sel)
        print('  ring %d %s (%d): vip %s' % (r, c, len(sel), dict(vip)))
        print('                exit %s' % dict(ex))
core = [b for b in balls if b['ring'] >= 7]
print('  core (%d): vip %s' % (len(core), dict(collections.Counter(b['vip'] or 'none' for b in core))))
print('  core nets: %s' % dict(collections.Counter(b['net'] for b in core)))
fv = collections.Counter('>'.join(s[:3] for s in v['span']) + ' %.2f/%.2f' % (v['size'], v['hole'])
                         for v in M['vias'] if inside(v['x'], v['y']))
print('\n== all vias inside the U1 field (boundary half a pitch outside the outer balls):')
for k, n in sorted(fv.items(), key=lambda kv: -kv[1]): print('  %-40s %d' % (k, n))
# vias at ball centres vs between balls
atball = 0; inter = 0; moat = 0
for v in M['vias']:
    if not inside(v['x'], v['y']): continue
    fi = (v['x'] - x0) / P; fj = (v['y'] - y0) / P
    if abs(fi - round(fi)) < 0.06 and abs(fj - round(fj)) < 0.06 and (round(fi), round(fj)) in grid: atball += 1
    elif 3 <= min(fi, fj, 18 - fi, 18 - fj) <= 5.6: moat += 1
    else: inter += 1
print('  via objects at ball centres %d, in the moat band (rings 4-6) %d, elsewhere (interstitial / edge) %d' % (atball, moat, inter))

# Rev 4's own 3 mil lanes between U1 lands (round 0.25 lands; a square model would put 11 pairs at 0.036 mm, which a
# DRC-clean board cannot have, so the lands are round)
U1 = ps
pairs = collections.Counter(); tr = set(); nets = set()
for k, t in enumerate(M['tracks']):
    if t['layer'] != 'Top Layer': continue
    for p in U1:
        if p['net'] == t['net'] or abs(p['x'] - (t['x1'] + t['x2']) / 2) > 3 or abs(p['y'] - (t['y1'] + t['y2']) / 2) > 3: continue
        d = seg_dist(t['x1'], t['y1'], t['x2'], t['y2'], p['x'], p['y']) - 0.125 - t['w'] / 2
        if d < 0.09: pairs[round(d, 3)] += 1; tr.add(k); nets.add(t['net'])
print('\n== Rev 4 Top copper closer than 0.09 to a foreign U1 land: %d track-land pairs (%s), %d track pieces, %d nets; min %.3f'
      % (sum(pairs.values()), dict(sorted(pairs.items())), len(tr), len(nets), min(pairs)))
