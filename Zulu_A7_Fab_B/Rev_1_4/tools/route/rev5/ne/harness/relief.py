"""relief.py -- polygon thermal-relief spokes of through-hole pads on the L2-GND / L5-VCC3V3 pours (Fab B Rev 4 JTAG
harness, 2026-12-10).  Read-only.  A MODEL of Altium's pour, not Altium: report it as such.

The board's PolygonConnect rule (All, priority 2) is Relief: 4 entries at 90 degrees, conductor 0.15 mm (5.9055 mil),
air gap 0.20 mm (7.874 mil); vias are Direct (PolygonConnect_Vias).  So JP3-3 (GND) joins L2 and JP4-3 (VCC3V3) joins
L5 through four 0.15 mm spokes that cross a 0.20 mm air gap.  Altium drops a spoke that would break a clearance and a
spoke whose far end finds no pour.

Model (planeweb.py's pour raster, unchanged rules: board inset 0.30, other-net objects + 0.09, through vias + 0.175):
a spoke along +x / -x / +y / -y runs from the land edge on that layer to the land edge + air gap; it EXISTS when
  * the spoke strip (0.15 wide) keeps the polygon clearance to every other-net object on the layer (0.09; 0.175 to a
    through via, rule Clearance_Plane_ThruVia), and
  * the pour pixel 0.05 mm beyond the air gap belongs to the layer's main pour component.
"""
# NE study copy (2026-12-16): paths relative.  Was: Rev 5 STEMMA harness copy (2026-12-15) of the Rev 4 file of the same name: paths re-pointed to Rev_5 / scratch copies.
import math

import numpy as np
from scipy import ndimage

import jtaglib as L

G = 0.02
AIR = 0.20
SPOKE_W = 0.15
CLR, CLR_THRU = 0.09, 0.175
PLANES = (('L2-GND', 'GND'), ('L5-VCC3V3', 'VCC3V3'))
DIRS = (('+x', 1, 0), ('-x', -1, 0), ('+y', 0, 1), ('-y', 0, -1))


def raster(M, layer, net):
    """planeweb.run's pour raster for one layer -> (labels, main label)"""
    import judge as J
    W, H = M['board']['w'], M['board']['h']
    nx, ny = int(W / G) + 1, int(H / G) + 1
    X = np.arange(nx) * G
    Y = np.arange(ny) * G
    a = np.ones((ny, nx), bool)
    e = int(round(0.3 / G))
    a[:e, :] = a[-e:, :] = False
    a[:, :e] = a[:, -e:] = False

    def disk(x, y, r):
        i0, i1 = max(0, int((x - r) / G) - 1), min(nx, int((x + r) / G) + 2)
        j0, j1 = max(0, int((y - r) / G) - 1), min(ny, int((y + r) / G) + 2)
        xx, yy = np.meshgrid(X[i0:i1], Y[j0:j1])
        a[j0:j1, i0:i1] &= (xx - x) ** 2 + (yy - y) ** 2 > r * r

    def rect(x, y, w, h, c):
        i0, i1 = max(0, int((x - w / 2 - c) / G)), min(nx, int((x + w / 2 + c) / G) + 2)
        j0, j1 = max(0, int((y - h / 2 - c) / G)), min(ny, int((y + h / 2 + c) / G) + 2)
        xx, yy = np.meshgrid(X[i0:i1], Y[j0:j1])
        dx = np.maximum(np.abs(xx - x) - w / 2, 0)
        dy = np.maximum(np.abs(yy - y) - h / 2, 0)
        a[j0:j1, i0:i1] &= dx * dx + dy * dy > c * c
    for v in M['vias']:
        if layer not in L.span(v) or v['net'] == net:
            continue
        disk(v['x'], v['y'], v['size'] / 2 + (CLR_THRU if L.span(v) == L.STACK else CLR))
    for p in M['pads']:
        if layer not in J.pad_layers(p) or p['net'] == net:
            continue
        q = L.pad_on_layer(p, layer)
        if J.C.pad_round(q):
            disk(q['x'], q['y'], min(q['w'], q['h']) / 2 + CLR)
        else:
            rect(q['x'], q['y'], q['w'], q['h'], CLR)
    for t in M['tracks']:
        if t['layer'] != layer or t['net'] == net:
            continue
        n = max(1, int(L.tlen(t) / 0.01))
        for k in range(n + 1):
            disk(t['x1'] + (t['x2'] - t['x1']) * k / n, t['y1'] + (t['y2'] - t['y1']) * k / n, t['w'] / 2 + CLR)
    lab, n = ndimage.label(a, structure=np.ones((3, 3)))
    sizes = np.bincount(lab.ravel())
    sizes[0] = 0
    return lab, int(np.argmax(sizes))


def spokes(M, cache=None):
    """every through-hole pad of a plane net on its plane layer -> {key: {layer, net, at, ok, spokes: [...]}}"""
    import judge as J
    cache = {} if cache is None else cache
    out = {}
    for layer, net in PLANES:
        pads = [p for p in M['pads'] if p['drill'] > 0 and p['net'] == net and layer in J.pad_layers(p)]
        if not pads:
            continue
        if layer not in cache:
            cache[layer] = raster(M, layer, net)
        lab, main = cache[layer]
        others = [('p', L.pad_on_layer(q, layer)) for q in M['pads'] if q['net'] != net and layer in J.pad_layers(q)] + \
                 [('t', t) for t in M['tracks'] if t['layer'] == layer and t['net'] != net] + \
                 [('v', v) for v in M['vias'] if layer in L.span(v) and v['net'] != net]
        for p0 in pads:
            p = L.pad_on_layer(p0, layer)
            rows = []
            for name, dx, dy in DIRS:
                r0 = (p['w'] if dx else p['h']) / 2
                if J.C.pad_round(p):
                    r0 = min(p['w'], p['h']) / 2
                x1, y1 = p['x'] + dx * r0, p['y'] + dy * r0
                x2, y2 = p['x'] + dx * (r0 + AIR), p['y'] + dy * (r0 + AIR)
                sp = {'net': net, 'layer': layer, 'w': SPOKE_W, 'x1': x1, 'y1': y1, 'x2': x2, 'y2': y2}
                worst = (9.9, None)
                for k, o in others:
                    b = J.bbox(k, o)
                    if b[0] > p['x'] + 2 or b[2] < p['x'] - 2 or b[1] > p['y'] + 2 or b[3] < p['y'] - 2:
                        continue
                    c = CLR_THRU if (k == 'v' and L.span(o) == L.STACK) else CLR
                    g = J.gap('t', sp, k, o) - c
                    if g < worst[0]:
                        worst = (g, J.desc(k, o))
                px, py = p['x'] + dx * (r0 + AIR + 0.05), p['y'] + dy * (r0 + AIR + 0.05)
                i, j = int(round(px / G)), int(round(py / G))
                inside = 0 <= j < lab.shape[0] and 0 <= i < lab.shape[1]
                on_main = bool(inside and lab[j, i] == main)
                ok = worst[0] >= -1e-4 and on_main
                rows.append({'dir': name, 'ok': ok, 'clear_margin': round(worst[0], 4), 'nearest': worst[1],
                             'end_on_main_pour': on_main})
            out['%s-%s' % (p['ref'], p['pad'])] = {'layer': layer, 'net': net, 'at': [p['x'], p['y']],
                                                   'land': [round(p['w'], 4), round(p['h'], 4)],
                                                   'ok': sum(1 for r in rows if r['ok']), 'spokes': rows}
    return out
