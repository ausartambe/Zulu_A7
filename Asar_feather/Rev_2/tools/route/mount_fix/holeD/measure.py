"""Own measurement for the hole-D Level 1 fix (independent of the project gates).  Read-only on the board.

    python measure.py keepout   > keepout.txt     r 2.9 envelope per side, before (model_base) and after (model_placed)
    python measure.py checks                      exact checks of every changed object (written into gates.txt)

Geometry: pads are axis-aligned rectangles (every pad near hole D is a plain Altium rectangle, shape 2, decoded from
Pads6; round header pads as circles), tracks are capsules, vias are discs of their land.  Mask openings are the pad
rectangle grown by the board's SolderMaskExpansion rule (sharp corners, as Altium grows them; X3 0.04, others 0.05;
vias tented).  Bodies: tools/body_check.py (nominal and maximum box) plus the decoded 3D body outlines
(ComponentBodies6), shifted with the moved part.  Silk: picture_dump.json overlay lines + board_pictures.read_texts
printed text boxes + the pin-1 dots, U4's own primitives moved with U4.  Pours: Regions6 of the L2/L5 pours.
"""
import hashlib
import json
import math
import os
import struct
import sys

import olefile

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, TOOLS)
import body_check  # noqa: E402
from board_pictures import read_texts  # noqa: E402

PCB = os.path.normpath(os.path.join(TOOLS, '..', 'Asar_feather.PrjPcb', 'asar_feather.PcbDoc'))
HX, HY, HOLE_R = 48.26, 20.32, 1.25
RMAX = 2.9
U = 2.54e-6
CLEAR, NPTH_CLR, PLANE_NPTH, SLIVER, SILK_MASK, SILK_SILK, HOLE_HOLE = 0.0762, 0.25, 0.40, 0.1, 0.254, 0.254, 0.24
MOVED = {'U4': (-0.55, 0.0), 'C11': (-0.35, -0.505)}
OUTER = {'Top Layer': 'Top', 'Bottom Layer': 'Bottom'}
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']


def mask_e(ref):
    return {'X3': 0.04, 'U1': 0.0, 'U2': 0.035, 'C3': 0.02, 'R130': 0.035, 'R133': 0.035}.get(ref, 0.05)


# ---------------------------------------------------------------- primitive distances
def seg_pt(x1, y1, x2, y2, px, py):
    vx, vy = x2 - x1, y2 - y1
    L = vx * vx + vy * vy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - x1) * vx + (py - y1) * vy) / L))
    return math.hypot(px - x1 - t * vx, py - y1 - t * vy)


def seg_seg(a, b):
    def cr(o, p, q):
        return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
    p1, p2, q1, q2 = a[:2], a[2:], b[:2], b[2:]
    d1, d2, d3, d4 = cr(q1, q2, p1), cr(q1, q2, p2), cr(p1, p2, q1), cr(p1, p2, q2)
    if d1 * d2 < 0 and d3 * d4 < 0:
        return 0.0
    return min(seg_pt(*b, *a[:2]), seg_pt(*b, *a[2:]), seg_pt(*a, *b[:2]), seg_pt(*a, *b[2:]))


def rect_pt(r, px, py):
    """r = (x0, y0, x1, y1); 0 inside"""
    return math.hypot(max(r[0] - px, px - r[2], 0), max(r[1] - py, py - r[3], 0))


def rect_seg(r, s):
    if rect_pt(r, s[0], s[1]) == 0 or rect_pt(r, s[2], s[3]) == 0:
        return 0.0
    e = [(r[0], r[1], r[2], r[1]), (r[2], r[1], r[2], r[3]), (r[2], r[3], r[0], r[3]), (r[0], r[3], r[0], r[1])]
    return min(seg_seg(s, x) for x in e)


def rect_rect(a, b):
    return math.hypot(max(a[0] - b[2], b[0] - a[2], 0), max(a[1] - b[3], b[1] - a[3], 0))


