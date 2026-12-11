"""build_plan.py -- planner C: write spec.json, plan_twin.json and spots.json for the chosen LD6 / R136 placement,
then pre-check every new copper item against other-net copper on its layers (judge.gap) and new-via hole spacing.
Read-only on the project; writes only into this folder.   python -B build_plan.py"""
import json, math, os, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
T = 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_3/tools'
sys.path.insert(0, T); sys.path.insert(0, T + '/route/rev2/judge'); sys.path.insert(0, T + '/route/rev3/ld6/harness')
import ld6lib as L
import judge as J

LY = float(os.environ.get('LY', '20.525'))     # LD6 origin y (scan knob)
LD6 = {'x': 27.875, 'y': LY, 'rot': 0}
R136 = {'x': 27.3, 'y': 21.42, 'rot': 0, 'layer': 'TOP'}
DOT = {'x': 28.675, 'y': 21.475}
LABEL = {'x': 24.07, 'y': 20.92, 'rot': 0, 'height': 0.80, 'width': 0.15}
K = (28.6751, LY)            # LD6-K pad centre at this placement (checked below)
A = (27.0749, LY)
R1 = (27.0, 21.42)
R2 = (27.6, 21.42)
VCC_VIA = (25.7, 20.575)     # existing VCC3V3 Top..L5 stack, tied to C155-2

W3 = 0.0762
FT_L3_A = [(34.15, 19.4), (35.9, 19.4), (36.1, 19.6), (36.9, 19.6), (37.05, 19.45), (37.65, 19.45), (37.9, 19.7),
           (37.9, 20.0), (37.45, 20.45), (36.45, 20.45), (36.36, 20.36), (34.79, 20.36), (34.05, 21.1), (32.7, 21.1),
           (32.45, 21.35)]
BUR1 = (32.45, 21.35)
BUR2 = (31.9, 21.9)
FT_L4 = [BUR1, BUR2]
FT_L3_B = [BUR2, (31.38, 22.42), (29.1, 22.42), (29.0, 22.32), (29.0, round(LY + 0.325, 4)), K]


def chain(net, layer, w, pts):
    return [{'net': net, 'layer': layer, 'w': w, 'x1': a[0], 'y1': a[1], 'x2': b[0], 'y2': b[1]}
            for a, b in zip(pts, pts[1:])]


def via(net, p, size, frm, to):
    return {'net': net, 'x': p[0], 'y': p[1], 'size': size, 'hole': 0.15, 'from': frm, 'to': to}


tracks = chain('FT-RXTX-LED', 'L3-SIG', W3, FT_L3_A) + chain('FT-RXTX-LED', 'L4-SIG', W3, FT_L4) + \
    chain('FT-RXTX-LED', 'L3-SIG', W3, FT_L3_B) + \
    chain('NetLD6_A', 'Top Layer', 0.1, [R2, (R2[0], round(A[1] + 0.55, 4)), (round(R2[0] - 0.2, 4), round(A[1] + 0.35, 4))]) + \
    chain('VCC3V3', 'Top Layer', 0.1, [VCC_VIA, (VCC_VIA[0] + (R1[1] - VCC_VIA[1]), R1[1]), R1])
vias = [via('FT-RXTX-LED', BUR1, 0.27, 'L3-SIG', 'L4-SIG'), via('FT-RXTX-LED', BUR2, 0.27, 'L3-SIG', 'L4-SIG'),
        via('FT-RXTX-LED', K, 0.3, 'Top Layer', 'L2-GND'), via('FT-RXTX-LED', K, 0.3, 'L2-GND', 'L3-SIG')]

M = json.load(open(L.CURRENT))
KEEP_T = {('FT-RXTX-LED', 'L3-SIG', 0.0762, (31.75, 19.1), (32.05, 19.8)),
          ('FT-RXTX-LED', 'L3-SIG', 0.0762, (32.05, 19.8), (32.4, 19.8)),
          ('FT-RXTX-LED', 'L3-SIG', 0.0762, (32.4, 19.8), (33.6, 19.4)),
          ('FT-RXTX-LED', 'L3-SIG', 0.0762, (33.6, 19.4), (34.15, 19.4))}
rm_keys = set(L.tk({'net': n, 'layer': l, 'w': w, 'x1': a[0], 'y1': a[1], 'x2': b[0], 'y2': b[1]})
              for n, l, w, a, b in L.OLD_TRACKS if (n, l, w, a, b) not in KEEP_T)
remove = [{k: t[k] for k in ('net', 'layer', 'w', 'x1', 'y1', 'x2', 'y2')} for t in M['tracks'] if L.tk(t) in rm_keys]
ovk = set(L.old_via_keys())
remove_vias = [{'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole'], 'span': L.span(v)}
               for v in M['vias'] if L.vk(v) in ovk]
