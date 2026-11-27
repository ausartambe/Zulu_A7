"""Via-reduction re-route (2026-11-27, Rev 4 clean-up). Greedy, one net at a time, every step verified.

    python tools/route/gloss/reroute.py --model tools/route/gloss/model_after.json --out-model M2.json
                                        --plan-out tools/route/gloss/reroute_plan.json [--nets A,B] [--worst N]
                                        [--via-scale 6] [--pops 400000]

Why: router.py priced a microvia stack at 0.8 mm of track and a through via at 1.5 mm, so it changed layer whenever
that saved a millimetre; its string pulling left any-angle segments. Here each candidate net is ripped (all its
tracks and vias; pads stay) and routed again by router.py's own A* (same rasters, rules, via types, hole-to-hole
and through-via-in-pad checks) with every VIA_COST multiplied by --via-scale, the cell path kept as is (no
any-angle pull), then made octilinear by gloss.rebuild. The new route is kept only if
  - it has FEWER via sites than the old one,
  - it is no longer than 1.05 x the old length + 0.5 mm,
  - the net is fully connected again (route_conn: no open connection on it),
  - every new track and via passes the exact clearance / edge / hole-to-hole check (route_check's rules).
Otherwise the old copper stays. The plan written is the net-level diff against the starting model:
{remove, remove_vias, tracks, vias} for emit_copper (vias as from/to objects).

Not re-routed: plane nets (GND, VCC3V3), power nets (wider tracks, current), the USB pair and the XADC pairs.
"""
import collections
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, TOOLS)
sys.path.insert(0, HERE)
import route_conn as C  # noqa: E402
import router as R  # noqa: E402
import gloss as GL  # noqa: E402

STACK = R.STACK
SKIP = {'GND', 'VCC3V3', 'VCC1V0', 'VCC1V8', 'VU', 'USB5V0', 'VBATT', 'FT-VCORE', 'USB_D_P', 'USB_D_N',
        'AIN15_P', 'AIN15_N', 'AIN16_P', 'AIN16_N'}


def span(v):
    return v['span'] if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def is_power(net, M):
    """any track of the net wider than the 3-mil signal width, or a PWR / SW style name"""
    if net in SKIP or net.startswith(('PWR', 'SW', 'VCC', 'VDD', 'LTC')):
        return True
    return any(t['w'] > 0.101 for t in M['tracks'] if t['net'] == net)


def sites(M, net):
    return {(round(v['x'], 3), round(v['y'], 3)) for v in M['vias'] if v['net'] == net}


def tlen(ts):
    return sum(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) for t in ts)


def exact_ok(Mbase, tracks, vias):
    """route_check's rules for new tracks/vias against everything in Mbase (other nets)"""
    sp = GL.Space(Mbase)
    for t in tracks:
        if not sp.seg_clear(t['net'], t['layer'], t['w'], (t['x1'], t['y1']), (t['x2'], t['y2'])):
            return 'track %s %s (%.3f,%.3f)-(%.3f,%.3f)' % (t['net'], t['layer'], t['x1'], t['y1'], t['x2'], t['y2'])
    allv = [dict(v, span=span(v)) for v in Mbase['vias']]
    for v in vias:
        sv = span(v)
        r = v['size'] / 2
        for l in sv:
            for iid in list(sp.grid[l].get((int(math.floor(v['x'] / GL.CELL)), int(math.floor(v['y'] / GL.CELL))), ())):
                pass
        # land vs other-net copper on every span layer
        for l in sv:
            x0, x1, y0, y1 = v['x'] - r - 0.3, v['x'] + r + 0.3, v['y'] - r - 0.3, v['y'] + r + 0.3
            seen = set()
            for cx in range(int(math.floor(x0 / GL.CELL)), int(math.floor(x1 / GL.CELL)) + 1):
                for cy in range(int(math.floor(y0 / GL.CELL)), int(math.floor(y1 / GL.CELL)) + 1):
                    for iid in sp.grid[l].get((cx, cy), ()):
                        if iid in seen:
                            continue
                        seen.add(iid)
                        _, kind, o, _bb = sp.items[iid]
                        onet = o.get('net') or ''
                        if onet == v['net']:
                            continue
                        if kind == 'p':
                            g = C.pad_point(o, v['x'], v['y']) - r
                        elif kind == 't':
                            g = C.seg_dist(o['x1'], o['y1'], o['x2'], o['y2'], v['x'], v['y']) - r - o['w'] / 2
                        else:
                            g = math.hypot(o['x'] - v['x'], o['y'] - v['y']) - r - o['size'] / 2
                        if g < max(R.clearance(v['net'], l), R.clearance(onet, l)) - 1e-4:
                            return 'via %s (%.3f,%.3f) on %s' % (v['net'], v['x'], v['y'], l)
        for o in allv:
            if not set(o['span']) & set(sv):
                continue
            d = math.hypot(o['x'] - v['x'], o['y'] - v['y'])
            if d > 1e-6 and d - o['hole'] / 2 - v['hole'] / 2 < R.HOLE_HOLE - 1e-4:
                return 'hole-hole via %s (%.3f,%.3f)' % (v['net'], v['x'], v['y'])
        for p in Mbase['pads']:
            if p['drill'] > 0 and p['net'] != v['net']:
                if math.hypot(p['x'] - v['x'], p['y'] - v['y']) - p['drill'] / 2 - v['hole'] / 2 < R.HOLE_HOLE - 1e-4:
                    return 'hole-hole pad %s-%s' % (p['ref'], p['pad'])
        if not sp.edge_ok(v['x'], v['y'], r):
            return 'edge via'
    # vias of this plan against each other (stacks at one point are exempt)
    for a in range(len(vias)):
        for b in range(a + 1, len(vias)):
            va, vb = vias[a], vias[b]
            if set(span(va)) & set(span(vb)):
                d = math.hypot(va['x'] - vb['x'], va['y'] - vb['y'])
                if d > 1e-6 and d - va['hole'] / 2 - vb['hole'] / 2 < R.HOLE_HOLE - 1e-4:
                    return 'hole-hole own vias %s' % va['net']
    return None


