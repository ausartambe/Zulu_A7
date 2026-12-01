"""plan = rip (remove, remove_vias) + hand seeds + routed copper; model_placed = model_parts + plan.
    python assemble.py <routed.json> <plan_out.json> [<placed_out.json>]"""
import sys
from common import *

rip = load(os.path.join(HERE, 'rip.json'))
hand = load(os.path.join(HERE, 'hand.json'))
rt = load(sys.argv[1])
plan = {'remove': rip['remove'], 'remove_vias': rip['remove_vias'], 'tracks': hand['tracks'] + rt['tracks'],
        'vias': hand['vias'] + rt['vias']}
# drop exact duplicates
seen, tr = set(), []
for t in plan['tracks']:
    k = tk(t)
    if k not in seen:
        seen.add(k); tr.append(t)
plan['tracks'] = tr
seen, vv = set(), []
for v in plan['vias']:
    k = vk(v)
    if k not in seen:
        seen.add(k); vv.append(v)
plan['vias'] = vv
save(plan, sys.argv[2], 0)
if len(sys.argv) > 3:
    M = apply(load(os.path.join(HERE, 'model_parts.json')), plan)
    save(M, sys.argv[3])
print('plan: remove %d, remove_vias %d, tracks %d, vias %d' % (len(plan['remove']), len(plan['remove_vias']),
                                                              len(plan['tracks']), len(plan['vias'])))
