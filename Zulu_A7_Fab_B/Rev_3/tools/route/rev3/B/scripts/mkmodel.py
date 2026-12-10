"""mkmodel.py: B/work/model_B.json = prep/after_rip.json (router start model, KO pads kept) minus the hand removals
plus the hand copper of B/work/hand.json (board copper for the router: not rippable)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bgeo as G
h = json.load(open(os.path.join(G.WORK, 'hand.json')))
M = G.load_model(os.path.join(G.PREP, 'after_rip.json'),
                 remove={'remove': h['remove'] + h['drop_kept'], 'remove_vias': h['remove_vias']}, add=h)
for v in M['vias']:
    v.pop('from', None); v.pop('to', None)
json.dump(M, open(os.path.join(G.WORK, 'model_B.json'), 'w', newline='\n'))
print('model_B: %d pads, %d tracks, %d vias' % (len(M['pads']), len(M['tracks']), len(M['vias'])))
