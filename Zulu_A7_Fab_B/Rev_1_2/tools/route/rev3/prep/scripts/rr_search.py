"""Where do Bottom R84 (LED2 | N$LD2A, the LD2 resistor) and R86 (GND | N$BTN, the button pull-down) go, now that
the moved X1-MH1 (PTH land 1.45 at (30.52, 21.2585)) sits on both?  READ-ONLY search.

    python -B tools/route/rev3/prep/scripts/rr_search.py          -> prep/rr_search.json  (~8 min, one process)
    python -B tools/route/rev3/prep/scripts/rr_search.py --pick-only   re-pick from the saved ranking

Base: prep.compute() with every other Rev 3 move applied and its rip done, R84 / R86 lifted off the board and the
copper that fed their OLD lands removed (rule F). Every centre on a 0.05 mm grid in x 28.5..37.5, y 18.0..24.6 and
every rotation 0/90/180/270 is tried for each part.
Legal (hard):  pads >= 0.40 from the edge; pad copper >= 0.09 from every other Bottom pad and >= 0.10 from every
               plated through-hole land (solder must not wick into a barrel); R0402 body (1.00 x 0.50 nominal,
               1.05 x 0.55 max) >= 0.254 from every other Bottom body (Component Clearance; 0.05 to the X2 housings,
               which are modelled as the Rev 3 runs 1-9 / 10-20 / 21-29 / 30-40), max bodies not overlapping, and
               body-to-pad >= 0.10 both ways (tools/body_check.py); R84 / R86 legal against each other.
Cost (soft):   copper the new pads would rip (rule C on the after-rip board), weighted per net: dead copper 0,
               GND 2, plain signals 3, power 8, SDRAM 15, CLK-12M-FT 25 (keep the 12 MHz clock intact), USB 100;
               plus a routing proxy per pad: planar mm from the pad to the nearest copper of the island it must
               join (LED2 -> the U1-M19 island, N$LD2A -> the LD2-A island, N$BTN -> the BTN island AND the R85-1
               island, GND -> the nearest Bottom GND copper tied to the plane, or a new via: 0.6 mm), +0.5 mm when
               that copper is not on Bottom (a layer change).
Old feeder copper of R84 / R86 (rule F) counts as part of its island when the candidate pad lands on it (prep
keeps such feeders), so spots that re-use the old routing are not penalised.
Pick ('chosen'): the score is a proxy, so among the spots within 0.25 of the best the larger pad margin wins (up to
0.15 beyond the rule), then the lower score; 'winner' is the plain best-score legal pair, kept for reference.
Also evaluates the named options (the investigation's spots, the Rev 1 spots) with the same cost, and writes the
ranked lists, the winner and the exact rip each option causes.
"""
import copy
import json
import math
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import prep as P  # noqa: E402

C, R, PS = P.C, P.R, P.PS
TOOLS = P.TOOLS
sys.path.insert(0, TOOLS)
import body_check as BC  # noqa: E402

PARTS = {'R84': ('LED2', 'N$LD2A'), 'R86': ('GND', 'N$BTN')}
BOX = (28.5, 18.0, 37.5, 24.6)
STEP = 0.05
ROTS = (0.0, 90.0, 180.0, 270.0)
BODY_NOM, BODY_MAX = (1.00, 0.50), (1.05, 0.55)
COMP_CLR, COMP_CLR_X2, BODY_PAD = 0.254, 0.05, 0.10
PAD_CLR, PTH_CLR = 0.09, 0.10
NEW_VIA_MM = 0.6
LAYER_HOP = 0.5
NAMED = {
    'investigation (R84 rot 0 / R86 rot 90)': ((32.10, 20.20, 0.0), (31.60, 22.80, 90.0)),
    'investigation spots, R84 rot 180 / R86 rot 270': ((32.10, 20.20, 180.0), (31.60, 22.80, 270.0)),
    'Rev 1 spots (+1.70, -0.60), rot 0': ((32.55, 20.2499, 0.0), (32.55, 21.4498, 0.0)),
}


def weight(net, dead):
    if dead:
        return 0
    if net in ('USB_D_P', 'USB_D_N'):
        return 100
    if net == 'CLK-12M-FT':
        return 25
    if net in R.SDRAM:
        return 15
    if net in ('VU', 'USB5V0', 'VBATT', 'VCC3V3', 'VCC1V8', 'VCC1V0', 'VCCADC'):
        return 8
    if net == 'GND':
        return 2
    return 3