class Obj(object):
    """kind pad/track/via; geometry: ('rect', box) | ('circle', x, y, r) | ('cap', x1, y1, x2, y2, r)"""
    def __init__(self, kind, name, net, layers, g, src=None):
        self.kind, self.name, self.net, self.layers, self.g, self.src = kind, name, net, layers, g, src

    def d_pt(self, px, py):
        g = self.g
        if g[0] == 'rect':
            return rect_pt(g[1], px, py)
        if g[0] == 'circle':
            return max(0.0, math.hypot(px - g[1], py - g[2]) - g[3])
        return max(0.0, seg_pt(*g[1:5], px, py) - g[5])

    def gap(self, o):
        """edge gap between two copper shapes (0 = touching or overlapping)"""
        a, b = self.g, o.g
        if a[0] == 'rect' and b[0] == 'rect':
            return rect_rect(a[1], b[1])
        if a[0] != 'rect' and b[0] == 'rect':
            return o.gap(self)
        if a[0] == 'rect':
            if b[0] == 'circle':
                return max(0.0, rect_pt(a[1], b[1], b[2]) - b[3])
            return max(0.0, rect_seg(a[1], b[1:5]) - b[5])
        # circle/cap vs circle/cap: both as capsules
        ca = a[1:5] + (a[5],) if a[0] == 'cap' else (a[1], a[2], a[1], a[2], a[3])
        cb = b[1:5] + (b[5],) if b[0] == 'cap' else (b[1], b[2], b[1], b[2], b[3])
        return max(0.0, seg_seg(ca[:4], cb[:4]) - ca[4] - cb[4])


def objects(M):
    out = []
    for p in M['pads']:
        if p['ref'] in ('X1', 'X2') and p['pad'] == '' and p['drill'] > 0 and not p.get('plated'):
            continue                                       # the NPTH mounting holes themselves
        layers = p['layers'] or STACK
        if p['drill'] > 0 and p.get('plated'):
            layers = STACK
        nm = '%s-%s' % (p['ref'], p['pad'] or 'EP')
        if p['shape'] == 'circle':
            g = ('circle', p['x'], p['y'], min(p['w'], p['h']) / 2)
        else:
            g = ('rect', (p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2))
        out.append(Obj('pad', nm, p['net'] or '', layers, g, p))
    for t in M['tracks']:
        out.append(Obj('track', 'track %s %s (%.4f,%.4f)-(%.4f,%.4f) w%.4f' % (t['net'], t['layer'], t['x1'], t['y1'], t['x2'],
                                                                              t['y2'], t['w']),
                       t['net'], [t['layer']], ('cap', t['x1'], t['y1'], t['x2'], t['y2'], t['w'] / 2), t))
    for v in M['vias']:
        out.append(Obj('via', 'via %s (%.4f,%.4f) %.2f/%.2f %s-%s' % (v['net'], v['x'], v['y'], v['size'], v['hole'],
                                                                     v['span'][0], v['span'][-1]),
                       v['net'], v['span'], ('circle', v['x'], v['y'], v['size'] / 2), v))
    return out


def opening(o):
    """mask opening rectangle of an SMD/TH pad on an outer layer (vias are tented: None)"""
    if o.kind != 'pad':
        return None
    e = mask_e(o.src['ref'])
    g = o.g
    if g[0] == 'rect':
        b = g[1]
        return ('rect', (b[0] - e, b[1] - e, b[2] + e, b[3] + e))
    return ('circle', g[1], g[2], g[3] + e)


# ---------------------------------------------------------------- board decode (bodies, pours)
def ole():
    f = olefile.OleFileIO(PCB)
    d = {'/'.join(e): f.openstream(e).read() for e in f.listdir(streams=True, storages=False)}
    f.close()
    return d


def split_bin(s, nsub=1):
    i, out = 0, []
    while i < len(s):
        i += 1
        subs = []
        for _ in range(nsub):
            n = struct.unpack_from('<I', s, i)[0]
            i += 4
            subs.append(s[i:i + n])
            i += n
        out.append(subs)
    return out


def kv(b):
    out = {}
    for p in b.decode('latin1').strip('\x00').split('|'):
        if '=' in p:
            k, v = p.split('=', 1)
            out[k] = v
    return out


def comps(d):
    s, i, out = d['Components6/Data'], 0, []
    while i < len(s):
        n = struct.unpack_from('<I', s, i)[0]
        out.append(kv(s[i + 4:i + 4 + n]))
        i += 4 + n
    return out


def bodies3d(d):
    C = comps(d)
    out = []
    for (s,) in split_bin(d['ComponentBodies6/Data']):
        comp = struct.unpack_from('<H', s, 7)[0]
        n = struct.unpack_from('<I', s, 18)[0]
        props = kv(s[22:22 + n])
        i = 22 + n
        nv = struct.unpack_from('<I', s, i)[0]
        i += 4
        pts = [(struct.unpack_from('<d', s, i + 16 * k)[0] * U, struct.unpack_from('<d', s, i + 16 * k + 8)[0] * U)
               for k in range(nv)]
        ref = C[comp].get('SOURCEDESIGNATOR') if comp < len(C) else None
        side = 'Bottom' if props.get('BODYPROJECTION') == '1' else 'Top'
        h = props.get('OVERALLHEIGHT', '0mil')
        out.append(dict(ref=ref, side=side, pts=pts, h=float(h.replace('mil', '')) * 0.0254 if 'mil' in h else 0.0))
    return out


