"""candidate sites for one bottom mover: python -B cand.py <base_moved.json> <REF> x0,y0,x1,y1 [step] [rots] [n]
scores every origin (pad centroid) on a grid against the other copper of base_moved (Bottom layer + through vias):
other-net tracks / vias within 0.09 of a pad (rips), other pads within 0.09 (infeasible; JP as 1.524 circles),
through vias inside a pad (infeasible), same-net copper already touching each pad (kept links)."""
import json, math, sys
from collections import defaultdict
sys.dont_write_bytecode = True
M = json.load(open(sys.argv[1]))
REF = sys.argv[2]
x0, y0, x1, y1 = map(float, sys.argv[3].split(','))
step = float(sys.argv[4]) if len(sys.argv) > 4 else 0.05
rots = [int(r) for r in sys.argv[5].split(',')] if len(sys.argv) > 5 else [0, 90, 180, 270]
NSHOW = int(sys.argv[6]) if len(sys.argv) > 6 else 15
BOT = 'Bottom Layer'
own = [p for p in M['pads'] if p['ref'] == REF]
cx = sum(p['x'] for p in own) / len(own); cy = sum(p['y'] for p in own) / len(own)
base_rot = int(sys.argv[7]) if len(sys.argv) > 7 else 0     # rotation of REF in base_moved
off = []
for p in own:
    dx, dy = p['x'] - cx, p['y'] - cy
    w, h = p['w'], p['h']
    for _ in range(base_rot // 90):
        dx, dy = dy, -dx
        w, h = h, w
    off.append((p['pad'], p['net'], dx, dy, w, h))
others = [p for p in M['pads'] if p['ref'] != REF and BOT in p['layers']]
tracks = [t for t in M['tracks'] if t['layer'] == BOT]
TB = defaultdict(list)
for i, t in enumerate(tracks):
    for gx in range(int(min(t['x1'], t['x2'])) - 2, int(max(t['x1'], t['x2'])) + 3):
        for gy in range(int(min(t['y1'], t['y2'])) - 2, int(max(t['y1'], t['y2'])) + 3):
            TB[(gx, gy)].append(i)
vias = [v for v in M['vias'] if BOT in v['span']]
VB = defaultdict(list)
for i, v in enumerate(vias):
    for gx in range(int(v['x']) - 2, int(v['x']) + 3):
        for gy in range(int(v['y']) - 2, int(v['y']) + 3):
            VB[(gx, gy)].append(i)
PB = defaultdict(list)
for p in others:
    for gx in range(int(p['x']) - 3, int(p['x']) + 4):
        for gy in range(int(p['y']) - 3, int(p['y']) + 4):
            PB[(gx, gy)].append(p)
# same-net Bottom anchor points for link-length estimate
ANCH = defaultdict(list)
for t in tracks:
    ANCH[t['net']].append(('t', t))
for v in vias:
    ANCH[v['net']].append(('v', v))
POWER = {'VCC1V0', 'VU', 'USB5V0', 'VBATT', 'VCC1V8', 'GND'}

def rect_pt(cx, cy, w, h, x, y):
    return math.hypot(max(abs(x - cx) - w / 2, 0), max(abs(y - cy) - h / 2, 0))

def pt_seg(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    s = 0.0 if L == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(px - ax - s * dx, py - ay - s * dy)

def seg_hits_rect(ax, ay, bx, by, x0, y0, x1, y1):
    t0, t1 = 0.0, 1.0
    dx, dy = bx - ax, by - ay
    for p, q in ((-dx, ax - x0), (dx, x1 - ax), (-dy, ay - y0), (dy, y1 - ay)):
        if p == 0:
            if q < 0:
                return False
        else:
            r = q / p
            if p < 0:
                t0 = max(t0, r)
            else:
                t1 = min(t1, r)
            if t0 > t1:
                return False
    return True

def seg_rect(t, cx, cy, w, h):
    x0, y0, x1, y1 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
    if seg_hits_rect(t['x1'], t['y1'], t['x2'], t['y2'], x0, y0, x1, y1):
        return 0.0
    d = min(rect_pt(cx, cy, w, h, t['x1'], t['y1']), rect_pt(cx, cy, w, h, t['x2'], t['y2']))
    for qx, qy in ((x0, y0), (x0, y1), (x1, y0), (x1, y1)):
        d = min(d, pt_seg(qx, qy, t['x1'], t['y1'], t['x2'], t['y2']))
    return d

def pad_gap(p, cx, cy, w, h):
    if p['ref'] in ('JP3', 'JP4'):
        return rect_pt(cx, cy, w, h, p['x'], p['y']) - 1.524 / 2
    return math.hypot(max(abs(p['x'] - cx) - (p['w'] + w) / 2, 0), max(abs(p['y'] - cy) - (p['h'] + h) / 2, 0))

def score(ox, oy, rot):
    pads = []
    for name, net, dx, dy, w, h in off:
        for _ in range(rot // 90):
            dx, dy = -dy, dx
        ww, hh = (w, h) if rot % 180 == 0 else (h, w)
        pads.append((name, net, ox + dx, oy + dy, ww, hh))
    if min(p[2] - p[4] / 2 for p in pads) < 0.4 or max(p[3] + p[5] / 2 for p in pads) > 25.0 or min(p[3] - p[5] / 2 for p in pads) < 0.4:
        return None
    bad_p, rip_t, rip_v, tv_in, keep, link = [], set(), set(), [], 0, 0.0
    for name, net, px, py, w, h in pads:
        linked = False
        for p in PB.get((int(px), int(py)), []):
            if p['net'] != net and pad_gap(p, px, py, w, h) < 0.09:
                bad_p.append('%s-%s' % (p['ref'], p['pad']))
        for i in TB.get((int(px), int(py)), []):
            t = tracks[i]
            g = seg_rect(t, px, py, w, h) - t['w'] / 2
            if t['net'] != net and g < 0.09:
                rip_t.add(i)
            elif t['net'] == net and g <= 0:
                linked = True
        for i in VB.get((int(px), int(py)), []):
            v = vias[i]
            g = rect_pt(px, py, w, h, v['x'], v['y']) - v['size'] / 2
            if v['span'][0] == 'Top Layer' and g < 0:
                tv_in.append(v['net'])
            if v['net'] != net and g < 0.09:
                rip_v.add(i)
            elif v['net'] == net and rect_pt(px, py, w, h, v['x'], v['y']) <= 0:
                linked = True
        keep += linked
        if not linked and net != 'VCC3V3':
            best = 99.0
            for k, o in ANCH[net]:
                d = (pt_seg(px, py, o['x1'], o['y1'], o['x2'], o['y2']) if k == 't' else math.hypot(o['x'] - px, o['y'] - py))
                best = min(best, d)
            link += best
    return dict(link=link, pw=sum(1 for i in rip_t if tracks[i]['net'] in POWER), bad_pads=sorted(set(bad_p)), rip_t=len(rip_t), rip_v=len(rip_v), th_in_pad=tv_in, linked=keep,
                nets=sorted({tracks[i]['net'] for i in rip_t} | {vias[i]['net'] for i in rip_v}))

if __name__ == '__main__':
    res = []
    nx, ny = int(round((x1 - x0) / step)), int(round((y1 - y0) / step))
    for rot in rots:
        for i in range(nx + 1):
            for j in range(ny + 1):
                ox, oy = round(x0 + i * step, 4), round(y0 + j * step, 4)
                s = score(ox, oy, rot)
                if s is None or s['bad_pads'] or s['th_in_pad']:
                    continue
                res.append((s['rip_t'] + 4 * s['pw'] + 2 * s['rip_v'] - s['linked'] + 0.5 * s['link'], ox, oy, rot, s))
    res.sort(key=lambda r: (r[0], math.hypot(r[1] - cx, r[2] - cy)))
    for r in res[:NSHOW]:
        print('cost %5.1f  centroid (%.3f, %.3f) rot %3d  rip tracks %d (power %d) vias %d  linked pads %d/%d  link est %.2f mm  nets %s' % (
            r[0], r[1], r[2], r[3], r[4]['rip_t'], r[4]['pw'], r[4]['rip_v'], r[4]['linked'], len(off), r[4]['link'], r[4]['nets']))
    print('feasible candidates:', len(res), 'current centroid (%.3f, %.3f)' % (cx, cy))
