"""Build the round-2 north inputs (strategy A).

    python prep.py [--free WE#,A3,...]     (reads ../model_renet.json, writes into this directory)

  model_parts.json  model_renet with ONLY the eight north balls on SDRAM-D0..7 (south balls back on Dn) + the 16 new
                    pads (nothing ripped, nothing moved): the base the plan is relative to
  rip.json          D0-D7 copper ripped: every track with an end east of x 29.45 or north of y 16.6, every via there,
                    plus D1's dog-bone (it sits where D2's Top piece from R121-2 runs)
  seed.json         zone copper (x 28.6-37.6, y 12.4-17.8) of the rippable nets, handed to the router as rippable
                    router copper; pieces that conflict with the hand copper (or a whole net listed in --free) are
                    dropped, so those nets open and get re-routed
  hand.json         hand copper: SDRAM-Dn stubs, D2's Top piece, the pad-2 stacks
  model_route.json  model_parts - rip - seed + hand copper + Bottom keep-outs under the work-area Top SMD pads
  conflicts.txt     every existing copper object (not ripped) closer than the rule to the new pads / hand copper
"""
import argparse
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
sys.path.insert(0, TOOLS)
sys.path.insert(0, HERE)
import route_conn as C  # noqa: E402
import router as R  # noqa: E402
import design  # noqa: E402

R.CLEAR = 0.077
STACK = R.STACK
DN = {'D%d' % i for i in range(8)}
NORTH_BALLS = {'A8': 0, 'B9': 1, 'B8': 2, 'C9': 3, 'C8': 4, 'D9': 5, 'D8': 6, 'E9': 7}
RIPPABLE = {'WE#', 'A3', 'BS1', 'SD-CMD', 'CHAN20', 'RAS#', 'LDQM'}
BOX = (28.6, 37.6, 12.4, 17.8)


def span(v):
    return v['span'] if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def keep_dn_track(t):
    return max(t['x1'], t['x2']) <= 29.45 and max(t['y1'], t['y2']) <= 16.6


def keep_dn_via(v):
    return v['x'] <= 29.45 and v['y'] <= 16.6


def in_box(x, y):
    return BOX[0] <= x <= BOX[1] and BOX[2] <= y <= BOX[3]


def track_in_box(t):
    return any(in_box(t['x1'] + (t['x2'] - t['x1']) * k / 20, t['y1'] + (t['y2'] - t['y1']) * k / 20) for k in range(21))


def clr(a, b, layer):
    return max(R.clearance(a, layer), R.clearance(b, layer))


def prim(o, layer):
    """('seg', (x1,y1,x2,y2), r) or ('pad', p) for an object on a layer, or None"""
    if 'x1' in o:
        return ('seg', (o['x1'], o['y1'], o['x2'], o['y2']), o['w'] / 2) if o['layer'] == layer else None
    if 'size' in o:
        return ('seg', (o['x'], o['y'], o['x'], o['y']), o['size'] / 2) if layer in span(o) else None
    if layer in (o['layers'] or STACK) or o['drill']:
        return ('pad', o)
    return None


def dist(a, b):
    if a[0] == 'seg' and b[0] == 'seg':
        return C.seg_seg(a[1], b[1]) - a[2] - b[2]
    if a[0] == 'pad' and b[0] == 'seg':
        a, b = b, a
    if a[0] == 'seg' and b[0] == 'pad':
        return C.pad_seg(b[1], a[1]) - a[2]
    p, q = a[1], b[1]
    if C.pad_round(p) or C.pad_round(q):
        r = p if C.pad_round(p) else q
        o = q if r is p else p
        return C.pad_point(o, r['x'], r['y']) - min(r['w'], r['h']) / 2
    dx = max(p['x'] - p['w'] / 2 - q['x'] - q['w'] / 2, q['x'] - q['w'] / 2 - p['x'] - p['w'] / 2)
    dy = max(p['y'] - p['h'] / 2 - q['y'] - q['h'] / 2, q['y'] - q['h'] / 2 - p['y'] - p['h'] / 2)
    return math.hypot(max(dx, 0), max(dy, 0)) if dx >= 0 or dy >= 0 else max(dx, dy)


def conflicts(newobjs, objs):
    out = []
    for o in objs:
        for n in newobjs:
            if o['net'] == n['net']:
                continue
            for L in STACK:
                a, b = prim(n, L), prim(o, L)
                if a and b:
                    d = dist(a, b)
                    if d < clr(n['net'], o['net'], L) - 1e-6:
                        out.append((d, L, n, o))
    return out