def x2_runs(pads):
    """X2 bottom housings by pad runs (a step > 1.5 x 2.54 starts a new strip), as generate_jlcpcb_assembly.x2_pin_runs"""
    rows = defaultdict(list)
    for p in pads:
        if p['ref'] == 'X2':
            rows[round(p['y'], 2)].append(p)
    out = []
    for y, ps in rows.items():
        ps.sort(key=lambda p: p['x'])
        run = [ps[0]]
        for p in ps[1:]:
            if p['x'] - run[-1]['x'] > 1.5 * 2.54:
                out.append(run)
                run = [p]
            else:
                run.append(p)
        out.append(run)
    boxes = []
    for r in out:
        xs = [p['x'] for p in r]
        nums = sorted(int(p['pad']) for p in r)
        boxes.append(('X2[%d-%d]' % (nums[0], nums[-1]), (min(xs) - 1.27, r[0]['y'] - 1.27, max(xs) + 1.27, r[0]['y'] + 1.27)))
    return boxes


def bottom_world(M, D):
    """other Bottom bodies (nominal, max) and Bottom-reaching pads of the moved board, R84 / R86 excluded"""
    MM = dict(M)
    MM['pads'] = [p for p in M['pads'] if p['ref'] not in ('X2', 'R84', 'R86', 'KO')]
    parts = BC.build(MM, D)['Bottom']
    bodies = []
    for ref, v in parts.items():
        for b, bt in zip(v['body'], v['bodyt']):
            bodies.append((ref, b, bt))
    for name, b in x2_runs(M['pads']):
        bodies.append((name, b, b))
    pads = [p for p in M['pads'] if p['ref'] not in ('R84', 'R86', 'KO') and 'Bottom Layer' in P.pad_layers(p)]
    return bodies, pads


def body_box(x, y, rot, size):
    L, Wd = size
    if round(rot) % 180 == 90:
        L, Wd = Wd, L
    return (x - L / 2, y - Wd / 2, x + L / 2, y + Wd / 2)


def legal(pads, cx, cy, rot, bodies, wpads):
    """-> (ok, worst margins dict)"""
    m = {}
    e = min(P.edge_gap_box(*P.pbox(p)) for p in pads)
    m['edge'] = e
    if e < P.EDGE_MIN - 1e-4:
        return False, m
    bn, bt = body_box(cx, cy, rot, BODY_NOM), body_box(cx, cy, rot, BODY_MAX)
    g_pad = 9.0
    for q in wpads:
        if abs(q['x'] - cx) > 2.5 or abs(q['y'] - cy) > 2.5:
            continue
        need = PTH_CLR if q['drill'] else PAD_CLR
        for p in pads:
            g = P.gap_pad_pad(p, q)
            g_pad = min(g_pad, g - need)
            if g < need - 1e-4:
                m['pad'] = round(g, 4)
                return False, m
        g = BC.gap(bn, P.pbox(q))
        if g < BODY_PAD - 1e-4:
            m['body_pad'] = round(g, 4)
            return False, m
    m['pad_margin'] = round(g_pad, 4)
    g_body = 9.0
    for ref, b, bmax in bodies:
        need = COMP_CLR_X2 if ref.startswith('X2[') else COMP_CLR
        g = BC.gap(bn, b)
        g_body = min(g_body, g - need)
        if g < need - 1e-4 or BC.gap(bt, bmax) < 0:
            m['body'] = round(g, 4)
            return False, m
        for p in pads:
            if BC.gap(b, P.pbox(p)) < BODY_PAD - 1e-4:
                m['pad_body'] = ref
                return False, m
    m['body_margin'] = round(g_body, 4)
    return True, m


