"""Round-2 south, strategy B (r2_south_B): all eight south bits D8-D15 re-planned together.

Topology (Top only for every SDRAM-Dn stub, no via on any SDRAM-Dn):
  upper row, rot 270 (pad 1 north at y 7.14, pad 2 at 6.54): R132 D13 x 32.14, R130 D11 x 33.02, R128 D9 x 34.06,
      R129 D10 x 34.68, R127 D8 x 35.375
  lower row, rot 270: R133 D14 x 32.60 (pad 1 6.078), R131 D12 x 33.56 (pad 1 6.22)
  west gap, rot 270: R134 D15 x 30.36 (pad 1 9.03, pad 2 8.43)
  SDRAM-Dn: D13 B2 -> A/B gap lane 32.14; D11 C2 -> B/C gap 33.08; D9 D2 -> C/D gap 33.88; D14/D12/D10/D8 straight
      down from row 1 (small jogs); D15 A2 west at y 9.03.
  Dn: D13 west along y 6.54 and up the U1-U3 gap (x 29.45, around FPGA-TCK's via at x 29.7) to H1;
      D14 west along y 6.175 to the old D14 track at (29.0, 6.675);
      D11 from the north through the B/C gap (west lane 32.92 -> 32.755) into pad 2;
      D12 stays on L3: its L3 route now ends at a new Top-L2-L3 stack (33.29, 7.81) just south of row 1 between the
          B/C lanes and C1; LED0_B and A4 dip locally on L3 to make room (both stay 0/45/90, A4 rebuilt);
      D9 / D10 swap their U1 tails (K3 / K2) as in r2_south_A; D9 down the C/D gap west lane 33.725, D10 along the
          row 2-3 channel y 9.38 into the D/E gap west lane 34.52, D8 down the D/E gap east lane 34.675;
      D15 pad 2 -> its through via (29.775, 8.225); the L3 hop of D15 and the Top->L3->Top hop of D14 go.
  R83 moved to (29.25, 4.75) rot 180 (pad 1 LED1 west); LED1 rerouted as r2_south_A (L3 stub, buried L3-L4 hop over
      CHAN6, stack to Top); N$LD1A on Top under the GND via (31.625, 5.635) along y 5.30 into LD1-A.
  BTN and FPGA-CCLK lose their south Top stretches; router.py routes them (route.py).
  U3 printing outline: the south edge keeps 30.85-31.65 (chamfer corner) and 35.87-39.15.
"""
import copy
from common import *

L3, L4 = 'L3-SIG', 'L4-SIG'
LAS = dict(size=0.3, hole=0.15)
BUR = dict(size=0.27, hole=0.15)

BALL = {8: 'E1', 9: 'D2', 10: 'D1', 11: 'C2', 12: 'C1', 13: 'B2', 14: 'B1', 15: 'A2'}
REF = {8: 'R127', 9: 'R128', 10: 'R129', 11: 'R130', 12: 'R131', 13: 'R132', 14: 'R133', 15: 'R134'}
# bit: (pad1 x, pad1 y, rot); rot 270 = pad 1 north
POS = {13: (32.14, 7.14), 11: (33.02, 7.14), 9: (34.06, 7.14), 10: (34.68, 7.14), 8: (35.375, 7.14),
       14: (32.60, 6.078), 12: (33.56, 6.22), 15: (30.36, 9.03)}
R83 = dict(ref='R83', rot=180, x=29.25, y=4.75)
R83P1, R83P2 = (28.60, 4.75), (29.90, 4.75)


def V(net, x, y, a, b, k):
    return dict(net=net, x=x, y=y, span=STACK[STACK.index(a):STACK.index(b) + 1], **k)


def stack(net, x, y):
    return [V(net, x, y, T, 'L2-GND', LAS), V(net, x, y, 'L2-GND', L3, LAS)]


def pads():
    out = {}
    for b, (x, y) in POS.items():
        out[b] = ((x, y), (x, round(y - 0.6, 4)))
    return out


PADS = pads()


def P1(b):
    return PADS[b][0]


def P2(b):
    return PADS[b][1]


# ---------------------------------------------------------------- copper
def sd(b):
    return 'SDRAM-D%d' % b