def poly_pt(pts, px, py):
    """(inside, distance to the boundary)"""
    ins, best = False, 9e9
    for i in range(len(pts)):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % len(pts)]
        if (y1 > py) != (y2 > py) and px < x1 + (py - y1) * (x2 - x1) / (y2 - y1):
            ins = not ins
        best = min(best, seg_pt(x1, y1, x2, y2, px, py))
    return ins, best


def pours(d):
    N = []
    s, i = d['Nets6/Data'], 0
    while i < len(s):
        n = struct.unpack_from('<I', s, i)[0]
        N.append(kv(s[i + 4:i + 4 + n]).get('NAME'))
        i += 4 + n
    out = []
    for (s,) in split_bin(d['Regions6/Data']):
        L = s[0]
        net, poly, comp = struct.unpack_from('<HHH', s, 3)
        if L not in (4, 5) or poly == 0xFFFF:
            continue
        nh = struct.unpack_from('<H', s, 14)[0]
        i = 18
        n = struct.unpack_from('<I', s, i)[0]
        i += 4 + n
        nv = struct.unpack_from('<I', s, i)[0]
        i += 4
        outline = [(struct.unpack_from('<d', s, i + 16 * k)[0] * U, struct.unpack_from('<d', s, i + 16 * k + 8)[0] * U)
                   for k in range(nv)]
        i += 16 * nv
        holes = []
        for _ in range(nh):
            m = struct.unpack_from('<I', s, i)[0]
            i += 4
            holes.append([(struct.unpack_from('<d', s, i + 16 * k)[0] * U, struct.unpack_from('<d', s, i + 16 * k + 8)[0] * U)
                          for k in range(m)])
            i += 16 * m
        # the poured regions carry no net index (0xFFFF): the net is the polygon's (L2_GND_FEATHER / L5_VCC3V3_FEATHER)
        out.append(dict(layer={4: 'L2-GND', 5: 'L5-VCC3V3'}[L],
                        net=N[net] if net < len(N) else {4: 'GND', 5: 'VCC3V3'}[L], outline=outline, holes=holes))
    return out


# ---------------------------------------------------------------- keepout envelope
def body_boxes(M, C):
    P = body_check.build(M, C)
    out = []
    for side in ('Top', 'Bottom'):
        for ref, e in P[side].items():
            for b in e['body']:
                out.append((side, ref, 'nominal', b))
            for b in e['bodyt']:
                out.append((side, ref, 'maximum', b))
    return out


def envelope(M, C, B3, moved):
    rows = []
    for o in objects(M):
        for L in o.layers:
            if L not in OUTER:
                continue
            d = o.d_pt(HX, HY)
            if d < RMAX:
                ex = ''
                if o.kind == 'pad':
                    op = opening(o)
                    dop = rect_pt(op[1], HX, HY) if op[0] == 'rect' else max(0.0, math.hypot(HX - op[1], HY - op[2]) - op[3])
                    ex = 'exposed (mask opening edge %.4f)' % dop
                elif o.kind == 'via':
                    ex = 'tented via land'
                else:
                    ex = 'masked track'
                rows.append((OUTER[L], d, 'copper %s [%s] %s' % (o.name, o.net or 'no net', ex)))
    for side, ref, tol, b in body_boxes(M, C):
        d = rect_pt(b, HX, HY)
        if d < RMAX:
            rows.append((side, d, 'body %s (body_check %s box %.3f..%.3f x %.3f..%.3f)' % (ref, tol, b[0], b[2], b[1], b[3])))
    for b in B3:
        dx, dy = moved.get(b['ref'], (0.0, 0.0))
        pts = [(x + dx, y + dy) for x, y in b['pts']]
        ins, d = poly_pt(pts, HX, HY)
        d = 0.0 if ins else d
        if d < RMAX:
            rows.append((b['side'], d, 'body %s (3D body outline from ComponentBodies6%s, h %.2f)' % (
                b['ref'], ', shifted with the part' if b['ref'] in moved else '', b['h'])))
    return sorted(rows, key=lambda r: (r[0] != 'Top', r[1]))


