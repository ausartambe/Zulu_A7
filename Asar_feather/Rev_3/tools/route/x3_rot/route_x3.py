"""X3 turn (Asar Feather Rev 2), step 2 of 3: route the new X3 fan-in with the revision's own tools/router.py.

    python -B route_x3.py            (after build.py; writes plan_raw.json in this folder)

router.py is used as a library (its Board raster, A* Router, commit and via table), with this job's rules added:
  * the two Hirose no-trace areas (grown 0.05 mm) are blocked on the Bottom for copper and via lands;
  * Level 1: discs of r 2.50 mm around holes A-D are blocked on the outer layers (Top, Bottom);
  * via lands keep at least 0.40 mm from the routed edge (the edge band is one cell wider than router.py's);
  * SD nets keep 0.30 mm from ANALOG-IO0/1 on a shared layer (and ANALOG-IO1 from the SD nets);
  * SD pads are reached only through IN-PAD laser stacks (L4-L5 + L5-Bottom, plus a buried L3-L4 on pad 3 for
    SD-CMD); pin 4 (VCC3V3) gets one L5-Bottom laser in the pad; GND pins 6 and G1-G4 get OFF-pad THROUGH-via
    dog-bones of 0.2 mm (router plane ties: a through via never lands in its own pad);
  * topology, by per-net fences (temporary blocks on the raster): SD-DAT3 and SD-DAT2 run on L4 along a north band
    and enter pads 2 and 1 from the west; SD-CMD runs on L3 from its kept junction (37.645, 12.62) -- the R35 branch
    stays as it is (owner 2026-12-04); SD-CLK, SD-DAT0, SD-DAT1 drop to L4, run east along a south band and enter
    pads 5, 7, 8 from the east strip (the pad order is reversed against the U1 side, so one layer cannot hold all six);
  * foreign copper re-joined afterwards: ANALOG-IO1 (its through via left the small no-trace area), CHAN-CLK (off the
    new G3) and FLASH-D00 (out of the long no-trace area).
"""
import copy
import json
import math
import os
import sys

import numpy as np

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, TOOLS)
import route_conn as C  # noqa: E402
import router as R  # noqa: E402

G = R.G
SD = ('SD-DAT0', 'SD-DAT1', 'SD-DAT2', 'SD-DAT3', 'SD-CMD', 'SD-CLK')
ANALOG = ('ANALOG-IO0', 'ANALOG-IO1')
ANALOG_CLEAR = 0.30
STACK_X = 48.80                                      # in-pad stacks sit 0.25 mm inside the pads' west end
HOLES = ((2.54, 2.54), (2.54, 20.32), (48.26, 2.54), (48.26, 20.32))
LEVEL1 = 2.50
TIE_LAND = 0.35                                      # through via 0.35/0.20
PAD_GAP = 0.10                                       # via land to any outer pad, copper to copper
ALL_VIAS = dict(R.VIAS)
CUR = {'net': None}
_orig_clear = R.clearance


def clearance(net, layer):
    cur = CUR['net']
    if (cur in SD and net in ANALOG) or (cur in ANALOG and net in SD):
        return ANALOG_CLEAR
    return _orig_clear(net, layer)


R.clearance = clearance


def rect(B, layers, x0, y0, x1, y1, only_free=True):
    """block a rectangle (cell centres inside) on the given layers; returns what to restore"""
    saved = []
    i0, i1 = max(0, int(math.ceil(y0 / G))), min(B.H - 1, int(math.floor(y1 / G)))
    j0, j1 = max(0, int(math.ceil(x0 / G))), min(B.W - 1, int(math.floor(x1 / G)))
    if i1 < i0 or j1 < j0:
        return saved
    for l in layers:
        sub = B.r[l][i0:i1 + 1, j0:j1 + 1]
        saved.append((l, i0, j0, sub.copy()))
        if only_free:
            sub[sub == 0] = -1
        else:
            sub[:] = -1
    return saved


def disc(B, layers, cx, cy, r):
    i0, i1 = max(0, int((cy - r) / G) - 1), min(B.H - 1, int((cy + r) / G) + 1)
    j0, j1 = max(0, int((cx - r) / G) - 1), min(B.W - 1, int((cx + r) / G) + 1)
    yy, xx = np.mgrid[i0:i1 + 1, j0:j1 + 1]
    m = (xx * G - cx) ** 2 + (yy * G - cy) ** 2 <= r * r
    for l in layers:
        sub = B.r[l][i0:i1 + 1, j0:j1 + 1]
        sub[m] = -1


