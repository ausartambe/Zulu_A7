"""review2 gate audit (2026-11-30): concrete tests of the r3 gates against the board's real rules (Rules6) and
synthetic probes. Runs the REAL gate scripts by subprocess on probe models/plans written next to this file.
Read only on the board; writes only into this folder (probe_*.json).

    python test_gates.py            (from anywhere)
"""
import copy
import json
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
R3 = os.path.normpath(os.path.join(HERE, '..', '..'))
TOOLS = os.path.normpath(os.path.join(R3, '..', '..', '..'))
sys.path.insert(0, TOOLS)
import route_conn as C  # noqa: E402

PY = sys.executable
MODEL = os.path.join(R3, 'model_placed.json')
MPARTS = os.path.join(R3, 'model_parts.json')
BASE = os.path.join(R3, '..', 'model_base.json')
PLAN = os.path.join(R3, 'plan.json')
REFS = ['R%d' % i for i in range(119, 135)] + ['R83']


def run(args):
    r = subprocess.run([PY] + args, capture_output=True, text=True, cwd=R3)
    return r.returncode, (r.stdout + r.stderr).strip().splitlines()


def dump(name, obj):
    p = os.path.join(HERE, name)
    json.dump(obj, open(p, 'w'))
    return p


def head(title):
    print('\n=== ' + title)


M = json.load(open(MODEL))
P = json.load(open(PLAN))

# ---------------------------------------------------------------------------------------------------------------
head('A. pad_gate corner web: old formula vs sharp-rect growth, the two Altium violations')
pads = {(p['ref'], p['pad']): p for p in M['pads']}
for a, b, altium in ((('R130', '2'), ('R133', '1'), 0.065), (('R132', '2'), ('R133', '1'), 0.086)):
    p, q = pads[a], pads[b]
    gx = abs(p['x'] - q['x']) - (p['w'] + q['w']) / 2
    gy = abs(p['y'] - q['y']) - (p['h'] + q['h']) / 2
    old = math.hypot(max(gx, 0), max(gy, 0)) - 0.10
    new = math.hypot(max(gx - 0.10, 0), max(gy - 0.10, 0))
    print('  %s-%s vs %s-%s: axis gaps gx %.4f gy %.4f | pad_gate web %.4f (PASS) | sharp-rect web %.4f | Altium %.3f'
          % (a[0], a[1], b[0], b[1], gx, gy, old, new, altium))

# ---------------------------------------------------------------------------------------------------------------
head('B. hole-to-hole: same-net via next to a PTH drill (rule HoleToHoleClearance is NETSCOPE AnyNet, 0.24)')
x2 = pads[('X2', '4')]                       # GND, circle 1.7, drill 1.0
vx = x2['x'] + x2['drill'] / 2 + 0.075 + 0.10   # laser hole edge 0.10 from the PTH drill edge
probe = {'remove': [], 'remove_vias': [], 'tracks': [],
         'vias': [{'net': 'GND', 'x': round(vx, 4), 'y': x2['y'], 'size': 0.30, 'hole': 0.15, 'from': 'Top Layer', 'to': 'L2-GND'}]}
pp = dump('probe_hole_plan.json', probe)
print('  probe: GND laser via at (%.3f, %.3f), hole edge 0.100 from X2-4 (GND) drill edge' % (vx, x2['y']))
rc, out = run([os.path.join(TOOLS, 'route_check.py'), pp, MODEL, '--clear', '0.0762'])
print('  route_check rc %d: %s' % (rc, ' | '.join(l for l in out if 'violations' in l or 'hole' in l or l in ('PASS', 'FAIL'))))
rc, out = run([os.path.join(TOOLS, 'hole_gate.py'), pp, os.path.join(R3, 'hole_in.json')])
print('  hole_gate (model hole_in.json, as gates.sh) rc %d: %s' % (rc, ' | '.join(out)))
probe['vias'][0]['net'] = 'D11'
pp2 = dump('probe_hole_plan_othernet.json', probe)
rc, out = run([os.path.join(TOOLS, 'route_check.py'), pp2, MODEL, '--clear', '0.0762'])
print('  control, same via on net D11: route_check rc %d: %s' % (rc, ' | '.join(l for l in out if 'hole-hole' in l)))
# the real plan: distance of every plan via hole to every drilled pad (any net)
dm = min((math.hypot(v['x'] - p['x'], v['y'] - p['y']) - v['hole'] / 2 - p['drill'] / 2, v['net'], p['ref'] + '-' + p['pad'])
         for v in P['vias'] for p in M['pads'] if p['drill'] > 0)
print('  real plan: nearest plan-via hole to any pad drill %.3f mm (%s vs %s) -> blind spot not exercised' % dm)

