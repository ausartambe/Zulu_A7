# NOT a delivered result: Bottom-side R124 in D5's Bottom run -- FAILS pad_gate (0.10 mm to the 1.3 x 1.5 mm C141-2 / C142-1 pads, mask web 0.0001). Kept for the record.
"""Round 2 north B -- DELIVERED result: D5 only, R124 on the BOTTOM side in line with D5's existing Bottom run.

    python final_d5.py      -> model_parts.json, plan.json, model_placed.json, parts.json, moves.json, silk.json,
                               silk_edits.json, comps_north.json, hole_in.json (all in this directory)

Why only D5 (full analysis in top_row/ and the structured report): every Top site for the north bits (the strip between
U3's body and the R6-R14 row, the U1-U3 gap) sits on the Top runs of A3 / BS1 / SD-CMD and their stubs cross WE#'s Top
run through U3's north ball rows, so a Top solution must re-route those four command/address nets together with D0-D7
through the same 1.6 mm gap and under U3's north edge; 16 router runs (sequential rip-up, three orders, negotiated
congestion) never closed better than 7 opens.  D5 is the one bit whose existing route already runs on the Bottom between
U3's decoupling columns (C141/C143 | C142/C98, x 32.75-34.25): the resistor drops into that run with no other net moved.

Electrical:  D9 ball -> existing Top fan-out -> existing via stack (33.025,13.275) Top-L4 -> existing L4 piece -> existing
L4-L5-Bottom stack (33.5,13.55) -> 0.30 mm Bottom -> R124 pad 1 (33.5,13.85) [SDRAM-D5] | pad 2 (33.5,14.45) [D5] ->
existing Bottom run north -> existing stack (33.5,16.375) -> L4 -> U1-W3.  The copper from the ball to pad 1 is re-netted
SDRAM-D5 (same geometry); the Bottom run (33.5,13.55)-(33.5,16.375) is cut at the part.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SR = os.path.normpath(os.path.join(HERE, '..'))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(SR, '..', '..'))
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']

REF, BIT, ROT, CX, CY = 'R124', 5, 90, 33.50, 14.15           # Bottom side; rot 90 = pads along y, pad 1 south
P1, P2 = (33.50, 13.85), (33.50, 14.45)
VIA_S = (33.5, 13.55)          # existing L4-L5 + L5-Bottom stack: SDRAM side
VIA_N = (33.5, 16.375)         # existing stack at the north end: Dn side
W_BOT = 0.1                    # SDRAM nets on Bottom (router.py width table)


def key(t):
    return (t['net'], t['layer'], frozenset({(round(t['x1'], 4), round(t['y1'], 4)), (round(t['x2'], 4), round(t['y2'], 4))}))


def gloss(M, plan):
    import subprocess
    Mx = json.loads(json.dumps(M))
    rk = {key(t) for t in plan['remove']}
    Mx['tracks'] = [t for t in Mx['tracks'] if key(t) not in rk] + [dict(t, new=True) for t in plan['tracks']]
    Mx['vias'] = [v for v in Mx['vias'] if not (v['net'] == 'D5' and any(abs(v['x'] - r['x']) < 1e-3 and abs(v['y'] - r['y']) < 1e-3
                                                                        for r in plan['remove_vias']))] + [
        dict(net=v['net'], x=v['x'], y=v['y'], size=v['size'], hole=v['hole'],
             span=STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]) for v in plan['vias']]
    json.dump(Mx, open(os.path.join(HERE, 'model_gloss_in.json'), 'w'))
    r = subprocess.run([sys.executable, 'gloss_new.py', '--model', 'model_gloss_in.json', '--out', 'gloss.json',
                        '--nets', 'SDRAM-D5,D5'], cwd=HERE, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return json.load(open(os.path.join(HERE, 'gloss.json')))


def main():
    B = json.load(open(os.path.join(SR, 'model_base.json')))
    M = json.loads(json.dumps(B))
    for p in M['pads']:
        if p['ref'] == 'U3' and p['pad'] == 'D9':
            assert p['net'] == 'D5'
            p['net'] = 'SDRAM-D5'
    new = [dict(ref=REF, pad='1', net='SDRAM-D5', x=P1[0], y=P1[1], shape='rect', w=0.3, h=0.3, layers=['Bottom Layer'],
                drill=0.0, plated=False),
           dict(ref=REF, pad='2', net='D5', x=P2[0], y=P2[1], shape='rect', w=0.3, h=0.3, layers=['Bottom Layer'],
                drill=0.0, plated=False)]
    M['pads'] += new
    json.dump(M, open(os.path.join(HERE, 'model_parts.json'), 'w'))
    # D5 copper between the ball and the south Bottom stack: everything of D5 with x > 32.9 and y < 13.6 on Top / L4,
    # plus the two stacks (33.025,13.275) and (33.5,13.55)
    sd_t = [t for t in M['tracks'] if t['net'] == 'D5' and t['layer'] in ('Top Layer', 'L4-SIG')
            and min(t['x1'], t['x2']) > 32.9 and max(t['y1'], t['y2']) < 14.6]
    sd_v = [v for v in M['vias'] if v['net'] == 'D5' and ((abs(v['x'] - 33.025) < 1e-3 and abs(v['y'] - 13.275) < 1e-3) or
                                                         (abs(v['x'] - VIA_S[0]) < 1e-3 and abs(v['y'] - VIA_S[1]) < 1e-3))]
    run = [t for t in M['tracks'] if t['net'] == 'D5' and t['layer'] == 'Bottom Layer' and
           {(round(t['x1'], 3), round(t['y1'], 3)), (round(t['x2'], 3), round(t['y2'], 3))} == {VIA_S, VIA_N}]
    assert len(sd_t) == 11 and len(sd_v) == 5 and len(run) == 1, (len(sd_t), len(sd_v), len(run))

    def pv(v, net):
        return dict(net=net, x=v['x'], y=v['y'], size=v['size'], hole=v['hole'], **{'from': v['span'][0]}, to=v['span'][-1])
    tracks = [dict(net='SDRAM-D5', layer=t['layer'], w=t['w'], x1=t['x1'], y1=t['y1'], x2=t['x2'], y2=t['y2']) for t in sd_t]
    tracks += [dict(net='SDRAM-D5', layer='Bottom Layer', w=W_BOT, x1=VIA_S[0], y1=VIA_S[1], x2=P1[0], y2=P1[1]),
               dict(net='D5', layer='Bottom Layer', w=W_BOT, x1=P2[0], y1=P2[1], x2=VIA_N[0], y2=VIA_N[1])]
    plan = {'remove': [dict(net=t['net'], layer=t['layer'], w=t['w'], x1=t['x1'], y1=t['y1'], x2=t['x2'], y2=t['y2'])
                       for t in sd_t + run],
            'remove_vias': [pv(v, 'D5') for v in sd_v],
            'tracks': tracks,
            'vias': [pv(v, 'SDRAM-D5') for v in sd_v]}
    # octilinear clean-up (gloss_new.py, anchors fixed, exact clearance) of the re-netted ball->stack copper: the existing
    # Top jog (33.5,13.5)-(33.55,13.525) and the L4 piece (33.025,13.275)-(33.5,13.55) are off 0/45/90
    G = gloss(M, plan)
    gk = lambda t: (t['net'], t['layer'], round(t['x1'], 4), round(t['y1'], 4), round(t['x2'], 4), round(t['y2'], 4))  # noqa: E731
    gone = {gk(t) for t in G['remove']}
    plan['tracks'] = [t for t in plan['tracks'] if gk(t) not in gone] + [
        {k: t[k] for k in ('net', 'layer', 'w', 'x1', 'y1', 'x2', 'y2')} for t in G['tracks']]
    print('gloss: %d re-netted tracks rebuilt as %d octilinear tracks' % (len(gone), len(G['tracks'])))
    json.dump(plan, open(os.path.join(HERE, 'plan.json'), 'w'), indent=1)
    parts = [dict(ref=REF, bit=BIT, net1='SDRAM-D5', net2='D5', rot=ROT, layer='Bottom', centre=[CX, CY], pad1=list(P1),
                  pad2=list(P2), pattern='R0201', value='22', mpn='RC0201FR-0722RL',
                  note='Bottom side, under U3 between the C141/C143 and C142/C98 decoupling columns')]
    json.dump(parts, open(os.path.join(HERE, 'parts.json'), 'w'), indent=1)
    json.dump([], open(os.path.join(HERE, 'moves.json'), 'w'))
    json.dump([], open(os.path.join(HERE, 'silk_edits.json'), 'w'))
    json.dump(json.load(open(os.path.join(SR, 'south_A', 'silk.json'))), open(os.path.join(HERE, 'silk.json'), 'w'), indent=0)
    # placed model (exact apply: tracks by net/layer/ends, vias by net/x/y/span)
    rk = {}
    for t in plan['remove']:
        rk[key(t)] = rk.get(key(t), 0) + 1
    out_t = []
    for t in M['tracks']:
        k = key(t)
        if rk.get(k, 0):
            rk[k] -= 1
            continue
        out_t.append(t)
    assert not any(rk.values())
    rv = {(v['net'], round(v['x'], 4), round(v['y'], 4), v['from'], v['to']) for v in plan['remove_vias']}
    out_v = [v for v in M['vias'] if (v['net'], round(v['x'], 4), round(v['y'], 4), v['span'][0], v['span'][-1]) not in rv]
    assert len(M['vias']) - len(out_v) == len(plan['remove_vias'])
    hole_in = [dict(v, **{'from': v['span'][0], 'to': v['span'][-1]}) for v in out_v]
    json.dump({'vias': hole_in, 'tracks': []}, open(os.path.join(HERE, 'hole_in.json'), 'w'))
    out_t += [dict(t) for t in plan['tracks']]
    out_v += [dict(net=v['net'], x=v['x'], y=v['y'], size=v['size'], hole=v['hole'],
                   span=STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]) for v in plan['vias']]
    P = dict(M)
    P['tracks'], P['vias'] = out_t, out_v
    json.dump(P, open(os.path.join(HERE, 'model_placed.json'), 'w'))
    comps = json.load(open(os.path.join(SR, 'south_A', 'comps.json')))
    comps['comps'] = [c for c in comps['comps'] if c['ref'] != REF] + [
        {'ref': REF, 'layer': 'BOTTOM', 'rot': float(ROT), 'pattern': 'R0201'}]
    json.dump(comps, open(os.path.join(HERE, 'comps_north.json'), 'w'))
    print('plan: %d removed tracks, %d removed vias, %d tracks, %d vias; placed: %d tracks %d vias %d pads' % (
        len(plan['remove']), len(plan['remove_vias']), len(plan['tracks']), len(plan['vias']), len(out_t), len(out_v),
        len(P['pads'])))


if __name__ == '__main__':
    main()