ADD = []
ADD += path(sd(13), [(32.6, 9.03), (32.14, 8.57), P1(13)])
ADD += path(sd(14), [(32.6, 8.23), P1(14)])
ADD += path(sd(11), [(33.4, 9.03), (33.08, 8.71), (33.08, 7.98), (33.02, 7.92), P1(11)])
ADD += path(sd(12), [(33.4, 8.23), (33.4, 8.10), (33.56, 7.94), P1(12)])
ADD += path(sd(9), [(34.2, 9.03), (33.88, 8.71), (33.88, 7.60), (34.06, 7.42), P1(9)])
ADD += path(sd(10), [(34.2, 8.23), (34.2, 7.62), P1(10)])
ADD += path(sd(8), [(35.0, 8.23), (35.0, 8.005), (35.375, 7.63), P1(8)])
ADD += path(sd(15), [(31.8, 9.03), P1(15)])
# Dn
ADD += path('D13', [P2(13), (30.15, 6.54), (29.75, 6.94), (29.45, 6.94), (29.45, 9.35), (29.70, 9.60), (29.70, 9.90),
                     (29.325, 10.275), (29.2, 10.275)])
ADD += path('D11', [(28.975, 10.875), (29.70, 10.15), (30.55, 10.15)])
ADD += path('D14', [P2(14), (32.40, 5.478), (31.703, 6.175), (30.10, 6.175), (29.60, 6.675), (29.0, 6.675)])
ADD += path('D11', [(32.45, 9.4), (32.92, 9.4), (32.92, 8.08), (32.755, 7.915), (32.755, 6.54), P2(11)])
ADD += path('D12', [(32.35, 8.875), (33.29, 7.935), (33.29, 7.81)], L3, 0.1)
ADD += path('D12', [(33.29, 7.81), (33.29, P2(12)[1]), P2(12)])
ADD += path('D15', [P2(15), (30.155, 8.225), (29.775, 8.225)])
# D9 (U1 K3) = old D10 bundle route, new K3 tail, down the C/D west lane into R128 pad 2
ADD += path('D9', [(27.9, 11.43), (28.155, 11.175), (28.8, 11.175), (29.025, 11.175), (29.125, 11.075),
                   (29.425, 10.775), (29.775, 10.775), (32.125, 10.775), (32.9, 10.0), (32.9, 9.975), (32.925, 9.95),
                   (32.925, 9.825), (33.0, 9.75), (33.0, 9.65), (33.3, 9.35), (33.55, 9.35), (33.725, 9.175),
                   (33.725, 6.54), P2(9)])
# D10 (U1 K2) = old D9 bundle route, new K2 tail, row 2-3 channel y 9.38 into the D/E west lane, R129 pad 2
ADD += path('D10', [(28.4, 11.43), (28.4, 11.675), (29.025, 11.675), (29.75, 10.95), (32.2, 10.95), (33.0, 10.15),
                    (33.55, 10.15), (33.725, 9.975), (33.725, 9.6), (33.945, 9.38), (34.44, 9.38), (34.52, 9.30),
                    (34.52, 7.78), (34.95, 7.35), (34.95, 6.54), P2(10)])
ADD += path('D8', [(34.525, 9.95), (34.525, 9.605), (34.675, 9.455), (34.675, 7.85), (35.105, 7.42), (35.105, 6.54),
                   P2(8)])
# L3 local dips for the D12 stack
ADD += path('LED0_B', [(32.95, 7.625), (33.055, 7.52), (33.525, 7.52), (33.63, 7.625), (37.5, 7.625)], L3)
ADD += path('A4', [(29.125, 7.425), (30.875, 7.425), (30.925, 7.375), (32.925, 7.375), (32.975, 7.325),
                   (37.375, 7.325)], L3, 0.1)
# LED1 / N$LD1A to the moved R83
ADD += path('LED1', [(26.9, 6.975), (27.775, 6.975), (27.9, 6.85)], L3)
ADD += path('LED1', [(27.9, 6.85), (27.9, 6.62), (28.2, 6.32), (28.2, 6.10)], L4)
ADD += path('LED1', [(28.2, 6.10), (28.2, 5.40)], L3)
ADD += path('LED1', [(28.2, 5.40), (28.6, 5.00), R83P1])
ADD += path('N$LD1A', [R83P2, (30.45, 5.30), (31.925, 5.30), (32.55, 4.675), (32.8, 4.675)])

