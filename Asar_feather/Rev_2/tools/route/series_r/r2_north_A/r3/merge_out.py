"""Merge router outputs (stage 1 D-route frozen in the model + stage 2) into one router output for assemble.py.
    python merge_out.py out.json a.json [b.json ...]"""
import json, sys
o = {'tracks': [], 'vias': []}
for f in sys.argv[2:]:
    P = json.load(open(f))
    o['tracks'] += P['tracks']
    o['vias'] += P['vias']
json.dump(o, open(sys.argv[1], 'w'), indent=0)
print('%d tracks %d vias' % (len(o['tracks']), len(o['vias'])))
