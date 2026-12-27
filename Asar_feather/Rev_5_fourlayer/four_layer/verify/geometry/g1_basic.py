"""Adversarial geometry check, part 1: arithmetic (claims 1, 3, 6), land shape, U1 rings, Rev 4 exit layers (claim 2),
Rev 4 crossings at x = 32 per layer (claim 4). Read-only on ../../rev4_model.json."""
import json, math, os, collections
HERE = os.path.dirname(os.path.abspath(__file__))
M = json.load(open(os.path.join(HERE, '..', '..', 'rev4_model.json')))
W = 0.0762
print('== claim 1: one track between two 0.25 lands at 0.5 mm')
for land in (0.25, 0.26, 0.24):
    c = (0.5 - land - W) / 2
    print('  land %.2f -> clearance %.4f  (>=0.0762 %s, >=0.09 %s)' % (land, c, c >= 0.0762 - 1e-9, c >= 0.09))
print('== claim 3: interstitial via, max land at 3 mil / 0.09 (round 0.25 lands)')
d = 0.5 * math.sqrt(2) / 2
for clr in (0.0762, 0.09):
    print('  clr %.4f: round lands max via land %.4f ; square lands max via land %.4f' % (
        clr, 2 * (d - 0.125 - clr), 2 * (d - 0.125 * math.sqrt(2) - clr)))
for land in (0.25, 0.27, 0.30, 0.35, 0.50):
    print('  via land %.2f: moat site clearance %.4f, interstitial %.4f, gap between adjacent moat lands %.4f' % (
        land, 0.5 - 0.125 - land / 2, d - 0.125 - land / 2, 0.5 - land))
# ---------- U1 grid
U1 = [p for p in M['pads'] if p['ref'] == 'U1']
X0, Y0 = min(p['x'] for p in U1), min(p['y'] for p in U1)
N = 19
B = {(round((p['x'] - X0) / 0.5), round((p['y'] - Y0) / 0.5)): p for p in U1}
ring = lambda i, j: min(i, j, N - 1 - i, N - 1 - j) + 1
def cls(n):
    if n == 'GND': return 'G'
    if n in ('VCC3V3', 'VCC1V0', 'VCC1V8', 'VCCADC'): return 'P'
    if not n: return '.'
    return 'S'
cnt = collections.Counter((ring(*k), cls(p['net'])) for k, p in B.items())
for r in range(1, 10):
    print('  ring %d: S %d P %d G %d unused %d' % (r, cnt[(r, 'S')], cnt[(r, 'P')], cnt[(r, 'G')], cnt[(r, '.')]))
sig = {k: p for k, p in B.items() if cls(p['net']) == 'S'}
print('  signals', len(sig), 'distinct signal nets', len(set(p['net'] for p in sig.values())),
      ' GNDADC is a U1 ball:', any(p['net'] == 'GNDADC' for p in U1))
pwr = collections.Counter((ring(*k), p['net']) for k, p in B.items() if cls(p['net']) == 'P')
print('  power by ring:', sorted(pwr.items()))
# ---------- land shape: Top tracks vs U1 lands, round vs square
def segdist_pt(x1, y1, x2, y2, px, py):
    dx, dy = x2 - x1, y2 - y1
    L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / L))
    return math.hypot(x1 + t * dx - px, y1 + t * dy - py)
def seg_rect_dist(t, cx, cy, h, n=40):
    best = 9
    for k in range(n + 1):
        s = k / n
        x = t['x1'] + s * (t['x2'] - t['x1']); y = t['y1'] + s * (t['y2'] - t['y1'])
        dx = max(abs(x - cx) - h, 0); dy = max(abs(y - cy) - h, 0)
        best = min(best, math.hypot(dx, dy))
    return best
top = [t for t in M['tracks'] if t['layer'] == 'Top Layer']
rnd, sq = [], []
for t in top:
    for k, p in B.items():
        if p['net'] == t['net']: continue
        dc = segdist_pt(t['x1'], t['y1'], t['x2'], t['y2'], p['x'], p['y'])
        if dc > 0.6: continue
        gr = dc - 0.125 - t['w'] / 2
        gs = seg_rect_dist(t, p['x'], p['y'], 0.125) - t['w'] / 2
        if gr < 0.09: rnd.append(round(gr, 4))
        if gs < 0.0762 - 1e-4: sq.append(round(gs, 4))
