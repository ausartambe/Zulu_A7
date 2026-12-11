"""planner C plan builder: python -B build.py <out_plan.json> [extra.json ...]
removals are copied verbatim from C/place/base_moved.json (board orientation); extra.json files are merged
(router outputs / hand edits: keys tracks, vias, remove, remove_vias)."""
import json, sys, math
sys.dont_write_bytecode = True
BM = 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_4/tools/route/rev4/jtag/C/place/base_moved.json'
B = json.load(open(BM))
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
BOT, L4 = 'Bottom Layer', 'L4-SIG'
P = {'moves': [], 'remove': [], 'remove_vias': [], 'tracks': [], 'vias': []}
TOL = 2e-3

def same(a, b):
    return abs(a[0] - b[0]) < TOL and abs(a[1] - b[1]) < TOL

def rt(net, layer, a, b, w=None):
    hit = [t for t in B['tracks'] if t['net'] == net and t['layer'] == layer and (w is None or abs(t['w'] - w) < 1e-4) and
           ((same((t['x1'], t['y1']), a) and same((t['x2'], t['y2']), b)) or (same((t['x1'], t['y1']), b) and same((t['x2'], t['y2']), a)))]
    assert len(hit) == 1, ('track', net, layer, a, b, len(hit))
    if hit[0] not in P['remove']:
        P['remove'].append(dict(hit[0]))

def rv(net, x, y, first=None, last=None):
    hit = [v for v in B['vias'] if v['net'] == net and same((v['x'], v['y']), (x, y)) and
           (first is None or v['span'][0] == first) and (last is None or v['span'][-1] == last)]
    assert len(hit) >= 1, ('via', net, x, y, first, last)
    for v in hit:
        if v not in P['remove_vias']:
            P['remove_vias'].append(dict(v))

def at(net, layer, w, *pts):
    for a, b in zip(pts, pts[1:]):
        P['tracks'].append({'net': net, 'layer': layer, 'w': w, 'x1': round(a[0], 4), 'y1': round(a[1], 4),
                            'x2': round(b[0], 4), 'y2': round(b[1], 4)})

KIND = {'th': (0.35, 0.20, 'Top Layer', 'Bottom Layer'), 'L5B': (0.30, 0.15, 'L5-VCC3V3', 'Bottom Layer'),
        'L4L5': (0.30, 0.15, 'L4-SIG', 'L5-VCC3V3'), 'L3L4': (0.27, 0.15, 'L3-SIG', 'L4-SIG'),
        'L2L3': (0.30, 0.15, 'L2-GND', 'L3-SIG'), 'TL2': (0.30, 0.15, 'Top Layer', 'L2-GND')}

def av(net, x, y, kind):
    s, h, f, t = KIND[kind]
    P['vias'].append({'net': net, 'x': round(x, 4), 'y': round(y, 4), 'size': s, 'hole': h, 'from': f, 'to': t})

