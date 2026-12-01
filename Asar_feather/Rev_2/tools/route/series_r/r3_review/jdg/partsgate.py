"""python partsgate.py A|B [placed.json] [dir]: pad-pad other parts, body boxes, under U1/U3, pad-to-silk,
silk edit legality, body_check"""
import json, sys, math, copy, subprocess
sys.path.insert(0, 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Asar_feather/Rev_2/tools')
import route_conn as C, body_check as BC
S = 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Asar_feather/Rev_2/tools/route/series_r/'
c = sys.argv[1]
placed = sys.argv[2] if len(sys.argv) > 2 else 'placed_%s.json' % c
d = sys.argv[3] if len(sys.argv) > 3 else S + 'r2_south_' + c + '/'
M = json.load(open(placed))
parts = json.load(open(d + 'parts.json')); moves = json.load(open(d + 'moves.json'))
REFS = [p['ref'] for p in parts] + [m['ref'] for m in moves]


def pbox(p): return (p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2)


def bgap(a, b):
    dx = max(a[0] - b[2], b[0] - a[2]); dy = max(a[1] - b[3], b[1] - a[3])
    return max(dx, dy) if dx < 0 and dy < 0 else math.hypot(max(dx, 0), max(dy, 0))


def ppgap(p, q):
    if p['shape'] == 'circle' and q['shape'] != 'circle':
        p, q = q, p
    if q['shape'] == 'circle':
        r = q['w'] / 2
        if p['shape'] == 'circle':
            return math.hypot(p['x'] - q['x'], p['y'] - q['y']) - p['w'] / 2 - r
        b = pbox(p)
        return math.hypot(max(b[0] - q['x'], q['x'] - b[2], 0), max(b[1] - q['y'], q['y'] - b[3], 0)) - r
    return bgap(pbox(p), pbox(q))


fail = 0
top = [p for p in M['pads'] if 'Top Layer' in p['layers'] or p['drill']]
print('## pad-to-pad other parts (>= 0.15)')
rows = []
for p in top:
    if p['ref'] not in REFS: continue
    for q in top:
        if q['ref'] == p['ref']: continue
        g = ppgap(p, q)
        if g < 0.4: rows.append((round(g, 4), p['ref'] + '-' + p['pad'], p['net'], q['ref'] + '-' + q['pad'], q['net']))
rows = sorted(set(rows))
for r in rows[:6]: print('  ', r)
bad = [r for r in rows if r[0] < 0.15]; fail += len(bad); print('  min %.4f, under 0.15: %d' % (rows[0][0], len(bad)))
D = json.load(open('C:/Users/tambe/Documents/Electronics/Zulu_A7/Asar_feather/Rev_2/tools/route/body_gate/comps.json'))
D = copy.deepcopy(D); have = {x['ref'] for x in D['comps']}
for q in parts:
    if q['ref'] not in have:
        D['comps'].append({'ref': q['ref'], 'layer': 'TOP', 'rot': float(q['rot']), 'pattern': 'R0201'})
    else:
        for x in D['comps']:
            if x['ref'] == q['ref']: x['rot'] = float(q['rot'])
for m in moves:
    for x in D['comps']:
        if x['ref'] == m['ref']: x['rot'] = float(m['rot'])
json.dump(D, open('comps_%s.json' % c, 'w'))
T = BC.build(M, D)['Top']


def mybox(r):
    ps = [p for p in M['pads'] if p['ref'] == r]
    cx, cy = sum(p['x'] for p in ps) / 2, sum(p['y'] for p in ps) / 2
    hz = abs(ps[0]['x'] - ps[1]['x']) > abs(ps[0]['y'] - ps[1]['y'])
    L, W = (1.05, 0.55) if r == 'R83' else (0.66, 0.36)
    w, h = (L, W) if hz else (W, L)
    return (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)


print('## bodies (box vs every other Top body; >= 0.26)')
rows = []
for r in REFS:
    b = mybox(r)
    for k, v in T.items():
        if k == r: continue
        ob = v['body']
        for x in ob: rows.append((round(bgap(b, x), 4), r, k))
rows = sorted(set(rows)); best = {}
for g, r, k in rows: best.setdefault(r, (g, k))
for r, (g, k) in sorted(best.items(), key=lambda x: x[1]): print('   %-5s %.4f to %s' % (r, g, k))
bad = [x for x in best.values() if x[0] < 0.26 - 1e-9]; fail += len(bad); print('  under 0.26:', len(bad))
under = []
for r in REFS:
    for p in M['pads']:
        if p['ref'] != r: continue
        for big in ('U1', 'U3'):
            for x in T[big]['body'] + T[big]['bodyt']:
                if bgap(pbox(p), x) < 0: under.append((r, p['pad'], big))
strict = sorted((round(bgap(mybox(a), mybox(b)), 4), a, b) for i, a in enumerate(REFS) for b in REFS[i + 1:])
mt = min((round(bgap(mybox(r), x), 4), r, k) for r in REFS for k in ('U1', 'U3') for x in T[k]['bodyt'])
print('  info: box-vs-box new pairs min', strict[0], '; box vs U1/U3 max-tolerance body min', mt)
print('  pads under U1/U3 bodies:', under); fail += len(under)
bo = []
for r in REFS:
    b = mybox(r)
    for p in top:
        if p['ref'] != r and bgap(b, pbox(p)) < 0.0: bo.append((r, p['ref'], p['pad']))
print('  new body box over other pads:', bo); fail += len(bo)
out = subprocess.run(['python', 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Asar_feather/Rev_2/tools/body_check.py', placed,
                      '--comps', 'comps_%s.json' % c, '--refs', ','.join(REFS)], capture_output=True, text=True)
print('## body_check:', out.stdout.strip().splitlines()[-3:], 'rc', out.returncode)
fail += out.returncode != 0
O = json.load(open(S + 'south_A/silk.json')); E = json.load(open(d + 'silk_edits.json')); Sk = json.load(open(d + 'silk.json'))
print('## silk')


def segkey(s): return tuple(round(v, 2) for v in s[:4])


R = []; used = 0
for s in O:
    if s['kind'] == 'track':
        e = [e for e in E if segkey(e['from']) == segkey(s['seg'])]
        if e:
            used += 1
            for t in e[0]['to']: R.append(('track', segkey(t)))
            continue
        R.append(('track', segkey(s['seg'])))
    else:
        R.append((s['kind'], tuple(round(v, 2) for v in s['box'])))
K = [('track', segkey(s['seg'])) if s['kind'] == 'track' else (s['kind'], tuple(round(v, 2) for v in s['box'])) for s in Sk]
print('  edits matched', used, 'of', len(E), '; silk.json == orig+edits:', sorted(R) == sorted(K))
west = (30.85, 7.28, 30.85, 15.58); ch = (30.85, 8.08, 31.65, 7.28)


def present(seg):
    return any(k == 'track' and all(abs(a - b) < 0.01 for a, b in zip(v, seg)) for k, v in K)


print('  west edge intact', present(west), ' chamfer intact', present(ch), ' north intact', present((30.85, 15.58, 33.9, 15.58)))
south = [v for k, v in K if k == 'track' and abs(v[1] - 7.28) < 0.01 and abs(v[3] - 7.28) < 0.01]
print('  south pieces', south)
okw = any(min(v[0], v[2]) <= 30.85 + 0.01 and max(v[0], v[2]) >= 31.65 - 0.01 for v in south)
oke = any(max(v[0], v[2]) >= 39.15 - 0.01 and abs(v[2] - v[0]) >= 0.5 - 1e-6 for v in south)
print('  west corner piece kept', okw, ' east piece >=0.5 ending 39.15', oke)
fail += (not okw) + (not oke) + (not present(west)) + (not present(ch))


def ccw(A, B, Cc): return (Cc[1] - A[1]) * (B[0] - A[0]) - (B[1] - A[1]) * (Cc[0] - A[0])


def seg_box(s, b):
    P1, P2 = (s[0], s[1]), (s[2], s[3])
    if any(b[0] <= x <= b[2] and b[1] <= y <= b[3] for x, y in (P1, P2)): return 0.0
    pts = [(b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3])]
    best = min(C.seg_dist(s[0], s[1], s[2], s[3], x, y) for x, y in pts)
    for i in range(4):
        a = pts[i]; bb = pts[(i + 1) % 4]
        for x, y in (P1, P2): best = min(best, C.seg_dist(a[0], a[1], bb[0], bb[1], x, y))
        if ccw(P1, P2, a) * ccw(P1, P2, bb) < 0 and ccw(a, bb, P1) * ccw(a, bb, P2) < 0: best = 0
    return best


def sgap(s, b):
    if s['kind'] == 'track': return seg_box(s['seg'], b) - s['seg'][4] / 2
    return bgap(s['box'], b)


rows = []
for p in M['pads']:
    if p['ref'] in REFS:
        rows.append(min((round(sgap(s, pbox(p)), 4), p['ref'] + '-' + p['pad'], s['kind'],
                         str([round(v, 2) for v in (s.get('seg') or s['box'])[:4]])) for s in Sk))
rows.sort()
for r in rows[:5]: print('  ', r)
bad = [r for r in rows if r[0] < 0.26 - 1e-9]; fail += len(bad)
print('  new pads to silk min %.4f under 0.26: %d' % (rows[0][0], len(bad)))
newp = [s for s in Sk if s['kind'] == 'track' and abs(s['seg'][1] - 7.28) < 0.01 and abs(s['seg'][3] - 7.28) < 0.01]
g = min((round(sgap(s, pbox(p)), 4), p['ref'] + '-' + p['pad']) for s in newp for p in top)
print('  south silk pieces to any Top pad min', g); fail += g[0] < 0.26 - 1e-9
print('PARTSGATE', c, 'FAIL %d' % fail if fail else 'PASS')
