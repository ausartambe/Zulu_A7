"""q.py <model.json> x0,y0,x1,y1 [layer-substr] [net,...]: list pads / tracks / vias in a box (exact numbers)"""
import json
import sys

STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']


def span(v):
    return v['span'] if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


M = json.load(open(sys.argv[1]))
x0, y0, x1, y1 = map(float, sys.argv[2].split(','))
lay = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] else None
nets = set(sys.argv[4].split(',')) if len(sys.argv) > 4 else None


def lok(ls):
    return lay is None or any(lay in l for l in ls)


for p in M['pads']:
    ls = p['layers'] or (STACK if p['drill'] else [])
    if nets and p['net'] not in nets:
        continue
    if x0 <= p['x'] + p['w'] / 2 and p['x'] - p['w'] / 2 <= x1 and y0 <= p['y'] + p['h'] / 2 and p['y'] - p['h'] / 2 <= y1 and lok(ls):
        print('P %-8s %-14s c(%.4f,%.4f) %.3fx%.3f x[%.3f,%.3f] y[%.3f,%.3f] %s drill %.2f %s' % (
            '%s-%s' % (p['ref'], p['pad']), p['net'], p['x'], p['y'], p['w'], p['h'], p['x'] - p['w'] / 2,
            p['x'] + p['w'] / 2, p['y'] - p['h'] / 2, p['y'] + p['h'] / 2, p['shape'], p['drill'],
            ','.join(l[:3] for l in p['layers'])))
for t in M['tracks']:
    if nets and t['net'] not in nets:
        continue
    if max(t['x1'], t['x2']) >= x0 and min(t['x1'], t['x2']) <= x1 and max(t['y1'], t['y2']) >= y0 and \
            min(t['y1'], t['y2']) <= y1 and lok([t['layer']]):
        print('T %-14s %-6s w%.3f (%.4f,%.4f)-(%.4f,%.4f)' % (t['net'], t['layer'][:6], t['w'], t['x1'], t['y1'],
                                                            t['x2'], t['y2']))
for v in M['vias']:
    if nets and v['net'] not in nets:
        continue
    sp = span(v)
    if x0 <= v['x'] <= x1 and y0 <= v['y'] <= y1 and lok(sp):
        print('V %-14s (%.4f,%.4f) %s-%s %.2f/%.2f' % (v['net'], v['x'], v['y'], sp[0][:3], sp[-1][:3], v['size'],
                                                      v['hole']))
