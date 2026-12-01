"""Independent exact clearance of EVERY changed object (plan tracks/vias, new/moved/re-netted pads) against all other-net
copper of model_placed on every shared signal layer (planes L2/L5 skipped). Also: L2-GND antipads of the new lasers vs
Top/L3 SDRAM/clock tracks crossing them (reference-plane holes), compared with the removed vias.
    python drc.py"""
import json, math, os, sys
from collections import defaultdict, Counter
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'r2_review')
SR = os.path.normpath(os.path.join(HERE, '..'))
sys.path.insert(0, os.path.normpath(os.path.join(SR, '..', '..')))
import route_conn as C
G = os.path.join(SR, 'r3_final')
ld = lambda p: json.load(open(p))
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
PLANES = {'L2-GND', 'L5-VCC3V3'}
B = ld(os.path.join(SR, 'model_base.json')); P = ld(os.path.join(G, 'model_placed.json')); plan = ld(os.path.join(G, 'plan.json'))


def span(v): return v.get('span') or STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def objs(M):
    out = []
    for p in M['pads']:
        for l in p['layers']:
            if l in PLANES: continue
            out.append(('p', l, p['net'], p, ('p', p['ref'], p['pad'], p['net'], round(p['x'], 5), round(p['y'], 5))))
    for t in M['tracks']:
        out.append(('t', t['layer'], t['net'], t, ('t', t['net'], t['layer'], round(t['w'], 5)) + tuple(sorted([(round(t['x1'], 5), round(t['y1'], 5)), (round(t['x2'], 5), round(t['y2'], 5))]))))
    for v in M['vias']:
        for l in span(v):
            if l in PLANES: continue
            out.append(('v', l, v['net'], v, ('v', v['net'], round(v['x'], 5), round(v['y'], 5), tuple(span(v)))))
    return out


def bbox(o):
    k, l, n, x, _ = o
    if k == 'p': return x['x'] - x['w'] / 2, x['y'] - x['h'] / 2, x['x'] + x['w'] / 2, x['y'] + x['h'] / 2
    if k == 't':
        r = x['w'] / 2; return min(x['x1'], x['x2']) - r, min(x['y1'], x['y2']) - r, max(x['x1'], x['x2']) + r, max(x['y1'], x['y2']) + r
    r = x['size'] / 2; return x['x'] - r, x['y'] - r, x['x'] + r, x['y'] + r


def rect(p): return (p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2)


def gap(a, b):
    ka, kb = a[0], b[0]
    if ka > kb: a, b = b, a; ka, kb = kb, ka
    A, Bo = a[3], b[3]
    if ka == 'p' and kb == 'p':
        ra, rb = C.pad_round(A), C.pad_round(Bo)
        if ra and rb: return math.hypot(A['x'] - Bo['x'], A['y'] - Bo['y']) - A['w'] / 2 - Bo['w'] / 2
        if ra: return C.pad_point(Bo, A['x'], A['y']) - A['w'] / 2
        if rb: return C.pad_point(A, Bo['x'], Bo['y']) - Bo['w'] / 2
        x0, y0, x1, y1 = rect(A); u0, v0, u1, v1 = rect(Bo)
        dx = max(u0 - x1, x0 - u1, 0); dy = max(v0 - y1, y0 - v1, 0)
        return math.hypot(dx, dy) if dx or dy else -1
    if ka == 'p' and kb == 't': return C.pad_seg(A, (Bo['x1'], Bo['y1'], Bo['x2'], Bo['y2'])) - Bo['w'] / 2
    if ka == 'p' and kb == 'v': return C.pad_point(A, Bo['x'], Bo['y']) - Bo['size'] / 2
    if ka == 't' and kb == 't': return C.seg_seg((A['x1'], A['y1'], A['x2'], A['y2']), (Bo['x1'], Bo['y1'], Bo['x2'], Bo['y2'])) - (A['w'] + Bo['w']) / 2
    if ka == 't' and kb == 'v': return C.seg_dist(A['x1'], A['y1'], A['x2'], A['y2'], Bo['x'], Bo['y']) - A['w'] / 2 - Bo['size'] / 2
    return math.hypot(A['x'] - Bo['x'], A['y'] - Bo['y']) - (A['size'] + Bo['size']) / 2


