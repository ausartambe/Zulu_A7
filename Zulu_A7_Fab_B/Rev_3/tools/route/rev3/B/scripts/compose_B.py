"""compose_B.py <router_plan.json>: hand copper (work/hand.json) + the router's leftovers -> work/route_B.json, then
prep's compose_rev3.py (kept split pieces of work/rip_B.json, T-junction snap, compose_plan prune) -> work/plan_routed.json
(relative to base_cur copper, moves [], applied to prep/base_new.json)."""
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bgeo as G
h = json.load(open(os.path.join(G.WORK, 'hand.json')))
r = json.load(open(sys.argv[1]))
if r.get('remove') or r.get('remove_vias'):
    sys.exit('router plan rips board copper: not expected')
rp = {'moves': [], 'remove': [], 'remove_vias': [],
      'tracks': h['tracks'] + [{k: t[k] for k in ('net', 'layer', 'w', 'x1', 'y1', 'x2', 'y2')} for t in r['tracks']],
      'vias': h['vias'] + [{k: v[k] for k in ('net', 'x', 'y', 'size', 'hole', 'from', 'to')} for v in r['vias']]}
p = os.path.join(G.WORK, 'route_B.json')
json.dump(rp, open(p, 'w', newline='\n'), indent=1)
out = os.path.join(G.WORK, 'plan_routed.json')
cmd = [sys.executable, '-B', os.path.join(G.PREP, 'scripts', 'compose_rev3.py'), os.path.join(G.PREP, 'base_new.json'),
       os.path.join(G.WORK, 'rip_B.json'), p, out]
print(' '.join(cmd))
sys.exit(subprocess.call(cmd))
