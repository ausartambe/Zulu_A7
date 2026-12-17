"""study_escape.py <ball>[+<ball2>] <scenario T|P|J> [site] [d] -- can a track from this U1 ball reach X5 pin 3 / 4?  Read-only.
  T  today's copper minus what the placement itself makes illegal (J1 + d, X5, R26 moved) and minus the ball's own net
  P  T minus all PMOD-x copper (J1 side of the series resistors)         J  P minus all JA-x copper (FPGA side) too
FT-PWREN# and UART_FT_DTR# copper is gone in every scenario.  First a no-rip A* over Top / L3 / L4 / Bottom with every via type
(router5, raster 0.025, infl 0.012, slack 0); if it fails, the path that crosses the least movable copper and the nets it hits.
With ball+ball2 the second net (to X5's other pin) is routed around the committed first one: channel capacity for a pair.
SDRAM, USB, GND, VCC*, VU, XADC (AIN*, ANALOG*) copper is never movable.  Writes JSON to scratch."""
import json
import os
import sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'harness'))
sys.path.insert(0, HERE)
import numpy as np  # noqa: E402
import r5lib as L  # noqa: E402
import place_rev5 as PL  # noqa: E402
import router5 as R  # noqa: E402
R.INFL, R.MARGIN = 0.012, 0.0
FIX = ('I2C-', 'GND', 'VCC', 'VU', 'USB', 'AIN', 'ANALOG', 'VBAT', 'VREF')