def desc(o):
    if 'x1' in o:
        return 'track %s %s (%.3f,%.3f)-(%.3f,%.3f)' % (o['net'], o['layer'], o['x1'], o['y1'], o['x2'], o['y2'])
    if 'size' in o:
        return 'via %s (%.3f,%.3f) %s-%s' % (o['net'], o['x'], o['y'], span(o)[0], span(o)[-1])
    return 'pad %s-%s %s' % (o['ref'], o['pad'], o['net'])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--free', default='WE#,A3,BS1,SD-CMD,CHAN20,RAS#,LDQM', help='rippable nets whose zone copper is always handed back (re-routed)')
    a = ap.parse_args()
    free = set(n for n in a.free.split(',') if n)
    M = json.load(open(os.path.join(HERE, '..', '..', 'model_renet.json')))
    nb = 0
    for p in M['pads']:
        if p['ref'] == 'U3' and p['net'].startswith('SDRAM-D'):
            if p['pad'] in NORTH_BALLS:
                assert p['net'] == 'SDRAM-D%d' % NORTH_BALLS[p['pad']]
                nb += 1
            else:
                p['net'] = p['net'][len('SDRAM-'):]          # south balls back on Dn (the south job's half)
    assert nb == 8
    new = design.pads()
    P = dict(M)
    P['pads'] = M['pads'] + new
    json.dump(P, open(os.path.join(HERE, 'model_parts.json'), 'w'))

    stubs = design.stub_tracks()
    hand_t = stubs + design.dn_hand_tracks() + design.collateral_tracks()
    hand_v = design.dn_hand_vias() + design.collateral_vias()
    gx, gy = design.GND_STACK
    hand_v += [dict(net='GND', x=gx, y=gy, size=sz, hole=0.15, **{'from': f}, to=t) for f, t, sz in
               (('L2-GND', 'L3-SIG', 0.30), ('L3-SIG', 'L4-SIG', 0.27), ('L4-SIG', 'L5-VCC3V3', 0.30), ('L5-VCC3V3', 'Bottom Layer', 0.30))]
    hand_vm = [dict(net=v['net'], x=v['x'], y=v['y'], size=v['size'], hole=v['hole'], span=span(v)) for v in hand_v]

    extra_t = [('D1', 'Top Layer', 28.95, 15.0, 29.4, 15.45), ('D4', 'L4-SIG', 29.0, 15.125, 29.05, 15.15),
               ('D4', 'L4-SIG', 29.05, 15.15, 29.375, 15.475)]
    extra_v = [('D1', 29.40, 15.45)]

    def is_extra_t(t):
        return any(t['net'] == n and t['layer'] == l and
                   {(round(t['x1'], 3), round(t['y1'], 3)), (round(t['x2'], 3), round(t['y2'], 3))} ==
                   {(round(x1, 3), round(y1, 3)), (round(x2, 3), round(y2, 3))} for n, l, x1, y1, x2, y2 in extra_t)
    rip_t = [t for t in M['tracks'] if t['net'] in DN and (not keep_dn_track(t) or t['net'] == 'D0' or is_extra_t(t))]
    rip_v = [v for v in M['vias'] if v['net'] in DN and (not keep_dn_via(v) or v['net'] == 'D0' or
                                                           any(v['net'] == n and abs(v['x'] - x) < 1e-3 and
                                                               abs(v['y'] - y) < 1e-3 for n, x, y in extra_v))]
    assert sum(1 for t in rip_t if is_extra_t(t)) == len(extra_t)

    def is_coll(t):
        return any(t['net'] == r['net'] and t['layer'] == r['layer'] and
                   {(round(t['x1'], 3), round(t['y1'], 3)), (round(t['x2'], 3), round(t['y2'], 3))} ==
                   {(round(r['x1'], 3), round(r['y1'], 3)), (round(r['x2'], 3), round(r['y2'], 3))}
                   for r in design.COLLATERAL_REMOVE)
    coll = [t for t in M['tracks'] if is_coll(t)]
    assert len(coll) == len(design.COLLATERAL_REMOVE), len(coll)
    rip_t = rip_t + coll
    gnd_t = [t for t in M['tracks'] if t['net'] == 'GND' and t['layer'] == 'L4-SIG' and abs(t['y1'] - 15.2) < 1e-3 and abs(t['x1'] - 31.7) < 1e-3]
    gnd_v = [v for v in M['vias'] if v['net'] == 'GND' and abs(v['y'] - 15.2) < 1e-3 and (abs(v['x'] - 31.7) < 1e-3 or abs(v['x'] - 32.1) < 1e-3)]
    assert len(gnd_t) == 1 and len(gnd_v) == 4, (len(gnd_t), len(gnd_v))
    rip_t = rip_t + gnd_t
    rip_v = rip_v + gnd_v
    rid = {id(o) for o in rip_t + rip_v}

    # every surviving copper object (and every pad) that is too close to the new pads / hand copper
    keep_t = [t for t in M['tracks'] if id(t) not in rid]
    keep_v = [v for v in M['vias'] if id(v) not in rid]
    newobjs = new + hand_t + hand_vm
    cf = conflicts(newobjs, keep_t + keep_v + M['pads'])
    with open(os.path.join(HERE, 'conflicts.txt'), 'w') as f:
        for d, L, n, o in sorted(cf, key=lambda r: (r[3]['net'], r[0])):
            f.write('%.4f %-11s %-50s vs %s\n' % (d, L, desc(o), desc(n)))
    cnets = sorted({o['net'] for d, L, n, o in cf})
    print('conflicting existing nets: %s' % cnets)
    hard = [r for r in cf if r[3]['net'] not in RIPPABLE]
    for d, L, n, o in hard:
        print('  NOT RIPPABLE  %.4f %s %s vs %s' % (d, L, desc(o), desc(n)))

    # seeds: zone copper of the rippable nets that conflict or are listed free
    seed_nets = (set(cnets) & RIPPABLE) | free
    seed_t = [t for t in keep_t if t['net'] in seed_nets and track_in_box(t)]
    seed_v = [v for v in keep_v if v['net'] in seed_nets and in_box(v['x'], v['y'])]
    bad_ids = {id(o) for d, L, n, o in cf}
    drop_t = [t for t in seed_t if id(t) in bad_ids or t['net'] in free]
    drop_v = [v for v in seed_v if id(v) in bad_ids or v['net'] in free]
    for v in list(drop_v):                      # a dropped via takes its stack partners with it
        for w in seed_v:
            if w not in drop_v and w['net'] == v['net'] and abs(w['x'] - v['x']) < 1e-4 and abs(w['y'] - v['y']) < 1e-4:
                drop_v.append(w)
    changed = True
    while changed:                              # seed tracks ending on a dropped via / dropped track end go too
        changed = False
        for t in seed_t:
            if t in drop_t:
                continue
            for v in drop_v:
                if t['net'] == v['net'] and t['layer'] in span(v) and any(
                        math.hypot(t[a] - v['x'], t[c] - v['y']) < 1e-3 for a, c in (('x1', 'y1'), ('x2', 'y2'))):
                    drop_t.append(t)
                    changed = True
                    break
    kept_seed_t = [t for t in seed_t if t not in drop_t]
    kept_seed_v = [v for v in seed_v if v not in drop_v]
    sid = {id(o) for o in seed_t + seed_v}
    Rm = dict(P)
    Rm['tracks'] = [t for t in keep_t if id(t) not in sid] + hand_t
    Rm['vias'] = [v for v in keep_v if id(v) not in sid] + hand_vm
    ko = []      # no Bottom keep-outs: the router has no through via (run_router.py), so Bottom copper under Top pads is harmless
    ko += [dict(ref='KO', pad='T%d' % i, net='', x=x, y=round(design.ROWY, 4), shape='rect', w=0.36, h=0.30,
                layers=['Top Layer'], drill=0.0, plated=False)
           for i, (r, (b, rot, x, y)) in enumerate(design.PARTS.items()) if rot == 90]
    Rm['pads'] = P['pads'] + ko
    json.dump(Rm, open(os.path.join(HERE, 'model_route.json'), 'w'))

    def pv(v):
        return dict(net=v['net'], x=v['x'], y=v['y'], size=v['size'], hole=v['hole'], **{'from': span(v)[0]}, to=span(v)[-1])
    json.dump({'remove': rip_t, 'remove_vias': [pv(v) for v in rip_v]}, open(os.path.join(HERE, 'rip.json'), 'w'), indent=0)
    json.dump({'tracks': kept_seed_t, 'vias': [pv(v) for v in kept_seed_v], 'remove': [],
               'all_tracks': seed_t, 'all_vias': [pv(v) for v in seed_v]}, open(os.path.join(HERE, 'seed.json'), 'w'), indent=0)
    json.dump({'tracks': hand_t, 'vias': hand_v}, open(os.path.join(HERE, 'hand.json'), 'w'), indent=0)
    json.dump(design.parts_json(), open(os.path.join(HERE, 'parts.json'), 'w'), indent=1)
    print('ripped D0-D7: %d tracks, %d vias' % (len(rip_t), len(rip_v)))
    print('seed nets %s: %d tracks %d vias kept as rippable router copper; dropped %d tracks %d vias on %s' % (
        sorted(seed_nets), len(kept_seed_t), len(kept_seed_v), len(drop_t), len(drop_v),
        sorted({o['net'] for o in drop_t + drop_v})))
    Mx = dict(Rm)
    Mx['tracks'] = Rm['tracks'] + kept_seed_t
    Mx['vias'] = Rm['vias'] + [dict(v, span=span(v)) for v in kept_seed_v]
    oc = C.open_count(C.islands(Mx))
    print('open before routing: %d: %s' % (sum(oc.values()), dict(sorted(oc.items()))))


if __name__ == '__main__':
    main()
