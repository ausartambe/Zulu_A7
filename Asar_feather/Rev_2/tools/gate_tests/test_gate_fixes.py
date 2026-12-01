"""Regression test for the 2026-11-30 gate fixes (review2 gate audit, docs/dq_series_resistors.md section 5/8).

Runs the REAL gate scripts by subprocess, the patched ones in tools/ and the pre-fix copies in tools/gate_tests/old/,
on (a) the pre-fix / probe cases, which the patched gates must FAIL, and (b) the current board, which they must PASS.
Read only on the board (PcbDoc Rules6 via olefile; MD5 checked before and after). Probe models are written to a
temporary folder and deleted at the end (they are full model copies, ~0.8 MB each, regenerated on every run).

    python tools/gate_tests/test_gate_fixes.py > tools/gate_tests/test_gate_fixes_out.txt

Exit 1 if any case does not give the expected result.
"""
import copy
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
REV2 = os.path.dirname(TOOLS)
OLD = os.path.join(HERE, 'old')
PROBES = tempfile.mkdtemp(prefix='gate_probes_')
R3 = os.path.join(TOOLS, 'route', 'series_r', 'r3_final')
PCB = os.path.join(REV2, 'Asar_feather.PrjPcb', 'asar_feather.PcbDoc')
MODEL = os.path.join(R3, 'model_placed.json')        # == saved copper (post_apply / review2_eng cmp.py)
MPARTS = os.path.join(R3, 'model_parts.json')
BASE = os.path.join(R3, '..', 'model_base.json')
PLAN = os.path.join(R3, 'plan.json')
HOLE_IN = os.path.join(R3, 'hole_in.json')
REFS = ['R%d' % i for i in range(119, 135)] + ['R83']
PY = sys.executable
sys.path.insert(0, TOOLS)
import route_conn as C  # noqa: E402

results = []


def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


def dump(name, obj):
    p = os.path.join(PROBES, name)
    with open(p, 'w') as f:
        json.dump(obj, f)
    return p


def run(script, args):
    env = dict(os.environ, PYTHONPATH=TOOLS)          # the old/ copies import route_conn / router from tools/
    r = subprocess.run([PY, script] + args, capture_output=True, text=True, cwd=TOOLS, env=env)
    return r.returncode, (r.stdout + r.stderr).strip().splitlines()


def case(name, script, args, want_rc, must=(), show=None):
    """run a gate; ok if rc == want_rc and every string in `must` appears in the output"""
    rc, out = run(script, args)
    miss = [m for m in must if not any(m in l for l in out)]
    ok = rc == want_rc and not miss
    results.append((name, ok))
    print('[%s] %s: rc %d (want %d)%s' % ('ok' if ok else 'UNEXPECTED', name, rc, want_rc,
                                         '; missing ' + repr(miss) if miss else ''))
    keep = [l for l in out if any(k in l for k in (show or ())) or l.strip() in ('PASS', 'FAIL') or
            l.startswith(('PASS', 'FAIL', 'hole_gate:', 'floating', 'violations')) or 'failing' in l or 'pairs under' in l]
    for l in keep[:12]:
        print('      ' + l)
    return rc, out


def check(name, ok, detail):
    results.append((name, ok))
    print('[%s] %s: %s' % ('ok' if ok else 'UNEXPECTED', name, detail))


def head(t):
    print('\n=== ' + t)


md5_start = md5(PCB)
print('board %s  MD5 %s (expected 267a1388...)' % (os.path.relpath(PCB, REV2), md5_start))
M = json.load(open(MODEL))
pads = {(p['ref'], p['pad']): p for p in M['pads']}
pad_gate, old_pad = os.path.join(TOOLS, 'pad_gate.py'), os.path.join(OLD, 'pad_gate.py')
hole_gate, old_hole = os.path.join(TOOLS, 'hole_gate.py'), os.path.join(OLD, 'hole_gate.py')
route_check, old_route = os.path.join(TOOLS, 'route_check.py'), os.path.join(OLD, 'route_check.py')
newpad, old_newpad = os.path.join(TOOLS, 'route', 'led_port', 'newpad_gate.py'), os.path.join(OLD, 'newpad_gate.py')
float_gate = os.path.join(TOOLS, 'float_gate.py')

