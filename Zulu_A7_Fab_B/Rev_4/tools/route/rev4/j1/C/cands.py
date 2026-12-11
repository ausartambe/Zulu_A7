"""cands.py -- planner C numeric site search for the five Bottom R0201 movers (read-only; prints a table).

    python -B cands.py <base_moved.json> <plan.json> [out.txt]

Environment = base_moved with the plan applied, minus the candidate part's own pads and minus the plan-ADDED copper of
that part's two nets (so a site is not judged by its own chosen routing).  Every site on a 0.05 mm grid in the free
Bottom areas round J1 (west strip x 61.6..62.6, south band y 2.5..5.0, north band y 19.6..22.5), rotations 0/90/180/270,
is scored on:
  hand   exact J1 copper (square pin 1, octagons) to the part's pads, Bottom (FAIL < 0.50, aim >= 0.5902 = Rev 2 min)
  cu     pad copper to other-net Bottom copper (pads, tracks, vias with Bottom in span)   (rule 0.09, aim 0.10)
  web    solder-mask web to other Bottom openings (pad gap - 2 x 0.05 expansion)          (rule 0.10)
  body   R0201 body to the other Bottom bodies (body_check boxes)                          (Altium CC 0.254)
  route  sum over both pins of the octilinear distance to the net's fixed escape point, and the number of other-net
         Bottom objects the straight pin->escape segment crosses (a blocked path costs a re-route or vias: 'x')
Feasible = hand >= 0.5902 (the Rev 2 Bottom minimum) and cu >= 0.10 and web >= 0.10 and body >= 0.254.  Rank: new vias, then blocked straight legs, then route length, then the larger hand gap.
"""
import json
import math
import sys

sys.dont_write_bytecode = True
ROOT = 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_4'
sys.path.insert(0, ROOT + '/tools/route/rev4/jtag/harness')
sys.path.insert(0, ROOT + '/tools')
sys.path.insert(0, ROOT + '/tools/route/rev4/j1/harness')
sys.path.insert(0, ROOT + '/tools/route/rev4/j1/C/work')
import judge as J  # noqa: E402
import j1lib as L  # noqa: E402
import body_check as BC  # noqa: E402
import ctool  # noqa: E402

BOT = 'Bottom Layer'
# Bottom "portals" of each net: (x, y, cost already spent to reach it from the fixed end, vias needed there).
# JA / TDI / CTS: the kept via or track end (cost 0).  J1-side PMOD nets: the mouth of a J1 channel on Bottom with the
# length from the J1 pin through the channels (all J1 channels are 0.66 wide, one track each).  PMOD-1 arrives on L4
# (column channel, then y 4.95): any point of that run plus an L4-L5 + L5-Bot pair.  VCC3V3: a kept VCC3V3 TH (strap)
# or one new L5-Bot laser beside the pad.
def _row(x0, x1, y, base, vias, n=6):
    return [(x0 + (x1 - x0) * k / n, y, base + abs(x0 + (x1 - x0) * k / n - x1), vias) for k in range(n + 1)]


ESC = {
    'R26': {'1': ('JA1', [(61.35, 6.20, 0.0, 0)]),
            '2': ('PMOD-1', _row(62.50, 65.13, 4.95, 1.796 + 12.83, 2))},
    'R29': {'1': ('JA4', [(62.45, 9.10, 0.0, 0)]),
            '2': ('PMOD-4', [(62.75, 11.43, 1.11, 0),                      # J1-4 straight west
                             (62.75, 7.62, 1.23 + 3.81 + 2.38, 0),         # kept stub, column channel, channel 7.62
                             (62.75, 10.16, 1.796 + 2.38, 0), (62.75, 12.70, 1.796 + 2.38, 0)])},
    'R32': {'1': ('PMOD-9', [(62.75, 12.70, 1.796 + 2.38, 0), (62.75, 10.16, 1.796 + 2.54 + 2.38, 0),
                             (62.75, 15.24, 1.796 + 2.38, 0)]),
            '2': ('JA9', [(61.62, 9.50, 0.0, 0)])},
    'R90': {'1': ('TDI', [(61.76, 3.72, 0.0, 0), (61.60, 12.30, 0.0, 0)]),    # TH 61.76,3.72 / the joint P (if a TH)
            '2': ('VCC3V3', [(61.82, 17.00, 0.0, 0), (61.82, 19.84, 0.0, 0), None])},
    'R93': {'1': ('UART_FT_CTS#', [(61.10, 17.35, 0.0, 0)]),
            '2': ('VCC3V3', [(61.82, 17.00, 0.0, 0), (61.82, 19.84, 0.0, 0), None])},
}
EXTRA_VIA = {'VCC3V3': 'a VCC3V3 pin needs a strap to a VCC3V3 TH or one L5-Bot laser'}
LOCAL = {0: [(-0.3, 0.0), (0.3, 0.0)], 180: [(0.3, 0.0), (-0.3, 0.0)], 270: [(0.0, 0.3), (0.0, -0.3)], 90: [(0.0, -0.3), (0.0, 0.3)]}


