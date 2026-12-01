"""Merge stage plans into one plan and a model with the new copper flagged.
    python combine.py out_plan.json out_model_new.json pre.json stage1.json ...   (model = model_parts.json)"""
import json, sys, os
from apply import apply, tk, vk
HERE = os.path.dirname(os.path.abspath(__file__))
added_t, added_v, rm_t, rm_v = {}, {}, [], []
for f in sys.argv[3:]:
    P = json.load(open(f))
    for t in P.get('remove', []):
        if tk(t) in added_t:
            del added_t[tk(t)]
        else:
            rm_t.append(t)
    for v in P.get('remove_vias', []):
        if vk(v) in added_v:
            del added_v[vk(v)]
        else:
            rm_v.append(v)
    for t in P.get('tracks', []):
        t = dict(t); t.pop('new', None)
        added_t[tk(t)] = t
    for v in P.get('vias', []):
        added_v[vk(v)] = dict(v)
plan = {'remove': rm_t, 'remove_vias': rm_v, 'tracks': list(added_t.values()), 'vias': list(added_v.values())}
json.dump(plan, open(sys.argv[1], 'w'), indent=0)
M = json.load(open(os.path.join(HERE, 'model_parts.json')))
M = apply(M, {'remove': plan['remove'], 'remove_vias': plan['remove_vias'], 'tracks': [dict(t, new=True) for t in plan['tracks']], 'vias': plan['vias']})
json.dump(M, open(sys.argv[2], 'w'))
print('plan: remove %d tracks %d vias, add %d tracks %d vias' % (len(plan['remove']), len(plan['remove_vias']), len(plan['tracks']), len(plan['vias'])))
