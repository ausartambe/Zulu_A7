"""First-pass search for 0201 series-resistor sites on the Asar DQ nets, read-only on ../board/model.json.

A site is an existing straight Top or Bottom segment of the DQ net long enough to cut and drop a 0201 in line
(this board's R0201: two 0.30 x 0.30 mm pads at 0.60 mm centres, 0.90 mm overall), with NO new via and NO other copper
moved. The part slides along the segment in 0.025 mm steps; a position is kept if
  * every pad keeps >= CLR from other-net copper on that layer (tracks as capsules, pads, via lands),
  * every pad keeps >= PART_GAP from any other component's pads and small-part bodies (hull of the pads of parts
    with <= 4 pads) on that side,
  * no pad lies inside a BGA body outline on the same side (U1 10 x 10 mm, U3 8 x 8 mm, Top),
  * the cut track pieces on both sides are not shorter than 0 (the pads may sit over the segment's ends).
This is a screen, not a DFM proof: no silk, no paste/mask, no 3D bodies other than the hulls, no rule for the
track stubs that join the pads (they are the existing track). Output: ../results/site_scan.json + a table.
"""
import json, math, os
HERE = os.path.dirname(os.path.abspath(__file__))
SI = os.path.dirname(HERE)
M = json.load(open(os.path.join(SI, 'board', 'model.json')))
CLR = 0.09          # board copper clearance (docs/routing.md)
PART_GAP = 0.15     # pad-to-other-part
PAD = 0.30
PITCH = 0.60
DQ = ['D%d' % i for i in range(16)]
SIDES = ['Top Layer', 'Bottom Layer']
BGA = {'U1': 5.0, 'U3': 4.0}      # half body size, Top side


def centre(ref):
    ps = [p for p in M['pads'] if p['ref'] == ref]
    return sum(p['x'] for p in ps) / len(ps), sum(p['y'] for p in ps) / len(ps)


BODY = {r: (centre(r), h) for r, h in BGA.items()}


def rect_dist(ax0, ay0, ax1, ay1, bx0, by0, bx1, by1):
    dx = max(bx0 - ax1, ax0 - bx1, 0.0)
    dy = max(by0 - ay1, ay0 - by1, 0.0)
    return math.hypot(dx, dy)


def seg_rect_dist(x1, y1, x2, y2, r):
    """distance from a segment to an axis-aligned rect (x0,y0,x1,y1): sampled (fine enough for 0.025 mm)."""
    L = math.hypot(x2 - x1, y2 - y1)
    n = max(2, int(L / 0.01) + 1)
    best = 1e9
    for k in range(n):
        u = k / (n - 1)
        px, py = x1 + u * (x2 - x1), y1 + u * (y2 - y1)
        best = min(best, rect_dist(px, py, px, py, *r))
    return best


def pad_rects(cx, cy, ang):
    ux, uy = math.cos(ang), math.sin(ang)
    out = []
    for s in (-0.5, 0.5):
        px, py = cx + s * PITCH * ux, cy + s * PITCH * uy
        # rotated square pad -> conservative axis-aligned box of the rotated square
        h = PAD / 2 * (abs(ux) + abs(uy))
        out.append((px - h, py - h, px + h, py + h))
    return out


def obstacles(layer, net):
    trk = [t for t in M['tracks'] if t['layer'] == layer and t['net'] != net]
    vias = [v for v in M['vias'] if layer in v['span'] and v['net'] != net]
    pads = [p for p in M['pads'] if layer in p['layers'] and p['net'] != net]
    parts = {}
    for p in M['pads']:
        if layer in p['layers'] and p['ref'][0] in 'RCLDQXJ' and p['ref'] not in BGA:
            parts.setdefault(p['ref'], []).append(p)
    hulls = []
    for ref, ps in parts.items():
        if len(ps) > 4:            # headers/connectors: their pads are already obstacles, a hull would span the board
            continue
        x0 = min(p['x'] - p['w'] / 2 for p in ps); x1 = max(p['x'] + p['w'] / 2 for p in ps)
        y0 = min(p['y'] - p['h'] / 2 for p in ps); y1 = max(p['y'] + p['h'] / 2 for p in ps)
        hulls.append((ref, (x0, y0, x1, y1)))
    return trk, vias, pads, hulls


def ok(rects, layer, net, obs):
    trk, vias, pads, hulls = obs
    for r in rects:
        cx, cy = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2
        if layer == 'Top Layer':
            for ref, ((bx, by), h) in BODY.items():
                if abs(cx - bx) < h + PAD / 2 and abs(cy - by) < h + PAD / 2:
                    return 'under %s body' % ref
        for t in trk:
            if min(t['x1'], t['x2']) - 1 > r[2] or max(t['x1'], t['x2']) + 1 < r[0] or min(t['y1'], t['y2']) - 1 > r[3] or max(t['y1'], t['y2']) + 1 < r[1]:
                continue
            if seg_rect_dist(t['x1'], t['y1'], t['x2'], t['y2'], r) < CLR + t['w'] / 2:
                return 'track %s' % t['net']
        for v in vias:
            if rect_dist(v['x'], v['y'], v['x'], v['y'], *r) < CLR + v['size'] / 2:
                return 'via %s' % v['net']
        for p in pads:
            if rect_dist(p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2, *r) < CLR:
                return 'pad %s-%s' % (p['ref'], p['pad'])
        for ref, h in hulls:
            if rect_dist(*h, *r) < PART_GAP:
                return 'part %s' % ref
    return None


def main():
    out = {}
    for net in DQ:
        sites, why = [], {}
        for layer in SIDES:
            segs = [t for t in M['tracks'] if t['net'] == net and t['layer'] == layer]
            if not segs:
                continue
            obs = obstacles(layer, net)
            for t in segs:
                L = math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1'])
                if L < PITCH:
                    continue
                ang = math.atan2(t['y2'] - t['y1'], t['x2'] - t['x1'])
                s = PITCH / 2
                good = []
                while s <= L - PITCH / 2 + 1e-9:
                    u = s / L
                    cx, cy = t['x1'] + u * (t['x2'] - t['x1']), t['y1'] + u * (t['y2'] - t['y1'])
                    w = ok(pad_rects(cx, cy, ang), layer, net, obs)
                    if w is None:
                        good.append((round(cx, 3), round(cy, 3)))
                    else:
                        why[w.split()[0] + ' ' + w.split()[1]] = why.get(w.split()[0] + ' ' + w.split()[1], 0) + 1
                    s += 0.025
                if good:
                    sites.append({'layer': layer, 'seg': [t['x1'], t['y1'], t['x2'], t['y2']], 'w': t['w'],
                                  'angle_deg': round(math.degrees(ang), 1), 'n_pos': len(good), 'first': good[0], 'mid': good[len(good) // 2], 'last': good[-1]})
        out[net] = {'sites': sites, 'blocked_by': dict(sorted(why.items(), key=lambda kv: -kv[1])[:6]),
                    'outer_mm': round(sum(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) for t in M['tracks'] if t['net'] == net and t['layer'] in SIDES), 2)}
    json.dump(out, open(os.path.join(SI, 'results', 'site_scan.json'), 'w'), indent=1)
    for net in DQ:
        o = out[net]
        s = o['sites']
        print('%-4s outer %5.2f mm  sites %d  %s  blocked: %s' % (
            net, o['outer_mm'], len(s), '; '.join('%s %s..%s (%d)' % (x['layer'][:3], x['first'], x['last'], x['n_pos']) for x in s[:3]), o['blocked_by']))


if __name__ == '__main__':
    main()