# FPGA-CCLK: L3 from its U1-side stack (27.4, 5.925) south of CHAN6 to a new stack (31.9, 4.175), Top under LD1-A,
# between LD1 and LD2, up the gap between R127 and R84 (x 35.75), east under U3's south edge into the old track end
ADD += path('FPGA-CCLK', [(27.4, 5.925), (27.4, 5.725), (28.95, 4.175), (31.9, 4.175)], L3)
ADD += path('FPGA-CCLK', [(31.9, 4.175), (32.0, 4.075), (33.3, 4.075), (33.4, 4.175), (33.4, 4.775), (34.85, 6.225),
                          (35.75, 6.225), (35.75, 7.6), (37.225, 7.6), (37.725, 8.1)])
# BTN: Top stub -> stack + buried (29.825, 5.975) -> L4 along y 5.975 -> buried + stack (35.95, 5.55) -> Top up the
# gap (x 35.95) and over R84 into the old track end (37.55, 6.875)
ADD += path('BTN', [(29.175, 6.1), (29.7, 6.1), (29.825, 5.975)])
ADD += path('BTN', [(29.825, 5.975), (35.525, 5.975), (35.95, 5.55)], L4)
ADD += path('BTN', [(35.95, 5.55), (35.95, 6.875), (37.55, 6.875)])

ADD_VIAS = stack('D12', 33.29, 7.81) + stack('LED1', 28.2, 5.40) + [
    V('LED1', 27.9, 6.85, L3, L4, BUR), V('LED1', 28.2, 6.10, L3, L4, BUR)] + stack('FPGA-CCLK', 31.9, 4.175) + \
    stack('BTN', 29.825, 5.975) + stack('BTN', 35.95, 5.55) + [V('BTN', 29.825, 5.975, L3, L4, BUR), V('BTN', 35.95, 5.55, L3, L4, BUR)]

# segments of model_base that go (net, a, b) -- matched exactly, each must exist once
DEL = []
DEL += [('D13', (29.2, 10.275), (30.575, 9.375)), ('D13', (30.575, 9.375), (32.075, 9.375)),
        ('D13', (32.075, 9.375), (32.45, 9.075))]
DEL += [('D11', (32.45, 9.4), (32.9, 9.4)), ('D11', (32.9, 9.4), (33.25, 9.075)), ('D11', (28.975, 10.875), (30.55, 10.15))]
DEL += [('D14', (29.0, 6.675), (30.2, 7.875)), ('D14', (30.2, 7.875), (30.425, 7.875)), ('D14', (30.425, 7.875), (30.6, 8.05)),
        ('D14', (30.6, 8.05), (30.8, 8.275)), ('D14', (32.375, 8.3), (32.45, 8.275)), ('D14', (30.8, 8.275), (32.375, 8.3), L3)]
DEL += [('D15', (29.775, 8.225), (30.325, 8.775), L3), ('D15', (30.325, 8.775), (31.35, 8.775), L3),
        ('D15', (31.35, 8.775), (31.375, 8.8), L3), ('D15', (31.375, 8.8), (31.4, 8.8), L3),
        ('D15', (31.4, 8.8), (31.55, 8.95), L3), ('D15', (31.55, 8.95), (31.675, 9.1), L3)]
DEL += [('D12', (32.35, 8.875), (33.175, 8.35), L3), ('D12', (33.175, 8.35), (33.25, 8.275))]
DEL += [('D8', (34.525, 8.8), (34.525, 9.95)), ('D8', (34.525, 8.8), (34.95, 8.375))]
DEL += [('LED0_B', (32.95, 7.625), (37.5, 7.625), L3), ('A4', (29.125, 7.425), (37.375, 7.325), L3)]
DEL += [('LED1', (32.25, 6.85), (32.55, 7.15)), ('LED1', (32.55, 7.15), (33.5, 7.15)), ('LED1', (33.5, 7.15), (34.575, 6.65)),
        ('LED1', (26.9, 6.975), (32.125, 6.975), L3), ('LED1', (32.125, 6.975), (32.25, 6.85), L3)]
