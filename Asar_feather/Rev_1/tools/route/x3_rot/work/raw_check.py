"""Independent raw check of the Rev 1 PcbDoc against the X3-turn plan (olefile only, no KiCad, no route_model).
Read-only.     python -B work/raw_check.py

The route models come from KiCad's Altium importer; the three Altium scripts find their objects in the PcbDoc itself.
This decodes Tracks6 / Vias6 / Pads6 / Components6 / Fills6 / Arcs6 / Regions6 straight from the file (work/rawlib.py,
the offsets of mount_fix/work/raw_check.py; Fills6 layer @0, keep-out flag @2, corners @13..@28) and proves:
  1. every plan removal matches exactly ONE raw primitive under emit_copper's guard (track: net, layer, width and both
     ends within 0.002 mm either way; via: net, hole and centre within 0.002, start / end layer = the span ends);
  2. no raw via sits at the emit_copper guard point, and no added track or via is in the file already;
  3. X3 and R80: the Components6 record (Bottom, rotation 90, origin = parts.json origin_from within 0.002 for X3),
     exactly 14 / 2 pads, each at its parts.json FROM place within 0.0005 on the Bottom with its net
     (X3PlaceR1's guard, 0.002 there); R80's in-pad laser exactly once at (40.85, 3.25) L5-Bottom, none at 3.15;
  4. nothing on the Bottom that the models do not carry: no Bottom fill, arc or region on the board at all (so the
     model-based Hirose check F in checks.py sees every Bottom object AsarX3Keepout_R1's pre-check will see), and no
     keep-out fill at the two boxes yet;
  5. the raw copper track / via counts equal model_base's.
Exit 1 on any failure."""
import json
import os
import struct
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
X3R = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import rawlib as RL  # noqa: E402

E = 0.002
FAIL = []


def fail(m):
    FAIL.append(m)
    print('  FAIL ' + m)


B = RL.load()
T, V, P, D = B['tracks'], B['vias'], B['pads'], B['D']
plan = json.load(open(os.path.join(X3R, 'plan.json')))
parts = json.load(open(os.path.join(X3R, 'parts.json')))
base = json.load(open(os.path.join(X3R, 'model_base.json')))
ko = json.load(open(os.path.join(X3R, 'keepouts.json')))
print('raw Rev 1 PcbDoc: %d copper tracks, %d vias, %d pads, %d nets, %d components (model_base: %d tracks, %d vias, %d '
      'pads)' % (len(T), len(V), len(P), len(B['nets']), len(B['refs']), len(base['tracks']), len(base['vias']),
                 len(base['pads'])))
if (len(T), len(V)) != (len(base['tracks']), len(base['vias'])):
    fail('raw track / via counts differ from model_base')


def near(a, b, c, d, e=E):
    return abs(a - c) < e and abs(b - d) < e


def thits(r):
    return [t for t in T if t['net'] == r['net'] and t['layer'] == r['layer'] and abs(t['w'] - r['w']) < E and (
        (near(t['x1'], t['y1'], r['x1'], r['y1']) and near(t['x2'], t['y2'], r['x2'], r['y2'])) or
        (near(t['x1'], t['y1'], r['x2'], r['y2']) and near(t['x2'], t['y2'], r['x1'], r['y1'])))]


def vspan(v):
    return (v['span'][0], v['span'][-1]) if 'span' in v else (v['from'], v['to'])


def vhits(r):
    a, b = vspan(r)
    return [v for v in V if v['net'] == r['net'] and abs(v['hole'] - r['hole']) < E and near(v['x'], v['y'], r['x'], r['y'])
            and {v['from'], v['to']} == {a, b}]


print('== 1 removals vs the raw file (emit_copper criteria)')
n1 = sum(len(thits(t)) == 1 for t in plan['remove'])
n2 = sum(len(vhits(v)) == 1 for v in plan['remove_vias'])
print('  tracks %d of %d matched exactly once; vias %d of %d matched exactly once' % (n1, len(plan['remove']), n2,
                                                                                   len(plan['remove_vias'])))
for t in plan['remove']:
    if len(thits(t)) != 1:
        fail('track removal matches %d raw tracks: %s' % (len(thits(t)), t))
for v in plan['remove_vias']:
    if len(vhits(v)) != 1:
        fail('via removal matches %d raw vias: %s' % (len(vhits(v)), v))

print('== 2 guard point and additions')
free = [v for v in plan['vias'] if not any(abs(v["x"] - r["x"]) < 0.02 and abs(v["y"] - r["y"]) < 0.02
                                           for r in plan['remove_vias'])]
v0 = free[0]
at = [v for v in V if near(v['x'], v['y'], v0['x'], v0['y'])]
print('  guard via %s (%.4f, %.4f): raw vias there %d' % (v0['net'], v0['x'], v0['y'], len(at)))
if at:
    fail('a raw via sits at the guard point')
