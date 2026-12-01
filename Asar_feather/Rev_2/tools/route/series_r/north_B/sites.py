"""Site screen for one 0201 (R0201: two 0.30 x 0.30 pads at 0.60 mm, body box 0.66 x 0.36) on the Top around U3's
north ball rows.  Read-only.
    python sites.py <model.json> [--rip A3,BS1,...] [--out sites.json]
Every centre on a 0.01 mm grid in the window, rotations 0 and 90 (180/270 are the same footprint mirrored, pad 1 on the
other side; the screen is symmetric), is kept when:
  body box 0.66 x 0.36 >= 0.26 from every other Top body (body_check nominal) and not over U1 / U3;
  pads >= 0.26 from printing Top silk (silk.py), >= 0.20 from other parts' Top pads (0.10 mask web at 0.05 expansion)
  and >= 0.0762 + 0.005 from FIXED Top copper of other nets (tracks, vias reaching Top);
  Top copper of the D0-D7 / SDRAM-D0-7 nets and of the --rip nets is not fixed: it is listed per site instead.
"""
import argparse
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, TOOLS)
sys.path.insert(0, HERE)
import body_check  # noqa: E402
import route_conn as C  # noqa: E402
from silk import silk_boxes  # noqa: E402

DQ = {'D%d' % i for i in range(8)} | {'SDRAM-D%d' % i for i in range(8)}


def gap(a, b):
    dx = max(a[0] - b[2], b[0] - a[2])
    dy = max(a[1] - b[3], b[1] - a[3])
    if dx < 0 and dy < 0:
        return max(dx, dy)
    return math.hypot(max(dx, 0), max(dy, 0))


def pads_of(x, y, rot):
    if rot == 0:
        return [(x - 0.3, y), (x + 0.3, y)]
    return [(x, y - 0.3), (x, y + 0.3)]


def body_of(x, y, rot):
    return (x - 0.33, y - 0.18, x + 0.33, y + 0.18) if rot == 0 else (x - 0.18, y - 0.33, x + 0.18, y + 0.33)


def screen(M, rip, win, step=0.01):
    parts = body_check.build(M, json.load(open(body_check.COMPS)))['Top']
    bodies = [(r, b) for r, v in parts.items() for b in v['body']]
    silk = silk_boxes()
    opads = [p for p in M['pads'] if (p['drill'] or 'Top Layer' in p['layers'])]
    trk = [t for t in M['tracks'] if t['layer'] == 'Top Layer']
    vias = [v for v in M['vias'] if 'Top Layer' in v['span']]
    out = []
    x0, x1, y0, y1 = win
    nx, ny = int(round((x1 - x0) / step)), int(round((y1 - y0) / step))
    for rot in (0, 90):
        for i in range(nx + 1):
            x = round(x0 + i * step, 3)
            for j in range(ny + 1):
                y = round(y0 + j * step, 3)
                bb = body_of(x, y, rot)
                if any(gap(bb, b) < 0.26 for r, b in bodies if abs(b[0] - x) < 12):
                    continue
                pp = pads_of(x, y, rot)
                prs = [(px - 0.15, py - 0.15, px + 0.15, py + 0.15) for px, py in pp]
                if any(gap(pr, s[:4]) < 0.26 for pr in prs for s in silk):
                    continue
                bad = False
                for p in opads:
                    if abs(p['x'] - x) > 1.5 or abs(p['y'] - y) > 1.5:
                        continue
                    for px, py in pp:
                        d = C.pad_point(p, px, py)          # centre to pad copper
                        # box-to-pad distance (square pad 0.30): conservative via corners
                        g = max(0.0, d - 0.15 * math.sqrt(2)) if C.pad_round(p) else gap(
                            (px - .15, py - .15, px + .15, py + .15),
                            (p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2))
                        if C.pad_round(p):
                            g = max(0.0, math.hypot(max(abs(p['x'] - px) - .15, 0), max(abs(p['y'] - py) - .15, 0))
                                    - min(p['w'], p['h']) / 2)
                        need = 0.20 if not p['drill'] else 0.0812
                        if g < need:
                            bad = True
                            break
                    if bad:
                        break
                if bad:
                    continue
                soft = set()
                for t in trk:
                    if not (min(t['x1'], t['x2']) - 1 < x < max(t['x1'], t['x2']) + 1 and
                            min(t['y1'], t['y2']) - 1 < y < max(t['y1'], t['y2']) + 1):
                        continue
                    g = min(C.pad_seg(dict(ref='R', shape='rect', x=px, y=py, w=0.3, h=0.3), (t['x1'], t['y1'], t['x2'], t['y2']))
                            for px, py in pp) - t['w'] / 2
                    if g < 0.0812:
                        if t['net'] in DQ or t['net'] in rip:
                            soft.add(t['net'])
                        else:
                            bad = True
                            break
                if bad:
                    continue
                for v in vias:
                    if abs(v['x'] - x) > 1 or abs(v['y'] - y) > 1:
                        continue
                    g = min(C.pad_point(dict(ref='R', shape='rect', x=px, y=py, w=0.3, h=0.3), v['x'], v['y'])
                            for px, py in pp) - v['size'] / 2
                    if g < 0.0812:
                        if v['net'] in DQ or v['net'] in rip:
                            soft.add(v['net'])
                        else:
                            bad = True
                            break
                if bad:
                    continue
                out.append(dict(x=x, y=y, rot=rot, rip=sorted(soft - DQ)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('model')
    ap.add_argument('--rip', default='A3,BS1,SD-CMD,WE#,CHAN20')
    ap.add_argument('--win', default='29.6,36.0,12.8,16.7')
    ap.add_argument('--out', default=os.path.join(HERE, 'sites.json'))
    a = ap.parse_args()
    M = json.load(open(a.model))
    s = screen(M, set(a.rip.split(',')), [float(v) for v in a.win.split(',')])
    json.dump(s, open(a.out, 'w'))
    print('%d sites' % len(s))
    # summary: per rotation, x ranges by y band
    import collections
    agg = collections.defaultdict(list)
    for q in s:
        agg[(q['rot'], round(q['y'], 1))].append(q['x'])
    for k in sorted(agg):
        xs = sorted(agg[k])
        runs, st = [], xs[0]
        for a_, b_ in zip(xs, xs[1:]):
            if b_ - a_ > 0.015:
                runs.append((st, a_))
                st = b_
        runs.append((st, xs[-1]))
        print('rot %3d y~%.1f: %s' % (k[0], k[1], ' '.join('%.2f-%.2f' % r for r in runs)))


if __name__ == '__main__':
    main()