# -------------------------------------------------------------------------------------------------------------------
head('1. pad_gate: sharp-rect mask growth, expansions from Rules6, same-net pairs judged')
SLIV = ('R130-2 [D11] rect e0.050 | R133-1 [SDRAM-D14]', 'R132-2 [D13] rect e0.050 | R133-1 [SDRAM-D14]')
case('pad_gate PRE-FIX (rule SolderMaskExpansion_SeriesR dropped -> 0.05), 17 parts', pad_gate,
     [MODEL] + REFS + ['--no-rule', 'SolderMaskExpansion_SeriesR', '--show', '0'], 1,
     must=['FAIL web 0.0651 cu 0.2016 T  ' + SLIV[0], 'FAIL web 0.0863 cu 0.2277 T  ' + SLIV[1], '2 failing'])
case('pad_gate PRE-FIX, whole board (Altium DRC then: exactly these 2 slivers)', pad_gate,
     [MODEL, '--all', '--no-rule', 'SolderMaskExpansion_SeriesR', '--show', '0'], 1, must=['; 2 failing'])
case('OLD pad_gate on the same copper (hard-coded 0.05, round-corner web) -> blind', old_pad, [MODEL] + REFS, 0,
     must=['gap 0.2016 web 0.1016  R130-2 [D11]  R133-1 [SDRAM-D14]'], show=('R133-1',))
case('pad_gate CURRENT board rules (SeriesR 0.035), 17 parts', pad_gate, [MODEL] + REFS + ['--show', '3'], 0,
     must=['web 0.1047 cu 0.2016 T  R130-2 [D11] rect e0.035', 'web 0.1075 cu 0.2277 T  R132-2 [D13] rect e0.050'],
     show=('web 0.10',))
case('pad_gate CURRENT, whole board (Altium DRC 0/0)', pad_gate, [MODEL, '--all', '--show', '0'], 0, must=['; 0 failing'])

# synthetic pads ('PRB*' -> 'All' rule 0.05): same-net diagonal sliver, same-net merged, other-net merged, round lands
q = pads[('R133', '1')]
x0, y0 = 20.0, 20.5          # empty Top area? keep the probe pads away from real copper; checked below by --all deltas


def rect(ref, net, x, y, w=0.3, h=0.3, shape='rect'):
    return {'ref': ref, 'pad': '1', 'net': net, 'x': x, 'y': y, 'shape': shape, 'w': w, 'h': h, 'layers': ['Top Layer'],
            'drill': 0.0, 'plated': False}


# gx = gy = 0.17 -> sharp web hypot(0.07, 0.07) = 0.099 (sliver); the old round formula said hypot(.17,.17) - .1 = 0.140
Mx = copy.deepcopy(M)
Mx['pads'] = [rect('PRBA', 'PRB_N', x0, y0), rect('PRBB', 'PRB_N', x0 + 0.47, y0 + 0.47)]
p1 = dump('pad_samenet_diag.json', Mx)
case('pad_gate same-net diagonal web 0.0990 (AnyNet sliver rule)', pad_gate, [p1, 'PRBA'], 1,
     must=['SLIVER (same net)', 'web 0.0990'])
Mx['pads'][1]['net'] = 'PRB_M'
p1b = dump('pad_othernet_diag.json', Mx)
case('OLD pad_gate, same geometry on two nets (round-corner web 0.1404) -> blind', old_pad, [p1b, 'PRBA'], 0,
     must=['web 0.1404'], show=('PRB',))
Mx['pads'] = [rect('PRBA', 'PRB_N', x0, y0), rect('PRBB', 'PRB_N', x0 + 0.38, y0)]
p2 = dump('pad_samenet_merged.json', Mx)
case('pad_gate same-net openings that merge (web -0.02) -> exempt', pad_gate, [p2, 'PRBA'], 0,
     must=['same-net merged, exempt'])
