"""south_B: fold the pieces into one emit_copper plan and the models the gates read.

    python assemble.py --parts parts.json --rip rip_all.json --seed seed_coll.json --router final_router.json
                       [--add plan.json:NET1,NET2 ...] --out plan_raw.json

  model_pre.json     model_base.json + bits 8-15's U3 DQ pads re-netted SDRAM-Dn + the 8 resistors (no copper change)
  plan_raw.json      remove (D8..D15 copper, the collateral chains, every seeded collateral net the router re-routed),
                     remove_vias, tracks, vias (from/to) -- all new copper
A seeded collateral net whose router copper equals its original copper is dropped from both lists (untouched).
"""
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
SR = os.path.dirname(HERE)
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
BITS = ['D%d' % i for i in range(8, 16)]
BALL = {'D8': 'E1', 'D9': 'D2', 'D10': 'D1', 'D11': 'C2', 'D12': 'C1', 'D13': 'B2', 'D14': 'B1', 'D15': 'A2'}


def tk(t):
    a, b = (round(t['x1'], 4), round(t['y1'], 4)), (round(t['x2'], 4), round(t['y2'], 4))
    return (t['net'], t['layer'], round(t['w'], 4)) + tuple(sorted([a, b]))


def vk(v):
    sp = v.get('span') or STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]
    return (v['net'], round(v['x'], 4), round(v['y'], 4), round(v['hole'], 4), round(v['size'], 4), sp[0], sp[-1])


def to_plan_via(v):
    if 'from' in v:
        return {k: x for k, x in v.items() if k != 'span'}
    return dict({k: x for k, x in v.items() if k != 'span'}, **{'from': v['span'][0], 'to': v['span'][-1]})


def model_pre(parts):
    M = json.load(open(os.path.join(SR, 'model_base.json')))
    n = 0
    done = {q['net2'] for q in parts}
    for p in M['pads']:
        for b, ball in BALL.items():
            if b not in done:
                continue
            if p['ref'] == 'U3' and p['pad'] == ball:
                assert p['net'] == b, p
                p['net'] = 'SDRAM-' + b
                n += 1
    assert n == len(done)
    for q in parts:
        for pad, net, xy in (('1', q['net1'], q['pad1']), ('2', q['net2'], q['pad2'])):
            M['pads'].append(dict(ref=q['ref'], pad=pad, net=net, x=xy[0], y=xy[1], shape='rect', w=0.3, h=0.3,
                                  layers=['Top Layer'], drill=0.0, plated=False))
    return M


def main():
    a = sys.argv[1:]

    def opt(k, d=None):
        return a[a.index(k) + 1] if k in a else d
    parts = json.load(open(opt('--parts')))
    rip = json.load(open(opt('--rip')))
    seed = json.load(open(opt('--seed'))) if opt('--seed') else {'tracks': [], 'vias': []}
    R = json.load(open(opt('--router')))
    adds = [a[i + 1] for i, x in enumerate(a) if x == '--add']
    M = model_pre(parts)
    json.dump(M, open(os.path.join(HERE, 'model_pre.json'), 'w'))
    seeded = sorted({t['net'] for t in seed['tracks']} | {v['net'] for v in seed['vias']})
    tracks = [t for t in R['tracks']]
    vias = [to_plan_via(v) for v in R['vias']]
    for spec in adds:
        f, nets = spec.split(':')
        nets = set(nets.split(','))
        P = json.load(open(f))
        tracks += [t for t in P['tracks'] if t['net'] in nets]
        vias += [to_plan_via(v) for v in P['vias'] if v['net'] in nets]
    remove = list(rip['remove'])
    remove_v = [to_plan_via(v) for v in rip['remove_vias']]
    unchanged, changed = [], []
    for n in seeded:
        old_t = Counter(tk(t) for t in seed['tracks'] if t['net'] == n)
        old_v = Counter(vk(v) for v in seed['vias'] if v['net'] == n)
        new_t = Counter(tk(t) for t in tracks if t['net'] == n)
        new_v = Counter(vk(v) for v in vias if v['net'] == n)
        if old_t == new_t and old_v == new_v:
            unchanged.append(n)
            tracks = [t for t in tracks if t['net'] != n]
            vias = [v for v in vias if v['net'] != n]
        else:
            changed.append(n)
            remove += [t for t in seed['tracks'] if t['net'] == n]
            remove_v += [to_plan_via(v) for v in seed['vias'] if v['net'] == n]
    # de-duplicate identical new objects
    seen, tt = set(), []
    for t in tracks:
        k = tk(t)
        if k not in seen:
            seen.add(k)
            tt.append({q: t[q] for q in ('net', 'layer', 'w', 'x1', 'y1', 'x2', 'y2')})
    seen, vv = set(), []
    for v in vias:
        k = vk(v)
        if k not in seen:
            seen.add(k)
            vv.append({q: v[q] for q in ('net', 'x', 'y', 'size', 'hole', 'from', 'to')})
    rm = [{q: t[q] for q in ('net', 'layer', 'w', 'x1', 'y1', 'x2', 'y2')} for t in remove]
    rmv = [{q: v[q] for q in ('net', 'x', 'y', 'size', 'hole', 'from', 'to')} for v in remove_v]
    plan = {'remove': rm, 'remove_vias': rmv, 'tracks': tt, 'vias': vv,
            'log': ['collateral re-routed: %s' % ' '.join(changed), 'collateral seeded but untouched: %s' % ' '.join(unchanged)]}
    json.dump(plan, open(opt('--out'), 'w'), indent=0)
    print('plan: remove %d tracks %d vias; add %d tracks %d vias' % (len(rm), len(rmv), len(tt), len(vv)))
    print('collateral re-routed:', changed, '| untouched:', unchanged)
    print('nets touched by the plan:', sorted({t['net'] for t in rm + tt} | {v['net'] for v in rmv + vv}))


if __name__ == '__main__':
    main()