# ---------------------------------------------------------------------------------------------------------------
head('C. Clearance_NPTH_Track (5 mil = 0.127, AnyNet, tracks/vias vs X1/X2 unnamed NPTH pads) not in route_check')
npth = [p for p in M['pads'] if p['drill'] > 0 and not p['plated']]
h = npth[0]
xt = h['x'] + h['w'] / 2 + 0.10 + 0.0381       # track edge 0.100 from the NPTH pad edge
probe = {'remove': [], 'remove_vias': [], 'vias': [],
         'tracks': [{'net': 'D11', 'layer': 'Top Layer', 'w': 0.0762, 'x1': round(xt, 4), 'y1': h['y'] - 0.2,
                     'x2': round(xt, 4), 'y2': h['y'] + 0.2}]}
pp = dump('probe_npth_plan.json', probe)
rc, out = run([os.path.join(TOOLS, 'route_check.py'), pp, MODEL, '--clear', '0.0762'])
hits = [l for l in out if 'X2' in l]
print('  probe: Top track 0.100 from NPTH %s at (%.2f, %.2f) (rule needs 0.127): route_check rc %d, X2 hits %d -> %s'
      % (h['ref'], h['x'], h['y'], rc, len(hits), 'BLIND' if not hits else 'caught'))
newobj = [('t', t) for t in P['tracks']] + [('v', v) for v in P['vias']]
best = 9
for p in npth:
    for k, o in newobj:
        if k == 't':
            g = C.seg_dist(o['x1'], o['y1'], o['x2'], o['y2'], p['x'], p['y']) - o['w'] / 2 - p['w'] / 2
        else:
            g = math.hypot(o['x'] - p['x'], o['y'] - p['y']) - o['size'] / 2 - p['w'] / 2
        best = min(best, g)
print('  real plan: nearest new copper to an NPTH pad %.3f mm -> not exercised' % best)

# ---------------------------------------------------------------------------------------------------------------
head('D. newpad_gate proximity pre-filters (tracks: an END within 4 mm; pads: centre within 2 mm)')
q = pads[('R133', '1')]
Mx = copy.deepcopy(M)
y = q['y'] + q['h'] / 2 + 0.03 + 0.0381         # long Top track 0.030 above R133-1, ends 5 mm away
Mx['tracks'].append({'net': 'PROBE', 'layer': 'Top Layer', 'w': 0.0762, 'x1': q['x'] - 5, 'y1': y, 'x2': q['x'] + 5, 'y2': y})
pm = dump('probe_newpad_longtrack.json', Mx)
rc, out = run([os.path.join(TOOLS, 'route', 'led_port', 'newpad_gate.py'), pm, 'R133'])
print('  long track 0.030 from R133-1, ends 5 mm away: newpad_gate rc %d, last line %r -> %s'
      % (rc, out[-1], 'BLIND' if rc == 0 else 'caught'))
Mx['tracks'][-1].update(x1=q['x'] - 1, x2=q['x'] + 1)
pm = dump('probe_newpad_shorttrack.json', Mx)
rc, out = run([os.path.join(TOOLS, 'route', 'led_port', 'newpad_gate.py'), pm, 'R133'])
print('  control, same track 2 mm long: newpad_gate rc %d, last line %r' % (rc, out[-1]))
Mx = copy.deepcopy(M)
Mx['pads'].append({'ref': 'PROBE', 'pad': '1', 'net': 'PROBE', 'x': q['x'] + 2.3, 'y': q['y'], 'shape': 'rect', 'w': 4.2,
                   'h': 1.0, 'layers': ['Top Layer'], 'drill': 0.0, 'plated': False})
pm = dump('probe_newpad_bigpad.json', Mx)
rc, out = run([os.path.join(TOOLS, 'route', 'led_port', 'newpad_gate.py'), pm, 'R133'])
print('  4.2 mm pad centred 2.3 mm away (its edge 0.05 from R133-1): newpad_gate rc %d, last line %r -> %s'
      % (rc, out[-1], 'BLIND' if rc == 0 else 'caught'))
# real board: unfiltered exact minimum, new/moved pads vs other-net Top tracks and pads
rows = []
for p in M['pads']:
    if p['ref'] not in REFS:
        continue
    for t in M['tracks']:
        if t['layer'] == 'Top Layer' and t['net'] != p['net']:
            rows.append((C.pad_seg(p, (t['x1'], t['y1'], t['x2'], t['y2'])) - t['w'] / 2, p['ref'] + '-' + p['pad'], 'track ' + t['net']))
    for o in M['pads']:
        if o is not p and o['net'] != p['net'] and ('Top Layer' in o['layers'] or o['drill']):
            g = math.hypot(max(abs(o['x'] - p['x']) - (o['w'] + p['w']) / 2, 0), max(abs(o['y'] - p['y']) - (o['h'] + p['h']) / 2, 0))
            rows.append((g, p['ref'] + '-' + p['pad'], 'pad ' + o['ref'] + '-' + o['pad']))
