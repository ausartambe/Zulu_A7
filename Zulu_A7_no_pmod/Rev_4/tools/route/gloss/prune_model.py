"""model -> the same model with prune_stubs' dead copper removed and its one-free-end tracks trimmed.
    python tools/route/gloss/prune_model.py <in_model.json> <out_model.json>"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
import prune_stubs as PS
M = json.load(open(sys.argv[1]))
dt, dv, nt, nv = PS.analyse(M)
for t in nt:
    t.pop('trimmed', None)
M['tracks'], M['vias'] = nt, nv
json.dump(M, open(sys.argv[2], 'w'))
print('dead tracks %d (some trimmed), dead vias %d' % (len(dt), len(dv)))
