"""Saved board (route_model.py extraction) vs npth_fix/model_placed.json: pads, tracks, vias as rounded multisets."""
import json, sys, collections
A = json.load(open(sys.argv[1])); B = json.load(open(sys.argv[2]))
def k_pad(p): return (p['ref'], p['pad'], p['net'], round(p['x'], 3), round(p['y'], 3))
def k_trk(t):
    a = (round(t['x1'], 3), round(t['y1'], 3)); b = (round(t['x2'], 3), round(t['y2'], 3))
    return (t['net'], t['layer'], round(t['w'], 3)) + tuple(sorted([a, b]))
def k_via(v): return (v['net'], round(v['x'], 3), round(v['y'], 3), round(v['size'], 3), round(v['hole'], 3), tuple(v['span']))
ok = True
for name, f in (('pads', k_pad), ('tracks', k_trk), ('vias', k_via)):
    ca = collections.Counter(map(f, A[name])); cb = collections.Counter(map(f, B[name]))
    miss = cb - ca; extra = ca - cb
    print('%-6s saved %d plan %d  missing %d extra %d' % (name, sum(ca.values()), sum(cb.values()), sum(miss.values()), sum(extra.values())))
    for x in list(miss)[:5]: print('   missing', x)
    for x in list(extra)[:5]: print('   extra  ', x)
    ok &= not miss and not extra
print('MATCH' if ok else 'DIFF')
