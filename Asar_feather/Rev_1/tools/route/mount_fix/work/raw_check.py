"""Independent raw check of the Rev 1 PcbDoc against the plan (olefile only, no KiCad, no route_model). Read-only.

    python -B work/raw_check.py

The route models come from KiCad's Altium importer. The Altium scripts, however, find their objects in the PcbDoc
itself, by emit_copper's / AsarMountPlace's own criteria. This check decodes Tracks6 / Vias6 / Pads6 / Components6 /
Nets6 straight from the Rev 1 file (record offsets as tools/mark_microvias.py and the KiCad altium_parser:
Tracks6 layer @0, net @3, component @7, ends @13..@28, width @29; Vias6 net @3, centre @13, size @21, hole @25, start
/ end layer @29 / @30; Pads6 subrecord 5: layer @0, net @3, component @7, centre @13; layer ids Top 1, L3-SIG 2,
L4-SIG 3, L2-GND 4, L5-VCC3V3 5, Bottom 32) and proves:
  1. every plan removal matches exactly ONE raw primitive under emit_copper's guard (track: net, layer, width and both
     ends within 0.002 mm either way; via: net, hole and centre within 0.002, start / end layer = the span ends);
  2. no raw via sits at the emit_copper guard point (the first plan via not at a removed site), and no added track or
     via exists in the file already;
  3. every pad of the 11 moved parts sits at its parts.json FROM position (within 0.0005 mm) on its FROM side, and
     the part has exactly that many pads (AsarMountPlace's guard, 0.005 there);
  4. the raw copper track / via counts equal model_base's.
Exit 1 on any failure."""
import json
import os
import struct
import sys

import olefile

HERE = os.path.dirname(os.path.abspath(__file__))
MF = os.path.dirname(HERE)
PCB = os.path.normpath(os.path.join(MF, '..', '..', '..', 'Asar_feather.PrjPcb', 'asar_feather.PcbDoc'))
U = 2.54e-6
LID = {1: 'Top Layer', 2: 'L3-SIG', 3: 'L4-SIG', 4: 'L2-GND', 5: 'L5-VCC3V3', 32: 'Bottom Layer'}
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
E = 0.002
FAIL = []


def fail(m):
    FAIL.append(m)
    print('  FAIL ' + m)


def split_bin(s, nsub):
    i, out = 0, []
    while i < len(s):
        t = s[i]
        i += 1
        subs = []
        for _ in range(nsub):
            n = struct.unpack_from('<I', s, i)[0]
            i += 4
            subs.append(s[i:i + n])
            i += n
        out.append((t, subs))
    assert i == len(s)
    return out


def split_ascii(s):
    i, out = 0, []
    while i < len(s):
        n = struct.unpack_from('<I', s, i)[0]
        i += 4
        out.append(s[i:i + n])
        i += n
    assert i == len(s)
    return out


def kv(r):
    d = {}
    for p in r.decode('latin1').strip('\x00').split('|'):
        if '=' in p:
            a, b = p.split('=', 1)
            d[a] = b
    return d


o = olefile.OleFileIO(PCB)
D = {'/'.join(e): o.openstream(e).read() for e in o.listdir(streams=True, storages=False)}
o.close()
B6 = kv(D['Board6/Data'])
assert B6.get('ORIGINX', '0mil') in ('0mil', '0') and B6.get('ORIGINY', '0mil') in ('0mil', '0'), 'origin not 0,0'
NETS = [kv(r).get('NAME') for r in split_ascii(D['Nets6/Data'])]
COMPS = [kv(r).get('SOURCEDESIGNATOR') for r in split_ascii(D['Components6/Data'])]


def net(i):
    return '' if i == 0xFFFF else NETS[i]


T = []
for _, (s,) in split_bin(D['Tracks6/Data'], 1):
    if s[0] in LID:
        x1, y1, x2, y2 = struct.unpack_from('<4i', s, 13)
        T.append({'net': net(struct.unpack_from('<H', s, 3)[0]), 'layer': LID[s[0]],
                  'w': struct.unpack_from('<i', s, 29)[0] * U, 'x1': x1 * U, 'y1': y1 * U, 'x2': x2 * U, 'y2': y2 * U})
