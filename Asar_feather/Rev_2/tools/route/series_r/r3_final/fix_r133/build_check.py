"""R133 0.05 mm south (DRC 2026-11-30: diagonal mask slivers R133-1 vs R130-2 0.065 / R132-2 0.086).
Builds model_parts_r133.json, then a board-wide EUCLIDEAN mask-web check of all Top SMD pads (exp 0.05, U1 0),
pad-to-silk and body checks for R133."""
import json, math
D = -0.05
m = json.load(open('model_parts.json'))
for p in m['pads']:
    if p['ref'] == 'R133': p['y'] = round(p['y'] + D, 4)
json.dump(m, open('fix_r133/model_parts_r133.json', 'w'))
pl = json.load(open('model_placed.json'))
for p in pl['pads']:
    if p['ref'] == 'R133': p['y'] = round(p['y'] + D, 4)
json.dump(pl, open('fix_r133/model_placed_r133.json', 'w'))
def rect(p, e):
    w, h = p['w'], p['h']
    return (p['x'] - w/2 - e, p['y'] - h/2 - e, p['x'] + w/2 + e, p['y'] + h/2 + e)
def rgap(a, b):
    dx = max(0, max(a[0], b[0]) - min(a[2], b[2])); dy = max(0, max(a[1], b[1]) - min(a[3], b[3]))
    return math.hypot(dx, dy)
top = [p for p in pl['pads'] if 'Top Layer' in p['layers'] and not p.get('drill')]
bad = []
for i, a in enumerate(top):
    for b in top[i+1:]:
        if a['ref'] == b['ref'] and a['pad'] == b['pad']: continue
        if abs(a['x'] - b['x']) > 1.5 or abs(a['y'] - b['y']) > 1.5: continue
        ea = 0 if a['ref'] == 'U1' else 0.05; eb = 0 if b['ref'] == 'U1' else 0.05
        web = rgap(rect(a, ea), rect(b, eb))
        if 0 < web < 0.1 and (a['ref'].startswith('R1') or b['ref'].startswith('R1')):
            bad.append((round(web, 4), a['ref'] + '-' + a['pad'], b['ref'] + '-' + b['pad']))
print('euclid mask webs < 0.10 involving R1xx pads (U1 lands as squares, conservative):')
for x in sorted(bad): print('  ', x)
r133 = [p for p in pl['pads'] if p['ref'] == 'R133']
for p in r133:
    near = sorted((rgap(rect(p, 0), rect(q, 0)), q['ref'] + '-' + q['pad'], q['net']) for q in top if q['ref'] != 'R133' and abs(q['x']-p['x']) < 1.5 and abs(q['y']-p['y']) < 1.5)[:3]
    print('R133-%s (%.3f,%.3f) nearest Top pads:' % (p['pad'], p['x'], p['y']), [(round(g, 3), r, n) for g, r, n in near])
silk = json.load(open('apply/silk_final.json'))
def segd(px, py, x1, y1, x2, y2):
    vx, vy = x2-x1, y2-y1; L = vx*vx + vy*vy
    t = 0 if L == 0 else max(0, min(1, ((px-x1)*vx + (py-y1)*vy) / L)); return math.hypot(px - x1 - t*vx, py - y1 - t*vy)
for p in r133:
    r = rect(p, 0); best = 9
    for s in silk:
        if 'box' in s:
            best = min(best, rgap(r, tuple(s['box'])))
        elif 'x1' in s:
            # distance rect to segment approx: sample
            for k in range(41):
                t = k / 40; x = s['x1'] + t*(s['x2']-s['x1']); y = s['y1'] + t*(s['y2']-s['y1'])
                best = min(best, rgap(r, (x - s.get('w', 0.15)/2, y - s.get('w', 0.15)/2, x + s.get('w', 0.15)/2, y + s.get('w', 0.15)/2)))
    print('R133-%s to printing silk min %.3f' % (p['pad'], best))
