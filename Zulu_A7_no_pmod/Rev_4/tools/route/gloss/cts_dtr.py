"""CTS# / DTR# un-crossing at U2's east side (2026-11-27). Writes an emit_copper plan; read-only on the model.

    python tools/route/gloss/cts_dtr.py [--model tools/route/gloss/model_after.json] [--out tools/route/gloss/cts_dtr_plan.json]

UART_FT_CTS# leaves U2-41 (south) for its Top->L3 stack at (39.4, 15.3) north-east; UART_FT_DTR# leaves U2-43
(north) on Top for its through via at (37.3, 13.8) south-east, so on Top the two must cross and CTS# makes a V
around DTR#'s via. Fix: DTR#'s through via moves to a point P just off U2-43, DTR# runs Top pin->P, then Bottom
P->(38.725, 12.375) (its existing Bottom corner), and CTS# runs octilinear from its pin to its stack with at most one
intermediate corner. Every candidate (P on a 0.025 mm grid, both doglegs of each connector, CTS corner on a
0.05 mm grid) is checked with exact geometry against all other copper (gloss.Space: 0.09 mm, edge, pads), the via
also against hole-to-hole 0.24 mm and through-via-in-pad; the shortest total with the fewest bends wins.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import gloss as GL  # noqa: E402
import reroute as RR  # noqa: E402

CTS, DTR = 'UART_FT_CTS#', 'UART_FT_DTR#'
W = 0.0762


def pl_len(p):
    return sum(GL.seglen(a, b) for a, b in zip(p, p[1:]))


def bends(p, din=None):
    n, prev = 0, din
    for a, b in zip(p, p[1:]):
        d = GL.direction(a, b)
        if prev is not None and d != prev:
            if GL.inside_angle(prev, d) < 90:
                return None
            n += 1
        prev = d
    return n


def main_l3():
    """variant B: CTS# drops to L3 next to its pin (Top->L2->L3 stack at S) and runs on L3 to (39.4, 15.3), where
    its L3 route already continues; the old Top path and the old stack at (39.4, 15.3) go. DTR# stays as glossed."""
    argv = sys.argv[1:]
    model = argv[argv.index('--model') + 1] if '--model' in argv else os.path.join(HERE, 'model_after.json')
    out = argv[argv.index('--out') + 1] if '--out' in argv else os.path.join(HERE, 'cts_dtr_plan.json')
    M = json.load(open(model))
    for v in M['vias']:
        v['span'] = RR.span(v)
    rm_t = [t for t in M['tracks'] if t['net'] == CTS and t['layer'] == 'Top Layer' and
            35.0 <= min(t['x1'], t['x2']) and max(t['x1'], t['x2']) <= 39.41 and
            13.4 <= min(t['y1'], t['y2']) and max(t['y1'], t['y2']) <= 15.31]
    rm_v = [v for v in M['vias'] if v['net'] == CTS and abs(v['x'] - 39.4) < 1e-3 and abs(v['y'] - 15.3) < 1e-3]
    ids = {id(t) for t in rm_t} | {id(v) for v in rm_v}
    base = dict(M)
    base['tracks'] = [t for t in M['tracks'] if id(t) not in ids]
    base['vias'] = [v for v in M['vias'] if id(v) not in ids]
    sp = GL.Space(base)
    a, b = (35.2, 14.7), (39.4, 15.3)
    old_len = sum(GL.seglen((t['x1'], t['y1']), (t['x2'], t['y2'])) for t in rm_t)
    best = None
    for i in range(0, 61):
        for j in range(0, 61):
            S = (round(35.3 + 0.025 * i, 3), round(13.9 + 0.025 * j, 3))
            vs = [{'net': CTS, 'x': S[0], 'y': S[1], 'size': 0.30, 'hole': 0.15, 'from': 'Top Layer', 'to': 'L2-GND'},
                  {'net': CTS, 'x': S[0], 'y': S[1], 'size': 0.30, 'hole': 0.15, 'from': 'L2-GND', 'to': 'L3-SIG'}]
            for top in GL.connectors(a, S):
                bt = bends(top)
                if bt is None or not all(sp.seg_clear(CTS, 'Top Layer', W, p, q) for p, q in zip(top, top[1:])):
                    continue
                cands = list(GL.connectors(S, b))
                for gx in range(0, 41):
                    for gy in range(0, 33):
                        Wp = (round(S[0] + 0.1 * gx, 3), round(13.6 + 0.05 * gy, 3))
                        for c1 in GL.connectors(S, Wp):
                            for c2 in GL.connectors(Wp, b):
                                cands.append(c1 + c2[1:])
                for c in cands:
                    c = [c[0]] + [q for k, q in enumerate(c[1:], 1) if GL.seglen(c[k - 1], q) > 1e-6]
                    if len(c) < 2 or any(GL.seglen(p, q) < W for p, q in list(zip(c, c[1:]))[1:-1]):
                        continue
                    bc = bends(c)
                    if bc is None:
                        continue
                    cost = pl_len(top) + pl_len(c) + 0.15 * (bt + bc)
                    if best and cost >= best[0]:
                        continue
                    if all(sp.seg_clear(CTS, 'L3-SIG', W, p, q) for p, q in zip(c, c[1:])) and not RR.exact_ok(base, [], vs):
                        best = (cost, S, top, c, vs)
    if not best:
        print('NO SOLUTION (L3 variant)')
        return 1
    cost, S, top, c, vs = best
    print('CTS stack at', S, 'Top', top, 'L3', c, 'Top+L3 length %.2f (old Top %.2f)' % (pl_len(top) + pl_len(c), old_len))

    def tr(net, layer, poly):
        return [{'net': net, 'layer': layer, 'w': W, 'x1': round(p[0], 4), 'y1': round(p[1], 4), 'x2': round(q[0], 4),
                 'y2': round(q[1], 4)} for p, q in zip(poly, poly[1:])]
    plan = {'remove': rm_t, 'remove_vias': [{k: v[k] for k in ('net', 'x', 'y', 'size', 'hole')} for v in rm_v],
            'tracks': tr(CTS, 'Top Layer', top) + tr(CTS, 'L3-SIG', c), 'vias': vs}
    json.dump(plan, open(out, 'w'), indent=0)
    print('plan ->', out)
    return 0


