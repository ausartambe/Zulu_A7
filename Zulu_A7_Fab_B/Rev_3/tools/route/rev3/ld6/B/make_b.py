"""make_b.py -- planner B (bottom resistor) for the Fab B Rev 3 LD6 move.  Writes only into route/rev3/ld6/B/.

    python -B tools/route/rev3/ld6/B/make_b.py [variant]        variant: column (default) | through

Placement (place_ld6.py): LD6 Top rot 180 (K west) at (27.80, 21.10) in the band west of X1; R136 Bottom rot 0 at
(28.05, 20.95), R136-2 straight under the NetLD6_A crossing inside LD6-A, R136-1 on its own L5-Bottom laser.
Copper (twin plan on base_moved, moves []):
  FT-RXTX-LED  keeps the U2-54 Top-L2 + L2-L3 source stack and the first four old L3 tracks up to (34.15, 19.40);
               new L3 east round the CHAN19 L3-L4 via (37.50, 19.80), west between LED2 and X1-MH2, an L3-L4 buried
               hop under CHAN11 (32.55, 21.05) -> (31.83, 21.80), west on L3 north of X1-MH1 and down into the band
               to a Top-L2 + L2-L3 stack inside LD6-K.  4 new vias, all off the planes but the LD6-K stack.
  NetLD6_A     column : Top-L2 / L2-L3 / L3-L4 / L4-L5 / L5-Bot stacked at one point inside LD6-A and R136-2 (no track).
               through: one 0.35/0.20 through via beside the pads, Top and Bottom stubs.
  VCC3V3       R136-1: one L5-Bottom laser in the pad, onto the L5 plane.
  removed      the old L3 tail (34.15, 19.40)-(34.45, 19.70), the old LD6-K stack, the old R136 Top tracks and
               the old 4-level VCC3V3 stack (all ld6lib OLD_* items except the four kept L3 tracks).
Then a quick exact margin pre-check of every new item (judge.gap), and the label spot.
"""
import json
import math
import os
import subprocess
import sys

sys.dont_write_bytecode = True
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
HERE = os.path.dirname(os.path.abspath(__file__))
REV3 = 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_3'
TOOLS = REV3 + '/tools'
sys.path.insert(0, TOOLS + '/route/rev3/ld6/harness')
sys.path.insert(0, TOOLS)
sys.path.insert(0, TOOLS + '/route/rev2/judge')
import ld6lib as L  # noqa: E402

VARIANT = sys.argv[1] if len(sys.argv) > 1 else 'column'
OUT = os.path.join(HERE, VARIANT)
os.makedirs(OUT, exist_ok=True)

LD6 = {'x': 27.80, 'y': 21.10, 'rot': 180}
R136 = {'x': 28.05, 'y': 20.95, 'rot': 0, 'layer': 'BOTTOM'}
if VARIANT == 'through':
    R136 = {'x': 28.05, 'y': 21.70, 'rot': 0, 'layer': 'BOTTOM'}
SPEC = {'_comment': 'planner B (%s): LD6 Top rot 180 (K west) west of X1, R136 on the Bottom' % VARIANT,
        'LD6': LD6, 'R136': R136}
W = 0.0762


def T(net, layer, pts, w=W):
    return [{'net': net, 'layer': layer, 'w': w, 'x1': a[0], 'y1': a[1], 'x2': b[0], 'y2': b[1]} for a, b in zip(pts, pts[1:])]


def V(net, x, y, fr, to):
    size = 0.35 if (fr, to) == ('Top Layer', 'Bottom Layer') else (0.27 if (fr, to) == ('L3-SIG', 'L4-SIG') else 0.30)
    hole = 0.20 if size == 0.35 else 0.15
    return {'net': net, 'x': x, 'y': y, 'size': size, 'hole': hole, 'from': fr, 'to': to}


# ----------------------------------------------------------------------------------------------- copper
K = (27.25, 21.10)                 # Top-L2 + L2-L3 stack inside LD6-K (27.00, 21.10)
FT = 'FT-RXTX-LED'
tracks = []
tracks += T(FT, 'L3-SIG', [(34.15, 19.40), (35.85, 19.40), (36.07, 19.62), (37.20, 19.62), (37.35, 19.47), (37.65, 19.47),
                           (37.82, 19.64), (37.82, 19.96), (37.37, 20.41), (36.20, 20.41), (36.15, 20.36), (34.95, 20.36),
                           (34.26, 21.05), (32.55, 21.05)])
tracks += T(FT, 'L4-SIG', [(32.55, 21.05), (31.83, 21.80)])
tracks += T(FT, 'L3-SIG', [(31.83, 21.80), (31.205, 22.425), (29.15, 22.425), (28.425, 21.70), (27.825, 21.10), K])
vias = [V(FT, 32.55, 21.05, 'L3-SIG', 'L4-SIG'), V(FT, 31.83, 21.80, 'L3-SIG', 'L4-SIG'),
        V(FT, K[0], K[1], 'Top Layer', 'L2-GND'), V(FT, K[0], K[1], 'L2-GND', 'L3-SIG')]
r1 = (round(R136['x'] - 0.30, 4), R136['y'])      # R136-1 (rot 0: pad 1 at -0.30 x, same on the Bottom)
r2 = (round(R136['x'] + 0.30, 4), R136['y'])
vias.append(V('VCC3V3', r1[0], r1[1], 'L5-VCC3V3', 'Bottom Layer'))
if VARIANT == 'column':
    c = r2                                         # inside LD6-A (28.6001, 21.10) and R136-2
    for fr, to in (('Top Layer', 'L2-GND'), ('L2-GND', 'L3-SIG'), ('L3-SIG', 'L4-SIG'), ('L4-SIG', 'L5-VCC3V3'),
                   ('L5-VCC3V3', 'Bottom Layer')):
        vias.append(V('NetLD6_A', c[0], c[1], fr, to))