V = []
for _, (s,) in split_bin(D['Vias6/Data'], 1):
    x, y = struct.unpack_from('<2i', s, 13)
    V.append({'net': net(struct.unpack_from('<H', s, 3)[0]), 'x': x * U, 'y': y * U,
              'size': struct.unpack_from('<i', s, 21)[0] * U, 'hole': struct.unpack_from('<i', s, 25)[0] * U,
              'from': LID[s[29]], 'to': LID[s[30]]})
P = []
for _, subs in split_bin(D['Pads6/Data'], 6):
    s = subs[4]
    x, y = struct.unpack_from('<2i', s, 13)
    c = struct.unpack_from('<H', s, 7)[0]
    P.append({'name': subs[0][1:].decode('latin1') if subs[0] else '', 'layer': s[0],
              'ref': None if c == 0xFFFF else COMPS[c], 'x': x * U, 'y': y * U, 'net': net(struct.unpack_from('<H', s, 3)[0])})

plan = json.load(open(os.path.join(MF, 'plan.json')))
parts = json.load(open(os.path.join(MF, 'parts.json')))
base = json.load(open(os.path.join(MF, 'model_base.json')))
print('raw Rev 1 PcbDoc: %d copper tracks, %d vias, %d pads, %d nets, %d components (model_base: %d tracks, %d vias, %d '
      'pads)' % (len(T), len(V), len(P), len(NETS), len(COMPS), len(base['tracks']), len(base['vias']), len(base['pads'])))
if (len(T), len(V)) != (len(base['tracks']), len(base['vias'])):
    fail('raw track / via counts differ from model_base')


def near(a, b, c, d):
    return abs(a - c) < E and abs(b - d) < E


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
free = [v for v in plan['vias'] if not any(abs(v['x'] - r['x']) < 0.02 and abs(v['y'] - r['y']) < 0.02
                                           for r in plan['remove_vias'])]
v0 = free[0]
at = [v for v in V if near(v['x'], v['y'], v0['x'], v0['y'])]
print('  guard via %s (%.4f, %.4f): raw vias there %d' % (v0['net'], v0['x'], v0['y'], len(at)))
if at:
    fail('a raw via sits at the guard point')
dt = [t for t in plan['tracks'] if thits(t)]
dv = [v for v in plan['vias'] if vhits(v) and not any(vhits(v)[0] is vhits(r)[0] for r in plan['remove_vias'] if vhits(r))]
print('  added tracks already in the file: %d; added vias already in the file (not being removed): %d' % (len(dt), len(dv)))
if dt or dv:
    fail('additions already present: %s %s' % (dt, dv))

print('== 3 moved parts: FROM pads in the raw file')
side = {'Top': 1, 'Bottom': 32}
npad = 0
for p in parts:
    raw = [q for q in P if q['ref'] == p['ref']]
    if len(raw) != len(p['from']['pads']):
        fail('%s has %d raw pads, plan %d' % (p['ref'], len(raw), len(p['from']['pads'])))
    for pn, (x, y) in p['from']['pads'].items():
        h = [q for q in raw if q['name'] == pn]
        if len(h) != 1 or abs(h[0]['x'] - x) > 0.0005 or abs(h[0]['y'] - y) > 0.0005 or h[0]['layer'] != side[p['from']['layer']] \
                or h[0]['net'] != p['nets'][pn]:
            fail('%s-%s raw %s, plan FROM (%.4f, %.4f) %s net %s' % (p['ref'], pn, h, x, y, p['from']['layer'], p['nets'][pn]))
        npad += 1
print('  %d parts, %d pads checked (position within 0.0005 mm, side, net)' % (len(parts), npad))
print('RAW CHECK: %s (%d failures)' % ('PASS' if not FAIL else 'FAIL', len(FAIL)))
sys.exit(1 if FAIL else 0)