# ---------------------------------------------------------------- C13 (owner site, turned 180)
rt('GND', BOT, (1.75, 21.44), (1.75, 22.25))          # old C13-1 to its via, under JP4-1
rv('GND', 1.75, 22.25)                                 # that GND through via, plane-only after the move
rv('VCC3V3', 3.025, 21.05)                             # old C13-2 laser-in-pad, 0.19 hole-hole to JP4-2
at('VCC3V3', BOT, 0.3, (1.3001, 19.59), (1.3001, 17.75))  # C13-2 south, out of the X3 G2 ring (L5 keep-out)
av('VCC3V3', 1.3001, 17.75, 'L5B')
at('GND', BOT, 0.4, (2.9999, 19.59), (4.6, 19.59))    # C13-1 -> C149-1 (GND TH 5.10,20.30)
# ---------------------------------------------------------------- C11 (slid 0.65 west, GND TH kept between pads)
rt('GND', BOT, (4.6499, 21.39), (4.6499, 22.15))
rv('VCC3V3', 5.675, 21.05)                             # old C11-2 laser-in-pad, 0.08 hole-hole to JP4-3
at('GND', BOT, 0.3, (3.9999, 22.34), (4.6499, 22.15))
av('VCC3V3', 5.2999, 22.34, 'L5B')                    # C11-2 laser in pad
# ---------------------------------------------------------------- C12 (slid 0.65 west, GND TH kept between pads)
rt('GND', BOT, (6.9498, 21.39), (6.9498, 22.14))
at('GND', BOT, 0.3, (6.2998, 22.34), (6.9498, 22.14))
rt('VCC3V3', BOT, (7.62, 21.38), (8.2498, 21.39))
at('VCC3V3', BOT, 0.2, (7.62, 21.38), (7.5998, 22.34))
# ---------------------------------------------------------------- R35 (turned 180; both THs kept)
rt('VCC3V3', BOT, (9.92, 21.38), (10.5498, 21.39))
at('VCC3V3', BOT, 0.2, (9.92, 21.38), (9.92, 22.34))
rt('SD-CMD', BOT, (9.2498, 21.39), (10.1, 20.55))
at('SD-CMD', BOT, 0.0762, (10.1, 20.55), (10.95, 22.2))
# ---------------------------------------------------------------- VU: loop over U7 (under JP3-1) -> under the pin row
LOOP = [(8.175, 19.8), (8.3, 20.075), (8.425, 20.2), (8.45, 20.2), (8.475, 20.225), (8.5, 20.225), (8.525, 20.25), (9.275, 20.25),
        (9.3, 20.225), (9.325, 20.225), (9.35, 20.2), (9.375, 20.2), (9.475, 20.1), (9.5, 20.05), (9.5, 20.025), (9.525, 20.0),
        (9.625, 19.8)]
for a, b in zip(LOOP, LOOP[1:]):
    rt('VU', BOT, a, b)
at('VU', BOT, 0.4, (9.325, 18.3), (9.125, 18.1), (8.15, 18.1), (7.95, 18.3), (7.95, 19.1))
# ---------------------------------------------------------------- R34 at the owner's site (rot 90)
# VCC3V3: the four old lasers are left behind; one laser in R34-7 + a strap down the VCC3V3 column
for x in (10.825, 12.025, 12.825, 13.225):
    rv('VCC3V3', x, 18.05)
av('VCC3V3', 15.3199, 17.99, 'L5B')
at('VCC3V3', BOT, 0.2, (15.3199, 17.1899), (15.3199, 19.59))
# VCC1V0 0.4 diagonal (crosses the VCC3V3 column) -> straight up between the two pad columns, then round JP3-3
for a_, b_ in [((14.325, 16.15), (15.375, 20.55)), ((15.375, 20.55), (15.375, 20.575)), ((15.375, 20.575), (15.4, 20.6)),
               ((15.4, 20.6), (15.4, 20.625)), ((15.4, 20.625), (15.425, 20.65)), ((15.425, 20.65), (15.425, 20.95)),
               ((15.4, 20.975), (15.425, 20.95)), ((15.4, 20.975), (15.4, 21.0)), ((15.375, 21.025), (15.4, 21.0)),
               ((15.375, 21.025), (15.375, 21.05)), ((14.65, 21.775), (15.375, 21.05)), ((14.525, 22.725), (14.65, 21.775))]:
    rt('VCC1V0', BOT, a_, b_)
at('VCC1V0', BOT, 0.4, (14.325, 16.15), (14.45, 16.4), (14.45, 19.9), (15.375, 20.85), (14.7, 21.85), (14.525, 22.725))
# SD-DAT0: chain to the old pad-1 spot -> along y 17.60 into R34-1
for a_, b_ in [((10.125, 17.9), (10.875, 17.15)), ((10.125, 17.9), (10.125, 18.325)), ((10.125, 18.325), (10.825, 19.85)),
               ((10.62, 20.1899), (11.0, 19.8099)), ((10.62, 20.1899), (11.02, 20.1899))]:
    rt('SD-DAT0', BOT, a_, b_)
