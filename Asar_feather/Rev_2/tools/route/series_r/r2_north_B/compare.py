"""Layout comparison for the north half (read-only).   python compare.py

1. Site screen of the freed strip and the U1-U3 gap with U3's north silk deleted (silk.json here): for every
   centre on a 0.005 mm line scan it tests the 0.66 x 0.36 body box (>= 0.26 to every Top body, nominal, incl. U1/U3),
   pads >= 0.26 to printing silk, pads >= 0.20 to other parts' pads (0.10 mask web), pads >= 0.0762 to the copper of
   nets that are NOT re-routed (XADC NODE_P0 / CHAN20, JTAG, RAS#, LDQM, ...), and for a ROW site (pad 2 north) whether
   a Dn microvia stack centred in pad 2 keeps 0.10 (SDRAM rule on L3) to the L3 copper that stays (CHAN20).
2. Octilinear stub-length estimate (ball -> pad 1, through the ball-field channels) per bit for four layouts.
"""
import json
import math
import os
import sys

import geo

HERE = os.path.dirname(os.path.abspath(__file__))
C = geo.C
REROUTED = {'D%d' % i for i in range(8)} | {'SDRAM-D%d' % i for i in range(8)} | {'A3', 'BS1', 'SD-CMD', 'WE#', 'FLASH-D01'}


