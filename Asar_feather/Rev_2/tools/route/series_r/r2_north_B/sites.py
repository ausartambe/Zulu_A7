"""Site screen for a single R0201 in the north zone (read-only).

    python sites.py [FREE_NET,...]

A site (rot 0 or 90, centre x, y) is legal when: the 0.66 x 0.36 box is >= 0.26 from every other Top body (nominal) and
does not overlap a max-tolerance body or U1/U3; both pads are >= 0.20 from every other Top pad (mask web 0.10 at
0.05 expansion); both pads are >= 0.26 from printing silk (U3's north segment trimmed); both pads are >= 0.0762 + 0.004
from Top copper of every net except the north DQ nets (their zone copper is rebuilt) and the FREE nets given.
Prints an ASCII map (rows y, cols x, 0.05 grid): '0' rot 0 only, '9' rot 90 only, 'B' both, '.' none.
"""
import json
import sys

import geo

C = geo.C
DQ = {'D%d' % i for i in range(8)} | {'SDRAM-D%d' % i for i in range(8)}


def main():
    free = set(a for a in (sys.argv[1].split(',') if len(sys.argv) > 1 else []) if a)
    M = geo.load_north_model()
    silk = [s['box'] for s in geo.silk_trimmed()]
    bodies = geo.top_bodies(M)
    obst_t = [t for t in M['tracks'] if t['layer'] == 'Top Layer' and not (t['net'] in DQ or t['net'] in free)]
    obst_v = [v for v in M['vias'] if 'Top Layer' in v['span'] and not (v['net'] in DQ or v['net'] in free)]
    toppads = [p for p in M['pads'] if 'Top Layer' in (p['layers'] or []) or p['drill'] > 0]
    X0, X1, Y0, Y1 = 29.5, 36.8, 12.9, 16.8
    S = 0.05
    nx, ny = int(round((X1 - X0) / S)) + 1, int(round((Y1 - Y0) / S)) + 1
    ok = {}
    for rot in (0, 90):
        for i in range(nx):
            for j in range(ny):
                x, y = round(X0 + i * S, 3), round(Y0 + j * S, 3)
                b = geo.box(rot, x, y)
                good = True
                for r, v in bodies.items():
                    for bb in v['body']:
                        g = geo.rgap(b, bb)
                        if (r in ('U1', 'U3') and g < 0.26) or g < 0.26:
                            good = False
                            break
                    if not good:
                        break
                    for bb in v['bodyt']:
                        if geo.rgap(b, bb) <= 0:
                            good = False
                            break
                    if not good:
                        break
                if not good:
                    continue
                pads = geo.part_pads('RX', 0, rot, x, y)
                for p in pads:
                    pr = geo.pad_rect(p)
                    if any(geo.rgap(pr, s) < 0.26 for s in silk):
                        good = False
                        break
                    for q in toppads:
                        if abs(q['x'] - p['x']) > 1.5 or abs(q['y'] - p['y']) > 1.5:
                            continue
                        if geo.rgap(pr, geo.pad_rect(q)) < 0.20:
                            good = False
                            break
                    if not good:
                        break
                    for t in obst_t:
                        if max(t['x1'], t['x2']) < p['x'] - 0.6 or min(t['x1'], t['x2']) > p['x'] + 0.6 or \
                           max(t['y1'], t['y2']) < p['y'] - 0.6 or min(t['y1'], t['y2']) > p['y'] + 0.6:
                            continue
                        if C.pad_seg(p, geo.seg_of(t)) - t['w'] / 2 < 0.0802:
                            good = False
                            break
                    if not good:
                        break
                    for v in obst_v:
                        if abs(v['x'] - p['x']) > 0.8 or abs(v['y'] - p['y']) > 0.8:
                            continue
                        if C.pad_point(p, v['x'], v['y']) - v['size'] / 2 < 0.0802:
                            good = False
                            break
                    if not good:
                        break
                if good:
                    ok[(rot, i, j)] = (x, y)
    print('free nets:', sorted(free))
    print('      ' + ''.join(('%-20.1f' % (X0 + i * S)) if i % 20 == 0 else '' for i in range(nx)))
    for j in reversed(range(ny)):
        row = ''
        for i in range(nx):
            a, b = (0, i, j) in ok, (90, i, j) in ok
            row += 'B' if a and b else '0' if a else '9' if b else '.'
        print('%6.2f %s' % (Y0 + j * S, row))
    json.dump([[k[0], v[0], v[1]] for k, v in ok.items()], open('sites_%s.json' % ('_'.join(sorted(free)) or 'base'), 'w'))


if __name__ == '__main__':
    main()