# r3_final: the review's prefix test also caught SD-CMD (microSD command, 'SD-') and AIN*/ANALOG-IO* ('A'), which are NOT
# SDRAM nets and have no 0.10 inner rule on the board or in the router; use router.py's exact SDRAM set (what route_check judges with) instead.
import router as _RC
def sdram_prefix(n): return n.startswith(('SDRAM', 'A', 'BS', 'SD-', 'WE', 'CAS', 'RAS', 'DQM', 'CS', 'CKE')) or (n[:1] == 'D' and n[1:].isdigit())
def sdram(n): return n in _RC.SDRAM


OB = objs(B); OP = objs(P)
bkeys = Counter(o[4] for o in OB)
changed = [o for o in OP if bkeys[o[4]] == 0]
print('changed objects (layer instances): %d  by kind %s' % (len(changed), Counter((o[0], o[1]) for o in changed)))
grid = defaultdict(list)
for i, o in enumerate(OP):
    x0, y0, x1, y1 = bbox(o)
    for gx in range(int(x0 // 0.5), int(x1 // 0.5) + 1):
        for gy in range(int(y0 // 0.5), int(y1 // 0.5) + 1):
            grid[(o[1], gx, gy)].append(i)
rows = []; seen = set()
for o in changed:
    x0, y0, x1, y1 = bbox(o)
    cand = set()
    for gx in range(int((x0 - 0.3) // 0.5), int((x1 + 0.3) // 0.5) + 1):
        for gy in range(int((y0 - 0.3) // 0.5), int((y1 + 0.3) // 0.5) + 1):
            cand.update(grid[(o[1], gx, gy)])
    for j in cand:
        q = OP[j]
        if q[2] == o[2] and o[2]: continue
        k = tuple(sorted([str(o[4]), str(q[4])])) + (o[1],)
        if k in seen: continue
        seen.add(k)
        g = gap(o, q)
        rule = 0.0762
        if o[1] in ('L3-SIG', 'L4-SIG') and (sdram(o[2]) or sdram(q[2])): rule = 0.10
        rows.append((g, rule, o[1], o[2], o[0], q[2], q[0], o[4], q[4]))
rows.sort(key=lambda r: r[0] - r[1])
viol = [r for r in rows if r[0] < r[1] - 1e-6]
print('pairs checked %d; violations (gap < rule): %d; shorts (gap <= 0): %d' % (len(rows), len(viol), sum(1 for r in viol if r[0] <= 0)))
for r in rows[:25]:
    print('  gap %.4f rule %.4f %-11s %-11s(%s) vs %-11s(%s)  %s | %s' % (r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7][:6], r[8][:6]))
# re-netted U3 balls: every other-net copper within 0.2
print('\nre-netted / new pads vs nearest other-net copper:')
for o in changed:
    if o[0] != 'p': continue
    best = min((r for r in rows if r[7] == o[4] or r[8] == o[4]), key=lambda r: r[0], default=None)
    if best: print('  %-5s %-4s %-10s nearest %.4f to %s' % (o[3]['ref'], o[3]['pad'], o[2], best[0], best[5] if best[7] == o[4] else best[3]))

# ---- L2 antipads
print('\nL2-GND antipads (laser lands on L2 of non-GND nets), new vs removed:')
def l2vias(vs): return [v for v in vs if 'L2-GND' in span(v) and v['net'] != 'GND']
newv = [dict(v, span=span(v)) for v in plan['vias']]; remv = [dict(v, span=span(v)) for v in plan['remove_vias']]
sites = lambda vs: sorted({(v['net'], v['x'], v['y'], v['size']) for v in l2vias(vs)})
for lab, vs in (('NEW', newv), ('REMOVED', remv)):
    for net, x, y, s in sites(vs):
        # antipad radius: land/2 + 0.2 (assumed plane clearance; see note) -> tracks on Top and L3 crossing it
        r = s / 2 + 0.2
        cross = sorted({(t['net'], t['layer']) for t in P['tracks'] + plan['remove'] if t['layer'] in ('Top Layer', 'L3-SIG') and t['net'] != net
                        and C.seg_dist(t['x1'], t['y1'], t['x2'], t['y2'], x, y) < r + t['w'] / 2
                        and (t in P['tracks'])})
        print('  %-7s %-10s (%.3f, %.3f) land %.2f: other-net Top/L3 tracks over a %.2f-radius antipad: %s' % (lab, net, x, y, s, r, cross))
