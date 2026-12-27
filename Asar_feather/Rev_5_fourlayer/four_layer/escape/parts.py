"""Escape study, step 3: U3 (54-ball 0.8 mm FBGA), U2 (FT2232HQ QFN-64), U8 (LTC3556 QFN, Bottom).

    python -B parts.py        (reads ../rev4_model.json; prints, and writes parts.txt)

For each part: pad map and gaps, channel arithmetic, the parts under/around it on the other side, and how Rev 4
leaves each pad (via in the pad, and the layer of the copper that crosses the part's pad box + 0.3 mm).
"""
import json, math, collections, os

HERE = os.path.dirname(os.path.abspath(__file__))
M = json.load(open(os.path.join(HERE, '..', 'rev4_model.json')))
out = []
pr = lambda *a: out.append(' '.join(str(x) for x in a))
TB = collections.defaultdict(list)
for t in M['tracks']: TB[t['net']].append(t)
VB = collections.defaultdict(list)
for v in M['vias']: VB[v['net']].append(v)
AB = {'Top Layer': 'Top', 'L2-GND': 'L2', 'L3-SIG': 'L3', 'L4-SIG': 'L4', 'L5-VCC3V3': 'L5', 'Bottom Layer': 'Bot'}


def sd(ax, ay, bx, by, px, py):
    dx, dy = bx - ax, by - ay; L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(ax + t * dx - px, ay + t * dy - py)


def exits(pad, box):
    """BFS from the pad over its net's copper inside box; layers of segments that cross the box edge; vias in the pad"""
    net = pad['net']; T = TB[net]; V = VB[net]
    x0, x1, y0, y1 = box
    ins = lambda x, y: x0 < x < x1 and y0 < y < y1
    items = [('t', k) for k in range(len(T))] + [('v', k) for k in range(len(V))]
    lay = lambda it: {T[it[1]]['layer']} if it[0] == 't' else set(V[it[1]]['span'])

    def touch(a, b):
        if not lay(a) & lay(b): return False
        if a[0] == 't' and b[0] == 't':
            p, q = T[a[1]], T[b[1]]
            d = min(sd(p['x1'], p['y1'], p['x2'], p['y2'], q['x1'], q['y1']), sd(p['x1'], p['y1'], p['x2'], p['y2'], q['x2'], q['y2']),
                    sd(q['x1'], q['y1'], q['x2'], q['y2'], p['x1'], p['y1']), sd(q['x1'], q['y1'], q['x2'], q['y2'], p['x2'], p['y2']))
            return d <= (p['w'] + q['w']) / 2 + 1e-3
        if a[0] == 'v' and b[0] == 'v':
            return math.hypot(V[a[1]]['x'] - V[b[1]]['x'], V[a[1]]['y'] - V[b[1]]['y']) < 0.01
        t, v = (T[a[1]], V[b[1]]) if a[0] == 't' else (T[b[1]], V[a[1]])
        return sd(t['x1'], t['y1'], t['x2'], t['y2'], v['x'], v['y']) <= v['size'] / 2 + t['w'] / 2

    def on_pad(it):
        if not lay(it) & set(pad['layers']): return False
        if it[0] == 'v':
            v = V[it[1]]; return abs(v['x'] - pad['x']) <= pad['w'] / 2 and abs(v['y'] - pad['y']) <= pad['h'] / 2
        t = T[it[1]]
        n = 20
        for k in range(n + 1):
            x = t['x1'] + k / n * (t['x2'] - t['x1']); y = t['y1'] + k / n * (t['y2'] - t['y1'])
            if abs(x - pad['x']) <= pad['w'] / 2 + t['w'] / 2 and abs(y - pad['y']) <= pad['h'] / 2 + t['w'] / 2: return True
        return False

    def inn(it):
        if it[0] == 'v': return ins(V[it[1]]['x'], V[it[1]]['y'])
        t = T[it[1]]; return ins(t['x1'], t['y1']) or ins(t['x2'], t['y2'])
    seen = set(q for q in items if on_pad(q)); q = list(seen)
    while q:
        a = q.pop()
        if not inn(a): continue
        for b in items:
            if b not in seen and touch(a, b): seen.add(b); q.append(b)
    vip = sorted(set('>'.join(AB[s] for s in V[it[1]]['span']) for it in seen if it[0] == 'v' and
                     abs(V[it[1]]['x'] - pad['x']) <= pad['w'] / 2 and abs(V[it[1]]['y'] - pad['y']) <= pad['h'] / 2))
    ex = sorted(set(AB[T[it[1]]['layer']] for it in seen if it[0] == 't' and
                    ins(T[it[1]]['x1'], T[it[1]]['y1']) != ins(T[it[1]]['x2'], T[it[1]]['y2'])))
    vin = collections.Counter('>'.join(AB[s] for s in V[it[1]]['span']) for it in seen if it[0] == 'v' and inn(it))
    return vip, ex, vin


def other_side(box, side):
    x0, x1, y0, y1 = box
    return sorted(set(p['ref'] for p in M['pads'] if p['layers'] == [side] and x0 < p['x'] < x1 and y0 < p['y'] < y1))


