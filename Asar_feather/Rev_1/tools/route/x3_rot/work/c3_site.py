"""Cross-check of the C3 site that checks.py section B found (report only: nothing here is part of the plan).

    python -B work/c3_site.py            (from route/x3_rot; reads checks.json, model_placed.json, comps_after.json)

Writes work/c3site_model.json (model_placed with C3's two pads on the Top at the site), work/c3site_plan.json (the
in-pad vias the site needs: a Top..L5 column in the VCC3V3 pad, a Top-L2 laser in the GND pad; C3's own Bottom
in-pad lasers removed) and work/c3site_comps.json (C3 TOP at the site's rotation). gates.sh then runs the project's
own gates on them: Rev_2 route_check (exact clearance, holes, edge, connectivity), pad_gate C3 (copper + mask web from
the board's Rules6, C3's 0.02 rule) and the release body gate verdict (relgate_plan.py)."""
import copy
import json
import math
import os

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))         # route/x3_rot
W = os.path.join(HERE, 'work')


def load(n):
    return json.load(open(os.path.join(HERE, n)))


opt = load('checks.json')['bypass']['c3_option']['free']
M = load('model_placed.json')
D = load('comps_after.json')
c3 = sorted((p for p in M['pads'] if p['ref'] == 'C3'), key=lambda p: p['pad'])
pitch = math.hypot(c3[0]['x'] - c3[1]['x'], c3[0]['y'] - c3[1]['y'])
vert = abs(c3[0]['x'] - c3[1]['x']) < 1e-6
along, across = (c3[0]['h'], c3[0]['w']) if vert else (c3[0]['w'], c3[0]['h'])
cx, cy = opt['centre']
vx, vy = opt['vcc_pad']
gx, gy = 2 * cx - vx, 2 * cy - vy
w, h = (across, along) if opt['rot'] == 90 else (along, across)
assert opt['side'] == 'Top'
M2 = copy.deepcopy(M)
for p in M2['pads']:
    if p['ref'] == 'C3':
        p['x'], p['y'] = (vx, vy) if p['net'] == 'VCC3V3' else (gx, gy)
        p['w'], p['h'], p['layers'] = w, h, ['Top Layer']
# C3's own Bottom in-pad lasers (the ones whose land sits inside an old C3 pad) go with it
old = [p for p in M['pads'] if p['ref'] == 'C3']


def inside(v, p):
    return abs(v['x'] - p['x']) <= p['w'] / 2 + 1e-6 and abs(v['y'] - p['y']) <= p['h'] / 2 + 1e-6


rm = [v for v in M['vias'] if any(inside(v, p) and v['net'] == p['net'] for p in old)]
assert len(rm) == 2, rm
for v in rm:
    v2 = [u for u in M2['vias'] if u == v]
    assert len(v2) == 1
    M2['vias'].remove(v2[0])
ax, ay = opt['vcc_vias_at']
bx, by = opt['gnd_via_at']


def via(net, x, y, a, b, size=0.30):
    return {'net': net, 'x': x, 'y': y, 'size': size, 'hole': 0.15, 'from': a, 'to': b}


plan = {'remove': [], 'remove_vias': [],
        'tracks': [],
        'vias': [via('VCC3V3', ax, ay, 'Top Layer', 'L2-GND'), via('VCC3V3', ax, ay, 'L2-GND', 'L3-SIG'),
                 via('VCC3V3', ax, ay, 'L3-SIG', 'L4-SIG', 0.27), via('VCC3V3', ax, ay, 'L4-SIG', 'L5-VCC3V3'),
                 via('GND', bx, by, 'Top Layer', 'L2-GND')]}
D2 = copy.deepcopy(D)
for c in D2['comps']:
    if c['ref'] == 'C3':
        c['layer'], c['rot'] = 'TOP', float(opt['rot'])
for n, o in (('c3site_model.json', M2), ('c3site_plan.json', plan), ('c3site_comps.json', D2)):
    with open(os.path.join(W, n), 'w', newline='\n') as f:
        json.dump(o, f, indent=0)
print('C3 site: Top rot %d centre (%.3f, %.3f); VCC3V3 pad (%.3f, %.3f) %.2f mm from X3-4, GND pad (%.3f, %.3f); '
      'removed C3 Bottom lasers %s; plan 5 vias (Top..L5 column at (%.3f, %.3f), Top-L2 at (%.3f, %.3f))' % (
          opt['rot'], cx, cy, vx, vy, opt['vcc_to_pin4'], gx, gy,
          ', '.join('(%.3f, %.3f)' % (v['x'], v['y']) for v in rm), ax, ay, bx, by))