class World:
    def __init__(self):
        base = P.load_base()
        B = P.load_board_read()
        self.comps = B['components']
        self.base = base
        res = P.compute(base, self.comps, parked=('R84', 'R86'))
        A = res['after']
        old = [p for p in base['pads'] if p['ref'] in ('R84', 'R86')]
        T, V = A['tracks'], A['vias']
        gT, gV = P.grid_index(T, P.tbox), P.grid_index(V, P.vbox)
        rip = P.Rip(T, V)
        for o in old:
            P.feeders_of_pad(o, None, T, V, gT, gV, rip, [])
        self.feeder_rip = rip
        A1 = dict(A)
        A1['tracks'] = [t for i, t in enumerate(T) if i not in rip.rt]
        A1['vias'] = [v for i, v in enumerate(V) if i not in rip.rv]
        for v in A1['vias']:
            v['span'] = list(v['span'])
        self.A = A1
        self.res = res
        # dead = copper in no island that holds a pad or reaches its pour (orphans; prune_stubs.analyse would also
        # find antennae on live islands, at 140 s a call; those are weighted as live here, the conservative side)
        isl = C.islands(A1)
        live_t = {i for gs in isl.values() for g in gs for i in g['tracks']}
        live_v = {i for gs in isl.values() for g in gs for i in g['vias']}
        self.dead_t = {P.tdesc(t) for i, t in enumerate(A1['tracks']) if i not in live_t}
        self.dead_v = {P.vdesc(v) for i, v in enumerate(A1['vias']) if i not in live_v}
        self.gT, self.gV = P.grid_index(A1['tracks'], P.tbox), P.grid_index(A1['vias'], P.vbox)
        D = json.load(open(os.path.join(TOOLS, 'route', 'release_gate', 'comps.json')))
        self.D = D
        self.bodies, self.wpads = bottom_world(A1, D)
        self.targets = self.find_targets()
        # the old feeders (rule F) stay when the new pad lands on them (prep.feeders_of_pad keeps copper that still
        # reaches a new land of its net): a candidate touching a feeder joins the island that feeder hangs from
        self.feeders = []
        for i in rip.rt:
            f = T[i]
            ends = [(f['x1'], f['y1']), (f['x2'], f['y2'])]
            for k, objs in enumerate(self.targets.get(f['net'], [])):
                hit = False
                for kind, o, layers in objs:
                    if f['layer'] not in layers:
                        continue
                    for (ex, ey) in ends:
                        if kind == 'track' and C.seg_dist(o['x1'], o['y1'], o['x2'], o['y2'], ex, ey) <= 1e-4:
                            hit = True
                        elif kind == 'via' and math.hypot(o['x'] - ex, o['y'] - ey) <= o['size'] / 2:
                            hit = True
                        elif kind == 'pad' and C.pad_point(o, ex, ey) <= 1e-4:
                            hit = True
                if hit:
                    self.feeders.append((f, k))

    def find_targets(self):
        A = self.A
        isl = C.islands(A)
        pads = A['pads']

        def pts(g, layer_ok=None):
            out = []
            for i in g['pads']:
                p = pads[i]
                out.append(('pad', p, set(P.pad_layers(p))))
            for i in g['tracks']:
                t = A['tracks'][i]
                out.append(('track', t, {t['layer']}))
            for i in g['vias']:
                v = A['vias'][i]
                out.append(('via', v, set(v['span'])))
            return out

        def island_with(net, ref, pad):
            for g in isl.get(net, []):
                if any(pads[i]['ref'] == ref and pads[i]['pad'] == pad for i in g['pads']):
                    return g
            return None
        tg = {}
        tg['LED2'] = [pts(island_with('LED2', 'U1', 'M19'))]
        tg['N$LD2A'] = [pts(island_with('N$LD2A', 'LD2', 'A'))]
        gb, gr = island_with('N$BTN', 'BTN', '3'), island_with('N$BTN', 'R85', '1')
        tg['N$BTN'] = [pts(gb)] if gb is gr else [pts(gb), pts(gr)]
        plane = [g for g in isl.get('GND', []) if g['plane']][0]
        tg['GND'] = [[o for o in pts(plane) if 'Bottom Layer' in o[2]]]
        self.island_desc = {n: [len(x) for x in v] for n, v in tg.items()}
        return tg

    def route_cost(self, p):
        """planar distance from pad p to each target island (+ hop when the nearest copper is not on Bottom)"""
        tot, parts = 0.0, []
        for k, objs in enumerate(self.targets[p['net']]):
            if any(f['net'] == p['net'] and kk == k and f['layer'] in P.pad_layers(p)
                   and C.pad_seg(p, P.tseg(f)) <= f['w'] / 2 + 1e-4 for f, kk in self.feeders):
                parts.append(0.0)               # lands on a kept feeder of that island
                continue
            best, hop = 99.0, 0.0
            for kind, o, layers in objs:
                if kind == 'pad':
                    if abs(o['x'] - p['x']) > 8 or abs(o['y'] - p['y']) > 8:
                        d = math.hypot(o['x'] - p['x'], o['y'] - p['y'])
                    else:
                        d = max(0.0, P.gap_pad_pad(p, o))
                elif kind == 'track':
                    d = max(0.0, P.gap_pad_track(p, o))
                else:
                    d = max(0.0, P.gap_pad_via(p, o))
                h = 0.0 if 'Bottom Layer' in layers else LAYER_HOP
                if d + h < best + hop:
                    best, hop = d, h
            c = best + hop
            if p['net'] == 'GND':
                c = min(c, NEW_VIA_MM)
            tot += c
            parts.append(round(c, 3))
        return tot, parts

    def rip_cost(self, pads):
        A = self.A
        rip = P.Rip(A['tracks'], A['vias'])
        for p in pads:
            P.conflicts_of_pad(p, A['tracks'], A['vias'], self.gT, self.gV, rip)
        cost, items = 0.0, []
        for i in rip.rt:
            t = A['tracks'][i]
            dead = P.tdesc(t) in self.dead_t
            cost += weight(t['net'], dead)
            items.append(('track', P.tdesc(t), dead))
        for i in rip.rv:
            v = A['vias'][i]
            dead = P.vdesc(v) in self.dead_v
            cost += weight(v['net'], dead)
            items.append(('via', P.vdesc(v), dead))
        return cost, items, rip

    def evaluate(self, ref, x, y, rot, full=False):
        pads = [n for _, n in P.place_pads(self.base, self.comps, ref, (x, y, rot))]
        ok, m = legal(pads, x, y, rot, self.bodies, self.wpads)
        if not ok and not full:
            return None
        rc, ritems, _ = self.rip_cost(pads)
        route, parts = 0.0, {}
        for p in pads:
            c, pp = self.route_cost(p)
            route += c
            parts['%s-%s %s' % (ref, p['pad'], p['net'])] = pp
        return {'ref': ref, 'x': round(x, 4), 'y': round(y, 4), 'rot': rot, 'legal': ok, 'margins': m,
                'rip_cost': rc, 'route_mm': round(route, 3), 'score': round(rc + route, 3), 'route_parts': parts,
                'rip': [list(i) for i in ritems],
                'pads': [{'pad': p['pad'], 'net': p['net'], 'x': p['x'], 'y': p['y'], 'w': p['w'], 'h': p['h']} for p in pads]}


