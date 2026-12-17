"""delta_vs_live.py -- what has to change on the LIVE Rev 5 board (plan D + TCK fix) to get the final north-east plan, and the proof.
usage: delta_vs_live.py <copy of the live PcbDoc> <gate result_model.json> [addon]     read-only on both; writes [addon_]delta_vs_live.json / .txt here
Keys are 0.1 um integers (apply/compare_rev5.py reads the native records).  Proof:
  1  the live copy has the pinned md5 and compare_rev5 --stage final says MATCH (live == stemma base - D.remove + D.add + TCK)
  2  live - remove + add == ne/base.json - plan.remove + plan.add, tracks and vias, as multisets; every removal is a record of the live file
  3  the same result == the board model the gate passed (result_model.json)
  4  live pads, turned and shifted by part_moves only == the pads of that model, place, size and net; pads whose net differs are listed"""
import collections
import contextlib
import hashlib
import io
import json
import math
import os
import sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
NE = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(NE), 'apply'))
import compare_rev5 as K  # noqa: E402
LIVE_MD5 = 'a904386f8842373e7c1d4ea9118fc25d'
C = collections.Counter
J = lambda *p: json.load(open(os.path.join(*p)))  # noqa: E731
LN = {'T': 'Top Layer', '2': 'L2-GND', '3': 'L3-SIG', '4': 'L4-SIG', '5': 'L5-VCC3V3', 'B': 'Bottom Layer'}
live, model = sys.argv[1], J(sys.argv[2])
pre = 'addon_' if sys.argv[3:] == ['addon'] else ''
spec, plan, base = J(HERE, pre + 'spec.json'), J(HERE, pre + 'plan.json'), J(NE, 'base.json')
assert hashlib.md5(open(live, 'rb').read()).hexdigest() == LIVE_MD5
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    rc = K.main([live, '--stage', 'final'])
assert rc == 0 and 'MATCH' in buf.getvalue(), buf.getvalue()
R = K.load(live)
lt, lv = C(map(K.tkey, K.routed(R))), C(map(K.vkey, R['vias']))
bt, bv = C(map(K.mtkey, base['tracks'])), C(map(K.mvkey, base['vias']))
rt, rv = C(map(K.mtkey, plan['remove'])), C(map(K.mvkey, plan['remove_vias']))
assert not rt - bt and not rv - bv                                                     # every plan removal is a base object
ft, fv = bt - rt + C(map(K.mtkey, plan['tracks'])), bv - rv + C(map(K.mvkey, plan['vias']))
dt, dv, at, av = lt - ft, lv - fv, ft - lt, fv - lv
# proof 2 and 3
okT = lt - dt + at == ft and not dt - lt
okV = lv - dv + av == fv and not dv - lv
okM = ft == C(map(K.mtkey, model['tracks'])) and fv == C(map(K.mvkey, model['vias']))


def near(rem, add, i):                                                                # same object written 0.1-2 um apart would be a false delta
    out = []
    for a in rem:
        for b in add:
            p, q = a.split('|'), b.split('|')
            if p[:i[0]] == q[:i[0]] and p[i[1]:] == q[i[1]:] and all(abs(int(u) - int(v)) <= 20 for u, v in zip(p[i[0]:i[1]], q[i[0]:i[1]])):
                out.append((a, b))
    return out


twins = near(dt, at, (3, 7)) + near(dv, av, (1, 3))
# pads: native pads, moved rigidly with their part
rf = K.refs(R)
comp = {c['SOURCEDESIGNATOR']: (K.mil(c['X']) * K.U, K.mil(c['Y']) * K.U, float(c['ROTATION']) % 360, c['LAYER']) for c in R['comps']}
rev4 = {p['ref'] for p in base['pads']}
want = {'J1': (65.13, 12.70 + spec['j1_d'], 90.0), 'X5': (65.80, 21.60, 90.0)}
want.update({r: (q['x'], q['y'], float(q['rot'])) for r, q in spec['parts'].items()})
want.update({q['ref']: (q['x'], q['y'], float(q['rot'])) for q in spec['new_parts']})
assert spec['x5'] == 'NE_E_0.40'
home = collections.defaultdict(list)
for p in base['pads']:
    home[p['ref']].append(p)
livepads = K.padset(R)
for r in ('R26',):                                                                     # moved by plan D, back to its Rev 4 place
    if r not in want:
        want[r] = (round(sum(p['x'] for p in home[r]) / 2, 3), round(sum(p['y'] for p in home[r]) / 2, 3), 0.0)
