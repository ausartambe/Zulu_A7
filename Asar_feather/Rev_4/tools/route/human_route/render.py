"""Draw one copper layer of a route model. Off-45 segments in red.  render.py model.json layer out.png [x0 y0 x1 y1] [scale] [--plain]

Asar Feather Rev 4 port (2026-12-23) of Fab B Rev 7 render.py: same drawing, plus the board's rounded outline (corner arcs r 2.54 mm
from lib/asar_facts.json) in grey and, on the Bottom layer, the nine X3 (Molex 503398) no-copper areas as orange frames.
"""
import json
import math
import os
import sys

from PIL import Image, ImageDraw

S = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
FACTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib', 'asar_facts.json')


def off(t):
    dx, dy = t['x2'] - t['x1'], t['y2'] - t['y1']
    if math.hypot(dx, dy) < 0.05:
        return False
    r = math.degrees(math.atan2(dy, dx)) % 45
    return min(r, 45 - r) > 0.5


def outline(d, P, k, W, H):
    """the board edge: straight runs between the corner arcs, arcs drawn as short chords"""
    F = json.load(open(FACTS))
    r = F['outline']['arcs'][0]['r'] if F['outline']['arcs'] else 0.0
    pts = []
    for cx, cy, a0 in ((W - r, r, -90), (W - r, H - r, 0), (r, H - r, 90), (r, r, 180)):
        for i in range(19):
            a = math.radians(a0 + 5 * i)
            pts.append(P(cx + r * math.cos(a), cy + r * math.sin(a)))
    d.line(pts + pts[:1], fill=(150, 150, 150), width=max(1, round(0.05 * k)))
    return F


def draw(M, L, box, k, plain=False):
    x0, y0, x1, y1 = box
    W, H = int((x1 - x0) * k), int((y1 - y0) * k)
    im = Image.new('RGB', (W, H), (16, 20, 28))
    d = ImageDraw.Draw(im)
    P = lambda x, y: ((x - x0) * k, (y1 - y) * k)
    for p in M['pads']:
        if L in p['layers'] or p['drill'] > 0:
            a = P(p['x'] - p['w'] / 2, p['y'] + p['h'] / 2)
            b = P(p['x'] + p['w'] / 2, p['y'] - p['h'] / 2)
            (d.ellipse if p['shape'] == 'circle' else d.rectangle)([a, b], fill=(120, 110, 60))

    def seg(t, c):
        a, b = P(t['x1'], t['y1']), P(t['x2'], t['y2'])
        w = max(1, round(t['w'] * k))
        d.line([a, b], fill=c, width=w)
        r = w / 2
        for q in (a, b):
            d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=c)
    ts = [t for t in M['tracks'] if t['layer'] == L]
    for t in ts:
        if plain or not off(t):
            seg(t, (90, 150, 210))
    if not plain:
        for t in ts:
            if off(t):
                seg(t, (240, 70, 60))
    for v in M['vias']:
        sp = v.get('span') or S[S.index(v['from']):S.index(v['to']) + 1]
        if L in sp:
            r = v['size'] / 2
            d.ellipse([P(v['x'] - r, v['y'] + r), P(v['x'] + r, v['y'] - r)], fill=(180, 180, 190))
            r = v['hole'] / 2
            d.ellipse([P(v['x'] - r, v['y'] + r), P(v['x'] + r, v['y'] - r)], fill=(40, 40, 50))
    F = outline(d, P, k, M['board']['w'], M['board']['h'])
    if L == F['keepout_areas']['layer']:
        for a in F['keepout_areas']['areas']:
            d.rectangle([P(a[0], a[3]), P(a[2], a[1])], outline=(230, 150, 40), width=max(1, round(0.04 * k)))
    return im


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if x != '--plain']
    M = json.load(open(a[0]))
    box = tuple(map(float, a[3:7])) if len(a) >= 7 else (0, 0, M['board']['w'], M['board']['h'])
    k = float(a[7]) if len(a) > 7 else 28
    draw(M, a[1], box, k, '--plain' in sys.argv).save(a[2])
