"""planes.py -- raster model of the L2-GND and L5-VCC3V3 pours: islands, copper cut off from the main pour, thermal-relief spokes and
reference-plane voids (Rev 5 ne/harness planeweb.py + relief.py on one shared raster).  A MODEL of Altium's pour, not Altium.

Asar Rev 4 port (2026-12-23) of Zulu_A7_Fab_B/Rev_7/tools/route/x3_molex/lib/planes.py.  On Asar the two pours are polygons on the
signal layers MidLayer3 / MidLayer4 (Board6), so their gaps follow the Clearance rules, not the PlaneClearance ones:
  pour      0.25 inside the outline (polygon outline 9.8425 mil from the edge, round corners r 2.54 - 0.25)
  gaps      0.0762 to other-net pads, tracks, lasers and buried vias (rule Clearance, 3 mil), 0.175 to through vias
            (Clearance_Plane_ThruVia), 0.40 to the non-plated holes (Clearance_Plane_NPTH) -- all three measured on the Rev 3
            Gerbers G1 / G4 of this same PcbDoc: 0.0762 / 0.175 everywhere
  joins     vias solid (PolygonConnect_Vias Direct), plated through-hole pads through four 0.15 mm spokes over a 0.20 mm gap
            (PolygonConnect Relief)
Grid 0.02 mm.  'open' = after an opening of radius 0.125 (necks under 0.25 mm do not count as a connection).
"""
import math

import numpy as np
from scipy import ndimage

import geo as G

CELL = 0.02
_F = G.FACTS
CLR, CLR_THRU, CLR_NPTH = _F['clearance']['rule_generic'], _F['clearance']['plane_thru_via'], _F['clearance']['plane_npth']
AIR, SPOKE_W = _F['polygon_connect']['air'], _F['polygon_connect']['spoke_w']
PULLBACK = 0.25                                    # Polygons6: outline vertices at 9.8425 mil from the board edge
PLANES = (('L2-GND', 'GND'), ('L5-VCC3V3', 'VCC3V3'))
DIRS = (('+x', 1, 0), ('-x', -1, 0), ('+y', 0, 1), ('-y', 0, -1))
EIGHT = np.ones((3, 3))


