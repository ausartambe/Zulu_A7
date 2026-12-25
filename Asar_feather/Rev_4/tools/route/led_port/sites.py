"""Asar Feather (2026-11-27): Top-side site search for the DONE LED (LD5 + R135) and the UART LED (LD6 + R136),
ported from Zulu_A7_no_pmod/Rev_4/tools/route/rxtx_led/sites.py.

    python tools/route/led_port/sites.py <model.json> <PcbDoc>

LED0603 pads 0.9 x 0.9 at +-0.8 (Asar LD3 land), R0201 pads 0.3 x 0.3 at +-0.3. Rules (Top side):
  pads >= 0.15 mm from every other Top / through pad, >= 0.30 mm inside the outline box (0.6 mm in the corner arcs);
  bodies >= 0.26 mm from every other Top body (body_check model; Component Clearance 0.254);
  pads and bodies >= 0.10 mm from every printed Top Overlay text box and overlay line;
  other-net Top tracks / Top-reaching vias within 0.09 mm of a new pad are counted as rips.
The resistor sits beside the anode, in line or turned 90. Score: rips, then the distance from the net end to its
target pad (LD5: R135 pad 1 -> U2-22 DONE; LD6: LED cathode -> U2-54/55). Prints the 15 best of each, 1 mm apart.
SITES_REGION='x0 y0 x1 y1' and SITES_STEP narrow the grid; SITES_ALL=<file> dumps every valid candidate.
"""
import hashlib
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, TOOLS)
import body_check  # noqa: E402
from board_pictures import read_texts  # noqa: E402


def box_gap(a, b):
    return math.hypot(max(a[0] - b[2], b[0] - a[2], 0), max(a[1] - b[3], b[1] - a[3], 0))


def pbox(p):
    return (p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2)


def seg_box_gap(t, b):
    n = max(2, int(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) / 0.05) + 1)
    return min(box_gap((x, y, x, y), b) for x, y in
               ((t['x1'] + (t['x2'] - t['x1']) * i / (n - 1), t['y1'] + (t['y2'] - t['y1']) * i / (n - 1)) for i in range(n)))


