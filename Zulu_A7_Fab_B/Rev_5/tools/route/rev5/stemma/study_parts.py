"""study_parts.py [d] -- free Bottom sites for a moved R26 and for two 0201 pull-ups with J1 at d (default 2.54) and X5 in the SE
corner.  Copper of the nets named in FREE counts as movable; everything else on Bottom stays.  Read-only."""
import os
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'harness'))
import r5lib as L  # noqa: E402
import judge as J  # noqa: E402
import gate_rev5 as GT  # noqa: E402
d = float(sys.argv[1]) if len(sys.argv) > 1 else 2.54


def scan(free, skip, x0, x1, y0, y1, step=0.05):
    b = L.build({'j1_d': d})
    M = b['base_moved']
    parts = GT.body_rows(M, b['comps'])[0]['Bottom']
    pads = [p for p in M['pads'] if 'Bottom Layer' in p['layers'] and p['ref'] not in skip and x0 - 4 < p['x'] < x1 + 4 and y0 - 4 < p['y'] < y1 + 4]
    tr = [t for t in M['tracks'] if t['layer'] == 'Bottom Layer' and t['net'] not in free]
    vi = [v for v in M['vias'] if 'Bottom Layer' in v['span'] and (v['net'] not in free) and x0 - 2 < v['x'] < x1 + 2 and y0 - 2 < v['y'] < y1 + 2]
    tr = [t for t in tr if max(t['x1'], t['x2']) > x0 - 1 and min(t['x1'], t['x2']) < x1 + 1 and max(t['y1'], t['y2']) > y0 - 1 and min(t['y1'], t['y2']) < y1 + 1]
    bod = [q for r, v in parts.items() if r.split('[')[0] not in skip and not r.startswith('X2') for q in v['body']]
    out = []
    nx, ny = int(round((x1 - x0) / step)), int(round((y1 - y0) / step))
    for rot in (0, 90):
        for i in range(nx + 1):
            for j in range(ny + 1):
                x, y = x0 + i * step, y0 + j * step
                ps = [{'x': x + s * (0 if rot else .3), 'y': y + s * (.3 if rot else 0), 'w': .3, 'h': .3, 'shape': 'rect', 'net': '?', 'ref': '?', 'pad': str(s),
                       'layers': ['Bottom Layer'], 'drill': 0} for s in (-1, 1)]
                bb = (x - (.175 if rot else .33), y - (.33 if rot else .175), x + (.175 if rot else .33), y + (.33 if rot else .175))
                if min(x - .45, y - .45, L.W - x - .45, L.H - y - .45) < 0.4:
                    continue
                m = 9.0
                for p in ps:
                    for q in pads:
                        need = 1.0 if q['ref'] == 'J1' else 0.2
                        g = J.gap('p', p, 'p', q)
                        if g < need:
                            m = -1
                            break
                        m = min(m, g - need + .1)
                    if m < 0:
                        break
                    for k, S in (('t', tr), ('v', vi)):
                        for o in S:
                            g = J.gap('p', p, k, o)
                            m = min(m, g)
                            if m < .095:
                                m = -1
                                break
                        if m < 0:
                            break
                    if m < 0:
                        break
                if m < 0 or any(GT.BC.gap(bb, q) < .26 for q in bod):
                    continue
                out.append((round(x, 3), round(y, 3), rot, round(m, 3)))
    return out


def cells(S, size=0.5):
    best = {}
    for s in S:
        k = (int(s[0] / size), int(s[1] / size), s[2])
        if k not in best or s[3] > best[k][3]:
            best[k] = s
    return sorted(best.values())


J1FREE = {'PMOD-%d' % k for k in range(1, 11)} | {'JA1'}
S = scan({'PMOD-1', 'JA1'}, {'R26'}, 57.5, 65.5, 14.0, 24.5)
print('R26 sites, only PMOD-1 / JA1 copper movable (x, y, rot, margin): %d grid points' % len(S))
print(cells(S))
S = scan(J1FREE, {'R26'}, 57.5, 65.5, 14.0, 24.5)
print('R26 sites, all PMOD-x copper movable: %d' % len(S))
print(cells(S))
S = scan(set(), set(), 59.0, 67.8, 0.7, 8.0)
print('pull-up sites SE, nothing movable: %d' % len(S))
print(cells(S, 1.0))