def raster(M, layer, net):
    """copper of the pour (bool) and its own-net objects"""
    nx, ny = int(M['board']['w'] / CELL) + 1, int(M['board']['h'] / CELL) + 1
    a = np.ones((ny, nx), bool)
    e = int(round(PULLBACK / CELL))
    a[:e, :] = a[-e:, :] = False
    a[:, :e] = a[:, -e:] = False
    W, H = M['board']['w'], M['board']['h']
    for c in G.ARCS:                                # round corners: no pour beyond r - pullback from each arc centre
        q = G._corner_box(c, W, H)
        i0, i1, j0, j1 = int(q[0] / CELL), min(nx, int(q[2] / CELL) + 2), int(q[1] / CELL), min(ny, int(q[3] / CELL) + 2)
        xx, yy = np.meshgrid(np.arange(i0, i1) * CELL, np.arange(j0, j1) * CELL)
        a[j0:j1, i0:i1] &= np.hypot(xx - c['cx'], yy - c['cy']) <= c['r'] - PULLBACK

    def cut(x0, y0, x1, y1, r):
        """clear everything within r of the segment / point (x0, y0)-(x1, y1)"""
        i0, i1 = max(0, int((min(x0, x1) - r) / CELL) - 1), min(nx, int((max(x0, x1) + r) / CELL) + 2)
        j0, j1 = max(0, int((min(y0, y1) - r) / CELL) - 1), min(ny, int((max(y0, y1) + r) / CELL) + 2)
        if i0 >= i1 or j0 >= j1:
            return
        xx, yy = np.meshgrid(np.arange(i0, i1) * CELL, np.arange(j0, j1) * CELL)
        dx, dy = x1 - x0, y1 - y0
        L2 = dx * dx + dy * dy
        t = 0.0 if L2 == 0 else np.clip(((xx - x0) * dx + (yy - y0) * dy) / L2, 0, 1)
        a[j0:j1, i0:i1] &= (xx - x0 - t * dx) ** 2 + (yy - y0 - t * dy) ** 2 > r * r

    def cut_rect(p, c):
        i0, i1 = max(0, int((p['x'] - p['w'] / 2 - c) / CELL)), min(nx, int((p['x'] + p['w'] / 2 + c) / CELL) + 2)
        j0, j1 = max(0, int((p['y'] - p['h'] / 2 - c) / CELL)), min(ny, int((p['y'] + p['h'] / 2 + c) / CELL) + 2)
        xx, yy = np.meshgrid(np.arange(i0, i1) * CELL, np.arange(j0, j1) * CELL)
        dx = np.maximum(np.abs(xx - p['x']) - p['w'] / 2, 0)
        dy = np.maximum(np.abs(yy - p['y']) - p['h'] / 2, 0)
        a[j0:j1, i0:i1] &= dx * dx + dy * dy > c * c
    mine = []
    for v in M['vias']:
        if layer in v['span']:
            if v['net'] == net:
                mine.append(('via', v['x'], v['y']))
            else:
                cut(v['x'], v['y'], v['x'], v['y'], v['size'] / 2 + (CLR_THRU if v['span'] == G.STACK else CLR))
    for p in M['pads']:
        if p['drill'] > 0 and not p['plated']:
            cut(p['x'], p['y'], p['x'], p['y'], p['drill'] / 2 + CLR_NPTH)
            continue
        if layer not in G.pad_layers(p):
            continue
        if p['net'] == net:
            mine.append(('pad %s-%s' % (p['ref'], p['pad']), p['x'], p['y']))
        elif G.C.pad_round(p):
            cut(p['x'], p['y'], p['x'], p['y'], min(p['w'], p['h']) / 2 + CLR)
        else:
            cut_rect(p, CLR)
    for t in M['tracks']:
        if t['layer'] == layer and t['net'] != net:
            cut(t['x1'], t['y1'], t['x2'], t['y2'], t['w'] / 2 + CLR)
    return a, mine


def label(a):
    lab, n = ndimage.label(a, structure=EIGHT)
    size = np.bincount(lab.ravel())
    size[0] = 0
    return lab, n, size, int(np.argmax(size))


def opened(a):
    r = int(round(0.125 / CELL))
    d = ndimage.distance_transform_edt(np.pad(a, 1)) if not a.all() else None       # opening by a disc through two EDTs
    core = d[1:-1, 1:-1] > r
    return ndimage.distance_transform_edt(~core) <= r


def off_main(lab, main, mine):
    off = []
    for kind, x, y in mine:
        i, j = int(round(x / CELL)), int(round(y / CELL))
        q = lab[j, i]
        if q == 0:
            w = lab[max(0, j - 8):j + 9, max(0, i - 8):i + 9]
            v = w[w > 0]
            q = int(np.bincount(v).argmax()) if v.size else 0
        if q != main:
            off.append('%s (%.3f,%.3f)' % (kind, x, y))
    return off


def analyse(M):
    """per plane: raster, labels and the counts of both modes"""
    out = {}
    for layer, net in PLANES:
        a, mine = raster(M, layer, net)
        d = {'net': net, 'objects': len(mine)}
        for mode, b in (('raw', a), ('open', opened(a))):
            lab, n, size, main = label(b)
            d[mode] = {'lab': lab.astype(np.int16), 'main': main, 'components': n, 'main_mm2': round(float(size[main]) * CELL * CELL, 2),
                       'off': off_main(lab, main, mine)}
        out[layer] = d
    return out


