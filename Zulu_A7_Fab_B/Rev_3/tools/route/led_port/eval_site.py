"""Fab B LED port: evaluate explicit placements with sites.py's rules (pads 0.15 from Top/through pads, bodies 0.26,
silk 0.10, edge 0.30; rips = other-net Top tracks / Top vias within 0.09 mm of a new pad) and print the margins.

    python tools/route/led_port/eval_site.py <model.json> '<json list of [name, [[x,y,w,h], ...], body_box]>'
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import body_check  # noqa: E402
from board_illustration import read_silk, silk_box  # noqa: E402
from sites import PCB, box_gap, pbox, seg_box_gap  # noqa: E402

M = json.load(open(sys.argv[1]))
P = body_check.load(sys.argv[1])['Top']
top_pads = [(p['ref'], p['pad'], pbox(p)) for p in M['pads'] if p['drill'] or 'Top Layer' in p['layers']]
bodies = [(r, b) for r, d in P.items() for b in d['body']]
silk = []
for t in read_silk(PCB, 33):
    x0, x1, y0, y1 = silk_box(t)
    silk.append((x0, y0, x1, y1))
tracks = [t for t in M['tracks'] if t['layer'] == 'Top Layer']
vias = [v for v in M['vias'] if 'Top Layer' in v['span']]
for name, pads, body in json.loads(sys.argv[2]):
    pb = [(x - w / 2, y - h / 2, x + w / 2, y + h / 2) for x, y, w, h in pads]
    np_ = min((box_gap(b, o), r + '-' + p) for b in pb for r, p, o in top_pads)
    nb = min((box_gap(body, o), r) for r, o in bodies)
    ns = min(box_gap(b, s) for b in pb + [body] for s in silk)
    rt = [(t['net'], round(seg_box_gap(t, b) - t['w'] / 2, 3)) for t in tracks for b in pb if seg_box_gap(t, b) < t['w'] / 2 + 0.09]
    rv = [(v['net'], round(box_gap((v['x'], v['y'], v['x'], v['y']), b) - v['size'] / 2, 3)) for v in vias for b in pb
          if box_gap((v['x'], v['y'], v['x'], v['y']), b) < v['size'] / 2 + 0.09]
    print('%-5s nearest pad %.3f (%s) [>=0.15]  body %.3f (%s) [>=0.26]  silk %.3f [>=0.10]  rips: tracks %s vias %s'
          % (name, np_[0], np_[1], nb[0], nb[1], ns, rt, rv))
