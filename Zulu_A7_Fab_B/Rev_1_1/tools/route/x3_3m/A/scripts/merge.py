"""merge.py <model.json> <out.json> plan.json ... : model + router plans (tracks/vias) -> model"""
import json, sys
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
M = json.load(open(sys.argv[1]))
for f in sys.argv[3:]:
    P = json.load(open(f))
    M['tracks'] += [{k: t[k] for k in ('net', 'layer', 'w', 'x1', 'y1', 'x2', 'y2')} for t in P['tracks']]
    M['vias'] += [dict(v, span=v['span'] if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]) for v in P['vias']]
json.dump(M, open(sys.argv[2], 'w'))