def pair_ok(a, b):
    pa = [dict(q, ref=a['ref'], layers=['Bottom Layer'], shape='rect', drill=0.0) for q in a['pads']]
    pb = [dict(q, ref=b['ref'], layers=['Bottom Layer'], shape='rect', drill=0.0) for q in b['pads']]
    if min(P.gap_pad_pad(p, q) for p in pa for q in pb) < PAD_CLR - 1e-4:
        return False
    ba, bb = body_box(a['x'], a['y'], a['rot'], BODY_NOM), body_box(b['x'], b['y'], b['rot'], BODY_NOM)
    if BC.gap(ba, bb) < COMP_CLR - 1e-4:
        return False
    if any(BC.gap(ba, P.pbox(q)) < BODY_PAD - 1e-4 for q in pb) or any(BC.gap(bb, P.pbox(q)) < BODY_PAD - 1e-4 for q in pa):
        return False
    return True


PICK_WINDOW = 0.25        # mm of routing proxy: inside it the proxy is noise, the assembly margin decides
PICK_CAP = 0.15           # pad margin (beyond the 0.09 / 0.10 rule) worth buying; above it the lower score wins


def pick(out):
    """the chosen pair: per part, the spots within PICK_WINDOW of the best score; the largest pad margin (capped at
    PICK_CAP), then the lowest score, then the largest margin; the pair must be legal together"""
    ch = {}
    for ref in ('R84', 'R86'):
        top = out['parts'][ref]['top']
        b = top[0]['score']
        c = [r for r in top if r['score'] <= b + PICK_WINDOW + 1e-9]
        c.sort(key=lambda r: (-min(r['margins']['pad_margin'], PICK_CAP), r['score'], -r['margins']['pad_margin']))
        ch[ref] = c
    for a in ch['R84']:
        for b in ch['R86']:
            if pair_ok(a, b):
                out['chosen'] = {'rule': pick.__doc__, 'R84': a, 'R86': b}
                print('CHOSEN R84 (%.2f, %.2f) rot %d  pad margin %.4f  score %.3f | R86 (%.2f, %.2f) rot %d  pad margin %.4f'
                      '  score %.3f' % (a['x'], a['y'], a['rot'], a['margins']['pad_margin'], a['score'], b['x'], b['y'],
                                        b['rot'], b['margins']['pad_margin'], b['score']))
                return out
    raise SystemExit('no legal pair inside the pick window')


