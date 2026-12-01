"""Router inputs for round 2 north (strategy B).   python prep.py

  model_parts.json  model_renet with ONLY the 8 north balls on SDRAM-Dn (south balls back on Dn) + the 16 new pads
  rip.json          D0-D7 copper east of U1's ball field (track end at x > 29.45 or y > 16.6; vias likewise) + the
                    FLASH-D01 detour (design.FLASH_RM)
  seed.json         zone copper (x 26.5-37.5, y 12.5-17.6) of the C/A nets that cross the work area (SEED_NETS), handed
                    to the router as rippable copper; pieces closer than CLR to the new fixed copper are dropped
  fixed.json        hand copper: SDRAM-Dn stubs, the pad-2 Dn microvia stacks, the FLASH-D01 straight run
  model_route.json  model_parts - rip - seed + fixed copper + Bottom keep-outs under the Top SMD pads of the zone
                    + Top keep-outs between the two pads of each new part
Also reports every OTHER net's copper that breaks CLR to the fixed copper (must be none).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
OUT = os.path.join(HERE, os.environ.get('R2NB_VARIANT', '')) if os.environ.get('R2NB_VARIANT') else HERE
sys.path.insert(0, TOOLS)
sys.path.insert(0, HERE)
import route_conn as C  # noqa: E402
import design  # noqa: E402
import geo  # noqa: E402

STACK = geo.STACK
DN = {'D%d' % i for i in range(8)}
KEEP_DN = {'D0'} if os.environ.get('R2NB_VARIANT') == 'row6' else set()   # row6: D0 keeps its whole route
SEED_NETS = {'WE#', 'A3', 'BS1', 'SD-CMD'}
BOX = (26.5, 37.5, 12.5, 17.6)
CLR = 0.0775


def keep_dn_track(t):
    return max(t['x1'], t['x2']) <= 29.45 and max(t['y1'], t['y2']) <= 16.6


def keep_dn_via(v):
    return v['x'] <= 29.45 and v['y'] <= 16.6


def in_box(x, y):
    return BOX[0] <= x <= BOX[1] and BOX[2] <= y <= BOX[3]


def track_in_box(t):
    return any(in_box(t['x1'] + (t['x2'] - t['x1']) * k / 20, t['y1'] + (t['y2'] - t['y1']) * k / 20) for k in range(21))


def vspan(v):
    return v['span'] if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def seg(t):
    return (t['x1'], t['y1'], t['x2'], t['y2'])


def conflict(obj, kind, fixed_t, fixed_v, pads, clr=CLR):
    """obj (track or via of some net) vs the fixed copper / new pads of OTHER nets"""
    if kind == 't':
        L = {obj['layer']}
    else:
        L = set(vspan(obj))
    for p in pads:
        if p['net'] == obj['net'] or 'Top Layer' not in L:
            continue
        d = C.pad_seg(p, seg(obj)) - obj['w'] / 2 if kind == 't' else C.pad_point(p, obj['x'], obj['y']) - obj['size'] / 2
        if d < clr:
            return 'pad %s-%s %.4f' % (p['ref'], p['pad'], d)
    for u in fixed_t:
        if u['net'] == obj['net'] or u['layer'] not in L:
            continue
        if kind == 't':
            d = C.seg_seg(seg(obj), seg(u)) - obj['w'] / 2 - u['w'] / 2
        else:
            d = C.seg_dist(u['x1'], u['y1'], u['x2'], u['y2'], obj['x'], obj['y']) - obj['size'] / 2 - u['w'] / 2
        if d < clr:
            return 'track %s %.4f' % (u['net'], d)
    for w in fixed_v:
        if w['net'] == obj['net'] or not (set(vspan(w)) & L):
            continue
        if kind == 't':
            d = C.seg_dist(obj['x1'], obj['y1'], obj['x2'], obj['y2'], w['x'], w['y']) - obj['w'] / 2 - w['size'] / 2
        else:
            d = ((obj['x'] - w['x']) ** 2 + (obj['y'] - w['y']) ** 2) ** 0.5 - obj['size'] / 2 - w['size'] / 2
        if d < clr:
            return 'via %s %.4f' % (w['net'], d)
    return None


def main():
    M = geo.load_north_model()
    placed_bits = {v[0] for v in design.PARTS.values()}
    for p_ in M['pads']:                       # balls of unplaced bits stay on Dn
        if p_['ref'] == 'U3' and p_['net'].startswith('SDRAM-D') and int(p_['net'][7:]) not in placed_bits:
            p_['net'] = p_['net'][6:]
    new = design.pads()
    P = dict(M)
    P['pads'] = M['pads'] + new
    json.dump(P, open(os.path.join(OUT, 'model_parts.json'), 'w'))
    fixed_t = design.stub_tracks() + design.FLASH_ADD
    fixed_vp = design.vip_vias()
    fixed_v = [dict(net=v['net'], x=v['x'], y=v['y'], size=v['size'], hole=v['hole'], span=vspan(v)) for v in fixed_vp]

    def is_flash_rm(t):
        return any(t['net'] == n and t['layer'] == l and
                   {(round(t['x1'], 3), round(t['y1'], 3)), (round(t['x2'], 3), round(t['y2'], 3))} ==
                   {(round(a, 3), round(b, 3)), (round(c, 3), round(d, 3))} for n, l, a, b, c, d in design.FLASH_RM)
    rip_t = [t for t in M['tracks'] if (t['net'] in DN and t['net'] not in KEEP_DN and not keep_dn_track(t)) or is_flash_rm(t)]
    rip_v = [v for v in M['vias'] if v['net'] in DN and v['net'] not in KEEP_DN and not keep_dn_via(v)]
    assert sum(1 for t in rip_t if is_flash_rm(t)) == len(design.FLASH_RM)
    seed_t = [t for t in M['tracks'] if t['net'] in SEED_NETS and track_in_box(t)]
    seed_v = [v for v in M['vias'] if v['net'] in SEED_NETS and in_box(v['x'], v['y'])]
    drop_t = [t for t in seed_t if conflict(t, 't', fixed_t, fixed_v, new)]
    drop_v = [v for v in seed_v if conflict(v, 'v', fixed_t, fixed_v, new)]
    for v in list(drop_v):
        for w in seed_v:
            if w not in drop_v and w['net'] == v['net'] and abs(w['x'] - v['x']) < 1e-4 and abs(w['y'] - v['y']) < 1e-4:
                drop_v.append(w)
    for t in seed_t:
        if t not in drop_t and any(t['net'] == v['net'] and t['layer'] in v['span'] and any(
                abs(t[a] - v['x']) < 1e-3 and abs(t[c] - v['y']) < 1e-3 for a, c in (('x1', 'y1'), ('x2', 'y2')))
                for v in drop_v):
            drop_t.append(t)
    keep_t = [t for t in seed_t if t not in drop_t]
    keep_v = [v for v in seed_v if v not in drop_v]
    gone = {id(o) for o in rip_t + rip_v + seed_t + seed_v}
    # every other surviving object vs the fixed copper
    bad = []
    for t in M['tracks']:
        if id(t) not in gone:
            c = conflict(t, 't', fixed_t, fixed_v, new)
            if c:
                bad.append('track %s %s (%.3f,%.3f)-(%.3f,%.3f): %s' % (t['net'], t['layer'], t['x1'], t['y1'], t['x2'], t['y2'], c))
    for v in M['vias']:
        if id(v) not in gone:
            c = conflict(v, 'v', fixed_t, fixed_v, new)
            if c:
                bad.append('via %s (%.3f,%.3f) %s: %s' % (v['net'], v['x'], v['y'], v['span'], c))
    for p in M['pads']:
        if p['ref'] in design.PARTS:
            continue
        if not (p['drill'] or 'Top Layer' in (p['layers'] or [])):
            continue
        for t in fixed_t:
            if t['net'] != p['net'] and C.pad_seg(p, seg(t)) - t['w'] / 2 < CLR:
                bad.append('pad %s-%s %s vs fixed track %s %.4f' % (p['ref'], p['pad'], p['net'], t['net'], C.pad_seg(p, seg(t)) - t['w'] / 2))
        for v in fixed_v:
            if v['net'] != p['net'] and C.pad_point(p, v['x'], v['y']) - v['size'] / 2 < CLR:
                bad.append('pad %s-%s %s vs fixed via %s' % (p['ref'], p['pad'], p['net'], v['net']))
    # fixed copper among itself
    for i, t in enumerate(fixed_t):
        c = conflict(t, 't', fixed_t[i + 1:], fixed_v, new)
        if c:
            bad.append('fixed track %s (%.3f,%.3f)-(%.3f,%.3f): %s' % (t['net'], t['x1'], t['y1'], t['x2'], t['y2'], c))
    print('fixed-copper conflicts with kept copper: %d' % len(bad))
    for b in bad:
        print('  ' + b)
    R = dict(M)
    R['tracks'] = [t for t in M['tracks'] if id(t) not in gone] + fixed_t
    R['vias'] = [v for v in M['vias'] if id(v) not in gone] + fixed_v
    ko = [dict(ref='KO', pad='B%d' % i, net='', x=p['x'], y=p['y'], shape='rect', w=p['w'], h=p['h'],
               layers=['Bottom Layer'], drill=0.0, plated=False)
          for i, p in enumerate(q for q in M['pads'] + new if not q['drill'] and q['layers'] == ['Top Layer']
                                and 26.0 < q['x'] < 39.5 and 12.0 < q['y'] < 18.5)]
    # Top keep-outs between the two pads of every new part: no other net threads under an 0201 body
    for ref, (bit, rot, x, y) in design.PARTS.items():
        w, h = (0.36, 0.26) if rot % 180 == 90 else (0.26, 0.36)
        ko.append(dict(ref='KO', pad='T' + ref, net='', x=x, y=y, shape='rect', w=w, h=h, layers=['Top Layer'],
                       drill=0.0, plated=False))
    R['pads'] = M['pads'] + new + ko
    json.dump(R, open(os.path.join(OUT, 'model_route.json'), 'w'))

    def pv(v):
        return dict(net=v['net'], x=v['x'], y=v['y'], size=v['size'], hole=v['hole'], **{'from': v['span'][0]}, to=v['span'][-1])
    json.dump({'remove': rip_t, 'remove_vias': [pv(v) for v in rip_v]}, open(os.path.join(OUT, 'rip.json'), 'w'), indent=0)
    json.dump({'tracks': keep_t, 'vias': [pv(v) for v in keep_v], 'remove': [], 'all_tracks': seed_t,
               'all_vias': [pv(v) for v in seed_v]}, open(os.path.join(OUT, 'seed.json'), 'w'), indent=0)
    json.dump({'tracks': fixed_t, 'vias': fixed_vp}, open(os.path.join(OUT, 'fixed.json'), 'w'), indent=0)
    print('ripped D0-D7 + FLASH detour: %d tracks, %d vias' % (len(rip_t), len(rip_v)))
    print('seed (rippable): %d tracks, %d vias kept; dropped %d tracks, %d vias on %s' % (
        len(keep_t), len(keep_v), len(drop_t), len(drop_v), sorted({o['net'] for o in drop_t + drop_v})))
    Mx = dict(R)
    Mx['tracks'] = R['tracks'] + keep_t
    Mx['vias'] = R['vias'] + keep_v
    oc = C.open_count(C.islands(Mx))
    print('open before routing: %d: %s' % (sum(oc.values()), dict(sorted(oc.items()))))


if __name__ == '__main__':
    main()