def cut_off(A0, A1):
    """pour area that belonged to the main pour of the base and is copper of another island now: [(mm2, x, y)]"""
    m0, m1 = A0['raw'], A1['raw']
    lost = (m0['lab'] == m0['main']) & (m1['lab'] > 0) & (m1['lab'] != m1['main'])
    if not lost.any():
        return []
    lab, n = ndimage.label(lost, structure=EIGHT)
    size = np.bincount(lab.ravel())
    cen = ndimage.center_of_mass(lost, lab, range(1, n + 1))
    return sorted(((round(float(size[i + 1]) * CELL * CELL, 4), round(c[1] * CELL, 2), round(c[0] * CELL, 2)) for i, c in enumerate(cen)),
                  reverse=True)


def spokes(M, A):
    """thermal-relief spokes of every through-hole pad of a plane net that exist: {pad: (count, [missing])}"""
    out = {}
    for layer, net in PLANES:
        lab, main = A[layer]['raw']['lab'], A[layer]['raw']['main']
        others = [(k, o) for k, o in G.objs(M) if o['net'] != net and layer in G.layers_of(k, o)]
        for p in M['pads']:
            if p['drill'] <= 0 or p['net'] != net or layer not in G.pad_layers(p):
                continue
            near = [(k, o) for k, o in others if G.box_box(G.bbox(k, o), G.pbox(p)) < 1.0]
            ok, miss = 0, []
            for name, dx, dy in DIRS:
                r0 = (p['w'] if dx else p['h']) / 2
                s = {'net': net, 'layer': layer, 'w': SPOKE_W, 'x1': p['x'] + dx * r0, 'y1': p['y'] + dy * r0,
                     'x2': p['x'] + dx * (r0 + AIR), 'y2': p['y'] + dy * (r0 + AIR)}
                hit = [G.desc(k, o) for k, o in near if G.gap('t', s, k, o) < (CLR_THRU if k == 'v' and o['span'] == G.STACK else CLR) - 1e-4]
                i, j = int(round((p['x'] + dx * (r0 + AIR + 0.05)) / CELL)), int(round((p['y'] + dy * (r0 + AIR + 0.05)) / CELL))
                on = 0 <= j < lab.shape[0] and 0 <= i < lab.shape[1] and lab[j, i] == main
                if on and not hit:
                    ok += 1
                else:
                    miss.append('%s%s' % (name, ' ' + hit[0] if hit else ' no pour'))
            out['%s-%s' % (p['ref'], p['pad'])] = (ok, miss)
    return out


def voids(M, A, tracks):
    """new signal tracks that run more than 1.0 mm in one piece over a void of their reference plane -> (rows, total mm)"""
    rows, tot = [], 0.0
    for t in tracks:
        L = G.tlen(t)
        if t['net'] in ('GND', 'VCC3V3') or L < 1e-6:
            continue
        lay = 'L2-GND' if t['layer'] in ('Top Layer', 'L3-SIG') else 'L5-VCC3V3'
        lab = A[lay]['raw']['lab']
        own = [(p['x'], p['y'], p['w'] / 2 + 0.30) for p in M['pads'] if p['drill'] and p['net'] == t['net']] + \
            [(v['x'], v['y'], v['size'] / 2 + 0.22) for v in M['vias'] if v['net'] == t['net']]
        n, run, best = max(1, int(L / CELL)), 0, (0, (0, 0))
        for q in range(n + 1):
            x, y = t['x1'] + (t['x2'] - t['x1']) * q / n, t['y1'] + (t['y2'] - t['y1']) * q / n
            i, j = min(int(round(x / CELL)), lab.shape[1] - 1), min(int(round(y / CELL)), lab.shape[0] - 1)
            void = not lab[j, i] and not any(math.hypot(x - a, y - b) < r for a, b, r in own)
            run = run + 1 if void else 0
            tot += L / n if void else 0
            best = max(best, (run, (round(x, 2), round(y, 2))))
        if best[0] * L / n > 1.0:
            rows.append('%.2f mm over a void of %s ending %s: %s' % (best[0] * L / n, lay, best[1], G.desc('t', t)))
    return rows, tot
