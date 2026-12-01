"""North half (bits 0-7) of the Asar Rev 2 DQ series resistors, strategy A: build the router input.

    python build.py            -> parts.json, model_parts.json (base + parts, nothing ripped; the plan's reference),
                                  model_route.json (router input: definite rips and seeds taken out),
                                  seed.json (rippable collateral copper, plan format), rip.json (definite rips)

Base = model_base.json with ONLY U3's eight north DQ balls (bits 0-7) re-netted SDRAM-Dn (bits 8-15 are the south
half's job and stay as they are on the board).
Definite rips: (a) each bit's Top copper that touches its U3 ball (the old Dn stub, or the via in the ball pad) and the
Top->L2 microvia at the stub's end (the inner copper behind it is kept: strategy A keeps every Dn route from U1 as far
as it goes; whatever ends up unused is pruned after routing); (b) other-net copper within 0.09 mm of a new pad (Top
tracks, vias reaching Top), the ripped vias' stack partners and the tracks that end on a ripped via.
Seeds: Top copper (tracks, and vias that reach Top with their stack partners and the tracks ending on them) of the
collateral nets inside the work zone. The router may rip a seeded net and re-route it; unripped seeds go back unchanged.
Placement comes from place.json (or the file given as argument; outputs then go beside it).
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, TOOLS)
import route_conn as C  # noqa: E402

CLR = 0.08
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
BALL = {'D0': 'A8', 'D1': 'B9', 'D2': 'B8', 'D3': 'C9', 'D4': 'C8', 'D5': 'D9', 'D6': 'D8', 'D7': 'E9'}


def pads_of(rot, cx, cy):
    """rot 0: pad1 at -x, 90: pad1 at -y, 180: pad1 at +x, 270: pad1 at +y"""
    d = {0: (-0.3, 0), 90: (0, -0.3), 180: (0.3, 0), 270: (0, 0.3)}[rot]
    return (round(cx + d[0], 4), round(cy + d[1], 4)), (round(cx - d[0], 4), round(cy - d[1], 4))


def box_pt(p, x, y):
    return math.hypot(max(abs(x - p['x']) - p['w'] / 2, 0), max(abs(y - p['y']) - p['h'] / 2, 0))


def box_seg(p, t):
    return C.pad_seg(dict(p, shape='rect', ref='R'), (t['x1'], t['y1'], t['x2'], t['y2']))


def touches_pad(t, p):
    return C.pad_seg(p, (t['x1'], t['y1'], t['x2'], t['y2'])) - t['w'] / 2 <= 1e-4


def base_model():
    """model_base with U3's eight north DQ balls re-netted SDRAM-Dn"""
    M = json.load(open(os.path.join(HERE, '..', 'model_base.json')))
    balls = {}
    for p in M['pads']:
        if p['ref'] == 'U3':
            for net, b in BALL.items():
                if p['pad'] == b:
                    assert p['net'] == net, p
                    p['net'] = 'SDRAM-' + net
                    balls[net] = p
    assert len(balls) == 8
    return M, balls


def pv(v):
    return {'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole'],
            'from': v['span'][0], 'to': v['span'][-1]}