def main():
    if '--pick-only' in sys.argv:
        p = os.path.join(P.PREP, 'rr_search.json')
        out = pick(json.load(open(p)))
        json.dump(out, open(p, 'w', newline='\n'), indent=1)
        return
    Wd = World()
    print('targets (objects per island):', Wd.island_desc)
    print('feeders that join an island when a new pad lands on them:', [(P.tdesc(f), k) for f, k in Wd.feeders])
    out = {'_note': __doc__.split('\n\n')[0], 'targets': Wd.island_desc, 'feeders_removed': {
        'tracks': [P.tdesc(Wd.feeder_rip.T[i]) for i in Wd.feeder_rip.rt],
        'vias': [P.vdesc(Wd.feeder_rip.V[i]) for i in Wd.feeder_rip.rv]},
        'feeders_reusable': [[P.tdesc(f), k] for f, k in Wd.feeders], 'parts': {}, 'named': {}}
    ranked = {}
    nx = int(round((BOX[2] - BOX[0]) / STEP))
    ny = int(round((BOX[3] - BOX[1]) / STEP))
    for ref in PARTS:
        res = []
        for rot in ROTS:
            for ix in range(nx + 1):
                for iy in range(ny + 1):
                    x, y = round(BOX[0] + ix * STEP, 4), round(BOX[1] + iy * STEP, 4)
                    r = Wd.evaluate(ref, x, y, rot)
                    if r:
                        res.append(r)
        res.sort(key=lambda r: (r['score'], r['rip_cost']))
        ranked[ref] = res
        print('%s: %d legal spots' % (ref, len(res)))
        for r in res[:12]:
            print('   (%.2f, %.2f) rot %3d  score %6.2f  rip %5.1f  route %.2f %s  margins %s' % (
                r['x'], r['y'], r['rot'], r['score'], r['rip_cost'], r['route_mm'], r['route_parts'], r['margins']))
        out['parts'][ref] = {'legal_spots': len(res), 'top': res[:40]}
    best = None
    for a in ranked['R84'][:150]:
        for b in ranked['R86'][:150]:
            if best and a['score'] + b['score'] >= best[0]:
                continue
            if pair_ok(a, b):
                best = (a['score'] + b['score'], a, b)
    out['winner'] = {'score': round(best[0], 3), 'R84': best[1], 'R86': best[2]}
    print('WINNER R84 (%.2f, %.2f) rot %d  R86 (%.2f, %.2f) rot %d  score %.2f' % (
        best[1]['x'], best[1]['y'], best[1]['rot'], best[2]['x'], best[2]['y'], best[2]['rot'], best[0]))
    for name, (a, b) in NAMED.items():
        ea, eb = Wd.evaluate('R84', *a, full=True), Wd.evaluate('R86', *b, full=True)
        out['named'][name] = {'R84': ea, 'R86': eb, 'pair_legal': pair_ok(ea, eb),
                              'score': round(ea['score'] + eb['score'], 3)}
        print('%-50s legal %s/%s pair %s score %.2f (R84 rip %.1f route %.2f | R86 rip %.1f route %.2f)' % (
            name, ea['legal'], eb['legal'], out['named'][name]['pair_legal'], ea['score'] + eb['score'],
            ea['rip_cost'], ea['route_mm'], eb['rip_cost'], eb['route_mm']))
        for x in (ea, eb):
            if not x['legal']:
                print('      %s illegal: %s' % (x['ref'], x['margins']))
            for it in x['rip']:
                print('      %s rips %s %s%s' % (x['ref'], it[0], it[1], ' (dead)' if it[2] else ''))
    pick(out)
    json.dump(out, open(os.path.join(P.PREP, 'rr_search.json'), 'w', newline='\n'), indent=1)


if __name__ == '__main__':
    main()
