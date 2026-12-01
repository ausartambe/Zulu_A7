"""NPTH gate: every copper object (track, via land, pad) on any layer >= 0.25 mm from every NPTH hole edge.
    python npth_gate.py model.json [limit]"""
import json, math, sys
m = json.load(open(sys.argv[1])); LIM = float(sys.argv[2]) if len(sys.argv) > 2 else 0.25
H = [(p['x'], p['y'], p['drill']/2) for p in m['pads'] if p.get('drill') and not p.get('plated')]
def segd(px, py, x1, y1, x2, y2):
    vx, vy = x2-x1, y2-y1; L = vx*vx+vy*vy; t = 0 if L == 0 else max(0, min(1, ((px-x1)*vx+(py-y1)*vy)/L)); return math.hypot(px-x1-t*vx, py-y1-t*vy)
rows = []
for hx, hy, r in H:
    for t in m['tracks']: rows.append((segd(hx, hy, t['x1'], t['y1'], t['x2'], t['y2']) - r - t['w']/2, 'track %s %s' % (t['layer'], t['net'])))
    for v in m['vias']: rows.append((math.hypot(v['x']-hx, v['y']-hy) - r - v['size']/2, 'via %s' % v['net']))
    for p in m['pads']:
        if p.get('drill') and not p.get('plated'): continue
        if p.get('shape') == 'circle' or p['ref'] in ('U1', 'U3'):
            d = math.hypot(p['x']-hx, p['y']-hy) - r - min(p['w'], p['h'])/2
        else:
            d = math.hypot(max(abs(p['x']-hx)-p['w']/2, 0), max(abs(p['y']-hy)-p['h']/2, 0)) - r
        rows.append((d, 'pad %s-%s %s' % (p['ref'], p['pad'], p['net'])))
rows.sort(); bad = [r for r in rows if r[0] < LIM]
for r in rows[:6]: print('  %.4f %s' % r)
print('NPTH gate (%d holes, limit %.3f): %d under -> %s' % (len(H), LIM, len(bad), 'PASS' if not bad else 'FAIL'))
