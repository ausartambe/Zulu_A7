"""Control: rebuild round 1's placed model (prev_r0/parts.json + prev_r0/plan.json on ../model_base.json) so the
new checks.py sections can be shown to catch round 1's defects (VU antenna, VU 0.100 from VCC1V0)."""
import copy, json, os
H = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(H, '..', '..')
S = json.load(open(os.path.join(R, '..', 'model_base.json')))
parts = json.load(open(os.path.join(R, 'prev_r0', 'parts.json')))
plan = json.load(open(os.path.join(R, 'prev_r0', 'plan.json')))
M = copy.deepcopy(S)
mv = {p['ref']: p for p in parts}
for p in M['pads']:
    if p['ref'] in mv:
        P = mv[p['ref']]
        p['x'], p['y'] = P['to']['pads'][p['pad']]
        if (P['to']['rot'] - P['from']['rot']) % 180 == 90:
            p['w'], p['h'] = p['h'], p['w']
ST = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
rk = [json.dumps(t, sort_keys=True) for t in plan['remove']]
M['tracks'] = [t for t in M['tracks'] if json.dumps(t, sort_keys=True) not in rk] + plan['tracks']
vk = [json.dumps(v, sort_keys=True) for v in plan['remove_vias']]
M['vias'] = [v for v in M['vias'] if json.dumps(v, sort_keys=True) not in vk] + [
    {'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole'],
     'span': ST[ST.index(v['from']):ST.index(v['to']) + 1]} for v in plan['vias']]
json.dump(M, open(os.path.join(H, 'model_placed.json'), 'w'))
print('round-1 placed: tracks', len(M['tracks']), 'vias', len(M['vias']))
