"""Cathode-dot spot check for LD5/LD6 (2026-11-27), the rules of tools/route/pin1_dots/plan_marks.py:
dot edge >= 0.254 from every Top mask opening (pad + 0.05; U1 lands + 0), from every printed Top text box and overlay
line and the other dots; dot centre >= 0.30 + r inside the outline; the dot off every other part's body (+0.05).
    python tools/route/led_port/dot_check.py <model.json> <PcbDoc> X Y [X Y ...]"""
import hashlib
import json
import math
import os
import sys

TOOLS = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..'))
sys.path.insert(0, TOOLS)
from board_pictures import read_texts  # noqa: E402
import body_check  # noqa: E402

R = 0.20
# holeA copy (2026-12-02): LD3/LD4 dots at their moved spots, LD5/LD6 added; a point is not tested against its own dot
DOTS = {'BTN': (39.975, 5.95), 'LD0': (37.925, 3.225), 'LD1': (30.55, 3.825), 'LD2': (33.75, 3.825), 'LD3': (8.165, 2.655),
        'LD4': (8.165, 3.955), 'LD5': (8.165, 6.385), 'LD6': (3.58, 5.75), 'Q1': (15.435, 16.625), 'RESET': (20.825, 5.3), 'U1': (29.125, 6.13), 'U2': (8.525, 11.675),
        'U3': (31.425, 6.755), 'U4': (40.975, 18.275), 'X4': (12.825, 14.1), 'X5': (44.425, 8.35)}


def bgap(px, py, b):
    return math.hypot(max(b[0] - px, px - b[2], 0), max(b[1] - py, py - b[3], 0))


def main():
    model, pcb = sys.argv[1:3]
    pts = list(map(float, sys.argv[3:]))
    M = json.load(open(model))
    W, H = M['board']['w'], M['board']['h']
    md5 = hashlib.md5(open(pcb, 'rb').read()).hexdigest()
    texts = [(t['box'][0], t['box'][2], t['box'][1], t['box'][3], t['text']) for t in read_texts(pcb, md5) if t['side'] == 'top']
    pd = json.load(open(os.path.join(TOOLS, 'picture_dump.json')))
    lines = [s for s in pd['silk'] if s['side'] == 'top']
    parts = body_check.load(model, os.environ.get('COMPS', os.path.join(TOOLS, 'route', 'body_gate', 'comps.json')))['Top']
    for i in range(0, len(pts), 2):
        x, y = pts[i], pts[i + 1]
        res = []
        for p in M['pads']:
            if p['drill'] or 'Top Layer' in p['layers']:
                e = 0.0 if p['ref'] == 'U1' else 0.05
                b = (p['x'] - p['w'] / 2 - e, p['y'] - p['h'] / 2 - e, p['x'] + p['w'] / 2 + e, p['y'] + p['h'] / 2 + e)
                res.append((bgap(x, y, b) - R, 'mask %s-%s' % (p['ref'], p['pad'])))
        for t in texts:
            res.append((bgap(x, y, t[:4]) - R, 'text %r' % t[4]))
        for s in lines:
            n = 40
            d = min(math.hypot(x - (s['x1'] + (s['x2'] - s['x1']) * k / n), y - (s['y1'] + (s['y2'] - s['y1']) * k / n)) for k in range(n + 1))
            res.append((d - s['w'] / 2 - R, 'line %s' % s['owner']))
        for ref, (dx, dy) in DOTS.items():
            if math.hypot(x - dx, y - dy) > 1e-6:
                res.append((math.hypot(x - dx, y - dy) - 2 * R, 'dot %s' % ref))
        res.append((min(x, y, W - x, H - y) - R - 0.30, 'edge'))
        bodies = [(bgap(x, y, b) - R, 'body %s' % ref) for ref, d in parts.items() for b in d['body']]
        res.sort()
        bad = [r for r in res if r[0] < 0.254 and not r[1].startswith('edge')] + [r for r in res if r[1] == 'edge' and r[0] < 0]
        bodies.sort()
        print('(%.3f, %.3f): nearest %s | bodies %s | %s' % (x, y, ['%.3f %s' % r for r in res[:4]], ['%.3f %s' % r for r in bodies[:3]],
                                                       'FAIL' if bad else 'PASS'))


if __name__ == '__main__':
    main()
