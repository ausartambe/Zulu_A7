"""south_A: build the router model for bits D8-D15 (strategy A, minimal).

    python build.py parts.json  -> pre.json (cuts + re-netted copper), model_route.json (router input: base with
                                   the placed bits' U3 balls re-netted, parts added, cuts and rips applied, Bottom
                                   keep-outs under Top SMD pads), model_parts.json (base + parts + balls re-netted,
                                   nothing cut)
parts file: [{ref, bit, rot, cx, cy}] (pad1 = SDRAM-Dn).  Only the placed bits' U3 balls are re-netted.
"""
import json
import os
import sys

from geom import r_pads

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(HERE, '..', 'model_base.json')
BALL = {8: 'E1', 9: 'D2', 10: 'D1', 11: 'C2', 12: 'C1', 13: 'B2', 14: 'B1', 15: 'A2'}
T = 'Top Layer'
L3 = 'L3-SIG'
# per bit: Dn copper cut near U3 (tracks by layer + endpoints, vias by x,y, every layer of the stack), copper
# re-netted to SDRAM-Dn, and SDRAM-Dn copper added
CUT = {
    8: {'t': [(T, 34.525, 8.8, 34.95, 8.375)], 'v': []},
    9: {'t': [(T, 33.725, 9.6, 34.15, 9.175)], 'v': []},
    10: {'t': [(T, 33.725, 8.8, 34.15, 8.375)], 'v': []},
    11: {'t': [(T, 28.975, 10.875, 30.55, 10.15), (T, 30.55, 10.15, 31.925, 10.15),
               (T, 31.925, 10.15, 31.95, 10.125), (T, 31.95, 10.125, 31.975, 10.125),
               (T, 31.975, 10.125, 32.1, 10.0), (T, 32.1, 9.975, 32.1, 10.0),
               (T, 32.1, 9.975, 32.125, 9.95), (T, 32.125, 9.725, 32.125, 9.95),
               (T, 32.125, 9.725, 32.45, 9.4), (T, 32.45, 9.4, 32.9, 9.4),
               (T, 32.9, 9.4, 33.25, 9.075)], 'v': []},
    12: {'t': [(T, 33.175, 8.35, 33.25, 8.275), (L3, 32.35, 8.875, 33.175, 8.35)], 'v': [(33.175, 8.35)]},
    13: {'t': [(T, 29.2, 10.275, 30.575, 9.375), (T, 30.575, 9.375, 32.075, 9.375),
               (T, 32.075, 9.375, 32.45, 9.075)], 'v': []},
    14: {'t': [(T, 32.375, 8.3, 32.45, 8.275), (L3, 30.8, 8.275, 32.375, 8.3),
               (T, 30.6, 8.05, 30.8, 8.275), (T, 30.425, 7.875, 30.6, 8.05),
               (T, 30.2, 7.875, 30.425, 7.875), (T, 29.0, 6.675, 30.2, 7.875)],
         'v': [(32.375, 8.3), (30.8, 8.275)]},
    15: {'t': [(L3, 29.775, 8.225, 30.325, 8.775), (L3, 30.325, 8.775, 31.35, 8.775),
               (L3, 31.35, 8.775, 31.375, 8.8), (L3, 31.375, 8.8, 31.4, 8.8),
               (L3, 31.4, 8.8, 31.55, 8.95), (L3, 31.55, 8.95, 31.675, 9.1)], 'v': [(31.675, 9.1)]},
}
# collateral rips: other-net Top copper in the U3-south corridor (re-routed by the router)
RIP_BOX = (28.4, 38.6, 5.5, 8.2)
RIP_NETS = ('BTN', 'FPGA-CCLK', 'LED1')
RIP_EXTRA_T = [(L3, 'LED1', 32.125, 6.975, 32.25, 6.85), (L3, 'LED1', 26.9, 6.975, 32.125, 6.975)]
RIP_EXTRA_V = [('LED1', 32.25, 6.85)]


def same_seg(t, layer, x1, y1, x2, y2):
    a = {(round(t['x1'], 3), round(t['y1'], 3)), (round(t['x2'], 3), round(t['y2'], 3))}
    return t['layer'] == layer and a == {(round(x1, 3), round(y1, 3)), (round(x2, 3), round(y2, 3))}


def vout(v):
    return {'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole'],
            'from': v['span'][0], 'to': v['span'][-1]}