print('== land shape: Top track to foreign U1 land: round model pairs <0.09: %d (min %.4f); square model pairs <0.0762: %d (min %s)' % (
    len(rnd), min(rnd), len(sq), min(sq) if sq else '-'))
# ---------- claim 2: exit layer per U1 signal net (copper crossing the box half a pitch outside the outer balls)
bx0, bx1, by0, by1 = X0 - 0.25, X0 + 9.25, Y0 - 0.25, Y0 + 9.25
inside = lambda x, y: bx0 < x < bx1 and by0 < y < by1
def crosses_box(t):
    a = inside(t['x1'], t['y1']); b = inside(t['x2'], t['y2'])
    if a != b: return True
    if a and b: return False
    # both outside: sample
    for k in range(1, 50):
        s = k / 50
        if inside(t['x1'] + s * (t['x2'] - t['x1']), t['y1'] + s * (t['y2'] - t['y1'])): return True
    return False
tr_by_net = collections.defaultdict(list)
for t in M['tracks']: tr_by_net[t['net']].append(t)
exit_l = {}
for k, p in sig.items():
    ls = sorted(set(t['layer'] for t in tr_by_net[p['net']] if crosses_box(t)))
    exit_l[k] = ls
short = {'Top Layer': 'T', 'L3-SIG': 'L3', 'L4-SIG': 'L4', 'Bottom Layer': 'B', 'L2-GND': 'L2', 'L5-VCC3V3': 'L5'}
tab = collections.Counter((ring(*k), '+'.join(short[l] for l in v) or 'none') for k, v in exit_l.items())
for r in (1, 2, 3):
    print('  ring %d exits:' % r, {kk[1]: n for kk, n in sorted(tab.items()) if kk[0] == r})
anyin = sum(1 for v in exit_l.values() if set(v) & {'L3-SIG', 'L4-SIG'})
onlyin = sum(1 for v in exit_l.values() if v and set(v) <= {'L3-SIG', 'L4-SIG'})
print('== claim 2: U1 signals leaving the field on L3/L4: any %d, only-inner %d, of %d' % (anyin, onlyin, len(sig)))
# multi-ball nets
mb = collections.Counter(p['net'] for p in sig.values())
print('  signal nets on >1 U1 ball:', {n: c for n, c in mb.items() if c > 1})
# ---------- claim 4: Rev 4 crossings at x = 32 per layer
def crossings(x0, y0=-1, y1=99):
    out = collections.defaultdict(list)
    for t in M['tracks']:
        xa, xb = sorted((t['x1'], t['x2']))
        if xa < x0 < xb or (xa == x0 != xb) :
            y = t['y1'] + (x0 - t['x1']) / (t['x2'] - t['x1']) * (t['y2'] - t['y1'])
            if y0 <= y <= y1:
                out[t['layer']].append((round(y, 3), t['net'], t['w']))
    return out
for X in (30.0, 31.0, 32.0, 32.5):
    c = crossings(X)
    per = {short[l]: len(v) for l, v in c.items()}
    nets = {short[l]: len(set(n for _, n, _ in v)) for l, v in c.items()}
    tot = sum(per.values()); inner = per.get('L3', 0) + per.get('L4', 0)
    np_ = sum(1 for v in c.values() for _, n, _ in v if n in ('GND', 'VCC3V3'))
    print('  x=%.1f crossings %s total %d (L3+L4 %d; GND/VCC3V3 %d), distinct nets per layer %s' % (X, per, tot, inner, np_, nets))
c = crossings(32.0)
json.dump({short[l]: sorted(v) for l, v in c.items()}, open(os.path.join(HERE, 'x32_crossings.json'), 'w'), indent=0)
w30 = crossings(30.0, 6, 17)
print('  x=30 window y6-17 crossings', {short[l]: len(v) for l, v in w30.items()}, 'total', sum(len(v) for v in w30.values()))
