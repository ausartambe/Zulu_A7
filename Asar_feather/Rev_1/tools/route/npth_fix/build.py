"""NPTH clearance fix (PCBWay 2026-11-30: NPTH >= 0.25 mm to traces, >= 0.4 mm to pours) on Asar Rev 1 (port of Rev_2/tools/route/npth_fix, 2026-12-01).
Start = model_base.json (route_model.py of the saved board 6169774b). Moves: R80 +0.04 y (with its in-pad VCC3V3 via
stack at (47.775,4.30), which moves to the pad centre (48.05,4.69)), C168 -0.04 y. N$LD0G re-laid past the X2 hole at (48.26,2.54). Writes model_parts.json (start +
part moves), plan.json (emit_copper format), parts_moves.json."""
import json, copy
S = json.load(open('model_base.json'))
MOV = {'R80': (0.0, 0.04), 'C168': (0.0, -0.04)}
M = copy.deepcopy(S)
for p in M['pads']:
    if p['ref'] in MOV:
        p['x'] = round(p['x'] + MOV[p['ref']][0], 4); p['y'] = round(p['y'] + MOV[p['ref']][1], 4)
json.dump(M, open('model_parts.json', 'w'))
N = 'N$LD0G'; W = 0.0762
old = [(46.85, 4.025, 47.9, 4.025), (47.9, 4.025, 47.95, 4.075), (47.95, 4.075, 48.45, 4.075), (48.45, 4.075, 48.525, 4.15), (48.525, 4.15, 48.525, 4.75)]
new = [(46.85, 4.025, 47.75, 4.025), (47.75, 4.025, 47.835, 4.11), (47.835, 4.11, 48.45, 4.11), (48.45, 4.11, 48.525, 4.185), (48.525, 4.185, 48.525, 4.75)]
rm = []
for o in old:
    hit = [t for t in S['tracks'] if t['net'] == N and t['layer'] == 'Top Layer' and
           (abs(t['x1']-o[0]) + abs(t['y1']-o[1]) + abs(t['x2']-o[2]) + abs(t['y2']-o[3]) < 1e-6 or
            abs(t['x1']-o[2]) + abs(t['y1']-o[3]) + abs(t['x2']-o[0]) + abs(t['y2']-o[1]) < 1e-6)]
    assert len(hit) == 1, o; rm.append(hit[0])
vrm = [v for v in S['vias'] if v['net'] == 'VCC3V3' and abs(v['x']-47.775) < 1e-6 and abs(v['y']-4.3) < 1e-6]
assert len(vrm) == 4, len(vrm)
vadd = [dict(v, x=48.05, y=4.69) for v in vrm]  # R80-1 in-pad stack to the (moved) pad centre
plan = {'remove': rm, 'remove_vias': vrm,
        'tracks': [{'net': N, 'layer': 'Top Layer', 'w': W, 'x1': a, 'y1': b, 'x2': c, 'y2': d} for a, b, c, d in new],
        'vias': [{'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole'], 'from': v['span'][0], 'to': v['span'][-1]} for v in vadd]}
json.dump(plan, open('plan.json', 'w'), indent=1)
P = copy.deepcopy(M)
P['tracks'] = [t for t in P['tracks'] if t not in rm] + [dict(net=N, layer='Top Layer', w=W, x1=a, y1=b, x2=c, y2=d) for a, b, c, d in new]
P['vias'] = [v for v in P['vias'] if v not in vrm] + vadd
json.dump(P, open('model_placed.json', 'w'))
json.dump([{'ref': k, 'dx': v[0], 'dy': v[1]} for k, v in MOV.items()], open('parts_moves.json', 'w'), indent=1)
print('plan: remove', len(rm), 'tracks', len(vrm), 'vias; add', len(plan['tracks']), 'tracks', len(plan['vias']), 'vias')
