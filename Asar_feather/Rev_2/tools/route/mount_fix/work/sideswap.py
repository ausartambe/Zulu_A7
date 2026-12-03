"""Top/Bottom-swapped copy of a route model, for newpad_gate on BOTTOM pads (newpad_gate reads Top copper only).
Layer names of pads, tracks and via spans are swapped; geometry is unchanged (holeC/gates.sh recipe, step 10).
    python -B sideswap.py <model.json> <out.json>"""
import json
import sys

M = json.load(open(sys.argv[1]))
sw = {'Top Layer': 'Bottom Layer', 'Bottom Layer': 'Top Layer'}
for p in M['pads']:
    p['layers'] = [sw.get(l, l) for l in p['layers']]
for t in M['tracks']:
    t['layer'] = sw.get(t['layer'], t['layer'])
for v in M['vias']:
    s = [sw.get(l, l) for l in v['span']]
    v['span'] = s[::-1] if s and s[0] == 'Bottom Layer' else s
json.dump(M, open(sys.argv[2], 'w'))
print('sideswap: %s -> %s (%d pads, %d tracks, %d vias)' % (sys.argv[1], sys.argv[2], len(M['pads']), len(M['tracks']),
                                                         len(M['vias'])))