def route_one(M, net, pops):
    """rip `net`, route it again; returns (tracks, vias) or (None, why)"""
    # keep each pin's escape (net copper within KEEP mm of one of the net's pads): the router's fattened rasters
    # cannot always re-enter a BGA lane routed at the rule limit; only the middle of the route is replaced
    keep_r = float(os.environ.get('RR_KEEP', '1.5'))
    pp = [(p['x'], p['y']) for p in M['pads'] if p['net'] == net]

    def near(x, y):
        return any(math.hypot(x - a, y - b) <= keep_r for a, b in pp)
    Mr = dict(M)
    Mr['tracks'] = [t for t in M['tracks'] if t['net'] != net or (near(t['x1'], t['y1']) and near(t['x2'], t['y2']))]
    Mr['vias'] = [v for v in M['vias'] if v['net'] != net or near(v['x'], v['y'])]
    R.MARGIN = float(os.environ.get('RR_SLACK', '0'))   # every result is re-checked exactly, so no raster slack
    B = R.Board(Mr)
    Rt = R.Router(B, pops)
    Rt.hw = float(os.environ.get('RR_HW', '1.3'))        # weighted A*: bounded-suboptimal, much faster
    Rt.pull = lambda n, l, pts: Rt.merge(pts)         # keep the octilinear cell path

    def cur():
        Mx = dict(Mr)
        Mx['tracks'] = Mr['tracks'] + Rt.out_t
        Mx['vias'] = Mr['vias'] + [dict(v, span=span(v)) for v in Rt.out_v]
        return Mx
    for _ in range(40):
        Mx = cur()
        isl = C.islands(Mx).get(net, [])
        isl = [g for g in isl if g['pads']] if isl else []
        if len(isl) <= 1:
            # the net as it now stands: kept escapes + new copper, dead escape leftovers pruned
            import prune_stubs as PS
            _, _, lt, lv = PS.analyse(Mx)
            return [t for t in lt if t['net'] == net],                 [dict(v, **{'from': span(v)[0], 'to': span(v)[-1]}) for v in lv if v['net'] == net]
        main_g = isl[0]
        mb = R.bbox(Mx, main_g)
        rest = sorted(isl[1:], key=lambda g: math.hypot(R.bbox(Mx, g)[0] - mb[0], R.bbox(Mx, g)[1] - mb[1]))
        gi = rest[0]
        r = None
        for mg in (2.5, 6.25, 60.0):
            win = R.window(B, [mb, R.bbox(Mx, gi)], mg)
            r = Rt.route(net, R.island_mask(B, Mx, main_g, win), R.island_mask(B, Mx, gi, win), win)
            if r:
                break
        if not r:
            return None, Rt.why or 'nopath'
        path, endvia = r
        Rt.commit(net, path, endvia, pull=False)
    return None, 'too many islands'