def keepout():
    base = json.load(open(os.path.join(HERE, '..', 'model_base.json')))
    placed = json.load(open(os.path.join(HERE, 'model_placed.json')))
    C = json.load(open(os.path.join(HERE, 'comps_base.json')))
    d = ole()
    B3 = bodies3d(d)
    md5 = hashlib.md5(open(PCB, 'rb').read()).hexdigest()
    print('Hole D (%.2f, %.2f), NPTH 2.50 (wall at r %.2f).  Own measurement (measure.py keepout), board %s.' % (HX, HY, HOLE_R, md5))
    print('Distances are from the hole CENTRE to the nearest point of the object (copper outline, body box/outline).')
    print('Every outer-layer copper object (pad, via land, track; masked or not) and every body within r %.1f.' % RMAX)
    print('Board edge: the NE corner arc is centred on the hole, r 2.540 (so nothing can sit beyond 2.54 on the N/E).')
    for title, M, mv in (('BEFORE (model_base.json = saved board 9909beed)', base, {}),
                         ('AFTER (model_placed.json = base + U4 0.55 W + C11 0.35 W 0.505 S + plan.json)', placed, MOVED)):
        print('\n=== %s' % title)
        rows = envelope(M, C, B3, mv)
        for side in ('Top', 'Bottom'):
            print('-- %s' % side)
            r = [x for x in rows if x[0] == side]
            for x in r:
                print('  %s %.4f  %s' % ('IN ' if x[1] < 2.5 else '   ', x[1], x[2]))
            n = [x for x in r if x[1] < 2.5]
            print('  => %s: %d object(s) inside r 2.50 %s' % (side, len(n), '(Level 1 PASS)' if not n else '(Level 1 FAIL)'))
            if r:
                cu = [x[1] for x in r if x[2].startswith('copper')]
                bn = [x[1] for x in r if x[2].startswith('body') and 'maximum' not in x[2]]
                bm = [x[1] for x in r if x[2].startswith('body') and 'maximum' in x[2]]
                print('  => nearest copper %s, nearest body nominal %s, maximum-tolerance %s' % (
                    '%.4f' % min(cu) if cu else '> %.1f' % RMAX, '%.4f' % min(bn) if bn else '> %.1f' % RMAX,
                    '%.4f' % min(bm) if bm else '> %.1f' % RMAX))


# ---------------------------------------------------------------- checks of every changed object
def key_t(t):
    return (t['net'], t['layer'], round(t['w'], 4), frozenset([(round(t['x1'], 4), round(t['y1'], 4)), (round(t['x2'], 4), round(t['y2'], 4))]))


def key_v(v):
    return (v['net'], round(v['x'], 4), round(v['y'], 4), round(v['size'], 4), round(v['hole'], 4), tuple(v['span']))


def edge_dist(o, W, H):
    """distance from a copper object to the board outline (straight edges + the r 2.54 corner arcs centred on the holes)"""
    corners = [(2.54, 2.54), (2.54, H - 2.54), (W - 2.54, 2.54), (W - 2.54, H - 2.54)]

    def pt(x, y):
        for cx, cy in corners:
            if (x - cx) * (1 if cx > W / 2 else -1) > 0 and (y - cy) * (1 if cy > H / 2 else -1) > 0:
                return 2.54 - math.hypot(x - cx, y - cy)
        return min(x, y, W - x, H - y)
    g = o.g
    if g[0] == 'rect':
        b = g[1]
        return min(pt(x, y) for x in (b[0], b[2]) for y in (b[1], b[3]))
    if g[0] == 'circle':
        return pt(g[1], g[2]) - g[3]
    n = 50
    return min(pt(g[1] + (g[3] - g[1]) * k / n, g[2] + (g[4] - g[2]) * k / n) for k in range(n + 1)) - g[5]