def main():
    ball, scen = sys.argv[1:3]
    ball, _, ball2 = ball.partition('+')
    site = sys.argv[3] if len(sys.argv) > 3 else 'SE_E_0.40'
    d = float(sys.argv[4]) if len(sys.argv) > 4 else 2.54
    base = L.load_base()
    old = next(p['net'] for p in base['pads'] if p['ref'] == 'U1' and p['pad'] == ball)
    old2 = next((p['net'] for p in base['pads'] if p['ref'] == 'U1' and p['pad'] == ball2), '?')
    spec = {'j1_d': d, 'x5': site, 'parts': {'R26': {'x': 61.1, 'y': 20.9}}, 'drop_nets': ['FT-PWREN#', 'UART_FT_DTR#'],
            'pin_map': {ball: 'I2C-T'}, 'x5_nets': {'3': 'I2C-T', '4': 'I2C-T'}}
    if ball2:
        spec['pin_map'][ball2] = 'I2C-U'
        spec['x5_nets'] = {'3': 'I2C-T', '4': 'I2C-U'}
    b = L.build(spec)
    B = b['base_moved']
    b0 = {(p['ref'], p['pad']): p for p in base['pads']}
    chg = [p for p in B['pads'] if L.JL.pk(p) != (L.JL.pk(b0[(p['ref'], p['pad'])]) if (p['ref'], p['pad']) in b0 else None)]
    rt, rv = PL.min_rip(B, chg)
    it, iv = {id(t) for t in rt}, {id(v) for v in rv}
    gone = lambda n: n in (old, old2, 'FT-PWREN#', 'UART_FT_DTR#') or (scen in 'PJ' and n.startswith('PMOD-')) or (  # noqa: E731
        scen == 'J' and n.startswith('JA'))
    T = [t for t in B['tracks'] if id(t) not in it and not gone(t['net'])]
    V = [v for v in B['vias'] if id(v) not in iv and not gone(v['net'])]
    net0 = 'I2C-T'
    src_p = next(p for p in B['pads'] if p['ref'] == 'U1' and p['pad'] == ball)
    win_mm = (44.0, 0.0, L.W, 17.0)

    def run(tracks, vias, seeds_t=None, seeds_v=None, net=net0):
        M = {'board': B['board'], 'planes': B['planes'], 'pads': B['pads'], 'tracks': tracks, 'vias': vias}
        bd = R.Board(M)
        for o in (seeds_t or []) + (seeds_v or []):
            bd.nid.setdefault(o['net'], len(bd.nid) + 1)
        bd.net_by_nid = {i: n for n, i in bd.nid.items()}
        rr = R.Router(bd, 6000000)
        if seeds_t is not None:
            rr.out_t = list(seeds_t)
            rr.out_v = [dict(v, **{'from': v['span'][0], 'to': v['span'][-1]}) for v in seeds_v]
            rr.rip(set())
            rr.soft = 0.5
        win = (int(win_mm[1] / R.G), min(bd.H, int(win_mm[3] / R.G) + 1), int(win_mm[0] / R.G), min(bd.W, int(win_mm[2] / R.G) + 1))
        ids = [i for i, p in enumerate(B['pads']) if p['net'] == net]
        s = [i for i in ids if B['pads'][i]['ref'] == 'U1']
        t = [i for i in ids if B['pads'][i]['ref'] == 'X5']
        e = {'tracks': [], 'vias': []}
        res = rr.route(net, R.island_mask(bd, M, dict(e, pads=s), win), R.island_mask(bd, M, dict(e, pads=t), win), win, base=seeds_t is not None)
        return rr, res

    def describe(path):
        out, cur = [], [path[0]]
        for a, q in zip(path, path[1:]):
            if q[3]:
                out.append((cur[0][0], cur))
                out.append((q[3], [q]))
                cur = [q]
            else:
                cur.append(q)
        out.append((cur[0][0], cur))
        tx, ln = [], 0.0
        for l, c in out:
            if l in R.VIAS:
                tx.append('%s(%.2f,%.2f)' % (l, c[0][1], c[0][2]))
                continue
            pts = [(c[0][1], c[0][2])]
            for q in range(1, len(c) - 1):
                (ax, ay), (bx, by), (cx, cy) = pts[-1], c[q][1:3], c[q + 1][1:3]
                if abs((bx - ax) * (cy - by) - (by - ay) * (cx - bx)) > 1e-6:
                    pts.append((bx, by))
            if len(c) > 1:
                pts.append((c[-1][1], c[-1][2]))
            ln += sum(float(np.hypot(p[0] - q[0], p[1] - q[1])) for p, q in zip(pts, pts[1:]))
            tx.append('%s %s' % (l.split()[0], ' '.join('%.2f,%.2f' % p for p in pts[:1] + pts[1:-1:max(1, len(pts) // 8)] + pts[-1:])))
        return ' > '.join(tx), round(ln, 1)
    o = {'ball': ball, 'old_net': old, 'scenario': scen, 'site': site, 'd': d}
    o['ball2'], o['old2'] = ball2, old2
    net = net0
    rr, r = run(T, V)
    if r and ball2:
        o['first'], o['len1'] = describe(r[0])
        rr.out_t, rr.out_v = [], []
        rr.commit(net, *r)
        T = T + rr.out_t
        V = V + [dict(v, span=L.JL.span(v)) for v in rr.out_v]
        net = 'I2C-U'
        rr, r = run(T, V, net=net)
    if r:
        o['free'], o['len'] = describe(r[0])
    else:
        o['free'] = None
        o['why'] = rr.why
        mov = lambda n: not n.startswith(FIX) and n not in R.SDRAM  # noqa: E731
        rr, r = run([t for t in T if not mov(t['net'])], [v for v in V if not mov(v['net'])], [t for t in T if mov(t['net'])],
                    [v for v in V if mov(v['net'])], net=net)
        if r:
            o['least_rip'], o['len'] = describe(r[0])
            o['blockers'] = sorted(rr.blockers(net, r[0], tight=True))
        else:
            o['least_rip'], o['why2'] = None, rr.why
    os.makedirs(L.SCRATCH + '/esc', exist_ok=True)
    json.dump(o, open(L.SCRATCH + '/esc/%s_%s_%s_%.2f.json' % (sys.argv[1], scen, site, d), 'w'), indent=1)
    print(json.dumps(o), flush=True)


main()