def main():
    M = geo.load_north_model()
    silk = [s['box'] for s in json.load(open(os.path.join(HERE, 'silk.json')))]
    bodies = geo.top_bodies(M)
    keep_t = [t for t in M['tracks'] if t['net'] not in REROUTED]
    top_t = [t for t in keep_t if t['layer'] == 'Top Layer']
    l3_t = [t for t in keep_t if t['layer'] == 'L3-SIG']
    top_v = [v for v in M['vias'] if v['net'] not in REROUTED and 'Top Layer' in v['span']]
    l3_v = [v for v in M['vias'] if v['net'] not in REROUTED and 'L3-SIG' in v['span']]
    toppads = [p for p in M['pads'] if 'Top Layer' in (p['layers'] or []) or p['drill'] > 0]

    def legal(rot, x, y, row):
        b = geo.box(rot, x, y)
        for r, v in bodies.items():
            if any(geo.rgap(b, bb) < 0.26 - 1e-9 for bb in v['body']):
                return 'body ' + r
        for p in geo.part_pads('RX', 0, rot, x, y):
            pr = geo.pad_rect(p)
            if any(geo.rgap(pr, s) < 0.26 - 1e-9 for s in silk):
                return 'silk'
            for q in toppads:
                if abs(q['x'] - p['x']) < 1.5 and abs(q['y'] - p['y']) < 1.5 and geo.rgap(pr, geo.pad_rect(q)) < 0.20:
                    return 'pad %s' % q['ref']
            for t in top_t:
                if C.pad_seg(p, geo.seg_of(t)) - t['w'] / 2 < 0.0762:
                    return 'Top ' + t['net']
            for v in top_v:
                if C.pad_point(p, v['x'], v['y']) - v['size'] / 2 < 0.0762:
                    return 'via ' + v['net']
        if row:
            px, py = geo.part_pads('RX', 0, rot, x, y)[1]['x'], geo.part_pads('RX', 0, rot, x, y)[1]['y']
            for t in l3_t:
                if C.seg_dist(t['x1'], t['y1'], t['x2'], t['y2'], px, py) - 0.15 - t['w'] / 2 < 0.10:
                    return 'L3 via vs ' + t['net']
            for v in l3_v:
                if math.hypot(v['x'] - px, v['y'] - py) - 0.15 - v['size'] / 2 < 0.10:
                    return 'L3 via vs via ' + v['net']
        return None

    print('== 1. ROW sites, rot 90 (pad 1 south), centre y 16.025, Dn stack in pad 2: legal x intervals')
    runs, cur, why = [], None, {}
    for i in range(int((35.2 - 29.6) / 0.005) + 1):
        x = round(29.6 + i * 0.005, 4)
        r = legal(90, x, 16.025, True)
        if r is None:
            cur = [x, x] if cur is None else [cur[0], x]
        else:
            why[r.split(' ')[0] + ' ' + (r.split(' ')[1] if ' ' in r else '')] = why.get(r, 0) + 1
            if cur:
                runs.append(cur)
                cur = None
    if cur:
        runs.append(cur)
    for a, b in runs:
        print('   x %.3f - %.3f  (%.3f wide)' % (a, b, b - a))
    print('   -> pitch 0.6205 (0.26 body gap): x 31.34-33.215 holds 4 sites; east of CHAN20 the two windows are < 0.6205 apart')
    print('      (34.035 + 0.6205 > 34.635), so only ONE centred-stack site fits there: R124 at 33.9995 takes its stack')
    print('      0.03 east / 0.035 south of the pad centre (34.03, 16.29) and R126 sits at 34.62.  x 29.84-30.365 is west')
    print('      of U3's west silk edge (NW corner) and serves no planar ball escape better than the gap column.')
    print('== 1b. GAP column, rot 180 (pad 1 east) at x 30.03: legal y intervals (y 12.8-16.2)')
    runs, cur = [], None
    for i in range(int((16.2 - 12.8) / 0.005) + 1):
        y = round(12.8 + i * 0.005, 4)
        r = legal(180, 30.03, y, False)
        if r is None:
            cur = [y, y] if cur is None else [cur[0], y]
        elif cur:
            runs.append(cur)
            cur = None
    if cur:
        runs.append(cur)
    for a, b in runs:
        print('   y %.3f - %.3f' % (a, b))

    # 2. stub estimates: col-9 ball goes straight from its ball; col-8 ball first goes 45 deg into the channel west of it
    ball = {0: (31.8, 13.83, 31.4), 1: (32.6, 14.63, None), 2: (32.6, 13.83, 32.2), 3: (33.4, 14.63, None),
            4: (33.4, 13.83, 33.0), 5: (34.2, 14.63, None), 6: (34.2, 13.83, 33.8), 7: (35.0, 14.63, None)}

    def octi(dx, dy):
        dx, dy = abs(dx), abs(dy)
        return max(dx, dy) + (math.sqrt(2) - 1) * min(dx, dy)

    def est(bit, px, py):
        bx, by, ch = ball[bit]
        if ch is None or py < 14.4:          # gap target at row-8 height: straight from the ball
            return octi(px - bx, py - by)
        return math.hypot(0.4, 0.4) + octi(px - ch, py - (by + 0.4))
    row = lambda x: (x, 15.725)  # noqa: E731
    layouts = {
        'A  row8 (8 x rot 90 in the strip, x 30.26-34.60)': {0: row(30.26), 2: row(30.88), 1: row(31.50), 4: row(32.12),
                                                            3: row(32.74), 6: row(33.36), 5: row(33.98), 7: row(34.60)},
        'B  row6 + gap2 (CHOSEN)': {0: (30.33, 14.0), 2: (30.33, 14.6205), 1: row(31.34), 4: row(31.9605), 3: row(32.581),
                                    6: row(33.2015), 5: row(33.9995), 7: row(34.62)},
        'C  row5 + gap3 (D1 in the gap at y 15.24)': {0: (30.33, 14.0), 2: (30.33, 14.62), 1: (30.33, 15.24),
                                                       4: row(31.34), 3: row(31.9605), 6: row(32.581), 5: row(33.2015),
                                                       7: row(34.02)},
        'D  row5 + gap2 + NW corner rot 90 (D1)': {0: (30.33, 14.0), 2: (30.33, 14.62), 1: (30.2, 15.40), 4: row(31.34),
                                                   3: row(31.9605), 6: row(32.581), 5: row(33.2015), 7: row(34.02)},
    }
    print('== 2. stub estimates (mm, octilinear, ball centre -> pad 1 centre)')
    for name, L in layouts.items():
        e = {b: est(b, *L[b]) for b in range(8)}
        legal_note = ''
        if name.startswith('A'):
            bad = [b for b in range(8) if legal(90, L[b][0], 16.025, True)]
            legal_note = '  ILLEGAL sites for bits %s (silk west edge / CHAN20 under the pad-2 stack)' % bad
        print('  %-48s worst %.2f (D%d), sum %.2f, >2 mm: %s%s' % (
            name, max(e.values()), max(e, key=e.get), sum(e.values()), [('D%d' % b, round(v, 2)) for b, v in e.items() if v > 2.0],
            legal_note))


if __name__ == '__main__':
    main()