def checks():
    base = json.load(open(os.path.join(HERE, '..', 'model_base.json')))
    P = json.load(open(os.path.join(HERE, 'model_placed.json')))
    plan = json.load(open(os.path.join(HERE, 'plan.json')))
    W, H = P['board']['w'], P['board']['h']
    bt, bv = set(key_t(t) for t in base['tracks']), set(key_v(v) for v in base['vias'])
    allo = objects(P)
    changed = [o for o in allo if (o.kind == 'pad' and o.src['ref'] in MOVED) or
               (o.kind == 'track' and key_t(o.src) not in bt) or (o.kind == 'via' and key_v(o.src) not in bv)]
    print('own checks: %d changed objects (moved U4/C11 pads, %d new tracks, %d new vias)' % (
        len(changed), sum(1 for o in changed if o.kind == 'track'), sum(1 for o in changed if o.kind == 'via')))
    fails = []
    # 1. copper clearance, every layer the changed object is on, against every other-net object
    print('-- 1. copper clearance to other nets (rule 0.0762; listing < 0.15)')
    rows = []
    for a in changed:
        for b in allo:
            if b is a or (a.net and a.net == b.net):
                continue
            sh = set(a.layers) & set(b.layers)
            if not sh:
                continue
            g = a.gap(b)
            if g < 0.15:
                rows.append((g, a.name, b.name, ','.join(sorted(sh))))
    seen = set()
    for r in sorted(rows):
        k = tuple(sorted((r[1], r[2])))
        if k in seen:
            continue
        seen.add(k)
        flag = 'FAIL' if r[0] < CLEAR - 1e-6 else 'ok  '
        if flag == 'FAIL':
            fails.append(r)
        print('  %s %.4f  %s  |  %s  [%s]' % (flag, r[0], r[1], r[2], r[3]))
    # 2. NPTH holes: copper >= 0.25 (Clearance_NPTH_Track), inner new copper vs plane rule irrelevant (no pour change)
    print('-- 2. NPTH holes (Clearance_NPTH_Track 0.25 from the 2.50 hole edge, all layers)')
    holes = [(p['x'], p['y'], p['drill'] / 2) for p in P['pads'] if p['drill'] > 0 and not p.get('plated')]
    worst = min((a.d_pt(hx, hy) - r, a.name, hx, hy) for a in changed for hx, hy, r in holes)
    print('  %s nearest changed object to any NPTH edge: %.4f  %s (hole %.2f,%.2f)' % (
        'ok  ' if worst[0] >= NPTH_CLR else 'FAIL', worst[0], worst[1], worst[2], worst[3]))
    if worst[0] < NPTH_CLR:
        fails.append(worst)
    # 3. board edge
    print('-- 3. board edge (outline with r 2.54 corner arcs; route_check keeps 0.30)')
    e = sorted((edge_dist(a, W, H), a.name) for a in changed)[:3]
    for d, n in e:
        print('  %s %.4f  %s' % ('ok  ' if d >= 0.30 else 'FAIL', d, n))
        if d < 0.30:
            fails.append((d, n))
    # 4. holes: new vias against every via sharing a dielectric and every drilled pad (HoleToHole 0.24, AnyNet)
    print('-- 4. hole to hole (0.24, AnyNet; stacks at one point exempt)')
    nv = [o for o in changed if o.kind == 'via']
    drills = [(p['x'], p['y'], p['drill'] / 2, '%s-%s' % (p['ref'], p['pad'] or 'NPTH')) for p in P['pads'] if p['drill'] > 0]
    rows = []
    for a in nv:
        va = a.src
        ia = set(range(STACK.index(va['span'][0]), STACK.index(va['span'][-1])))
        for v in P['vias']:
            if v is va:
                continue
            ib = set(range(STACK.index(v['span'][0]), STACK.index(v['span'][-1])))
            dd = math.hypot(v['x'] - va['x'], v['y'] - va['y'])
            if not ia & ib or dd < 1e-6:
                continue
            rows.append((dd - (v['hole'] + va['hole']) / 2, a.name, 'via %s (%.3f,%.3f)' % (v['net'], v['x'], v['y'])))
        for x, y, r, n in drills:
            rows.append((math.hypot(x - va['x'], y - va['y']) - r - va['hole'] / 2, a.name, 'drill ' + n))
    for r in sorted(rows)[:4]:
        print('  %s %.4f  %s  |  %s' % ('ok  ' if r[0] >= HOLE_HOLE else 'FAIL', r[0], r[1], r[2]))
        if r[0] < HOLE_HOLE:
            fails.append(r)
    # 5. mask: moved pads' openings vs every other opening (sliver 0.10 AnyNet, merged same-net openings exempt);
    #    tented new via lands and new tracks vs other-net openings (must stay outside: no exposed other-net copper)
    print('-- 5. solder mask (sliver 0.10; tented vias / masked tracks must stay outside other-net openings)')
    outer = [o for o in allo if o.kind == 'pad' and any(L in OUTER for L in o.layers)]
    rows = []
    for a in changed:
        for L in a.layers:
            if L not in OUTER:
                continue
            for b in outer:
                if b is a or L not in b.layers:
                    continue
                ob = opening(b)
                if a.kind == 'pad':
                    oa = opening(a)
                    if oa[0] == 'rect' and ob[0] == 'rect':
                        g = rect_rect(oa[1], ob[1])
                        if a.net == b.net and a.net and g <= 0:
                            continue
                        rows.append((g, 'web', a.name, b.name, L, SLIVER))
                else:
                    if b.net == a.net and a.net:
                        continue
                    og = Obj('x', '', '', [L], ob)
                    g = a.gap(og)
                    rows.append((g, 'copper-to-opening', a.name, b.name, L, 1e-4))
            if a.kind == 'pad':
                # the moved pad's NEW opening against every other-net track / tented via that stays (and the new ones)
                oa = Obj('x', '', '', [L], opening(a))
                for b in allo:
                    if b.kind == 'pad' or L not in b.layers or (a.net and b.net == a.net):
                        continue
                    rows.append((b.gap(oa), 'copper-to-opening', b.name, a.name, L, 1e-4))
    seen = set()
    for r in sorted(rows):
        if r[0] > 0.2:
            break
        k = (r[1],) + tuple(sorted((r[2], r[3])))
        if k in seen:
            continue
        seen.add(k)
        flag = 'FAIL' if r[0] < r[5] - 1e-6 else 'ok  '
        if flag == 'FAIL':
            fails.append(r)
        print('  %s %-17s %.4f  %s  |  opening of %s  [%s]' % (flag, r[1], r[0], r[2], r[3], OUTER[r[4]]))
    # 6. via-in-pad: no new via inside any pad except a laser of an existing in-pad type; no through via in a pad
    print('-- 6. via in pad (no through via may touch a pad; new lasers are dog-bones here)')
    for a in nv:
        hits = [b for b in outer if set(a.layers) & set(b.layers) and a.gap(b) <= 1e-6]
        print('  %s %s touches %s' % ('FAIL' if hits else 'ok  ', a.name, [b.name for b in hits] or 'no pad'))
        if hits:
            fails.append((0, a.name))
    # 7. pours: each new via that passes L2 / L5 -- inside the pour outline, not in an existing void; distance from
    #    its land to the nearest existing void edge (necking); the GND vias must land in the L2 copper
    print('-- 7. pours (Regions6 L2-GND / L5-VCC3V3)')
    d = ole()
    PO = pours(d)
    rmv = plan['remove_vias']
    for a in nv:
        v = a.src
        for g in PO:
            if g['layer'] not in v['span']:
                continue
            ins, _ = poly_pt(g['outline'], v['x'], v['y'])
            if not ins:
                continue
            inv, dv = [], 9e9
            for hpts in g['holes']:
                hi, hd = poly_pt(hpts, v['x'], v['y'])
                cx = sum(p[0] for p in hpts) / len(hpts)
                cy = sum(p[1] for p in hpts) / len(hpts)
                own = any(math.hypot(cx - r['x'], cy - r['y']) < 0.05 for r in rmv)   # the void of a removed via
                if hi:
                    inv.append(own)
                elif not own:
                    dv = min(dv, hd)
            conn = v['net'] == g['net']
            clr = 0.0 if conn else (0.175 if v['span'][0] == 'Top Layer' and v['span'][-1] == 'Bottom Layer' else 0.165)
            void_r = 0.0 if conn else v['size'] / 2 + clr
            print('  %s on %s (%s): inside the pour outline; %s; nearest other void edge %.3f from the centre, '
                  'neck after its own %s %.3f' % (
                      a.name, g['layer'], 'connects' if conn else 'antipad r %.3f' % void_r,
                      'sits in %d existing void(s) (%s)' % (len(inv), 'its old via void' if all(inv) else 'FOREIGN') if inv
                      else 'not in any existing void', dv, 'land' if conn else 'antipad', dv - (void_r or v['size'] / 2)))
            if conn and inv and not all(inv):
                fails.append((0, a.name, 'lands in a foreign void'))
    # 9. component bodies of the moved parts: decoded 3D bodies (what Altium's Component Clearance measures: rule
    #    ComponentClearance 10 mil = 0.254, X2 2 mil) and body_check boxes (nominal and maximum) against every other
    #    body on the same side, and the moved bodies against every other part's pads (>= 0.10; 0.25 to connectors)
    print('-- 9. bodies (ComponentClearance 0.254 / X2 0.05 on the 3D bodies; body_check boxes nominal + maximum)')
    B3 = bodies3d(d)

    def pp_gap(A, B):
        def inside(pt, poly):
            return poly_pt(poly, pt[0], pt[1])[0]
        if any(inside(p, B) for p in A) or any(inside(q, A) for q in B):
            return 0.0
        best = 9e9
        for X, Y in ((A, B), (B, A)):
            for p in X:
                for i in range(len(Y)):
                    best = min(best, seg_pt(Y[i][0], Y[i][1], Y[(i + 1) % len(Y)][0], Y[(i + 1) % len(Y)][1], p[0], p[1]))
        return best
    rows = []
    for a in B3:
        if a['ref'] not in MOVED:
            continue
        dx, dy = MOVED[a['ref']]
        A = [(x + dx, y + dy) for x, y in a['pts']]
        for b in B3:
            if b is a or b['side'] != a['side']:
                continue
            ex, ey = MOVED.get(b['ref'], (0.0, 0.0))
            Bp = [(x + ex, y + ey) for x, y in b['pts']]
            lim = 0.05 if 'X2' in (a['ref'], b['ref']) else 0.254
            rows.append((pp_gap(A, Bp), '3D body %s' % a['ref'], '3D body %s' % b['ref'], lim))
    C = json.load(open(os.path.join(HERE, 'comps_base.json')))
    BB = body_check.build(P, C)
    for side in ('Top', 'Bottom'):
        for ref in MOVED:
            if ref not in BB[side]:
                continue
            e = BB[side][ref]
            for other, f in BB[side].items():
                if other == ref:
                    continue
                for tol, k in (('nominal', 'body'), ('maximum', 'bodyt')):
                    for b1 in e[k]:
                        for b2 in f[k]:
                            rows.append((rect_rect(b1, b2), 'box %s %s' % (tol, ref), 'box %s' % other, 0.0 if tol == 'maximum' else 0.10))
                for b1 in e['body']:
                    for pb, p in f['pads']:
                        lim = 0.25 if other.startswith('X') else 0.10
                        rows.append((rect_rect(b1, pb), 'box nominal %s' % ref, 'pad %s-%s' % (other, p['pad']), lim))
                for b2 in f['body']:
                    for pb, p in e['pads']:
                        lim = 0.25 if other.startswith('X') else 0.10
                        rows.append((rect_rect(b2, pb), 'box nominal %s' % other, 'pad %s-%s' % (ref, p['pad']), lim))
    seen = set()
    for r in sorted(rows)[:40]:
        k = (r[1], r[2])
        if k in seen:
            continue
        seen.add(k)
        if len(seen) > 8:
            break
        flag = 'FAIL' if r[0] < r[3] - 1e-6 else 'ok  '
        print('  %s %.4f  %s  |  %s  (limit %.3f)' % (flag, r[0], r[1], r[2], r[3]))
    bad = [r for r in rows if r[0] < r[3] - 1e-6]
    fails += bad
    # 10. existing vias in the moved pads (laser via-in-pad register, VIA_IN_PAD.csv): position class before / after
    #     (fab_facts rule: hole fully inside the copper = in_pad, hole edge crosses the copper edge = on_pad_edge)
    print('-- 10. vias in the moved pads (position class as tools/fab_facts.py: before -> after)')

    def cls(M):
        out = {}
        for p in M['pads']:
            if p['ref'] not in MOVED:
                continue
            r = (p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2)
            for v in M['vias']:
                if v['span'][0] != 'Top Layer' or rect_pt(r, v['x'], v['y']) > v['size'] / 2:
                    continue
                h = v['hole'] / 2
                inside = r[0] <= v['x'] - h and v['x'] + h <= r[2] and r[1] <= v['y'] - h and v['y'] + h <= r[3]
                cross = rect_pt(r, v['x'], v['y']) < h
                c = 'in_pad' if inside else ('on_pad_edge' if cross or rect_pt(r, v['x'], v['y']) == 0 else 'land_only')
                out[(v['net'], round(v['x'], 4), round(v['y'], 4), v['span'][-1])] = (
                    '%s-%s' % (p['ref'], p['pad'] or 'EP'), c,
                    min(v['x'] - h - r[0], r[2] - v['x'] - h, v['y'] - h - r[1], r[3] - v['y'] - h))
        return out
    b4, af = cls(base), cls(P)
    for k in sorted(set(b4) | set(af)):
        x, y = b4.get(k), af.get(k)
        print('  %s (%.3f,%.3f) Top-%s: %s -> %s' % (k[0], k[1], k[2], k[3],
                                                     '%s %s (hole margin %.3f)' % x if x else 'not in a pad',
                                                     '%s %s (hole margin %.3f)' % y if y else 'not in a pad'))
        if x and y and x[1] != y[1]:
            fails.append((0, 'VIP class changed', k))
    print('own checks: %d failure(s) -> %s' % (len(fails), 'PASS' if not fails else 'FAIL'))
    return fails