else:
    tv = (28.60, 21.82)                            # through via between LD6-A and R136-2, off both pads
    vias.append(V('NetLD6_A', tv[0], tv[1], 'Top Layer', 'Bottom Layer'))
    tracks += T('NetLD6_A', 'Top Layer', [(28.6001, 21.10), tv], 0.10)
    tracks += T('NetLD6_A', 'Bottom Layer', [tv, r2], 0.10)

KEEP_OLD = {(round(a[0], 4), round(a[1], 4), round(b[0], 4), round(b[1], 4)) for a, b in (
    ((31.75, 19.1), (32.05, 19.8)), ((32.05, 19.8), (32.4, 19.8)), ((32.4, 19.8), (33.6, 19.4)), ((33.6, 19.4), (34.15, 19.4)))}
remove = [{'net': n, 'layer': l, 'w': w, 'x1': a[0], 'y1': a[1], 'x2': b[0], 'y2': b[1]} for n, l, w, a, b in L.OLD_TRACKS
          if (a[0], a[1], b[0], b[1]) not in KEEP_OLD]
remove_vias = [{'net': n, 'x': x, 'y': y, 'size': s, 'hole': h, 'span': L.STACK[L.STACK.index(f):L.STACK.index(t) + 1]}
               for n, x, y, s, h, f, t in L.OLD_VIAS]
plan = {'_comment': 'planner B %s twin plan on B/%s/place/base_moved.json (moves [])' % (VARIANT, VARIANT),
        'moves': [], 'remove': remove, 'remove_vias': remove_vias, 'tracks': tracks, 'vias': vias}

# ----------------------------------------------------------------------------------------------- silk spot
# The riding dot (K + 0.975 west on LD6's axis) would take the only label room near LD6 (west of LD6-K, between the
# C155 openings and the X2 'C8' / 'C7' texts; above LD6 the 'C7' text leaves 0.56 mm, below it the U2 pins), so the
# LD6-owned dot is re-made under LD6-K (FabBLedDots.pas pattern: remove the old owned arc, add an owned arc) and the
# label goes west of LD6-K.  Ink box (rev3_silk.box_of, rot 0): (x - 0.075, y - 0.075, x + 2.2833, y + 0.875).
SPOTS = {'_comment': 'planner B: "LD6" label west of LD6-K (board text size); cathode dot moved under LD6-K',
         'label': {'x': 23.98, 'y': 20.88, 'rot': 0, 'height': 0.80, 'width': 0.15},
         'dot': {'x': 27.05, 'y': 20.17}}


def main():
    spec_p, plan_p, spots_p = OUT + '/spec.json', OUT + '/plan_twin.json', OUT + '/spots.json'
    json.dump(SPEC, open(spec_p, 'w', newline='\n'), indent=1)
    json.dump(plan, open(plan_p, 'w', newline='\n'), indent=1)
    json.dump(SPOTS, open(spots_p, 'w', newline='\n'), indent=1)
    r = subprocess.run([sys.executable, '-B', TOOLS + '/route/rev3/ld6/place_ld6.py', spec_p, L.CURRENT, OUT + '/place'],
                       capture_output=True, text=True, cwd=REV3)
    open(OUT + '/place.txt', 'w', newline='\n').write(r.stdout + r.stderr)
    print(r.stdout + r.stderr)
    if r.returncode:
        sys.exit(r.returncode)
    # quick exact pre-check: every new track / via against other-net copper on shared layers
    import judge as J
    import compose_plan as CP
    Bn = json.load(open(OUT + '/place/base_moved.json'))
    for v in Bn['vias']:
        v['span'] = L.span(v)
    Res = CP.apply(Bn, plan)
    for v in Res['vias']:
        v['span'] = L.span(v)
    new = [('t', t) for t in plan['tracks']] + [('v', dict(v, span=L.span(v))) for v in plan['vias']] + \
          [('p', p) for p in Res['pads'] if p['ref'] in L.MOVERS]
    objs = [('p', p) for p in Res['pads']] + [('t', t) for t in Res['tracks']] + [('v', v) for v in Res['vias']]

    def lays(k, o):
        return set(J.pad_layers(o)) if k == 'p' else ({o['layer']} if k == 't' else set(o['span']))
    worst = []
    for ka, a in new:
        ba = J.bbox(ka, a)
        best = (9.0, '')
        for kb, b in objs:
            if (b.get('net') or '') == (a.get('net') or '') and a.get('net'):
                continue
            if ka == 'p' and kb == 'p' and a['ref'] == b['ref']:
                continue
            if not (lays(ka, a) & lays(kb, b)):
                continue
            bb = J.bbox(kb, b)
            if bb[0] > ba[2] + 0.6 or ba[0] > bb[2] + 0.6 or bb[1] > ba[3] + 0.6 or ba[1] > bb[3] + 0.6:
                continue
            g = J.gap(ka, a, kb, b)
            if g < best[0]:
                best = (g, J.desc(kb, b))
        worst.append((round(best[0], 4), J.desc(ka, a), best[1]))
    worst.sort()
    print('pre-check, nearest other-net copper per new item (tightest 12):')
    for w in worst[:12]:
        print('  %.4f  %s  <->  %s' % w)
    tl = sum(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) for t in plan['tracks'])
    print('plan: remove %d tracks + %d vias, add %d tracks (%.3f mm) + %d vias' % (len(remove), len(remove_vias), len(tracks), tl, len(vias)))


if __name__ == '__main__':
    main()