at('SD-DAT0', BOT, 0.0762, (10.875, 17.15), (11.2, 17.6), (12.5, 17.6), (13.2, 17.3))
# SD-DAT1: bottom chain over JP3-2/JP3-3 -> L4 trunk under the row; R34-2 tapped on Bottom from the kept stack
for a_, b_ in [((11.45, 19.1), (11.45, 20.16)), ((11.4201, 20.1899), (11.45, 20.16)), ((11.4201, 20.1899), (11.4201, 20.3201)),
               ((11.4201, 20.3201), (11.9, 20.8)), ((11.9, 20.8), (14.95, 20.8)), ((11.4201, 20.1899), (11.8201, 20.1899))]:
    rt('SD-DAT1', BOT, a_, b_)
rv('SD-DAT1', 14.95, 20.8)                             # L4-L5 + L5-Bottom pair, nothing left on L5/Bottom
at('SD-DAT1', L4, 0.0762, (11.45, 19.1), (14.5, 19.1), (14.95, 20.8))
at('SD-DAT1', BOT, 0.0762, (11.45, 19.1), (12.56, 17.99), (13.3, 17.99))
# SD-DAT2: bottom chain (crosses R34-1/-2) -> from its kept stack up the lane between R34-1/-2 and VCC1V0 into R34-3
for a_, b_ in [((13.4, 16.75), (13.85, 16.3)), ((13.4, 16.75), (13.525, 17.55)), ((13.525, 17.55), (13.825, 17.85)),
               ((13.825, 17.85), (13.825, 18.925)), ((13.6, 19.15), (13.825, 18.925)), ((13.1, 19.15), (13.6, 19.15)),
               ((12.95, 19.3), (13.1, 19.15)), ((12.95, 19.3), (12.95, 19.525)), ((12.925, 19.55), (12.95, 19.525)),
               ((12.8, 19.85), (12.925, 19.55))]:
    rt('SD-DAT2', BOT, a_, b_)
at('SD-DAT2', BOT, 0.0762, (13.85, 16.3), (14.11, 16.56), (14.11, 18.6), (13.9, 18.79))   # its stack kept; up the 0.28 lane
# SD-DAT3: stack now in R34-4; the dog-leg to the old pad spot goes
rt('SD-DAT3', BOT, (13.25, 19.45), (13.25, 19.9599))
rt('SD-DAT3', BOT, (13.02, 20.1899), (13.25, 19.9599))
rt('SD-DAT3', BOT, (13.02, 20.1899), (13.42, 20.1899))
# ---------------------------------------------------------------- TDI: the old JP4-1 hole was the Top <-> L4 link
av('TDI', 61.76, 3.72, 'th')

# ---------------------------------------------------------------- dead east-end spurs to the old JP3-1 / JP3-2 holes
TOP = 'Top Layer'
rt('TCK', TOP, (60.228, 19.378), (61.76, 20.91))
rt('TCK', TOP, (61.76, 20.91), (61.76, 21.68))
rt('TMS', TOP, (60.15, 18.578), (62.0, 19.5))
rt('TMS', TOP, (62.0, 19.5), (64.3, 21.68))

for f in sys.argv[2:]:
    X = json.load(open(f))
    for t in X.get('remove', []):
        rt(t['net'], t['layer'], (t['x1'], t['y1']), (t['x2'], t['y2']), t['w'])
    for v in X.get('remove_vias', []):
        rv(v['net'], v['x'], v['y'], v['span'][0] if 'span' in v else v['from'], v['span'][-1] if 'span' in v else v['to'])
    for t in X.get('tracks', []):
        P['tracks'].append({k: t[k] for k in ('net', 'layer', 'w', 'x1', 'y1', 'x2', 'y2')})
    for v in X.get('vias', []):
        sp = v['span'] if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]
        P['vias'].append({'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole'], 'from': sp[0], 'to': sp[-1]})
json.dump(P, open(sys.argv[1], 'w'), indent=1)
print('remove %d tracks, %d vias; add %d tracks, %d vias -> %s' % (len(P['remove']), len(P['remove_vias']), len(P['tracks']), len(P['vias']), sys.argv[1]))