Mx['pads'][1]['net'] = 'PRB_M'
p3 = dump('pad_othernet_merged.json', Mx)
case('pad_gate other-net openings that merge (web -0.02, copper 0.08) -> FAIL', pad_gate, [p3, 'PRBA'], 1,
     must=['merged-openings'])
# two round lands d = 0.48: copper 0.18, web = 0.48 - 2*(0.15 + 0.05) = 0.08; diagonal so a rect model would differ
Mx['pads'] = [rect('PRBA', 'PRB_N', x0, y0, shape='circle'), rect('PRBB', 'PRB_M', x0 + 0.48 / math.sqrt(2), y0 + 0.48 / math.sqrt(2), shape='circle')]
p4 = dump('pad_round_lands.json', Mx)
case('pad_gate round lands grow their radius (web 0.0800)', pad_gate, [p4, 'PRBA'], 1, must=['web 0.0800', 'round e0.050'])

# -------------------------------------------------------------------------------------------------------------------
head('2. hole_gate: drilled pads (PTH/NPTH, X1 plated slots) vs vias of any net')
x2 = pads[('X2', '4')]                                # GND PTH, drill 1.0
vx = x2['x'] + x2['drill'] / 2 + 0.075 + 0.10         # laser hole edge 0.100 from the drill edge
probe = {'remove': [], 'remove_vias': [], 'tracks': [],
         'vias': [{'net': 'GND', 'x': round(vx, 4), 'y': x2['y'], 'size': 0.30, 'hole': 0.15, 'from': 'Top Layer', 'to': 'L2-GND'}]}
ph = dump('hole_samenet_pth.json', probe)
case('hole_gate GND laser 0.100 from the X2-4 (GND) drill', hole_gate, [ph, HOLE_IN, '--pads', MPARTS], 1,
     must=['0.1000 GND 14.645,1.270', 'pad X2-4 PTH [GND]'])
case('OLD hole_gate, same probe (as gates.sh: hole_in.json) -> blind', old_hole, [ph, HOLE_IN], 0)
case('hole_gate on hole_in.json without pads -> refuses (exit 2), no silent pass', hole_gate, [ph, HOLE_IN], 2)
mh = pads[('X1', 'MH1')]                              # plated slot 0.50 x 1.20 along x
sx = mh['x'] + 0.60 + 0.075 + 0.20                    # hole edge 0.200 past the slot END
sy = mh['y'] + 0.25 + 0.075 + 0.26                    # hole edge 0.260 from the slot SIDE (round-1.2 model: -0.09)
probe = {'remove': [], 'remove_vias': [], 'tracks': [],
         'vias': [{'net': 'D0', 'x': round(sx, 4), 'y': mh['y'], 'size': 0.30, 'hole': 0.15, 'from': 'Top Layer', 'to': 'L2-GND'}]}
case('hole_gate laser 0.200 from the X1-MH1 slot end', hole_gate, [dump('hole_slot_end.json', probe), HOLE_IN, '--pads', MPARTS], 1,
     must=['0.2000 D0', 'pad X1-MH1 PTH'])
probe['vias'][0].update(x=mh['x'], y=round(sy, 4))
case('hole_gate laser 0.260 from the X1-MH1 slot side (stadium, not a 1.2 circle)', hole_gate,
     [dump('hole_slot_side.json', probe), HOLE_IN, '--pads', MPARTS], 0)
case('hole_gate CURRENT plan (hole_in.json + pads of model_parts)', hole_gate, [PLAN, HOLE_IN, '--pads', MPARTS], 0)
empty = dump('empty_plan.json', {'remove': [], 'remove_vias': [], 'tracks': [], 'vias': []})
case('hole_gate CURRENT whole board (all 1781 vias vs 34 drilled pads, Altium DRC 0)', hole_gate, [empty, MODEL], 0)
dm = min((HG_gap, v['net'], p['ref'] + '-' + p['pad']) for p in M['pads'] if p['drill'] > 0 for v in M['vias']
         for HG_gap in [math.hypot(v['x'] - p['x'], v['y'] - p['y']) - v['hole'] / 2 - p['drill'] / 2])