DEL += [('N$LD1A', (33.15, 5.025), (33.275, 5.95))]
BTN_DEL = [(29.175, 6.1), (29.95, 6.875), (31.875, 6.875), (32.125, 7.125), (32.275, 7.125), (32.45, 7.3), (32.475, 7.3),
           (32.5, 7.325), (34.525, 7.325), (35.5, 6.875), (37.55, 6.875)]
DEL += [('BTN', BTN_DEL[i], BTN_DEL[i + 1]) for i in range(len(BTN_DEL) - 1)]
CCLK_DEL = [(27.4, 5.925), (27.625, 5.9), (27.875, 5.9), (28.475, 6.5), (29.05, 6.5), (29.1, 6.525), (30.275, 7.7), (30.475, 7.7), (30.5, 7.725),
            (30.525, 7.725), (30.6, 7.8), (31.9, 7.8), (32.0, 7.9), (37.5, 7.9), (37.55, 7.925), (37.575, 7.95),
            (37.6, 7.95), (37.675, 8.025), (37.675, 8.05), (37.725, 8.1)]
DEL += [('FPGA-CCLK', CCLK_DEL[i], CCLK_DEL[i + 1]) for i in range(len(CCLK_DEL) - 1)]
DEL_NETS_ALL_TOP = ('D9', 'D10')          # every Top track of these two nets is re-emitted (net swap)
DEL_VIAS = [('D14', 30.8, 8.275), ('D14', 32.375, 8.3), ('D15', 31.675, 9.1), ('D12', 33.175, 8.35), ('LED1', 32.25, 6.85)]

SILK_EDITS = [{'from': [30.85, 7.28, 39.15, 7.28], 'to': [[30.85, 7.28, 31.65, 7.28], [35.87, 7.28, 39.15, 7.28]]}]


def same_seg(t, a, b):
    s = {(round(t['x1'], 3), round(t['y1'], 3)), (round(t['x2'], 3), round(t['y2'], 3))}
    return s == {(round(a[0], 3), round(a[1], 3)), (round(b[0], 3), round(b[1], 3))}


def model_parts():
    """model_base + 8 south U3 balls re-netted SDRAM-Dn + R127-R134 pads + R83 pads moved"""
    M = load(os.path.join(SR, 'model_base.json'))
    inv = {v: k for k, v in BALL.items()}
    for p in M['pads']:
        if p['ref'] == 'U3' and p['pad'] in inv:
            b = inv[p['pad']]
            assert p['net'] == 'D%d' % b, (p['pad'], p['net'])
            p['net'] = sd(b)
        if p['ref'] == 'R83':
            x, y = R83P1 if p['pad'] == '1' else R83P2
            p['x'], p['y'] = x, y
    parts = []
    for b in sorted(POS):
        (x1, y1), (x2, y2) = PADS[b]
        for pad, net, x, y in (('1', sd(b), x1, y1), ('2', 'D%d' % b, x2, y2)):
            M['pads'].append(dict(ref=REF[b], pad=pad, net=net, x=x, y=y, shape='rect', w=0.3, h=0.3, layers=[T],
                                  drill=0.0, plated=False))
        parts.append(dict(ref=REF[b], bit=b, rot=270, cx=x1, cy=round((y1 + y2) / 2, 4), pad1=[x1, y1], pad2=[x2, y2],
                          net1=sd(b), net2='D%d' % b, side='Top', pattern='R0201', value='22R', mpn='RC0201FR-0722RL'))
    parts.sort(key=lambda q: q['bit'])
    return M, parts


