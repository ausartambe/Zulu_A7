"""Negotiated checkpoint -> copper {tracks, vias} (cell paths merged into 0/45/90 runs, vias per type, GND tie stack).
Path ends that sit next to (not on) the island's copper get a short exact connector onto it.
    python commit.py <model_route.json> <ckpt.json> <out.json>"""
import json, math, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import *
import negotiate_c as N
import route_conn as C
R = N.R


def merge(pts):
    c = [pts[0]]
    for q in range(1, len(pts) - 1):
        (ax, ay), (bx, by), (cx, cy) = c[-1], pts[q], pts[q + 1]
        if abs((bx - ax) * (cy - by) - (by - ay) * (cx - bx)) > 1e-9:
            c.append(pts[q])
    if len(pts) > 1:
        c.append(pts[-1])
    return c


def snap(M, net, layer, x, y):
    """connector point on the net's copper for an end at (x, y) on layer, or None if already exact"""
    best = None
    for p in M['pads']:
        if p['net'] == net and layer in (p['layers'] or []) and C.pad_point(p, x, y) < 1e-3:
            return None
    for v in M['vias']:
        if v['net'] == net and layer in v['span'] and math.hypot(v['x'] - x, v['y'] - y) < 1e-3:
            return None
    for t in M['tracks']:
        if t['net'] != net or t['layer'] != layer:
            continue
        d = C.seg_dist(t['x1'], t['y1'], t['x2'], t['y2'], x, y)
        if d < 1e-3:
            return None
        if best is None or d < best[0]:
            vx, vy = t['x2'] - t['x1'], t['y2'] - t['y1']
            L = vx * vx + vy * vy
            s = 0 if L == 0 else max(0, min(1, ((x - t['x1']) * vx + (y - t['y1']) * vy) / L))
            best = (d, (r4(t['x1'] + s * vx), r4(t['y1'] + s * vy)))
    for v in M['vias']:
        if v['net'] == net and layer in v['span']:
            d = math.hypot(v['x'] - x, v['y'] - y)
            if d < v['size'] / 2 and (best is None or d < best[0]):
                best = (d, (v['x'], v['y']))
    return best[1] if best else None


def convert(M, ck):
    tracks, vias = [], []
    for name, J in ck['jobs'].items():
        net = J['net']
        if J.get('plane'):
            x, y = J['xy']
            for fr, to, size, hole in N.GND_STACK:
                vias.append({'net': net, 'x': x, 'y': y, 'size': size, 'hole': hole, 'from': fr, 'to': to})
            continue
        path = J['path']
        segs, vv = [], []
        cur = [path[0]]
        for a, b in zip(path, path[1:]):
            if b[3]:
                vv.append((b[3], b[1], b[2]))
                segs.append(cur)
                cur = [b]
            else:
                cur.append(b)
        segs.append(cur)
        for si, s in enumerate(segs):
            l = s[0][0]
            pts = [(round(p[1], 4), round(p[2], 4)) for p in s]
            if si == 0:
                q = snap(M, net, l, *pts[0])
                if q:
                    pts = [q] + pts
            if si == len(segs) - 1:
                q = snap(M, net, l, *pts[-1])
                if q:
                    pts = pts + [q]
            if len(pts) < 2:
                continue
            for a, b in zip(merge(pts), merge(pts)[1:]):
                tracks.append(trk(net, a, b, l, R.width(net, l)))
        for kind, x, y in vv:
            for fr, to, size, hole in R.VIAS[kind][0]:
                v = {'net': net, 'x': r4(x), 'y': r4(y), 'size': size, 'hole': hole, 'from': fr, 'to': to}
                if not any(vk(v) == vk(u) for u in vias):
                    vias.append(v)
    return {'tracks': tracks, 'vias': vias}


if __name__ == '__main__':
    M = load(sys.argv[1])
    ck = load(sys.argv[2])
    out = convert(M, ck)
    save(out, sys.argv[3], 0)
    print('it %s shared %s: %d tracks, %d vias' % (ck['it'], ck['shared'], len(out['tracks']), len(out['vias'])))