def main():
    argv = sys.argv[1:]
    model = argv[argv.index('--model') + 1] if '--model' in argv else os.path.join(HERE, 'model_after.json')
    out = argv[argv.index('--out') + 1] if '--out' in argv else os.path.join(HERE, 'cts_dtr_plan.json')
    M = json.load(open(model))
    for v in M['vias']:
        v['span'] = RR.span(v)
    # the copper this fix replaces
    rm_t = [t for t in M['tracks'] if t['layer'] == 'Top Layer' and
            ((t['net'] == CTS and 35.0 <= min(t['x1'], t['x2']) and max(t['x1'], t['x2']) <= 39.41 and
              13.4 <= min(t['y1'], t['y2']) and max(t['y1'], t['y2']) <= 15.31) or
             (t['net'] == DTR and 35.0 <= min(t['x1'], t['x2']) and max(t['x1'], t['x2']) <= 37.31 and
              13.79 <= min(t['y1'], t['y2']) and max(t['y1'], t['y2']) <= 15.71))]
    rm_t += [t for t in M['tracks'] if t['net'] == DTR and t['layer'] == 'Bottom Layer' and
             abs(t['x1'] - 37.3) < 1e-3 and abs(t['y1'] - 13.8) < 1e-3]
    rm_v = [v for v in M['vias'] if v['net'] == DTR and abs(v['x'] - 37.3) < 1e-3 and abs(v['y'] - 13.8) < 1e-3]
    print('replacing %d tracks, %d via' % (len(rm_t), len(rm_v)))
    for t in rm_t:
        print('   ', t['net'], t['layer'], (t['x1'], t['y1']), (t['x2'], t['y2']))
    ids = {id(t) for t in rm_t} | {id(v) for v in rm_v}
    base = dict(M)
    base['tracks'] = [t for t in M['tracks'] if id(t) not in ids]
    base['vias'] = [v for v in M['vias'] if id(v) not in ids]
    sp = GL.Space(base)
    cts_a, cts_b = (35.2, 14.7), (39.4, 15.3)
    dtr_a, dtr_bot = (35.2, 15.7), (38.725, 12.375)
    best = None
    thr = []                                  # through via 0.35/0.20 at P
    for i in range(0, 81):
        for j in range(0, 121):
            P = (round(35.3 + 0.025 * i, 3), round(13.5 + 0.025 * j, 3))
            v = {'net': DTR, 'x': P[0], 'y': P[1], 'size': 0.35, 'hole': 0.20, 'span': list(GL.STACK)}
            if RR.exact_ok(base, [], [v]):
                continue
            # no through via in any pad (Top or Bottom)
            if any(p['drill'] == 0 and abs(P[0] - p['x']) <= p['w'] / 2 + 0.175 and abs(P[1] - p['y']) <= p['h'] / 2 + 0.175
                   for p in base['pads']):
                continue
            thr.append(P)
    print('through-via sites clear: %d' % len(thr))
    for P in thr:
        for top in GL.connectors(dtr_a, P):
            if not all(sp.seg_clear(DTR, 'Top Layer', W, a, b) for a, b in zip(top, top[1:])):
                continue
            bt = bends(top)
            if bt is None:
                continue
            for bot in GL.connectors(P, dtr_bot):
                if not all(sp.seg_clear(DTR, 'Bottom Layer', W, a, b) for a, b in zip(bot, bot[1:])):
                    continue
                bb = bends(bot)
                if bb is None:
                    continue
                # DTR copper now blocks CTS: add it to a copy of the space
                sp2 = GL.Space(base)
                for a, b in zip(top, top[1:]):
                    sp2.add_track({'net': DTR, 'layer': 'Top Layer', 'w': W, 'x1': a[0], 'y1': a[1], 'x2': b[0], 'y2': b[1]})
                r = 0.175
                sp2.add('Top Layer', 'v', {'net': DTR, 'x': P[0], 'y': P[1], 'size': 0.35}, P[0] - r, P[1] - r, P[0] + r, P[1] + r)
                cands = [[cts_a, *c[1:]] for c in GL.connectors(cts_a, cts_b)]
                for gx in range(0, 85):
                    for gy in range(0, 41):
                        Wp = (round(35.3 + 0.05 * gx, 3), round(13.5 + 0.05 * gy, 3))
                        for c1 in GL.connectors(cts_a, Wp):
                            for c2 in GL.connectors(Wp, cts_b):
                                cands.append(c1 + c2[1:])
                for c in cands:
                    c = [c[0]] + [q for k, q in enumerate(c[1:], 1) if GL.seglen(c[k - 1], q) > 1e-6]
                    if any(GL.seglen(a, b) < W for a, b in list(zip(c, c[1:]))[1:-1]):
                        continue
                    bc = bends(c)
                    if bc is None:
                        continue
                    cost = pl_len(c) + pl_len(top) + pl_len(bot) + 0.15 * (bc + bt + bb)
                    if best and cost >= best[0]:
                        continue
                    if all(sp2.seg_clear(CTS, 'Top Layer', W, a, b) for a, b in zip(c, c[1:])):
                        best = (cost, P, top, bot, c)
        if best:
            pass
    if not best:
        print('NO SOLUTION')
        return 1
    cost, P, top, bot, c = best
    print('DTR via at', P, 'Top', top, 'Bottom', bot)
    print('CTS', c, 'length %.2f (was %.2f)' % (pl_len(c), sum(GL.seglen((t['x1'], t['y1']), (t['x2'], t['y2']))
                                                             for t in rm_t if t['net'] == CTS)))

    def tr(net, layer, poly):
        return [{'net': net, 'layer': layer, 'w': W, 'x1': round(a[0], 4), 'y1': round(a[1], 4), 'x2': round(b[0], 4),
                 'y2': round(b[1], 4)} for a, b in zip(poly, poly[1:])]
    plan = {'remove': rm_t, 'remove_vias': [{k: v[k] for k in ('net', 'x', 'y', 'size', 'hole')} for v in rm_v],
            'tracks': tr(DTR, 'Top Layer', top) + tr(DTR, 'Bottom Layer', bot) + tr(CTS, 'Top Layer', c),
            'vias': [{'net': DTR, 'x': P[0], 'y': P[1], 'size': 0.35, 'hole': 0.20, 'from': 'Top Layer',
                      'to': 'Bottom Layer'}]}
    json.dump(plan, open(out, 'w'), indent=0)
    print('plan ->', out)


if __name__ == '__main__':
    sys.exit(main_l3() if '--l3' in sys.argv else main())