rows.sort()
print('  real board, no pre-filter: min %.4f %s %s (gate reported 0.0769 R130-1 track D11) -> same answer, not exercised' % rows[0])

# ---------------------------------------------------------------------------------------------------------------
head('E. microvia lands exposed inside an other-net SMD mask opening (vip_check (c) covers THROUGH vias only)')
RULE = {'C3': 0.02, 'U2': 0.035, 'U1': 0.0, 'X3': 0.04, 'R130': 0.025, 'R133': 0.025}


def exposed(Mm, side):
    """lasers that reach `side` but not the other outer layer (through vias are vip_check's) vs other-net SMD openings
    on that side: rect pads grow to a sharp rect, round lands (circle / U1 / U3) grow their radius"""
    other = 'Bottom Layer' if side == 'Top Layer' else 'Top Layer'
    out = []
    smd = [p for p in Mm['pads'] if not p['drill'] and p['layers'] == [side]]
    for v in Mm['vias']:
        sp = v.get('span') or []
        if side not in sp or other in sp:
            continue
        for p in smd:
            if p['net'] == v['net']:
                continue
            e = RULE.get(p['ref'], 0.05)
            if p['ref'] in ('U1', 'U3') or p['shape'] == 'circle':
                d = math.hypot(v['x'] - p['x'], v['y'] - p['y']) - min(p['w'], p['h']) / 2 - e
            else:
                d = math.hypot(max(abs(v['x'] - p['x']) - p['w'] / 2 - e, 0), max(abs(v['y'] - p['y']) - p['h'] / 2 - e, 0))
            if d < v['size'] / 2 - 1e-6:
                out.append((round(d - v['size'] / 2, 4), v['net'], round(v['x'], 3), round(v['y'], 3), p['ref'] + '-' + p['pad'], p['net']))
    return sorted(out)


for side in ('Top Layer', 'Bottom Layer'):
    eb, ef = exposed(json.load(open(BASE)), side), exposed(M, side)
    newe = [x for x in ef if x not in eb]
    print('  %s laser lands overlapping an other-net mask opening: base %d, final %d, new %d' % (side, len(eb), len(ef), len(newe)))
    for x in newe[:10]:
        print('    NEW overlap %.4f  via %s (%.3f, %.3f)  in opening of %s [%s]' % x)

# ---------------------------------------------------------------------------------------------------------------
head('F. copper islands with no pad and no plane (invisible to opens / leaf-pruning stubs / ends)')


def floating(Mm):
    # route_conn.islands() DROPS groups that have neither a pad nor the plane (last line of islands()), so the copper
    # it does not return is exactly the floating copper
    I = C.islands(Mm)
    seen_t = {i for isl in I.values() for g in isl for i in g['tracks']}
    seen_v = {i for isl in I.values() for g in isl for i in g['vias']}
    out = [('t', t['net'], t['layer'], round(t['x1'], 3), round(t['y1'], 3)) for i, t in enumerate(Mm['tracks']) if i not in seen_t]
    out += [('v', v['net'], round(v['x'], 3), round(v['y'], 3)) for i, v in enumerate(Mm['vias']) if i not in seen_v]
    return sorted(out)


fb, ff = floating(json.load(open(BASE))), floating(M)
print('  floating islands: base %d, final %d; new %s' % (len(fb), len(ff), [x for x in ff if x not in fb]))
Mx = copy.deepcopy(M)
tri = [(36.0, 9.0), (36.3, 9.0), (36.15, 9.25)]
for i in range(3):
    a, b = tri[i], tri[(i + 1) % 3]
    Mx['tracks'].append({'net': 'D11', 'layer': 'L3-SIG', 'w': 0.1, 'x1': a[0], 'y1': a[1], 'x2': b[0], 'y2': b[1]})
pm = dump('probe_loop_model.json', Mx)
rc, out = run([os.path.join(R3, 'stubs.py'), MODEL, pm])
print('  probe: closed 3-track D11 loop on L3 touching nothing: stubs.py says %r' % out[-1])
rc, out = run([os.path.join(R3, 'judge', 'ends2.py'), MODEL, pm])
print('  judge/ends2.py: %r' % out[-1])
print('  route_conn opens on the probe: %s' % C.open_count(C.islands(Mx)).get('D11', 0))
print('  floating islands on the probe: %s' % [x for x in floating(Mx) if x not in ff])