print('      (engaged: nearest board via hole to a pad drill, round model, %.4f mm, %s vs %s)' % dm)

# -------------------------------------------------------------------------------------------------------------------
head('3. route_check: same-net via vs PTH drill, Clearance_NPTH_Track 0.127')
case('route_check GND via 0.100 from the X2-4 (GND) drill', route_check, [ph, MODEL, '--clear', '0.0762'], 1,
     must=['hole-hole via GND at 14.645,1.270 0.1000 from X2-4'], show=('hole-hole',))
case('OLD route_check, same probe -> blind', old_route, [ph, MODEL, '--clear', '0.0762'], 0, must=['violations: 0'])
npth = [p for p in M['pads'] if p['ref'] in ('X1', 'X2') and p['pad'] == '' and p['drill'] > 0]
h = npth[0]
xt = h['x'] + h['w'] / 2 + 0.10 + 0.0381
probe = {'remove': [], 'remove_vias': [], 'vias': [],
         'tracks': [{'net': 'D11', 'layer': 'Top Layer', 'w': 0.0762, 'x1': round(xt, 4), 'y1': h['y'] - 0.2,
                     'x2': round(xt, 4), 'y2': h['y'] + 0.2}]}
pn = dump('npth_track.json', probe)
case('route_check Top track 0.100 from an X2 NPTH (rule 0.127)', route_check, [pn, MODEL, '--clear', '0.0762'], 1,
     must=['npth track D11 Top Layer', '0.1000 from X2 NPTH'], show=('npth',))
case('OLD route_check, same probe -> blind', old_route, [pn, MODEL, '--clear', '0.0762'], 0, must=['violations: 0'])
probe['tracks'] = []
probe['vias'] = [{'net': 'GND', 'x': round(h['x'], 4), 'y': round(h['y'] + h['w'] / 2 + 0.11 + 0.125, 4), 'size': 0.25,
                  'hole': 0.10, 'from': 'L3-SIG', 'to': 'L4-SIG'}]
case('route_check buried GND via 0.110 from an X2 NPTH on L3/L4 (any net, any layer)', route_check,
     [dump('npth_via.json', probe), MODEL, '--clear', '0.0762'], 1, must=['npth via GND', '0.1100 from X2 NPTH'], show=('  ',))
case('route_check CURRENT plan --clear 0.0762', route_check, [PLAN, MPARTS, '--clear', '0.0762'], 0, must=['violations: 0'])
case('route_check CURRENT plan --clear 0.077', route_check, [PLAN, MPARTS, '--clear', '0.077'], 0, must=['violations: 0'])
g = min(min([C.pad_seg(p, (t['x1'], t['y1'], t['x2'], t['y2'])) - t['w'] / 2 for t in M['tracks']] +
            [C.pad_point(p, v['x'], v['y']) - v['size'] / 2 for v in M['vias']]) for p in npth)
check('calibration: every board track/via vs the 4 X2 NPTH pads, all layers', g >= 0.127 - 1e-4,
      'minimum %.4f mm >= 0.127 (Altium DRC 0 agrees with the model)' % g)

# -------------------------------------------------------------------------------------------------------------------
head('4. newpad_gate: grown bounding boxes instead of endpoint/centre proximity')
y = q['y'] + q['h'] / 2 + 0.03 + 0.0381
Mx = copy.deepcopy(M)
Mx['tracks'].append({'net': 'PROBE', 'layer': 'Top Layer', 'w': 0.0762, 'x1': q['x'] - 5, 'y1': y, 'x2': q['x'] + 5, 'y2': y})
pl = dump('newpad_longtrack.json', Mx)
case('newpad_gate 10 mm track 0.030 from R133-1, ends 5 mm away', newpad, [pl, 'R133'], 1,
     must=['0.0300  R133-1   track PROBE'], show=('PROBE',))
