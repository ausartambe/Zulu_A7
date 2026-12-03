"""Informational: merge the four hole plans (A-D as they stand on disk) onto model_base and write
work/merged_parts.json + work/merged_plan.json for route_check / hole_gate. Read-only on the other folders."""
import json, os, collections
HERE = os.path.dirname(os.path.abspath(__file__))
MF = os.path.normpath(os.path.join(HERE, '..', '..'))
base = json.load(open(os.path.join(MF, 'model_base.json')))
pads = {(p['ref'], p['pad']): p for p in base['pads']}
order = [k for k in ((p['ref'], p['pad']) for p in base['pads'])]
plan = {'remove': [], 'remove_vias': [], 'tracks': [], 'vias': []}
seen_rm = collections.Counter()
for h in ('holeA', 'holeB', 'holeC', 'holeD'):
    d = os.path.join(MF, h)
    try:
        parts = json.load(open(os.path.join(d, 'parts.json')))
        mp = json.load(open(os.path.join(d, 'model_parts.json')))
        pl = json.load(open(os.path.join(d, 'plan.json')))
    except Exception as e:
        print(h, 'skipped:', e); continue
    refs = {p['ref'] for p in parts}
    for p in mp['pads']:
        if p['ref'] in refs:
            pads[(p['ref'], p['pad'])] = p
    for k in plan:
        plan[k] += pl.get(k, [])
    for t in pl['remove'] + pl['remove_vias']:
        seen_rm[json.dumps(t, sort_keys=True)] += 1
    print(h, 'refs', sorted(refs), 'plan', {k: len(pl.get(k, [])) for k in plan})
dup = [k for k, n in seen_rm.items() if n > 1]
print('objects removed by more than one plan:', len(dup))
m = dict(base); m['pads'] = [pads[k] for k in order]
json.dump(m, open(os.path.join(HERE, 'merged_parts.json'), 'w'))
json.dump(plan, open(os.path.join(HERE, 'merged_plan.json'), 'w'))
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
rk = {json.dumps(t, sort_keys=True) for t in plan['remove']}
rv = {json.dumps(v, sort_keys=True) for v in plan['remove_vias']}
P = dict(m)
P['tracks'] = [t for t in m['tracks'] if json.dumps(t, sort_keys=True) not in rk] + plan['tracks']
P['vias'] = [v for v in m['vias'] if json.dumps(v, sort_keys=True) not in rv] + [
    {'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole'],
     'span': STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]} if 'from' in v else v for v in plan['vias']]
json.dump(P, open(os.path.join(HERE, 'merged_placed.json'), 'w'))
print('merged: tracks %d -> %d, vias %d -> %d' % (len(base['tracks']), len(P['tracks']), len(base['vias']), len(P['vias'])))