def silk():
    """U4's moved overlay primitives and C11 (no overlay silk) against pads, texts, lines, dots, bodies, edge"""
    P = json.load(open(os.path.join(HERE, 'model_placed.json')))
    S = json.load(open(os.path.join(HERE, 'silk.json')))
    C = json.load(open(os.path.join(HERE, 'comps_base.json')))
    pd = json.load(open(os.path.join(TOOLS, 'picture_dump.json')))
    md5 = hashlib.md5(open(PCB, 'rb').read()).hexdigest()
    assert pd['board']['md5'] == md5, 'picture_dump.json is not of the saved board'
    texts = [t for t in read_texts(PCB, md5) if t['side'] == 'top']
    lines = [s for s in pd['silk'] if s['side'] == 'top' and s['owner'] != 'U4']
    dots = {'BTN': (39.975, 5.95), 'LD0': (37.925, 3.225), 'LD1': (30.55, 3.825), 'LD2': (33.75, 3.825),
            'LD3': (7.305, 2.655), 'LD4': (7.305, 3.955), 'Q1': (15.435, 16.625), 'RESET': (20.825, 5.3),
            'U1': (29.125, 6.13), 'U2': (8.525, 11.675), 'U3': (31.425, 6.755), 'X4': (12.825, 14.1), 'X5': (44.425, 8.35)}
    tops = [o for o in objects(P) if o.kind == 'pad' and 'Top Layer' in o.layers]
    bodies = body_check.build(P, C)['Top']
    W, H = P['board']['w'], P['board']['h']
    fails = []
    print('-- 8. silk (SilkToSolderMask 0.254 to EXPOSED COPPER; the opening distance is listed too, the pin-1 dot '
          'planner kept 0.254 to the opening; SilkToSilk 0.254 to text BOXES and lines)')
    for s in S:
        if s['op'] != 'move':
            continue
        n = s['new']
        if s['kind'] == 'arc':
            geom = ('circle', n['cx'], n['cy'], n['r'] + n['w'] / 2)
            nm = 'U4 pin-1 dot (%.3f,%.3f) dia %.2f' % (n['cx'], n['cy'], 2 * n['r'] + n['w'])
        else:
            geom = ('cap', n['x1'], n['y1'], n['x2'], n['y2'], n['w'] / 2)
            nm = 'U4 line (%.3f,%.3f)-(%.3f,%.3f) w%.2f' % (n['x1'], n['y1'], n['x2'], n['y2'], n['w'])
        me = Obj('silk', nm, '', ['Top Layer'], geom)
        res = []
        for p in tops:
            if p.src['ref'] == 'U4':
                continue                  # own pads: footprint geometry, unchanged relative to the silk
            res.append((me.gap(p), 'exposed copper %s' % p.name, SILK_MASK))
            res.append((me.gap(Obj('x', '', '', [], opening(p))), 'mask opening %s (info)' % p.name, 0.0))
        for t in texts:
            b = t['box']
            res.append((me.gap(Obj('x', '', '', [], ('rect', (b[0], b[2], b[1], b[3])))), 'text box %r' % t['text'], SILK_SILK))
        for l in lines:
            res.append((me.gap(Obj('x', '', '', [], ('cap', l['x1'], l['y1'], l['x2'], l['y2'], l['w'] / 2))),
                        'line %s' % l['owner'], SILK_SILK))
        for k, (x, y) in dots.items():
            res.append((me.gap(Obj('x', '', '', [], ('circle', x, y, 0.2))), 'dot %s' % k, SILK_SILK))
        if s['kind'] == 'arc':
            for ref, e in bodies.items():
                if ref == 'U4':
                    continue
                for b in e['body']:
                    res.append((me.gap(Obj('x', '', '', [], ('rect', b))), 'body %s' % ref, 0.05))
            res.append((min(n['cx'], n['cy'], W - n['cx'], H - n['cy']) - 0.2, 'board edge', 0.30))
        res.sort()
        bad = [r for r in res if r[0] < r[2] - 1e-6]
        fails += bad
        print('  %s %s: nearest %s' % ('FAIL' if bad else 'ok  ', nm, '; '.join('%.4f %s' % r[:2] for r in res[:4])))
    print('  C11: no Top Overlay primitive (its outline is on Mechanical layers only); U4/C11 designators hidden')
    print('silk: %d failure(s) -> %s' % (len(fails), 'PASS' if not fails else 'FAIL'))
    return fails


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'checks'
    if what == 'keepout':
        keepout()
    else:
        f = checks() + silk()
        sys.exit(1 if f else 0)