def restore(B, saved):
    for l, i0, j0, a in reversed(saved):
        B.r[l][i0:i0 + a.shape[0], j0:j0 + a.shape[1]] = a


def cur_model(M, Rt):
    Mx = dict(M)
    Mx['tracks'] = M['tracks'] + Rt.out_t
    Mx['vias'] = M['vias'] + [dict(v, span=R.STACK[R.STACK.index(v['from']):R.STACK.index(v['to']) + 1])
                              for v in Rt.out_v]
    return Mx


def place_via(Rt, net, kind, x, y):
    """a fixed via (an in-pad stack) committed as router copper"""
    Rt.commit(net, [('Bottom Layer', x, y, None)], (kind, x, y), pull=False)
    Rt.out_t = [t for t in Rt.out_t if not (t['net'] == net and t['x1'] == t['x2'] and t['y1'] == t['y2'])]


def win_of(B, x0, y0, x1, y1):
    return (max(0, int(y0 / G)), min(B.H, int(y1 / G) + 1), max(0, int(x0 / G)), min(B.W, int(x1 / G) + 1))


def mask_box(B, M, isl, win, layers, box):
    m = R.island_mask(B, M, isl, win)
    i0, _, j0, _ = win
    out = {}
    for l in layers:
        if l not in m:
            continue
        a = m[l].copy()
        yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
        X, Y = (xx + j0) * G, (yy + i0) * G
        a &= (X >= box[0]) & (X <= box[2]) & (Y >= box[1]) & (Y <= box[3])
        if a.any():
            out[l] = a
    return out


def point_mask(win, layer, x, y, r=0.06):
    i0, i1, j0, j1 = win
    yy, xx = np.mgrid[0:i1 - i0, 0:j1 - j0]
    X, Y = (xx + j0) * G, (yy + i0) * G
    return {layer: (X - x) ** 2 + (Y - y) ** 2 <= r * r}


