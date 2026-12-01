"""model_placed.json = model_pre.json with plan.json applied (vip_check.apply_plan keys: exact removal or error).
    python apply_plan.py model_pre.json plan.json model_placed.json"""
import json, os, sys
TOOLS = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
sys.path.insert(0, os.path.join(TOOLS, 'route', 'thru_vip_noplug'))
import vip_check as V
M = V.apply_plan(json.load(open(sys.argv[1])), json.load(open(sys.argv[2])))
json.dump(M, open(sys.argv[3], 'w'))
print('model_placed: %d pads, %d tracks, %d vias' % (len(M['pads']), len(M['tracks']), len(M['vias'])))
