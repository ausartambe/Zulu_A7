"""Apply an emit_copper-style plan to a model: model - remove (+ remove_vias) + tracks/vias -> out model.
    python tools/route/gloss/apply_plan.py <model.json> <plan.json> <out_model.json>"""
import json, sys
M = json.load(open(sys.argv[1])); P = json.load(open(sys.argv[2]))
def k(t):
    return (t['net'], t['layer'], frozenset({(round(t['x1'], 3), round(t['y1'], 3)), (round(t['x2'], 3), round(t['y2'], 3))}))
rm = {k(t) for t in P.get('remove', [])}
n0 = len(M['tracks'])
M['tracks'] = [t for t in M['tracks'] if k(t) not in rm] + P['tracks']
M['vias'] = M['vias'] + P.get('vias', [])
json.dump(M, open(sys.argv[3], 'w'))
print('tracks %d -> %d (removed %d, added %d)' % (n0, len(M['tracks']), n0 - (len(M['tracks']) - len(P['tracks'])), len(P['tracks'])))