assert len(remove) == len(rm_keys) == 5, (len(remove), len(rm_keys))
assert len(remove_vias) == 6, len(remove_vias)

plan = {'_comment': 'Fab B Rev 3 LD6 move, planner C: LD6 rot 0 (K east) at (27.875, 20.525) west of X1, R136 rot 0 at '
                    '(27.3, 21.42) above LD6; FT-RXTX-LED keeps its U2-54 source and first 4 L3 tracks, runs '
                    'L3 round the east end of CHAN19, hops CHAN11 on L4 (2 buried L3-L4) and lands in LD6-K with a '
                    'Top-L2 + L2-L3 microvia stack in the pad; R136-1 fed from the existing VCC3V3 stack at '
                    '(25.7, 20.575) on Top; old LD6/R136 hook-up removed',
        'moves': [], 'remove': remove, 'remove_vias': remove_vias, 'tracks': tracks, 'vias': vias}
json.dump({'LD6': LD6, 'R136': R136}, open(os.path.join(HERE, 'spec.json'), 'w'), indent=1)
json.dump(plan, open(os.path.join(HERE, 'plan_twin.json'), 'w'), indent=1)
json.dump({'_comment': 'planner C: label west of LD6-A (only free side), cathode dot north of LD6-K (the riding dot '
                       'would sit beside X1-MH1)', 'label': LABEL, 'dot': DOT},
          open(os.path.join(HERE, 'spots.json'), 'w'), indent=1)

# ---------------------------------------------------------------- pre-check on base - removals + moves + new copper
bp = {(p['ref'], p['pad']): p for p in M['pads']}
newp = {}
for ref, pl in (('LD6', LD6), ('R136', R136)):
    for q in L.place_pads(bp, ref, pl['x'], pl['y'], pl['rot'], pl.get('layer', 'TOP')):
        newp[(ref, q['pad'])] = q
assert abs(newp[('LD6', 'K')]['x'] - K[0]) < 1e-4 and abs(newp[('LD6', 'A')]['x'] - A[0]) < 1e-4
assert abs(newp[('R136', '1')]['x'] - R1[0]) < 1e-4 and abs(newp[('R136', '2')]['x'] - R2[0]) < 1e-4
pads = [newp.get((p['ref'], p['pad']), p) for p in M['pads']]
rt = set(L.tk(t) for t in remove); rv = set(L.vk(v) for v in remove_vias)
otr = [t for t in M['tracks'] if L.tk(t) not in rt]
ovs = [dict(v, span=L.span(v)) for v in M['vias'] if L.vk(v) not in rv]
nv = [dict(v, span=L.span(v)) for v in vias]
objs = [('p', p, J.pad_layers(p)) for p in pads] + [('t', t, [t['layer']]) for t in otr] + \
       [('v', v, v['span']) for v in ovs]
newo = [('t', t, [t['layer']]) for t in tracks] + [('v', v, v['span']) for v in nv] + \
       [('p', q, q['layers']) for q in newp.values()]
worst = []
for kn, n, ln in newo:
    if kn == 'v' and n['span'] == ['Top Layer', 'L2-GND'] and False:
        pass
    bn = J.bbox(kn, n)
    rows = []
    for ko, o, lo in objs + [x for x in newo if x[1] is not n]:
        if o['net'] == n['net'] or not set(ln) & set(lo):
            continue
        b = J.bbox(ko, o)
        if b[0] > bn[2] + 1 or b[2] < bn[0] - 1 or b[1] > bn[3] + 1 or b[3] < bn[1] - 1:
            continue
        rows.append((round(J.gap(kn, n, ko, o), 4), J.desc(ko, o)))
    rows.sort()
    if rows:
        worst.append((rows[0][0], J.desc(kn, n), rows[0][1]))
worst.sort()
print('new copper vs other nets, worst 14:')
for w in worst[:14]:
    print('  %.4f  %s  <->  %s' % w)
# hole to hole for new vias (edge to edge, shared layers)
allv = [(v, v['span']) for v in ovs] + [(p, J.pad_layers(p)) for p in pads if p.get('drill', 0) > 0]
hh = []
for v in nv:
    for o, lo in allv + [(x, x['span']) for x in nv if x is not v]:
        if not set(v['span']) & set(lo):
            continue
        if abs(o['x'] - v['x']) < 1e-6 and abs(o['y'] - v['y']) < 1e-6 and o['net'] == v['net']:
            continue
        hole_o = o.get('hole', o.get('drill', 0))
        d = math.hypot(o['x'] - v['x'], o['y'] - v['y']) - v['hole'] / 2 - hole_o / 2
        if d < 0.5:
            hh.append((round(d, 4), (v['x'], v['y'], v['span'][0], v['span'][-1]), (o.get('net'), o['x'], o['y'], lo[0], lo[-1])))
hh.sort()
print('new via hole-to-hole (shared layers), worst:', hh[:4])