def gloss_net(Mfull, net):
    """octilinear rebuild of the net's chains in Mfull (in place); returns the net's tracks"""
    space = GL.Space(Mfull)
    new_tracks = [t for t in Mfull['tracks'] if t['net'] != net]
    keep = []
    for n, layer, w, seq, pts in list(GL.chains(Mfull)):
        if n != net:
            continue
        skip = {space.track_ids[i] for i in seq}
        nb = GL.rebuild(space, net, layer, w, pts, skip) if GL.defects(pts, w) else None
        if nb is None:
            keep += [Mfull['tracks'][i] for i in seq]
            continue
        for i in seq:
            space.remove(space.track_ids.pop(i))
        for a, b in zip(nb, nb[1:]):
            t = {'net': net, 'layer': layer, 'w': w, 'x1': round(a[0], 4), 'y1': round(a[1], 4),
                 'x2': round(b[0], 4), 'y2': round(b[1], 4)}
            keep.append(t)
            space.add_track(t)
    # tracks of the net that were not part of any chain (T carriers) stay as they are
    chained = set()
    for n, layer, w, seq, pts in GL.chains(Mfull):
        if n == net:
            chained.update(seq)
    keep += [t for i, t in enumerate(Mfull['tracks']) if t['net'] == net and i not in chained]
    return keep


def main():
    argv = sys.argv[1:]

    def opt(name, default):
        return argv[argv.index(name) + 1] if name in argv else default
    model = opt('--model', os.path.join(HERE, 'model_after.json'))
    out_model = opt('--out-model', os.path.join(HERE, 'model_rerouted.json'))
    plan_out = opt('--plan-out', os.path.join(HERE, 'reroute_plan.json'))
    scale = float(opt('--via-scale', '6'))
    pops = int(opt('--pops', '400000'))
    for k in list(R.VIA_COST):
        R.VIA_COST[k] *= scale
    M0 = json.load(open(model))
    M = json.loads(json.dumps(M0))
    for v in M['vias']:
        v['span'] = span(v)
    pads = collections.Counter(p['net'] for p in M['pads'] if p['net'])
    if '--nets' in argv:
        nets = opt('--nets', '').split(',')
    else:
        rows = []
        for n in {v['net'] for v in M['vias']}:
            if pads[n] < 2 or is_power(n, M):
                continue
            rows.append((len(sites(M, n)) / (pads[n] - 1), n))
        rows.sort(reverse=True)
        nets = [n for r, n in rows if r >= float(opt('--min-ratio', '3'))][:int(opt('--worst', '999'))]
    log = []
    for net in nets:
        old_t = [t for t in M['tracks'] if t['net'] == net]
        old_s = sites(M, net)
        res, why = route_one(M, net, pops)
        if res is None:
            log.append((net, 'FAIL route', why))
            print('%-16s route failed (%s)' % (net, why), flush=True)
            continue
        new_t, new_v = res, why
        Mx = dict(M)
        Mx['tracks'] = [t for t in M['tracks'] if t['net'] != net] + new_t
        Mx['vias'] = [v for v in M['vias'] if v['net'] != net] + [dict(v, span=span(v)) for v in new_v]
        new_t = gloss_net(Mx, net)
        Mx['tracks'] = [t for t in M['tracks'] if t['net'] != net] + new_t
        new_s = {(round(v['x'], 3), round(v['y'], 3)) for v in new_v}
        Lo, Ln = tlen(old_t), tlen(new_t)
        opens = C.open_count(C.islands(Mx)).get(net, 0)
        base = dict(M)
        base['tracks'] = [t for t in M['tracks'] if t['net'] != net]
        base['vias'] = [v for v in M['vias'] if v['net'] != net]
        bad = exact_ok(base, new_t, new_v)
        verdict = 'KEEP'
        if len(new_s) >= len(old_s):
            verdict = 'no via gain'
        elif Ln > Lo * 1.05 + 0.5:
            verdict = 'too long'
        elif opens:
            verdict = 'open %d' % opens
        elif bad:
            verdict = 'check: ' + bad
        print('%-16s sites %2d -> %2d  len %6.2f -> %6.2f  %s' % (net, len(old_s), len(new_s), Lo, Ln, verdict), flush=True)
        log.append((net, verdict, len(old_s), len(new_s), round(Lo, 2), round(Ln, 2)))
        if verdict == 'KEEP':
            M = Mx
    json.dump(M, open(out_model, 'w'))
    # net-level diff against the starting model
    changed = {r[0] for r in log if r[1] == 'KEEP'}
    plan = {'remove': [t for t in M0['tracks'] if t['net'] in changed],
            'remove_vias': [v for v in M0['vias'] if v['net'] in changed],
            'tracks': [t for t in M['tracks'] if t['net'] in changed],
            'vias': []}
    for v in M['vias']:
        if v['net'] in changed:
            sv = span(v)
            plan['vias'].append({'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole'],
                                 'from': sv[0], 'to': sv[-1]})
    json.dump(plan, open(plan_out, 'w'), indent=0)
    json.dump(log, open(plan_out.replace('.json', '_log.json'), 'w'), indent=0)
    print('kept %d of %d nets; plan -> %s' % (len(changed), len(nets), plan_out))


if __name__ == '__main__':
    main()
