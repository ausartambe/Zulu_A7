"""hole_gate.py input: the model's vias (minus the plan's remove_vias) with from/to fields.
    python hole_model.py model.json plan.json out.json"""
import json, sys
from apply import vk
M = json.load(open(sys.argv[1])); P = json.load(open(sys.argv[2]))
rv = {vk(v) for v in P.get('remove_vias', [])}
vias = [dict(v, **{'from': v['span'][0], 'to': v['span'][-1]}) for v in M['vias'] if vk(v) not in rv]
json.dump({'vias': vias}, open(sys.argv[3], 'w'))
print('%d vias (%d removed by the plan)' % (len(vias), len(M['vias']) - len(vias)))
