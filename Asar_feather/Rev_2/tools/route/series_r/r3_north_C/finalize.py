"""plan.json (final) -> model_placed.json, placed.json (copy for the judge's ends.py), hole_in.json (model_parts minus
remove_vias, for hole_gate), altium_apply.json summary.   python finalize.py"""
import copy
from collections import Counter
from common import *

plan = load(os.path.join(HERE, 'plan.json'))
MP = load(os.path.join(HERE, 'model_parts.json'))
M = apply(copy.deepcopy(MP), plan)
save(M, os.path.join(HERE, 'model_placed.json'))
save(M, os.path.join(HERE, 'placed.json'))
H = copy.deepcopy(MP)
rv = {vk(v) for v in plan['remove_vias']}
H['vias'] = [dict(v, **{'from': vspan(v)[0], 'to': vspan(v)[-1]}) for v in H['vias'] if vk(v) not in rv]
save(H, os.path.join(HERE, 'hole_in.json'))
kinds = Counter((v['from'][:3], v['to'][:3], v['size'], v['hole']) for v in plan['vias'])
save({'parts': load(os.path.join(HERE, 'parts.json')), 'silk_edits': load(os.path.join(HERE, 'silk_edits.json')),
      'remove_tracks': len(plan['remove']), 'remove_vias': len(plan['remove_vias']), 'add_tracks': len(plan['tracks']),
      'add_vias': len(plan['vias']), 'via_kinds': {'%s-%s %.2f/%.2f' % k: n for k, n in kinds.items()}},
     os.path.join(HERE, 'altium_apply.json'), 1)
print('model_placed: tracks %d vias %d pads %d; plan: remove %d, remove_vias %d, tracks %d, vias %d; via kinds %s' % (
    len(M['tracks']), len(M['vias']), len(M['pads']), len(plan['remove']), len(plan['remove_vias']), len(plan['tracks']),
    len(plan['vias']), dict(kinds)))