case('OLD newpad_gate, same probe -> blind', old_newpad, [pl, 'R133'], 0)
Mx = copy.deepcopy(M)
Mx['pads'].append({'ref': 'PROBE', 'pad': '1', 'net': 'PROBE', 'x': q['x'] + 2.3, 'y': q['y'], 'shape': 'rect', 'w': 4.2,
                   'h': 1.0, 'layers': ['Top Layer'], 'drill': 0.0, 'plated': False})
pb = dump('newpad_bigpad.json', Mx)
case('newpad_gate 4.2 mm pad centred 2.3 mm away (edge 0.05 from R133-1)', newpad, [pb, 'R133'], 1,
     must=['0.0500  R133-1   pad PROBE-1 PROBE'], show=('PROBE',))
case('OLD newpad_gate, same probe -> blind', old_newpad, [pb, 'R133'], 0)
Mx = copy.deepcopy(M)
Mx['tracks'].append({'net': 'PROBE', 'layer': 'Top Layer', 'w': 0.0762, 'x1': q['x'] - 3, 'y1': q['y'] - 3,
                     'x2': q['x'] + 3, 'y2': q['y'] + 3})
case('newpad_gate 45-degree track crossing R133-1 (exact segment/rectangle, overlap)', newpad,
     [dump('newpad_crossing.json', Mx), 'R133'], 1, must=['-0.0381  R133-1   track PROBE'], show=('PROBE',))
rc, out = case('newpad_gate CURRENT board, 17 parts', newpad, [MODEL] + REFS, 0, must=['PASS (min 0.0769)'])
rc2, out2 = run(old_newpad, [MODEL] + REFS)
check('newpad_gate CURRENT: same minimum as the old gate', out[-1] == out2[-1], 'new %r, old %r' % (out[-1], out2[-1]))

# -------------------------------------------------------------------------------------------------------------------
head('5. float_gate (new): copper groups with no pad and no plane')
case('float_gate CURRENT board vs model_base', float_gate, [MODEL, BASE], 0, must=['groups (no pad, no plane): 0; base 0; new 0'])
case('float_gate CURRENT board, absolute', float_gate, [MODEL], 0)
Mx = copy.deepcopy(M)
tri = [(36.0, 9.0), (36.3, 9.0), (36.15, 9.25)]
for i in range(3):
    a, b = tri[i], tri[(i + 1) % 3]
    Mx['tracks'].append({'net': 'D11', 'layer': 'L3-SIG', 'w': 0.1, 'x1': a[0], 'y1': a[1], 'x2': b[0], 'y2': b[1]})
case('float_gate closed 3-track D11 loop on L3 touching nothing', float_gate, [dump('float_loop.json', Mx), MODEL], 1,
     must=['NEW  D11', 'closed loop'], show=('NEW',))
Mx = copy.deepcopy(M)
Mx['tracks'].append({'net': 'D11', 'layer': 'L3-SIG', 'w': 0.1, 'x1': 36.0, 'y1': 9.0, 'x2': 36.3, 'y2': 9.0})
Mx['vias'].append({'net': 'D11', 'x': 36.3, 'y': 9.0, 'size': 0.25, 'hole': 0.10, 'span': ['L3-SIG', 'L4-SIG']})
case('float_gate orphan track + buried via (open, not a loop)', float_gate, [dump('float_orphan.json', Mx), MODEL], 1,
     must=['NEW  D11          1 tracks 1 vias'], show=('NEW',))

# -------------------------------------------------------------------------------------------------------------------
md5_end = md5(PCB)
check('board file untouched', md5_start == md5_end and md5_end.startswith('267a1388'), 'MD5 %s' % md5_end)
bad = [n for n, ok in results if not ok]
print('\n%d cases, %d as expected, %d UNEXPECTED%s' % (len(results), len(results) - len(bad), len(bad),
                                                      (': ' + '; '.join(bad)) if bad else ''))
print('ALL OK' if not bad else 'TEST FAILED')
shutil.rmtree(PROBES, ignore_errors=True)
sys.exit(1 if bad else 0)