def report(ref, power=('GND',)):
    ps = [p for p in M['pads'] if p['ref'] == ref]
    xs = [p['x'] for p in ps]; ys = [p['y'] for p in ps]
    box = (min(p['x'] - p['w'] / 2 for p in ps) - 0.3, max(p['x'] + p['w'] / 2 for p in ps) + 0.3,
           min(p['y'] - p['h'] / 2 for p in ps) - 0.3, max(p['y'] + p['h'] / 2 for p in ps) + 0.3)
    side = ps[0]['layers'][0]
    pr('\n== %s on %s: %d pads, box x %.2f-%.2f y %.2f-%.2f' % (ref, side, len(ps), *box))
    pr('   parts on the other side inside the box:', other_side(box, 'Bottom Layer' if side == 'Top Layer' else 'Top Layer'))
    nets = collections.Counter('GND' if p['net'] == 'GND' else ('PWR' if p['net'].startswith(('VCC', 'VU', 'FT-V', 'VBAT', 'USB5', 'V1', 'PWR_V', 'VOUT', 'VIN', 'SW'))
                                                                else ('none' if not p['net'] else 'sig')) for p in ps)
    pr('   pad nets:', dict(nets))
    res = collections.Counter(); vips = collections.Counter(); vin = collections.Counter()
    for p in ps:
        if not p['net']: continue
        v, e, vi = exits(p, box)
        res['+'.join(e) or 'none'] += 1; vips['+'.join(v) or 'none'] += 1; vin.update(vi)
    pr('   Rev 4, exit layer of the copper leaving the box (per pad):', dict(res))
    pr('   Rev 4, via in pad:', dict(vips))
    pr('   Rev 4, vias inside the box by span:', dict(vin))
    return ps, box


# ---------------- U3
ps, box = report('U3')
xs = sorted(set(round(p['x'], 2) for p in ps)); ys = sorted(set(round(p['y'], 2) for p in ps))
pr('   columns x:', xs); pr('   rows y:', ys)
g = {(xs.index(round(p['x'], 2)), ys.index(round(p['y'], 2))): p for p in ps}
pr('   map (north up; s signal, G GND, P supply, . none):')
for j in reversed(range(len(ys))):
    pr('     ' + ' '.join(('G' if g[(i, j)]['net'] == 'GND' else 'P' if g[(i, j)]['net'].startswith('VCC') else '.' if not g[(i, j)]['net'] else 's')
                         if (i, j) in g else ' ' for i in range(len(xs))))
pr('   nets of the supply balls:', dict(collections.Counter(p['net'] for p in ps if p['net'] == 'GND' or p['net'].startswith('VCC'))))
pitch = 0.8; pad = 0.40
pr('   gap between lands %.2f: one 0.10 track -> clearance %.3f; two 0.0762 -> %.4f; two 0.10 -> %.3f' % (
    pitch - pad, (pitch - pad - 0.1) / 2, (pitch - pad - 2 * 0.0762) / 3, (pitch - pad - 0.2) / 3))
for land in (0.35, 0.45, 0.50):
    pr('   interstitial via land %.2f: land-to-pad %.3f; between two interstitial vias (0.8): gap %.2f -> one 0.10 track at %.3f' % (
        land, pitch * math.sqrt(2) / 2 - pad / 2 - land / 2, pitch - land, (pitch - land - 0.1) / 2))
# U1 -> U3 gap obstacles
gx0, gx1 = 28.9 + 0.3, min(xs) - 0.25
pr('   U1-U3 gap x %.2f-%.2f: Top parts %s; Bottom parts %s' % (gx0, gx1,
   sorted(set(p['ref'] for p in M['pads'] if 'Top Layer' in p['layers'] and len(p['layers']) == 1 and gx0 < p['x'] < gx1 and 6 < p['y'] < 17 and p['ref'] not in ('U1', 'U3'))),
   sorted(set(p['ref'] for p in M['pads'] if p['layers'] == ['Bottom Layer'] and gx0 < p['x'] < gx1 and 6 < p['y'] < 17))))
SD = set(p['net'] for p in ps if p['net'] and p['net'] != 'GND' and not p['net'].startswith('VCC'))
u1n = set(p['net'] for p in M['pads'] if p['ref'] == 'U1')
pr('   U3 signal nets %d, of them on U1 %d' % (len(SD), len(SD & u1n)))

# ---------------- U2, U8
for ref in ('U2', 'U8'):
    ps, box = report(ref)
    small = [p for p in ps if max(p['w'], p['h']) < 1.5]
    ep = [p for p in ps if max(p['w'], p['h']) >= 1.5]
    # pitch and pin gap along a side
    rows = collections.defaultdict(list)
    for p in small: rows[(round(p['y'], 2) if p['w'] < p['h'] else None, round(p['x'], 2) if p['w'] > p['h'] else None)].append(p)
    gaps = []
    for k, r in rows.items():
        if len(r) < 2: continue
        r.sort(key=lambda p: p['x'] if k[0] is not None else p['y'])
        for a, b in zip(r, r[1:]):
            d = abs(b['x'] - a['x']) if k[0] is not None else abs(b['y'] - a['y'])
            gaps.append((round(d, 3), round(d - (a['w'] if k[0] is not None else a['h']), 3)))
    pr('   pitch / copper gap between pins:', dict(collections.Counter(gaps)))
    for e in ep:
        pr('   exposed pad %s %.2f x %.2f net %s; vias in it: %s' % (e['pad'], e['w'], e['h'], e['net'], dict(collections.Counter(
            '>'.join(AB[s] for s in v['span']) + ' %.2f/%.2f' % (v['size'], v['hole']) for v in M['vias']
            if abs(v['x'] - e['x']) < e['w'] / 2 and abs(v['y'] - e['y']) < e['h'] / 2))))
    pr('   pin nets:', sorted(set(p['net'] for p in small)))

open(os.path.join(HERE, 'parts.txt'), 'w').write('\n'.join(out) + '\n')
print('\n'.join(out))