moves = {}
for r, w in sorted(want.items()):
    h = comp[r]
    if math.hypot(h[0] - w[0], h[1] - w[1]) > .002 or abs((h[2] - w[2] + 180) % 360 - 180) > .01:
        moves[r] = {'layer': h[3], 'from': [round(h[0], 3), round(h[1], 3), h[2]], 'to': list(w)}
got = C()
L = []
for (ref, pad), ps in livepads.items():
    for p in ps:
        x, y, w, h = p['x'], p['y'], p['w'], p['h']
        if ref in moves:
            f, t = moves[ref]['from'], moves[ref]['to']
            k = int(round(((t[2] - f[2]) % 360) / 90))
            dx, dy = x - comp[ref][0], y - comp[ref][1]
            for _ in range(k):
                dx, dy, w, h = -dy, dx, h, w
            x, y = t[0] + dx, t[1] + dy
        L.append((ref, pad, p['net'], x, y, w, h))
Q = collections.defaultdict(list)
for p in model['pads']:
    Q[(p['ref'], p['pad'])].append(p)
badp, netch = [], []
for ref, pad, net, x, y, w, h in L:
    hit = next((q for q in Q[(ref, pad)] if abs(q['x'] - x) < .002 and abs(q['y'] - y) < .002 and abs(q['w'] - w) < .003 and abs(q['h'] - h) < .003), None)
    if hit is None:
        badp.append((ref, pad, round(x, 3), round(y, 3), round(w, 3), round(h, 3)))
        continue
    Q[(ref, pad)].remove(hit)
    if hit['net'] != net:
        netch.append({'pad': ref + '-' + pad, 'live': net, 'final': hit['net']})
left = [k for k, v in Q.items() if v]
um = lambda s: int(s) / 10000.0  # noqa: E731


def tr(c):
    out = []
    for k, n in sorted(c.items()):
        a = k.split('|')
        out += [{'net': a[0], 'layer': LN[a[1]], 'w': um(a[2]), 'x1': um(a[3]), 'y1': um(a[4]), 'x2': um(a[5]), 'y2': um(a[6])}] * n
    return out


def vi(c):
    out = []
    for k, n in sorted(c.items()):
        a = k.split('|')
        out += [{'net': a[0], 'x': um(a[1]), 'y': um(a[2]), 'size': um(a[4]), 'hole': um(a[3]), 'from': LN[a[5]], 'to': LN[a[6]]}] * n
    return out


kind = lambda c: dict(C({'3000': 'laser', '2700': 'buried', '3500': 'through'}[k.split('|')[4]] for k in c.elements()))  # noqa: E731
bynet = lambda a, b: {n: [sum(v for k, v in c.items() if k.split('|')[0] == n) for c in (a, b)] for n in sorted({k.split('|')[0] for k in list(a) + list(b)})}  # noqa: E731
proof = {'live md5': LIVE_MD5, 'live == plan D + TCK fix (compare_rev5 final)': rc == 0, 'tracks: live - remove + add == base - plan.remove + plan.tracks': okT,
         'vias: live - remove + add == base - plan.remove_vias + plan.vias': okV, 'result == gate result_model': okM, 'near twins in the delta': len(twins),
         'pads matched': len(L) - len(badp), 'pads of the model': len(model['pads']), 'pads not matched': badp + left,
         'tracks live / final': [sum(lt.values()), sum(ft.values())], 'vias live / final': [sum(lv.values()), sum(fv.values())]}
ok = okT and okV and okM and not twins and not badp and not left and not netch
D = {'ok': ok, 'proof': proof, 'part_moves': moves, 'pad_net_changes': netch,
     'counts': {'remove tracks': sum(dt.values()), 'remove vias': sum(dv.values()), 'add tracks': sum(at.values()), 'add vias': sum(av.values()),
                'remove vias by type': kind(dv), 'add vias by type': kind(av), 'vias live': kind(lv), 'vias final': kind(fv)},
     'tracks per net [remove, add]': bynet(dt, at), 'vias per net [remove, add]': bynet(dv, av),
     'remove': tr(dt), 'remove_vias': vi(dv), 'tracks': tr(at), 'vias': vi(av)}
s = json.dumps({k: v for k, v in D.items() if k not in ('remove', 'remove_vias', 'tracks', 'vias')}, indent=1)
for k in ('remove', 'remove_vias', 'tracks', 'vias'):
    s = s[:-2] + ',\n "%s": [\n  %s\n ]\n}' % (k, ',\n  '.join(json.dumps(q) for q in D[k]))
json.loads(s)
open(os.path.join(HERE, pre + 'delta_vs_live.json'), 'w', newline='\n').write(s + '\n')
print('ok' if ok else 'NOT OK')
print(json.dumps({k: v for k, v in D.items() if k not in ('remove', 'remove_vias', 'tracks', 'vias')}, indent=1))
print(twins)
