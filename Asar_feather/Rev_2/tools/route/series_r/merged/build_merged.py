"""Merged DQ series-R plan for Asar Rev 2 (judged picks: north = none, south = south_A + the judge's R131 fix).

    python build_merged.py     -> plan.json, parts.json, comps_merged.json, model_parts.json (pre-plan),
                                  model_placed.json (plan applied), hole_in.json (hole_gate input)

North (D0-D7): neither candidate reaches 0 open connections (north_A 5 opens + sliver joints, north_B 7 opens on
SD-CMD/CHAN20/RAS#/WE#/BS1/A3), so no north copper is merged.  D9/D10 (R128/R129) have no site either.
Those 10 U3 balls are put BACK on their Dn nets (model_renet re-nets all 16; left re-netted with no resistor they
would short Dn copper to an SDRAM-Dn pad).  Placed bits: D8, D11, D12, D13, D14, D15.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SR = os.path.join(HERE, '..')
JUDGE = 'C:/Users/tambe/AppData/Local/Temp/claude/604b57bd2ceda17d/52f614a9-b2f5-42ff-ae9c-6f659acff616/scratchpad/judge_s'
sys.path.insert(0, os.path.join(SR, 'south_A'))
from apply import apply  # noqa: E402

BALL = {0: 'A8', 1: 'B9', 2: 'B8', 3: 'C9', 4: 'C8', 5: 'D9', 6: 'D8', 7: 'E9',
        8: 'E1', 9: 'D2', 10: 'D1', 11: 'C2', 12: 'C1', 13: 'B2', 14: 'B1', 15: 'A2'}
T = 'Top Layer'
# rot: 90 pad1 south, 270 pad1 north (south_A geom.r_pads); R131 = judge fix (+0.02 mm x)
PARTS = [
    ('R127', 8, 270, 35.80, 6.485),
    ('R130', 11, 90, 30.20, 9.70),
    ('R131', 12, 90, 32.70, 6.485),
    ('R132', 13, 270, 30.20, 7.44),
    ('R133', 14, 270, 32.10, 6.485),
    ('R134', 15, 270, 30.20, 8.55),
]


def pads_of(cx, cy, rot):
    d = {0: (-0.3, 0), 180: (0.3, 0), 90: (0, -0.3), 270: (0, 0.3)}[rot]
    return (round(cx + d[0], 4), round(cy + d[1], 4)), (round(cx - d[0], 4), round(cy - d[1], 4))


def main():
    M = json.load(open(os.path.join(SR, 'model_renet.json')))
    placed_bits = {b for _, b, _, _, _ in PARTS}
    reverted = []
    for p in M['pads']:
        if p['ref'] == 'U3':
            for b, ball in BALL.items():
                if p['pad'] == ball and b not in placed_bits:
                    assert p['net'] == 'SDRAM-D%d' % b, p
                    p['net'] = 'D%d' % b
                    reverted.append(ball)
    assert len(reverted) == 10, reverted
    parts = []
    for ref, b, rot, cx, cy in PARTS:
        p1, p2 = pads_of(cx, cy, rot)
        for pad, net, (x, y) in (('1', 'SDRAM-D%d' % b, p1), ('2', 'D%d' % b, p2)):
            M['pads'].append(dict(ref=ref, pad=pad, net=net, x=x, y=y, shape='rect', w=0.3, h=0.3, layers=[T],
                                  drill=0.0, plated=False))
        parts.append(dict(ref=ref, bit=b, rot=rot, cx=cx, cy=cy, pad1=list(p1), pad2=list(p2), net1='SDRAM-D%d' % b,
                          net2='D%d' % b, side='Top', pattern='R0201', value='22R', mpn='RC0201FR-0722RL'))
    # the model with parts but no plan: must equal model_base + these pads + these 6 balls re-netted (= south_A input)
    base = json.load(open(os.path.join(SR, 'model_base.json')))
    sa = json.load(open(os.path.join(SR, 'south_A', 'model_parts.json')))
    assert M['tracks'] == base['tracks'] == sa['tracks'] and M['vias'] == base['vias'] == sa['vias']
    key = lambda p: (p['ref'], p['pad'], p['net'], round(p['x'], 4), round(p['y'], 4))
    dif = {key(p) for p in M['pads']} ^ {key(p) for p in sa['pads']}
    print('pads differing from south_A model_parts (expect only R131 moved +0.02):', sorted(dif))
    json.dump(M, open(os.path.join(HERE, 'model_parts.json'), 'w'))
    plan = json.load(open(os.path.join(JUDGE, 'planA_fix.json')))
    json.dump(plan, open(os.path.join(HERE, 'plan.json'), 'w'), indent=0)
    json.dump(parts, open(os.path.join(HERE, 'parts.json'), 'w'), indent=1)
    P = apply(json.loads(json.dumps(M)), plan)
    json.dump(P, open(os.path.join(HERE, 'model_placed.json'), 'w'))
    # hole_gate input: surviving model vias (plan adds its own)
    sys.argv = ['x']
    from apply import vk
    rv = {vk(v) for v in plan['remove_vias']}
    hv = [dict(v, **{'from': v['span'][0], 'to': v['span'][-1]}) for v in M['vias'] if vk(v) not in rv]
    json.dump({'vias': hv}, open(os.path.join(HERE, 'hole_in.json'), 'w'))
    comps = json.load(open(os.path.join(SR, 'south_A', 'comps.json')))
    refs = {p['ref'] for p in parts}
    comps['comps'] = [c for c in comps['comps'] if c['ref'] not in refs] + [
        {'ref': p['ref'], 'layer': 'TOP', 'rot': float(p['rot']), 'pattern': 'R0201'} for p in parts]
    json.dump(comps, open(os.path.join(HERE, 'comps_merged.json'), 'w'))
    jp = json.load(open(os.path.join(JUDGE, 'placed_Afix.json')))
    tk = lambda t: (t['net'], t['layer'], frozenset({(round(t['x1'], 3), round(t['y1'], 3)), (round(t['x2'], 3), round(t['y2'], 3))}))
    vk2 = lambda v: (v['net'], round(v['x'], 3), round(v['y'], 3), tuple(v['span']))
    print('vs judge placed_Afix: tracks %d/%d sym-diff %d, vias %d/%d sym-diff %d, pads sym-diff %d' % (
        len(P['tracks']), len(jp['tracks']), len({tk(t) for t in P['tracks']} ^ {tk(t) for t in jp['tracks']}),
        len(P['vias']), len(jp['vias']), len({vk2(v) for v in P['vias']} ^ {vk2(v) for v in jp['vias']}),
        len({key(p) for p in P['pads']} ^ {key(p) for p in jp['pads']})))
    print('reverted U3 balls to Dn:', reverted)
    print('plan: %d removes, %d via removes, %d tracks, %d vias; placed: %d tracks %d vias %d pads' % (
        len(plan['remove']), len(plan['remove_vias']), len(plan['tracks']), len(plan['vias']),
        len(P['tracks']), len(P['vias']), len(P['pads'])))


if __name__ == '__main__':
    main()