def final(M):
    F = copy.deepcopy(M)
    used = [0] * len(DEL)
    keep = []
    for t in F['tracks']:
        if t['net'] in DEL_NETS_ALL_TOP and t['layer'] == T:
            continue
        hit = False
        for i, d in enumerate(DEL):
            n, a, b = d[:3]
            lay = d[3] if len(d) > 3 else T
            if t['net'] == n and t['layer'] == lay and same_seg(t, a, b):
                used[i] += 1
                hit = True
                break
        if not hit:
            keep.append(t)
    miss = [DEL[i] for i in range(len(DEL)) if used[i] != 1]
    assert not miss, miss
    F['tracks'] = keep + [dict(t) for t in ADD]
    n0 = len(F['vias'])
    F['vias'] = [v for v in F['vias'] if not any(v['net'] == n and abs(v['x'] - x) < 1e-3 and abs(v['y'] - y) < 1e-3
                                                  for n, x, y in DEL_VIAS)]
    assert n0 - len(F['vias']) == 2 * len(DEL_VIAS), n0 - len(F['vias'])
    F['vias'] += [dict(v) for v in ADD_VIAS]
    return F


def trim_silk():
    S = load(os.path.join(HERE, 'silk_orig.json'))
    out, n = [], 0
    for s in S:
        if s['kind'] == 'track':
            q = s['seg']
            hit = None
            for e in SILK_EDITS:
                if all(abs(a - b) < 0.01 for a, b in zip(q[:4], e['from'])):
                    hit = e
            if hit:
                n += 1
                w = q[4]
                for t in hit['to']:
                    out.append({'kind': 'track', 'seg': [t[0], t[1], t[2], t[3], w],
                                'box': [min(t[0], t[2]) - w / 2, min(t[1], t[3]) - w / 2, max(t[0], t[2]) + w / 2,
                                        max(t[1], t[3]) + w / 2]})
                continue
        out.append(s)
    assert n == len(SILK_EDITS), n
    return out


def comps(parts):
    D = load(os.path.join(HERE, 'comps_base.json'))
    refs = {q['ref'] for q in parts}
    D['comps'] = [c for c in D['comps'] if c['ref'] not in refs] + [
        {'ref': q['ref'], 'layer': 'TOP', 'rot': float(q['rot']), 'pattern': 'R0201'} for q in parts]
    return D


if __name__ == '__main__':
    M, parts = model_parts()
    F = final(M)
    plan = diff_plan(M, F)
    save(M, os.path.join(HERE, 'model_parts.json'))
    save(plan, os.path.join(HERE, 'plan_hand.json'), 0)
    P = apply(copy.deepcopy(M), plan)
    save(P, os.path.join(HERE, 'model_hand.json'))
    save(plan, os.path.join(HERE, 'plan.json'), 0)
    save(P, os.path.join(HERE, 'model_placed.json'))
    rv = {vk(v) for v in plan['remove_vias']}
    save({'vias': [dict(v, **{'from': v['span'][0], 'to': v['span'][-1]}) for v in M['vias'] if vk(v) not in rv]},
         os.path.join(HERE, 'hole_in.json'))
    tk2 = lambda t: (t['net'], t['layer'], frozenset({(round(t['x1'], 3), round(t['y1'], 3)), (round(t['x2'], 3), round(t['y2'], 3))}), round(t['w'], 4))
    vk2 = lambda v: (v['net'], round(v['x'], 3), round(v['y'], 3), tuple(vspan(v)), v['size'], v['hole'])
    print('model_placed vs design final: tracks sym-diff %d, vias sym-diff %d' % (
        len({tk2(t) for t in P['tracks']} ^ {tk2(t) for t in F['tracks']}), len({vk2(v) for v in P['vias']} ^ {vk2(v) for v in F['vias']})))
    save(parts, os.path.join(HERE, 'parts.json'), 1)
    save(comps(parts), os.path.join(HERE, 'comps_r2b.json'))
    save(trim_silk(), os.path.join(HERE, 'silk.json'), 0)
    save(SILK_EDITS, os.path.join(HERE, 'silk_edits.json'), 1)
    save([dict(ref='R83', rot=R83['rot'], x=R83['x'], y=R83['y'], pad1=list(R83P1), pad2=list(R83P2), net1='LED1',
               net2='N$LD1A', pattern='R0402', was=dict(rot=180, x=34.2, y=6.3, pad1=[34.85, 6.3], pad2=[33.55, 6.3]))],
         os.path.join(HERE, 'moves.json'), 1)
    print('hand plan: %d rm, %d rmv, %d tracks, %d vias' % (len(plan['remove']), len(plan['remove_vias']),
                                                           len(plan['tracks']), len(plan['vias'])))