def main():
    M = json.load(open(os.path.join(HERE, 'model_rip.json')))
    rip = json.load(open(os.path.join(HERE, 'rip.json')))
    ko = json.load(open(os.path.join(HERE, 'keepouts.json')))
    pads = {p['pad']: p for p in M['pads'] if p['ref'] == 'X3'}
    B = R.Board(M)
    Rt = R.Router(B, max_pops=3000000)
    log = []

    def say(*a):
        s = ' '.join(str(x) for x in a)
        log.append(s)
        print(s, flush=True)

    # ---- permanent rules on the raster -------------------------------------------------------------------------------
    g = ko['grow_gate']
    for name, b in ko['areas'].items():
        rect(B, ['Bottom Layer'], b[0] - g, b[1] - g, b[2] + g, b[3] + g, only_free=False)
    for hx, hy in HOLES:
        disc(B, ['Top Layer', 'Bottom Layer'], hx, hy, LEVEL1)
    e = int(round(R.EDGE / G))                       # one more edge cell: via lands >= 0.40 mm from the routed edge
    for l in R.ROUTE:
        a = B.r[l]
        for sl in ((e, slice(None)), (-e - 1, slice(None)), (slice(None), e), (slice(None), -e - 1)):
            sub = a[sl]
            sub[sub == 0] = -1
    B.base = {l: a.copy() for l, a in B.r.items()}

    # ---- fixed in-pad copper -------------------------------------------------------------------------------------------
    for pn in ('1', '2', '5', '7', '8'):
        p = pads[pn]
        place_via(Rt, p['net'], 'stack_bot', STACK_X, p['y'])
    p3 = pads['3']
    place_via(Rt, 'SD-CMD', 'stack_bot', STACK_X, p3['y'])
    place_via(Rt, 'SD-CMD', 'buried', STACK_X, p3['y'])
    place_via(Rt, 'VCC3V3', 'uvia_bot', pads['4']['x'], pads['4']['y'])
    say('in-pad stacks at x %.3f on pads 1 2 3 5 7 8 (pad 3 with a buried L3-L4); pin 4 laser at (%.3f, %.3f)' % (
        STACK_X, pads['4']['x'], pads['4']['y']))

    def route(net, src_box, src_layers, dst, vias, fences, layer_cost=None, win_box=None, plane=None):
        CUR['net'] = net
        R.VIAS = {k: ALL_VIAS[k] for k in vias}
        saved = []
        for layers, box in fences:
            saved += rect(B, layers, *box)
        Mx = cur_model(M, Rt)
        isl = C.islands(Mx)[net]
        wb = win_box
        win = win_of(B, *wb)
        src = {}
        for gi in isl:
            m = mask_box(B, Mx, gi, win, src_layers, src_box)
            for l, a in m.items():
                src[l] = src.get(l, np.zeros_like(a)) | a
        if not src:
            restore(B, saved)
            raise SystemExit('no source cells for %s in %s' % (net, src_box))
        Rt.layer_cost = {net: layer_cost} if layer_cost else {}
        if dst is None:
            d = None
        elif isinstance(dst, dict):                  # the net's copper inside a box (another island)
            d = {}
            for gi in isl:
                m = mask_box(B, Mx, gi, win, dst['layers'], dst['box'])
                for l, a in m.items():
                    if src.get(l) is not None and (a & src[l]).any():
                        continue
                    d[l] = d.get(l, np.zeros_like(a)) | a
        else:
            d = point_mask(win, dst[0], dst[1], dst[2])
        r = Rt.route(net, src, d, win, plane=plane)
        restore(B, saved)
        R.VIAS = dict(ALL_VIAS)
        if not r:
            say('FAIL %s (%s, %d pops)' % (net, Rt.why, getattr(Rt, 'pops', 0)))
            return False
        n0t, n0v = len(Rt.out_t), len(Rt.out_v)
        Rt.commit(net, *r)
        say('%-10s routed: %d tracks, %d vias (%d pops)' % (net, len(Rt.out_t) - n0t, len(Rt.out_v) - n0v, Rt.pops))
        return True

    W = M['board']['w']
    big = [33.0, 4.0, W, 19.6]
    # ANALOG-IO1 first: its L4 island ends where the through via was; re-join it to the Top island with lasers + a
    # buried via (no land on the Bottom, so the small no-trace area stays clear)
    # buried via (no land on the Bottom, so the small no-trace area stays clear) at exactly the old through via's place
    CUR['net'] = 'ANALOG-IO1'
    aw = win_of(B, 37.0, 10.5, 42.0, 15.5)
    aD = Rt.dist('ANALOG-IO1', aw)
    for kind in ('buried', 'stack_top'):
        assert Rt.via_ok('ANALOG-IO1', kind, 39.575, 12.85, aD, aw), kind
        place_via(Rt, 'ANALOG-IO1', kind, 39.575, 12.85)
    say('ANALOG-IO1: through via (39.575, 12.85) -> buried L3-L4 + Top-L2-L3 lasers at the same point')
    # north group: L4 only; no east strip, no south band
    north_f = [(['L4-SIG'], [STACK_X + 0.17, 0, W, 22.86]), (['L4-SIG'], [38.3, 0, W, 8.0])]
    # SD-DAT2 first: it must take the south lane of the band (on its diagonal SD-DAT3 lies north-east of it), so
    # that in the west strip SD-DAT3 is the lane next to the stacks and ends first, at pad 2
    route('SD-DAT2', [35.6, 16.2, 36.3, 16.9], ['L4-SIG'], ('L4-SIG', STACK_X, pads['1']['y']), [], north_f,
          win_box=big)
    route('SD-DAT3', [33.9, 18.7, 34.3, 19.1], ['L4-SIG'], ('L4-SIG', STACK_X, pads['2']['y']), [], north_f,
          win_box=big)
    # SD-CMD on L3 from its junction
    route('SD-CMD', [37.55, 12.52, 37.75, 12.72], ['L3-SIG'], ('L3-SIG', STACK_X, p3['y']), [], [], win_box=big)
    # south group: Bottom only west of x 38.9, then L4 along the south band and up the east strip
    south_f = [(['L4-SIG'], [38.9, 8.15, STACK_X - 0.2, 22.86]), (['Bottom Layer'], [38.9, 0, W, 22.86])]
    route('SD-CLK', [37.0, 9.0, 37.9, 10.1], ['Bottom Layer'], ('L4-SIG', STACK_X, pads['5']['y']), ['stack_bot'],
          south_f, win_box=big)
    route('SD-DAT0', [37.0, 7.6, 37.9, 7.9], ['L4-SIG'], ('L4-SIG', STACK_X, pads['7']['y']), [], south_f,
          win_box=big)
    route('SD-DAT1', [37.0, 6.5, 37.9, 6.7], ['Bottom Layer'], ('L4-SIG', STACK_X, pads['8']['y']), ['stack_bot'],
          south_f, win_box=big)

    # foreign copper: CHAN-CLK from its cut end to X2-16, FLASH-D00 between its two through vias
    allv = list(ALL_VIAS)
    route('CHAN-CLK', [39.0, 7.1, 39.6, 7.6], ['Bottom Layer'], {'box': [43.5, 0.3, 45.4, 2.2], 'layers': R.ROUTE},
          allv, [], win_box=[36.0, 0.3, 47.0, 10.0])
    route('FLASH-D00', [39.9, 6.75, 40.4, 7.25], R.ROUTE, {'box': [45.45, 12.275, 45.95, 12.775], 'layers': R.ROUTE},
          allv, [], win_box=[38.0, 4.5, 48.0, 15.0])
    # GND: an OFF-pad through-via dog-bone (0.2 mm Bottom stub, as the old ones) per X3 ground pad. The via land keeps
    # PAD_GAP from every pad on either outer side (no via in any pad: no-plug rule), passes router.py's via_ok (every
    # layer of its span, hole-to-hole, NPTH/PTH drills, keep-outs and Level 1 discs painted above) and the stub must be
    # clear on the Bottom; the shortest stub wins.
    R.WIDTH_OVERRIDE['GND'] = [0.2, 0.2]
    CUR['net'] = 'GND'
    R.VIAS = dict(ALL_VIAS)
    outer = [q for q in M['pads'] if q['layers'] and set(q['layers']) & {'Top Layer', 'Bottom Layer'}]
    for pn in ('6', 'G1', 'G2', 'G3', 'G4'):
        p = pads[pn]
        hw, hh = p['w'] / 2, p['h'] / 2
        win = win_of(B, p['x'] - hw - 2.0, p['y'] - hh - 2.0, p['x'] + hw + 2.0, p['y'] + hh + 2.0)
        D = Rt.dist('GND', win)
        Rt.last = (D, win)
        best = None
        i0, i1, j0, j1 = win
        for i in range(i0, i1):
            for j in range(j0, j1):
                x, y = j * G, i * G
                gap = C.pad_point(p, x, y) - TIE_LAND / 2
                if gap < PAD_GAP or gap > 1.2:
                    continue
                if any(C.pad_point(q, x, y) < TIE_LAND / 2 + PAD_GAP for q in outer if abs(q['x'] - x) < 3 and
                       abs(q['y'] - y) < 3):
                    continue
                # stub end inside the pad, 0.05 mm in from its edge, on the line to the via
                ex = min(max(x, p['x'] - hw + 0.05), p['x'] + hw - 0.05)
                ey = min(max(y, p['y'] - hh + 0.05), p['y'] + hh - 0.05)
                L = math.hypot(x - ex, y - ey)
                if best and L >= best[0]:
                    continue
                if not Rt.via_ok('GND', 'through', x, y, D, win):
                    continue
                if not Rt.line_free('GND', 'Bottom Layer', (ex, ey), (x, y)):
                    continue
                best = (L, x, y, ex, ey)
        if not best:
            say('GND tie X3-%s: FAILED' % pn)
            continue
        L, x, y, ex, ey = best
        Rt.commit('GND', [('Bottom Layer', ex, ey, None), ('Bottom Layer', x, y, None)], ('through', x, y), pull=False)
        say('GND tie X3-%s: through via (%.3f, %.3f), stub %.3f mm from (%.3f, %.3f)' % (pn, x, y, L, ex, ey))
    del R.WIDTH_OVERRIDE['GND']

    plan = {'remove': rip['remove'], 'remove_vias': rip['remove_vias'], 'tracks': Rt.out_t, 'vias': Rt.out_v,
            'log': log}
    with open(os.path.join(HERE, 'plan_raw.json'), 'w', newline='\n') as f:
        json.dump(plan, f, indent=0)
    say('wrote plan_raw.json: %d tracks, %d vias' % (len(Rt.out_t), len(Rt.out_v)))


if __name__ == '__main__':
    main()
