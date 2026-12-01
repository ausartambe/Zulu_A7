"""Merge plans into a model as fixed copper, and move whole collateral nets out of it into a rippable seed plan.
    python make_fixed.py MODEL_IN MODEL_OUT SEED_OUT --fix plan.json:NET1,NET2 [--fix ...] --seed-nets A,B,C"""
import json, sys
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
a = sys.argv[1:]
M = json.load(open(a[0])); out, sout = a[1], a[2]
fix, seeds = [], set()
i = 3
while i < len(a):
    if a[i] == '--fix':
        f, nets = a[i + 1].split(':'); fix.append((f, set(nets.split(',')))); i += 2
    elif a[i] == '--seed-nets':
        seeds = set(a[i + 1].split(',')); i += 2
    else:
        raise SystemExit('bad arg ' + a[i])
for f, nets in fix:
    P = json.load(open(f))
    M['tracks'] += [t for t in P['tracks'] if t['net'] in nets]
    M['vias'] += [dict({k: v for k, v in x.items() if k not in ('from', 'to')}, span=STACK[STACK.index(x['from']):STACK.index(x['to']) + 1])
                  for x in P['vias'] if x['net'] in nets]
S = {'tracks': [t for t in M['tracks'] if t['net'] in seeds],
     'vias': [dict({k: v for k, v in x.items() if k != 'span'}, **{'from': x['span'][0], 'to': x['span'][-1]}) for x in M['vias'] if x['net'] in seeds],
     'remove': []}
M['tracks'] = [t for t in M['tracks'] if t['net'] not in seeds]
M['vias'] = [x for x in M['vias'] if x['net'] not in seeds]
json.dump(M, open(out, 'w')); json.dump(S, open(sout, 'w'), indent=0)
print('fixed from %s; seeded %d tracks %d vias of %s' % ([f for f, _ in fix], len(S['tracks']), len(S['vias']), sorted(seeds)))
