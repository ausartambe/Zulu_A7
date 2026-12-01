"""Build the router inputs for the north half (strategy B).

    python prep.py            (reads ../model_renet.json, writes into this directory)

  rip.json          the D0-D7 copper ripped (everything east of U1's ball field: tracks with an end at x > 29.45 or
                    y > 16.6, vias at x > 29.45 or y > 16.6) -> plan 'remove' / 'remove_vias'
  seed.json         the zone copper (x 29.4-37.5, y 13.0-17.3, any layer) of the rippable nets WE#, A3, BS1, SD-CMD,
                    CHAN20, taken out of the base and handed to the router as rippable router copper; pieces that
                    break 0.077 mm to a new pad or to a hand stub are dropped (seed_dropped.json), so those nets
                    open and get re-routed
  stubs.json        the hand-drawn SDRAM-Dn stubs (design.STUBS) and the hand Dn pieces (design.DN_HAND)
  model_route.json  base - rip - seed + the 16 new pads + the stubs (fixed copper) + Bottom keep-outs under every Top
                    SMD pad of the work area (no through via in a pad)
  model_parts.json  base + the 16 new pads only (nothing ripped; for the final placed model)
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, TOOLS)
sys.path.insert(0, HERE)
import route_conn as C  # noqa: E402
import design  # noqa: E402

DN = {'D%d' % i for i in range(8)}
SEED_NETS = {'WE#', 'A3', 'BS1', 'SD-CMD', 'CHAN20', 'RAS#'}
FREE_NETS = {'CHAN20', 'WE#'}      # zone copper always taken out: CHAN20's L3 run crosses the Dn lanes, WE#'s Top run crosses the stubs in U3's ball field
BOX = (29.4, 37.5, 13.0, 17.3)
CLR = 0.077


def keep_dn_track(t):
    return max(t['x1'], t['x2']) <= 29.45 and max(t['y1'], t['y2']) <= 16.6


def keep_dn_via(v):
    return v['x'] <= 29.45 and v['y'] <= 16.6


def in_box(x, y):
    return BOX[0] <= x <= BOX[1] and BOX[2] <= y <= BOX[3]


def track_in_box(t):
    if in_box(t['x1'], t['y1']) or in_box(t['x2'], t['y2']):
        return True
    for k in range(1, 20):
        if in_box(t['x1'] + (t['x2'] - t['x1']) * k / 20, t['y1'] + (t['y2'] - t['y1']) * k / 20):
            return True
    return False


def main():
    M = json.load(open(os.path.join(HERE, '..', 'model_renet.json')))
    new = design.pads()
    stubs = design.stub_tracks()
    P = dict(M)
    P['pads'] = M['pads'] + new
    json.dump(P, open(os.path.join(HERE, 'model_parts.json'), 'w'))
    def extra_t(t):
        return any(t['net'] == e['net'] and t['layer'] == e['layer'] and
                   {(round(t['x1'], 3), round(t['y1'], 3)), (round(t['x2'], 3), round(t['y2'], 3))} ==
                   {(round(e['x1'], 3), round(e['y1'], 3)), (round(e['x2'], 3), round(e['y2'], 3))}
                   for e in design.DN_RIP_EXTRA_TRACKS)

    def extra_v(v):
        return any(v['net'] == n and abs(v['x'] - x) < 1e-3 and abs(v['y'] - y) < 1e-3 for x, y, n in design.DN_RIP_EXTRA_VIAS)
    rip_t = [t for t in M['tracks'] if t['net'] in DN and (not keep_dn_track(t) or extra_t(t) or
                                                          (t['net'], t['layer']) in design.DN_RIP_NET_LAYER)]
    rip_v = [v for v in M['vias'] if v['net'] in DN and (not keep_dn_via(v) or extra_v(v))]

    def gnd_t(t):
        return any(t['net'] == n and t['layer'] == l and
                   {(round(t['x1'], 3), round(t['y1'], 3)), (round(t['x2'], 3), round(t['y2'], 3))} ==
                   {(round(a, 3), round(b, 3)), (round(c, 3), round(d, 3))} for n, l, a, b, c, d in design.GND_RIP_TRACKS)
    gnd_rip = [t for t in M['tracks'] if gnd_t(t)]
    assert len(gnd_rip) == len(design.GND_RIP_TRACKS), len(gnd_rip)
    rip_t = rip_t + gnd_rip
    assert sum(1 for t in rip_t if extra_t(t)) == len(design.DN_RIP_EXTRA_TRACKS)
    stubs = stubs + design.dn_hand_tracks()
    hand_v = design.dn_hand_vias() + design.GND_ADD_VIAS
    json.dump(stubs, open(os.path.join(HERE, 'stubs.json'), 'w'), indent=0)
    json.dump(hand_v, open(os.path.join(HERE, 'hand_vias.json'), 'w'), indent=0)
    STK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
    hand_vm = [dict(net=v['net'], x=v['x'], y=v['y'], size=v['size'], hole=v['hole'],
                    span=STK[STK.index(v['from']):STK.index(v['to']) + 1]) for v in hand_v]
    seed_t = [t for t in M['tracks'] if t['net'] in SEED_NETS and track_in_box(t)]
    seed_v = [v for v in M['vias'] if v['net'] in SEED_NETS and in_box(v['x'], v['y'])]

    def conflict_t(t):
        s = (t['x1'], t['y1'], t['x2'], t['y2'])
        if t['layer'] != 'Top Layer':
            return False
        for p in new:
            if C.pad_seg(p, s) - t['w'] / 2 < CLR:
                return True
        for u in stubs:
            if C.seg_seg(s, (u['x1'], u['y1'], u['x2'], u['y2'])) - t['w'] / 2 - u['w'] / 2 < CLR:
                return True
        return False

    def conflict_v(v):
        if 'Top Layer' not in v['span']:
            return False
        for p in new:
            if C.pad_point(p, v['x'], v['y']) - v['size'] / 2 < CLR:
                return True
        for u in stubs:
            if C.seg_dist(u['x1'], u['y1'], u['x2'], u['y2'], v['x'], v['y']) - v['size'] / 2 - u['w'] / 2 < CLR:
                return True
        return False
    drop_t = [t for t in seed_t if conflict_t(t) or t['net'] in FREE_NETS]
    drop_v = [v for v in seed_v if conflict_v(v) or v['net'] in FREE_NETS]
    # a dropped via takes its stack partners and the seed tracks that end on it with it
    for v in list(drop_v):
        for w in seed_v:
            if w not in drop_v and w['net'] == v['net'] and abs(w['x'] - v['x']) < 1e-4 and abs(w['y'] - v['y']) < 1e-4:
                drop_v.append(w)
    # seed tracks that end on a dropped via go with it (no dangling seed copper)
    for t in seed_t:
        if t not in drop_t and any(t['net'] == v['net'] and t['layer'] in v['span'] and any(
                abs(t[a] - v['x']) < 1e-3 and abs(t[c] - v['y']) < 1e-3 for a, c in (('x1', 'y1'), ('x2', 'y2')))
                for v in drop_v):
            drop_t.append(t)
    keep_t = [t for t in seed_t if t not in drop_t]
    keep_v = [v for v in seed_v if v not in drop_v]
    ids = {id(o) for o in rip_t + rip_v + seed_t + seed_v}
    R = dict(M)
    R['tracks'] = [t for t in M['tracks'] if id(t) not in ids] + stubs
    R['vias'] = [v for v in M['vias'] if id(v) not in ids] + hand_vm
    ko = [dict(ref='KO', pad='B%d' % i, net='', x=p['x'], y=p['y'], shape='rect', w=p['w'], h=p['h'],
               layers=['Bottom Layer'], drill=0.0, plated=False)
          for i, p in enumerate(q for q in M['pads'] + new if not q['drill'] and q['layers'] == ['Top Layer']
                                and 26.0 < q['x'] < 39.5 and 12.0 < q['y'] < 18.5)]
    R['pads'] = M['pads'] + new + ko
    json.dump(R, open(os.path.join(HERE, 'model_route.json'), 'w'))
    # fixed-collateral variant: the surviving seed copper is base copper (the router may only rip D0-D7)
    F = dict(R)
    F['tracks'] = R['tracks'] + keep_t
    F['vias'] = R['vias'] + keep_v
    json.dump(F, open(os.path.join(HERE, 'model_route_fixed.json'), 'w'))

    def as_plan_via(v):
        return dict(net=v['net'], x=v['x'], y=v['y'], size=v['size'], hole=v['hole'], **{'from': v['span'][0]},
                    to=v['span'][-1])
    json.dump({'remove': rip_t, 'remove_vias': rip_v}, open(os.path.join(HERE, 'rip.json'), 'w'), indent=0)
    json.dump({'tracks': keep_t, 'vias': [as_plan_via(v) for v in keep_v], 'remove': [], 'all_tracks': seed_t,
               'all_vias': seed_v}, open(os.path.join(HERE, 'seed.json'), 'w'), indent=0)
    json.dump({'tracks': drop_t, 'vias': drop_v}, open(os.path.join(HERE, 'seed_dropped.json'), 'w'), indent=0)
    print('ripped D0-D7: %d tracks, %d vias' % (len(rip_t), len(rip_v)))
    print('seed (rippable): %d tracks, %d vias; dropped for the new pads / stubs: %d tracks, %d vias on %s' % (
        len(keep_t), len(keep_v), len(drop_t), len(drop_v), sorted({o['net'] for o in drop_t + drop_v})))
    print('%d Bottom keep-outs' % len(ko))
    Mx = dict(R)
    Mx['tracks'] = R['tracks'] + keep_t
    Mx['vias'] = R['vias'] + keep_v
    oc = C.open_count(C.islands(Mx))
    print('open before routing: %d: %s' % (sum(oc.values()), dict(sorted(oc.items()))))


if __name__ == '__main__':
    main()