def main():
    model, pcb = sys.argv[1:3]
    M = json.load(open(model))
    W, H = M['board']['w'], M['board']['h']
    P = body_check.load(model)['Top']
    top_pads = [pbox(p) for p in M['pads'] if p['drill'] or 'Top Layer' in p['layers']]
    bodies = [b for d in P.values() for b in d['body']]
    md5 = hashlib.md5(open(pcb, 'rb').read()).hexdigest()
    silk = [(t['box'][0], t['box'][2], t['box'][1], t['box'][3]) for t in read_texts(pcb, md5) if t['side'] == 'top']
    pd = json.load(open(os.path.join(TOOLS, 'picture_dump.json')))
    silk += [(min(s['x1'], s['x2']) - s['w'] / 2, min(s['y1'], s['y2']) - s['w'] / 2,
              max(s['x1'], s['x2']) + s['w'] / 2, max(s['y1'], s['y2']) + s['w'] / 2) for s in pd['silk'] if s['side'] == 'top']
    tracks = [t for t in M['tracks'] if t['layer'] == 'Top Layer']
    vias = [v for v in M['vias'] if 'Top Layer' in v['span']]
    pad = {(p['ref'], p['pad']): p for p in M['pads']}
    T = {'LD5': [(pad['U2', '22']['x'], pad['U2', '22']['y'])],
         'LD6': [(pad['U2', k]['x'], pad['U2', k]['y']) for k in ('54', '55')]}
    corners = ((2.54, 2.54), (W - 2.54, 2.54), (2.54, H - 2.54), (W - 2.54, H - 2.54))

    def inside(b):
        if b[0] < 0.3 or b[1] < 0.3 or b[2] > W - 0.3 or b[3] > H - 0.3:
            return False
        for cx, cy in corners:
            for x, y in ((b[0], b[1]), (b[2], b[1]), (b[0], b[3]), (b[2], b[3])):
                outward = (x - cx) * (cx - W / 2) >= 0 and (y - cy) * (cy - H / 2) >= 0
                if outward and math.hypot(x - cx, y - cy) > 2.54 - 0.6:
                    return False
        return True

    def ok(pads, body):
        for b in pads:
            if not inside(b) or any(box_gap(b, o) < 0.15 for o in top_pads) or any(box_gap(b, s) < 0.10 for s in silk):
                return False
        return not (any(box_gap(body, o) < 0.26 for o in bodies) or any(box_gap(body, s) < 0.10 for s in silk))

    def rips(pads):
        bb = (min(b[0] for b in pads) - 1, min(b[1] for b in pads) - 1, max(b[2] for b in pads) + 1, max(b[3] for b in pads) + 1)
        tr = [t for t in tracks if box_gap((min(t['x1'], t['x2']), min(t['y1'], t['y2']),
                                            max(t['x1'], t['x2']), max(t['y1'], t['y2'])), bb) == 0]
        n = sum(1 for t in tr if any(seg_box_gap(t, b) < t['w'] / 2 + 0.09 for b in pads))
        n += sum(1 for v in vias if any(box_gap((v['x'], v['y'], v['x'], v['y']), b) < v['size'] / 2 + 0.09 for b in pads))
        return n
    res = {'LD5': [], 'LD6': []}
    reg = [float(v) for v in os.environ.get('SITES_REGION', '0 0 %g %g' % (W, H)).split()]
    step = float(os.environ.get('SITES_STEP', '0.1'))
    for ix in range(int(round(reg[0] / step)), int(round(reg[2] / step)) + 1):
        for iy in range(int(round(reg[1] / step)), int(round(reg[3] / step)) + 1):
            cx, cy = round(ix * step, 3), round(iy * step, 3)
            for rot in (0, 90, 180, 270):
                ux, uy = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}[rot]     # anode -> cathode direction
                a, k = (cx - 0.8 * ux, cy - 0.8 * uy), (cx + 0.8 * ux, cy + 0.8 * uy)
                led = [(q[0] - .45, q[1] - .45, q[0] + .45, q[1] + .45) for q in (a, k)]
                lbody = (cx - 0.8, cy - 0.4, cx + 0.8, cy + 0.4) if rot in (0, 180) else (cx - 0.4, cy - 0.8, cx + 0.4, cy + 0.8)
                if not ok(led, lbody):
                    continue
                for dx, dy in ((-ux, -uy), (uy, ux), (-uy, -ux)):      # in line behind the anode, or either side of it
                    p2 = (a[0] + dx * 1.05, a[1] + dy * 1.05)
                    p1 = (p2[0] + dx * 0.6, p2[1] + dy * 0.6)
                    rp = [(q[0] - .15, q[1] - .15, q[0] + .15, q[1] + .15) for q in (p1, p2)]
                    rbody = (min(p1[0], p2[0]) - .15, min(p1[1], p2[1]) - .15, max(p1[0], p2[0]) + .15, max(p1[1], p2[1]) + .15)
                    if not ok(rp, rbody) or box_gap(rbody, lbody) < 0.26:
                        continue
                    r = rips(led + rp)
                    for led_ref in ('LD5', 'LD6'):
                        end = p1 if led_ref == 'LD5' else k
                        d = min(math.hypot(end[0] - t[0], end[1] - t[1]) for t in T[led_ref])
                        res[led_ref].append((r, round(d, 2), round(cx, 2), round(cy, 2), rot,
                                             tuple(round(v, 3) for v in p1), tuple(round(v, 3) for v in p2)))
    if os.environ.get('SITES_ALL'):
        json.dump(res, open(os.environ['SITES_ALL'], 'w'))
    out = {}
    for ref, L in res.items():
        L.sort()
        seen = []
        for o in L:
            if any(math.hypot(o[2] - s[2], o[3] - s[3]) < 1.0 for s in seen):
                continue
            seen.append(o)
            if len(seen) >= 15:
                break
        print(ref)
        for o in seen:
            print('  rips %2d  dist %5.2f  LED centre (%.2f, %.2f) rot %3d (A->K)  R pads 1 %s 2 %s' % o)
        out[ref] = [dict(rips=o[0], dist=o[1], cx=o[2], cy=o[3], rot=o[4], r1=o[5], r2=o[6]) for o in seen]
    json.dump(out, open(os.path.join(HERE, 'sites.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