def octi(a, b):
    dx, dy = abs(a[0] - b[0]), abs(a[1] - b[1])
    return max(dx, dy) + (math.sqrt(2) - 1) * min(dx, dy)


def seg_x(a, b, c, d):
    def o(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return (o(a, b, c) * o(a, b, d) < 0) and (o(c, d, a) * o(c, d, b) < 0)


def main():
    base = json.load(open(sys.argv[1]))
    base, _ = L._jl().strip_ko(base)
    plan = json.load(open(sys.argv[2]))
    R, probs = ctool.apply(base, plan)
    assert not probs, probs
    D = json.load(open(ROOT + '/tools/route/rev4/j1/C/place/comps_j1.json'))
    parts = BC.build(R, D)
    j1 = [p for p in R['pads'] if p['ref'] == 'J1']
    out = []
    chosen = {p['ref']: p for p in R['pads'] if p['ref'] in ESC}
    for ref in ('R26', 'R29', 'R32', 'R90', 'R93'):
        nets = {ESC[ref][k][0] for k in ESC[ref]}
        added = {id(t) for t in R['tracks'][len(R['tracks']) - len(plan['tracks']):]}
        env_t = [t for t in R['tracks'] if t['layer'] == BOT and not (id(t) in added and t['net'] in nets)]
        env_v = [v for v in R['vias'] if BOT in v['span']]
        env_p = [p for p in R['pads'] if p['ref'] != ref and (BOT in p['layers'] or not p['layers'] or p['drill'] > 0)]
        bodies = [(o, b) for o, v in parts['Bottom'].items() if o.split('[')[0] != ref for b in v['body']]
        cur = [p for p in R['pads'] if p['ref'] == ref]
        c0 = (round(sum(p['x'] for p in cur) / 2, 4), round(sum(p['y'] for p in cur) / 2, 4))
        p1 = [p for p in cur if p['pad'] == '1'][0]
        rot0 = {(0.0, 0.3): 270, (0.0, -0.3): 90, (-0.3, 0.0): 0, (0.3, 0.0): 180}[(round(p1['x'] - c0[0], 1) + 0.0, round(p1['y'] - c0[1], 1) + 0.0)]
        rows = []
        sites = set()
        for ix in range(0, 21):                         # west strip, 0.05 grid
            for iy in range(0, 293):
                sites.add((round(61.60 + 0.05 * ix, 2), round(5.00 + 0.05 * iy, 2)))
        for ix in range(0, 45):                         # south / north bands, 0.10 grid
            for iy in range(0, 28):
                sites.add((round(61.60 + 0.10 * ix, 2), round(2.30 + 0.10 * iy, 2)))
                sites.add((round(61.60 + 0.10 * ix, 2), round(19.70 + 0.10 * iy, 2)))
        sites.add((round(c0[0], 2), round(c0[1], 2)))     # the chosen site itself (may be off the grid)
        sites = sorted(sites)
        env_t = [t for t in env_t if max(t['x1'], t['x2']) > 59.5]
        env_v = [v for v in env_v if v['x'] > 59.5]
        env_p = [p for p in env_p if p['x'] > 59.0]
        for (x, y) in sites:
            for rot in (0, 90, 180, 270):
                pads = []
                for k, (lx, ly) in zip(('1', '2'), LOCAL[rot]):
                    q = dict(p1, pad=k, net=ESC[ref][k][0], x=x + lx, y=y + ly, w=0.3, h=0.3)
                    pads.append(q)
                jn = [p for p in j1 if abs(p['x'] - x) < 3.0 and abs(p['y'] - y) < 3.0]
                hg = min([r[0] for r in L.hand_gap(jn, {'1': 2}, pads)] or [9.0])
                if hg < 0.5902 - 1e-4:
                    continue
                cu, web = 9.0, 9.0
                for q in pads:
                    for t in env_t:
                        if t['net'] != q['net'] and min(t['x1'], t['x2']) - 1 < x < max(t['x1'], t['x2']) + 1 and \
                                min(t['y1'], t['y2']) - 1 < y < max(t['y1'], t['y2']) + 1:
                            cu = min(cu, J.gap('p', q, 't', t))
                    for v in env_v:
                        if v['net'] != q['net'] and abs(v['x'] - x) < 2 and abs(v['y'] - y) < 2:
                            cu = min(cu, J.gap('p', q, 'v', v))
                    for p in env_p:
                        if abs(p['x'] - x) > 3 or abs(p['y'] - y) > 3:
                            continue
                        pl = ctool.J.pad_layers(p)
                        if BOT not in pl:
                            continue
                        pb = L._jl().pad_on_layer(p, BOT) if p['drill'] > 0 else p
                        g = J.gap('p', q, 'p', pb)
                        if p['net'] != q['net']:
                            cu = min(cu, g)
                        web = min(web, g - 0.10)
                if cu < 0.10 or web < 0.10:
                    continue
                if any(v['span'] == ctool.STACK and J.gap('p', q, 'v', v) < 0.0 for q in pads for v in env_v
                       if abs(v['x'] - x) < 1 and abs(v['y'] - y) < 1):
                    continue                                    # a through-via land may not overlap an SMD pad
                bw, bh = (0.6, 0.3) if rot in (0, 180) else (0.3, 0.6)
                mine = (x - bw / 2, y - bh / 2, x + bw / 2, y + bh / 2)
                bg = min((BC.gap(mine, b), o) for o, b in bodies)
                if bg[0] < 0.254:
                    continue
                dist, xs, nv = 0.0, 0, 0
                for q, k in zip(pads, ('1', '2')):
                    net, esc = ESC[ref][k]
                    best = None
                    for e in esc:
                        if e is None:                       # new L5-Bot laser beside the pad (0.45 strap), +1 via
                            c = (1, 0, 0.45)
                        else:
                            tk = {'net': net, 'layer': BOT, 'w': 0.0762, 'x1': q['x'], 'y1': q['y'], 'x2': e[0], 'y2': e[1]}
                            bx = (min(q['x'], e[0]) - 0.5, max(q['x'], e[0]) + 0.5, min(q['y'], e[1]) - 0.5, max(q['y'], e[1]) + 0.5)
                            n = 0
                            for kk, o in [('t', t) for t in env_t] + [('v', v) for v in env_v] + [('p', p) for p in env_p]:
                                if (o.get('net') or '') == net:
                                    continue
                                ox, oy = (o['x'], o['y']) if kk != 't' else ((o['x1'] + o['x2']) / 2, (o['y1'] + o['y2']) / 2)
                                if kk == 't':
                                    if max(o['x1'], o['x2']) < bx[0] or min(o['x1'], o['x2']) > bx[1] or \
                                            max(o['y1'], o['y2']) < bx[2] or min(o['y1'], o['y2']) > bx[3]:
                                        continue
                                elif not (bx[0] - 1.0 < ox < bx[1] + 1.0 and bx[2] - 1.0 < oy < bx[3] + 1.0):
                                    continue
                                if kk == 'p' and BOT not in ctool.J.pad_layers(o):
                                    continue
                                ob = L._jl().pad_on_layer(o, BOT) if kk == 'p' and o['drill'] > 0 else o
                                if J.gap('t', tk, kk, ob) < 0.09:
                                    n += 1
                            c = (e[3], n, e[2] + octi((q['x'], q['y']), e[:2]))
                        if best is None or c < best:
                            best = c
                    nv += best[0]
                    xs += best[1]
                    dist += best[2]
                rows.append((nv, xs, round(dist, 3), -round(hg, 4), round(cu, 4), round(web, 4), round(bg[0], 4), x, y, rot))
        rows.sort()
        ch = [r for r in rows if abs(r[7] - c0[0]) < 2e-3 and abs(r[8] - c0[1]) < 2e-3 and r[9] == rot0]
        fmt = lambda r: 'vias %d blocked %d route %.2f hand %.4f cu %.4f web %.4f body %.4f at (%.2f, %.2f) rot %d' % (r[:3] + (-r[3],) + r[4:])
        out.append('%s (%s / %s): %d feasible sites x rotations; CHOSEN %s; rank %s of %d' % (
            ref, ESC[ref]['1'][0], ESC[ref]['2'][0], len(rows), fmt(ch[0]) if ch else '(%.2f, %.2f) rot %d NOT FEASIBLE' % (c0[0], c0[1], rot0),
            rows.index(ch[0]) + 1 if ch else '-', len(rows)))
        seen = set()
        k = 0
        for r in rows:
            key = (round(r[7], 1), round(r[8], 1), r[9])
            if key in seen:
                continue
            seen.add(key)
            out.append('   #%-3d %s' % (k + 1, fmt(r)))
            k += 1
            if k >= 8:
                break
    txt = '\n'.join(out)
    print(txt)
    if len(sys.argv) > 3:
        open(sys.argv[3], 'w', newline='\n').write(txt + '\n')


if __name__ == '__main__':
    main()