def main():
    pf = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'place.json')
    OUT = os.path.dirname(os.path.abspath(pf))
    PLACE = json.load(open(pf))
    SEED_NETS = set(PLACE.get('seed_nets', []))
    x0, x1, y0, y1 = PLACE.get('zone', [29.3, 36.4, 12.9, 16.66])
    M, balls = base_model()
    parts, new = [], []
    for ref, (bit, rot, cx, cy) in sorted(PLACE['parts'].items()):
        p1, p2 = pads_of(rot, cx, cy)
        parts.append(dict(ref=ref, rot=rot, pad1=list(p1), pad2=list(p2), net1='SDRAM-' + bit, net2=bit,
                          centre=[cx, cy]))
        for pad, net, (x, y) in (('1', 'SDRAM-' + bit, p1), ('2', bit, p2)):
            d = dict(ref=ref, pad=pad, net=net, x=x, y=y, shape='rect', w=0.3, h=0.3, layers=['Top Layer'],
                     drill=0.0, plated=False)
            M['pads'].append(d)
            new.append(d)
    json.dump(parts, open(os.path.join(OUT, 'parts.json'), 'w'), indent=1)
    json.dump(M, open(os.path.join(OUT, 'model_parts.json'), 'w'))

    ids_t, ids_v = set(), set()

    def rip_t(t, L):
        if id(t) not in ids_t:
            ids_t.add(id(t))
            L.append(t)

    def rip_v(v, L):
        if id(v) not in ids_v:
            ids_v.add(id(v))
            L.append(v)
    why = []
    # (a) the old Dn stubs at U3: Top copper of net Dn connected to the ball, walked to the first via
    rm_t, rm_v = [], []
    for net, ball in balls.items():
        front = [('pad', ball)]
        seen = set()
        while front:
            kind, o = front.pop()
            for t in M['tracks']:
                if t['net'] != net or t['layer'] != 'Top Layer' or id(t) in seen:
                    continue
                if kind == 'pad':
                    hit = touches_pad(t, o)
                else:
                    hit = C.seg_seg((t['x1'], t['y1'], t['x2'], t['y2']),
                                    (o['x1'], o['y1'], o['x2'], o['y2'])) <= (t['w'] + o['w']) / 2 + 1e-4
                if hit:
                    seen.add(id(t))
                    rip_t(t, rm_t)
                    front.append(('t', t))
            for v in M['vias']:
                if v['net'] != net or v['span'][0] != 'Top Layer' or id(v) in seen:
                    continue
                if kind == 'pad':
                    hit = C.pad_point(o, v['x'], v['y']) <= v['size'] / 2
                else:
                    hit = C.seg_dist(o['x1'], o['y1'], o['x2'], o['y2'], v['x'], v['y']) <= v['size'] / 2 + o['w'] / 2
                if hit:
                    seen.add(id(v))
                    rip_v(v, rm_v)                     # the Top->L2 microvia; its partners below stay (pruned later)
                    if kind == 'pad':                  # a via in the ball pad: its whole stack goes
                        for w in M['vias']:
                            if w['net'] == net and abs(w['x'] - v['x']) < 1e-4 and abs(w['y'] - v['y']) < 1e-4:
                                rip_v(w, rm_v)
    why.append('old Dn stubs at U3: %d tracks %d vias' % (len(rm_t), len(rm_v)))
    # (b) other-net copper on the new pads
    hard_t, hard_v = [], []
    for p in new:
        for t in M['tracks']:
            if t['layer'] == 'Top Layer' and t['net'] != p['net'] and box_seg(p, t) < t['w'] / 2 + CLR:
                rip_t(t, hard_t)
        for v in M['vias']:
            if 'Top Layer' in v['span'] and v['net'] != p['net'] and box_pt(p, v['x'], v['y']) < v['size'] / 2 + CLR:
                rip_v(v, hard_v)
    for v in list(hard_v):
        for w in M['vias']:
            if abs(w['x'] - v['x']) < 1e-4 and abs(w['y'] - v['y']) < 1e-4 and w['net'] == v['net']:
                rip_v(w, hard_v)
    for v in list(hard_v):
        for t in M['tracks']:
            if t['net'] == v['net'] and t['layer'] in v['span'] and any(
                    abs(t[a] - v['x']) < 1e-3 and abs(t[c] - v['y']) < 1e-3 for a, c in (('x1', 'y1'), ('x2', 'y2'))):
                rip_t(t, hard_t)
    why.append('other-net copper on the new pads: %d tracks %d vias, nets %s' % (
        len(hard_t), len(hard_v), sorted({o['net'] for o in hard_t + hard_v})))
    # seeds: collateral nets' Top copper in the zone
    seed_t, seed_v = [], []

    def inz(x, y):
        return x0 <= x <= x1 and y0 <= y <= y1
    ALL = set(PLACE.get('seed_all_layers', []))
    for t in M['tracks']:
        if t['net'] in SEED_NETS and (t['layer'] == 'Top Layer' or t['net'] in ALL) and \
                (inz(t['x1'], t['y1']) or inz(t['x2'], t['y2'])):
            rip_t(t, seed_t)
    for v in M['vias']:
        if v['net'] in SEED_NETS and (v['span'][0] == 'Top Layer' or v['net'] in ALL) and inz(v['x'], v['y']):
            rip_v(v, seed_v)
    for v in list(seed_v):
        for w in M['vias']:
            if abs(w['x'] - v['x']) < 1e-4 and abs(w['y'] - v['y']) < 1e-4 and w['net'] == v['net']:
                rip_v(w, seed_v)
    for v in list(seed_v):
        for t in M['tracks']:
            if t['net'] == v['net'] and t['layer'] in v['span'] and any(
                    abs(t[a] - v['x']) < 1e-3 and abs(t[c] - v['y']) < 1e-3 for a, c in (('x1', 'y1'), ('x2', 'y2'))):
                rip_t(t, seed_t)
    why.append('seeds: %d tracks %d vias, nets %s' % (len(seed_t), len(seed_v),
                                                      sorted({o['net'] for o in seed_t + seed_v})))
    # cuts: [net, x0, x1, y0, y1]: that net's tracks with both ends in the box and its vias in the box are removed
    # (copper that strategy A keeps only because it leads back to U3; the router then joins the resistor to the rest)
    cut_t, cut_v = [], []
    for net, cx0, cx1, cy0, cy1 in PLACE.get('cuts', []):
        def inb(x, y):
            return cx0 <= x <= cx1 and cy0 <= y <= cy1
        for t in M['tracks']:
            if t['net'] == net and inb(t['x1'], t['y1']) and inb(t['x2'], t['y2']):
                rip_t(t, cut_t)
        for v in M['vias']:
            if v['net'] == net and inb(v['x'], v['y']):
                rip_v(v, cut_v)
    rm_t += cut_t
    rm_v += cut_v
    why.append('cuts: %d tracks %d vias' % (len(cut_t), len(cut_v)))
    R = dict(M)
    R['tracks'] = [t for t in M['tracks'] if id(t) not in ids_t]
    R['vias'] = [v for v in M['vias'] if id(v) not in ids_v]
    # fixed via columns (place.json 'vias': [net, x, y, kind]) go into the router input as fixed copper
    KIND = {'stack_top': [('Top Layer', 'L2-GND', 0.30, 0.15), ('L2-GND', 'L3-SIG', 0.30, 0.15)],
            'col4': [('Top Layer', 'L2-GND', 0.30, 0.15), ('L2-GND', 'L3-SIG', 0.30, 0.15),
                     ('L3-SIG', 'L4-SIG', 0.27, 0.15)],
            'buried': [('L3-SIG', 'L4-SIG', 0.27, 0.15)]}
    fixed = []
    for net, x, y, kind in PLACE.get('vias', []):
        for fr, to, size, hole in KIND[kind]:
            fixed.append({'net': net, 'x': x, 'y': y, 'size': size, 'hole': hole, 'from': fr, 'to': to})
            R['vias'].append({'net': net, 'x': x, 'y': y, 'size': size, 'hole': hole,
                              'span': STACK[STACK.index(fr):STACK.index(to) + 1]})
    json.dump({'tracks': [], 'vias': fixed}, open(os.path.join(OUT, 'fixed.json'), 'w'), indent=0)
    why.append('fixed via columns: %d vias' % len(fixed))
    json.dump(R, open(os.path.join(OUT, 'model_route.json'), 'w'))
    json.dump({'tracks': seed_t, 'vias': [pv(v) for v in seed_v]}, open(os.path.join(OUT, 'seed.json'), 'w'), indent=0)
    json.dump({'remove': rm_t + hard_t + seed_t, 'remove_vias': [pv(v) for v in rm_v + hard_v + seed_v],
               'definite_tracks': rm_t + hard_t, 'definite_vias': [pv(v) for v in rm_v + hard_v]},
              open(os.path.join(OUT, 'rip.json'), 'w'), indent=0)
    for w in why:
        print(w)
    oc = C.open_count(C.islands(R))
    print('open connections in model_route: %d: %s' % (sum(oc.values()), dict(oc)))


if __name__ == '__main__':
    main()
