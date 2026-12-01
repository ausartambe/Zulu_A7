"""south_B: build the router model for one placement.

    python build.py placement.json [tag]   -> model_route[_tag].json, model_placed_parts[_tag].json, rip_all[_tag].json,
                                              parts[_tag].json

placement.json: [{ref, bit, cx, cy, rot}]  (R0201: pad 1 at local x -0.30; rot 0 pad 1 west, 90 south, 180 east,
270 north).  Pad 1 = SDRAM-Dn (U3 side), pad 2 = Dn (U1 side).
Model = model_renet.json  - every D8..D15 object except D12's J3 stack (prep0.py)
                          - the rip chains of the collateral nets (RIP below)
                          + the 16 resistor pads.
RIP (collateral, re-routed later): FPGA-CCLK's Top chain between its stacks at (27.40, 5.925) and (42.15, 13.325);
BTN's Top chain between its stacks at (26.25, 5.075) and (40.55, 8.375); LED1's run from its stack at
(26.15, 7.175) (L3 staircase, L3 y 6.975, the stack at (32.25, 6.85), the Top run) to R83-1.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def in_chain(o, net):
    if net == 'FPGA-CCLK':
        return o.get('layer') == 'Top Layer' and min(o['x1'], o['x2']) >= 27.39 and max(o['x1'], o['x2']) <= 42.16 \
            and max(o['y1'], o['y2']) < 13.40
    if net == 'BTN':
        return o.get('layer') == 'Top Layer' and min(o['x1'], o['x2']) >= 26.24 and max(o['x1'], o['x2']) <= 40.56 \
            and max(o['y1'], o['y2']) < 8.40
    if net == 'LED1':
        if o.get('layer') == 'Top Layer':
            return min(o['x1'], o['x2']) >= 32.2 and max(o['y1'], o['y2']) < 7.2
        if o.get('layer') == 'L3-SIG':
            return min(o['x1'], o['x2']) >= 26.14 and max(o['y1'], o['y2']) <= 7.18 and min(o['y1'], o['y2']) >= 6.8
    return False


def via_rip(v):
    return v['net'] == 'LED1' and abs(v['x'] - 32.25) < 1e-3 and abs(v['y'] - 6.85) < 1e-3


def pads_of(p):
    import math
    a = math.radians(p['rot'])
    ca, sa = round(math.cos(a)), round(math.sin(a))
    p1 = (round(p['cx'] - 0.3 * ca, 4), round(p['cy'] - 0.3 * sa, 4))
    p2 = (round(p['cx'] + 0.3 * ca, 4), round(p['cy'] + 0.3 * sa, 4))
    return p1, p2


def main():
    P = json.load(open(sys.argv[1]))
    tag = ('_' + sys.argv[2]) if len(sys.argv) > 2 else ''
    M = json.load(open(os.path.join(HERE, 'model_rip0.json')))
    rm_t = [t for t in M['tracks'] if t['net'] in ('FPGA-CCLK', 'BTN', 'LED1') and in_chain(t, t['net'])]
    rm_v = [v for v in M['vias'] if via_rip(v)]
    ids_t, ids_v = {id(t) for t in rm_t}, {id(v) for v in rm_v}
    M['tracks'] = [t for t in M['tracks'] if id(t) not in ids_t]
    M['vias'] = [v for v in M['vias'] if id(v) not in ids_v]
    base_rip = json.load(open(os.path.join(HERE, 'rip_dn.json')))
    json.dump({'remove': base_rip['remove'] + rm_t, 'remove_vias': base_rip['remove_vias'] + rm_v},
              open(os.path.join(HERE, 'rip_all%s.json' % tag), 'w'), indent=0)
    from collections import Counter
    print('collateral rip: tracks %s, vias %s' % (dict(Counter(t['net'] for t in rm_t)), dict(Counter(v['net'] for v in rm_v))))
    parts = []
    for p in P:
        p1, p2 = pads_of(p)
        n = p['bit']
        for pad, net, (x, y) in (('1', 'SDRAM-' + n, p1), ('2', n, p2)):
            M['pads'].append(dict(ref=p['ref'], pad=pad, net=net, x=x, y=y, shape='rect', w=0.3, h=0.3,
                                  layers=['Top Layer'], drill=0.0, plated=False))
        parts.append(dict(ref=p['ref'], rot=p['rot'], pad1=list(p1), pad2=list(p2), net1='SDRAM-' + n, net2=n,
                          centre=[p['cx'], p['cy']], side='Top', pattern='R0201', value='22'))
    json.dump(M, open(os.path.join(HERE, 'model_placed_parts%s.json' % tag), 'w'))
    # router-only keep-outs: the gap between each new resistor's two pads (no track under a 0201 body)
    for p in parts:
        (x1, y1), (x2, y2) = p['pad1'], p['pad2']
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        w, h = (0.3, 0.3) if abs(x1 - x2) > abs(y1 - y2) else (0.3, 0.3)
        M['pads'].append(dict(ref='KO', pad=p['ref'], net='', x=cx, y=cy, shape='rect', w=0.29, h=0.29,
                              layers=['Top Layer'], drill=0.0, plated=False))
    json.dump(M, open(os.path.join(HERE, 'model_route%s.json' % tag), 'w'))
    json.dump(parts, open(os.path.join(HERE, 'parts%s.json' % tag), 'w'), indent=1)
    print('parts:', ' '.join('%s %s@(%.3f,%.3f) r%d' % (p['ref'], p['bit'], p['cx'], p['cy'], p['rot']) for p in P))


if __name__ == '__main__':
    main()