dt = [t for t in plan['tracks'] if thits(t)]
removed_ids = {id(h) for r in plan['remove_vias'] for h in vhits(r)}
dv = [v for v in plan['vias'] if any(id(h) not in removed_ids for h in vhits(v))]
print('  added tracks already in the file: %d; added vias already in the file (not being removed): %d' % (len(dt), len(dv)))
if dt or dv:
    fail('additions already present: %s %s' % (dt, dv))

print('== 3 X3 and R80 in the raw file (FROM state)')
for p in parts:
    rec = [c for c in B['comps'] if c.get('SOURCEDESIGNATOR') == p['ref']]
    if len(rec) != 1:
        fail('%s: %d Components6 records' % (p['ref'], len(rec)))
        continue
    c = rec[0]
    ox, oy, rot = RL.mil(c['X']), RL.mil(c['Y']), float(c.get('ROTATION', '0'))
    print('  %s %s layer %s rotation %.3f origin (%.5f, %.5f)' % (p['ref'], c.get('PATTERN'), c.get('LAYER'), rot, ox, oy))
    if c.get('LAYER') != 'BOTTOM' or abs(rot - p['from']['rot']) > 1e-3 or c.get('PATTERN') != p['pattern']:
        fail('%s record differs from FROM: %s %s %s' % (p['ref'], c.get('LAYER'), rot, c.get('PATTERN')))
    if 'origin_from' in p and not near(ox, oy, p['origin_from'][0], p['origin_from'][1]):
        fail('%s origin (%.5f, %.5f) is not origin_from %s' % (p['ref'], ox, oy, p['origin_from']))
    raw = [q for q in P if q['ref'] == p['ref']]
    if len(raw) != len(p['from']['pads']):
        fail('%s has %d raw pads, plan %d' % (p['ref'], len(raw), len(p['from']['pads'])))
    worst = 0.0
    for pn, (x, y) in p['from']['pads'].items():
        h = [q for q in raw if q['name'] == pn]
        if len(h) != 1 or abs(h[0]['x'] - x) > 0.0005 or abs(h[0]['y'] - y) > 0.0005 or h[0]['layer'] != 32 \
                or h[0]['net'] != p['nets'][pn]:
            fail('%s-%s raw %s, plan FROM (%.4f, %.4f) net %s' % (p['ref'], pn, h, x, y, p['nets'][pn]))
        else:
            worst = max(worst, abs(h[0]['x'] - x), abs(h[0]['y'] - y))
    print('    %d pads at FROM on the Bottom with their nets (worst offset %.6f mm)' % (len(raw), worst))
vm = [p for p in parts if 'via_move' in p][0]['via_move']
old = [v for v in V if v['net'] == vm['net'] and near(v['x'], v['y'], vm['x'], vm['y']) and
       {v['from'], v['to']} == {vm['from'], vm['to']} and abs(v['hole'] - vm['hole']) < E]
new = [v for v in V if near(v['x'], v['y'], vm['x'], vm['to_y'], 0.01)]
print('  R80 laser at (%.2f, %.2f): %d; any via at (%.2f, %.2f): %d' % (vm['x'], vm['y'], len(old), vm['x'], vm['to_y'], len(new)))
if len(old) != 1 or new:
    fail('R80 laser FROM state')

print('== 4 Bottom objects the models do not carry; keep-out fills')
nf = na = nr = 0
kf = []
for _, (s,) in RL.split_bin(D['Fills6/Data'], 1):
    if s[0] == 32:
        nf += 1
        x1, y1, x2, y2 = [u * RL.U for u in struct.unpack_from('<4i', s, 13)]
        for k in ko['keepouts']:
            b = k['box']
            if near(min(x1, x2), min(y1, y2), b[0], b[1], 0.01) and near(max(x1, x2), max(y1, y2), b[2], b[3], 0.01):
                kf.append(k['name'])
for _, (s,) in RL.split_bin(D['Arcs6/Data'], 1):
    na += s[0] == 32
for _, (s,) in RL.split_bin(D['Regions6/Data'], 1):
    nr += s[0] == 32
polys = [RL.kv(r).get('LAYER') for r in RL.split_ascii(D['Polygons6/Data'])]
print('  Bottom fills %d, Bottom arcs %d, Bottom regions %d; polygons on %s; keep-out fills at the boxes %d' % (
    nf, na, nr, polys, len(kf)))
if nf or na or nr or 'BOTTOM' in polys or kf:
    fail('Bottom objects outside the model, or keep-outs already present')
print('RAW CHECK: %s (%d failures)' % ('PASS' if not FAIL else 'FAIL', len(FAIL)))
sys.exit(1 if FAIL else 0)