def build(parts, rip=True):
    M = json.load(open(BASE))
    bits = {p['bit'] for p in parts}
    for p in M['pads']:
        if p['ref'] == 'U3':
            for b in bits:
                if p['pad'] == BALL[b]:
                    assert p['net'] == 'D%d' % b, p
                    p['net'] = 'SDRAM-D%d' % b
    for q in parts:
        (x1, y1), (x2, y2) = r_pads(q['cx'], q['cy'], q['rot'])
        for pad, net, x, y in (('1', 'SDRAM-D%d' % q['bit'], x1, y1), ('2', 'D%d' % q['bit'], x2, y2)):
            M['pads'].append(dict(ref=q['ref'], pad=pad, net=net, x=round(x, 4), y=round(y, 4), shape='rect', w=0.3,
                                  h=0.3, layers=[T], drill=0.0, plated=False))
    placed = json.loads(json.dumps(M))
    rm_t, rm_v, add_t = [], [], []
    for b in sorted(bits):
        c = CUT[b]
        net = 'D%d' % b
        for spec in c['t'] + c.get('renet', []):
            hit = [t for t in M['tracks'] if t['net'] == net and same_seg(t, *spec)]
            assert len(hit) == 1, (b, spec, len(hit))
            rm_t.append(hit[0])
        for spec in c.get('renet', []) + c.get('add', []):
            lay, x1, y1, x2, y2 = spec
            add_t.append(dict(net='SDRAM-D%d' % b, layer=lay, w=0.0762, x1=x1, y1=y1, x2=x2, y2=y2))
        for x, y in c['v']:
            hit = [v for v in M['vias'] if v['net'] == net and abs(v['x'] - x) < 1e-3 and abs(v['y'] - y) < 1e-3]
            assert hit, (b, x, y)
            rm_v += hit
    if rip:
        x0, x1, y0, y1 = RIP_BOX
        for t in M['tracks']:
            if t['net'] in RIP_NETS and t['layer'] == T and all(
                    x0 <= x <= x1 and y0 <= y <= y1 for x, y in ((t['x1'], t['y1']), (t['x2'], t['y2']))):
                rm_t.append(t)
        for lay, n, a, b_, c_, d in RIP_EXTRA_T:
            hit = [t for t in M['tracks'] if t['net'] == n and same_seg(t, lay, a, b_, c_, d)]
            assert len(hit) == 1
            rm_t.append(hit[0])
        for n, x, y in RIP_EXTRA_V:
            hit = [v for v in M['vias'] if v['net'] == n and abs(v['x'] - x) < 1e-3 and abs(v['y'] - y) < 1e-3]
            assert hit
            rm_v += hit
    ids = {id(t) for t in rm_t}
    idv = {id(v) for v in rm_v}
    M['tracks'] = [t for t in M['tracks'] if id(t) not in ids] + add_t
    M['vias'] = [v for v in M['vias'] if id(v) not in idv]
    pre = {'remove': [dict(t) for t in rm_t], 'remove_vias': [vout(v) for v in rm_v], 'tracks': add_t, 'vias': []}
    return placed, M, pre


def main():
    parts = json.load(open(sys.argv[1]))
    placed, M, pre = build(parts)
    json.dump(placed, open(os.path.join(HERE, 'model_parts.json'), 'w'))
    json.dump(pre, open(os.path.join(HERE, 'pre.json'), 'w'), indent=0)
    ko = [dict(ref='KO', pad='B%d' % i, net='', x=p['x'], y=p['y'], shape='rect', w=p['w'], h=p['h'],
               layers=['Bottom Layer'], drill=0.0, plated=False)
          for i, p in enumerate(q for q in M['pads'] if not q['drill'] and q['layers'] == [T]
                                and 18.0 < q['x'] < 41.0 and 2.0 < q['y'] < 17.0)]
    R = dict(M)
    R['pads'] = M['pads'] + ko
    json.dump(R, open(os.path.join(HERE, 'model_route.json'), 'w'))
    print('removed %d tracks, %d vias; added %d tracks; %d Bottom keep-outs' % (
        len(pre['remove']), len(pre['remove_vias']), len(pre['tracks']), len(ko)))
    sys.path.insert(0, os.path.join(HERE, '..', '..', '..'))
    import route_conn as C
    oc = C.open_count(C.islands(M))
    print('open now:', dict(sorted(oc.items())))


if __name__ == '__main__':
    main()
