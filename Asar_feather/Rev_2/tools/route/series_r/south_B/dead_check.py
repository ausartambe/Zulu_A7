"""Dead-copper check on model_placed.json for the nets the plan touches: a track end that touches no same-net pad,
via or other track on its layer, and a via stack (one net, one point) that touches fewer than two other same-net
objects. Old and new copper both count.   python dead_check.py model_placed.json plan.json"""
import json, math, os, sys
TOOLS = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
sys.path.insert(0, TOOLS)
import route_conn as C
M = json.load(open(sys.argv[1])); P = json.load(open(sys.argv[2]))
nets = {t['net'] for t in P['tracks'] + P['remove']} | {v['net'] for v in P['vias'] + P['remove_vias']}
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
T = [t for t in M['tracks'] if t['net'] in nets]; V = [v for v in M['vias'] if v['net'] in nets]
Pd = [p for p in M['pads'] if p['net'] in nets]
def pad_on(p, l): return l in (p['layers'] or (STACK if p['drill'] else []))
bad = []
for t in T:
    for x, y in ((t['x1'], t['y1']), (t['x2'], t['y2'])):
        ok = any(p['net'] == t['net'] and pad_on(p, t['layer']) and C.pad_point(p, x, y) <= t['w'] / 2 + 1e-3 for p in Pd) or \
             any(v['net'] == t['net'] and t['layer'] in v['span'] and math.hypot(v['x'] - x, v['y'] - y) <= v['size'] / 2 + 1e-3 for v in V) or \
             any(u is not t and u['net'] == t['net'] and u['layer'] == t['layer'] and C.seg_dist(u['x1'], u['y1'], u['x2'], u['y2'], x, y) <= 0.02 for u in T)
        if not ok: bad.append('free track end %s %s (%.3f, %.3f)' % (t['net'], t['layer'], x, y))
pts = {}
for v in V: pts.setdefault((v['net'], round(v['x'], 3), round(v['y'], 3)), []).append(v)
for (n, x, y), st in pts.items():
    ls = {l for v in st for l in v['span']}
    k = sum(1 for p in Pd if p['net'] == n and any(pad_on(p, l) for l in ls) and C.pad_point(p, x, y) <= 0.15)
    k += sum(1 for t in T if t['net'] == n and t['layer'] in ls and C.seg_dist(t['x1'], t['y1'], t['x2'], t['y2'], x, y) <= st[0]['size'] / 2 + t['w'] / 2)
    if n in ('GND', 'VCC3V3'): k += 1
    if k < 2: bad.append('dead-end via stack %s (%.3f, %.3f) %s' % (n, x, y, sorted(ls, key=STACK.index)))
print('nets checked: %s' % ' '.join(sorted(nets)))
for b in bad: print('  ' + b)
print('dead_check: %s' % ('%d findings' % len(bad) if bad else 'PASS (no free track end, no dead via stack)'))
