"""Round-2 south (strategy A) full build: python build.py
-> model_parts.json (merged model_parts + D1/D2 re-netted + R128/R129 + R83 moved, BEFORE the plan),
   plan.json (FULL south plan relative to model_parts: round-1 merged plan + this round), parts.json (8 south parts),
   moves.json, model_placed.json (model_parts + plan), hole_in.json, comps_r2.json, silk.json (trimmed), silk_edits.json
R83 (R0402 as placed, 0.7 x 0.9 pads at 1.3 mm) rot 180: centre (29.25, 4.75), pad1 LED1 west (28.60,4.75), pad2
N$LD1A east (29.90,4.75). LED1: L3 stub cut at x 27.9, buried L3-L4 hop over CHAN6 (L3) to (28.2,6.10), back to L3,
Top-L2-L3 stack at (28.2,5.40), Top into pad1. N$LD1A: pad2 -> stack (30.48,4.75) -> L3 under LD1-K -> stack (31.95,4.35)
between LD1's pads -> Top into LD1-A. The old LED1 stack at (29.8,6.85) and every LED1 / N$LD1A Top track near U3 go.
"""
import copy
from common import *
from design import model_parts, final, R128, R129, pads_of

R83 = dict(ref='R83', rot=180, x=29.25, y=4.75)
P1, P2 = (28.60, 4.75), (29.90, 4.75)
r83 = {'R83': {'1': (P1[0], P1[1], 0.7, 0.9), '2': (P2[0], P2[1], 0.7, 0.9)}}
L3, L4 = 'L3-SIG', 'L4-SIG'
LAS = dict(size=0.3, hole=0.15)
BUR = dict(size=0.27, hole=0.15)


def V(net, x, y, a, b, k):
    return dict(net=net, x=x, y=y, span=STACK[STACK.index(a):STACK.index(b) + 1], **k)


EXTRA_DEL = [('LED1', (29.8, 6.85), (30.975, 6.85))]
EXTRA_ADD = (
    # LED1: L3 track shortened (re-added below as 26.825 -> 27.9), L4 hop, L3 drop, Top stub
    path('LED1', [(26.825, 6.85), (27.9, 6.85)], L3) +
    path('LED1', [(27.9, 6.85), (27.9, 6.62), (28.2, 6.32), (28.2, 6.10)], L4) +
    path('LED1', [(28.2, 6.10), (28.2, 5.40)], L3) +
    path('LED1', [(28.2, 5.40), (28.6, 5.00), (28.6, 4.75)]) +
    # N$LD1A
    path('N$LD1A', [(29.90, 4.75), (30.48, 4.75)]) +
    path('N$LD1A', [(30.48, 4.75), (30.88, 4.35), (31.95, 4.35)], L3) +
    path('N$LD1A', [(31.95, 4.35), (32.275, 4.675), (32.8, 4.675)]))
EXTRA_VIAS = [V('LED1', 27.9, 6.85, L3, L4, BUR), V('LED1', 28.2, 6.10, L3, L4, BUR),
              V('LED1', 28.2, 5.40, T, 'L2-GND', LAS), V('LED1', 28.2, 5.40, 'L2-GND', L3, LAS),
              V('N$LD1A', 30.48, 4.75, T, 'L2-GND', LAS), V('N$LD1A', 30.48, 4.75, 'L2-GND', L3, LAS),
              V('N$LD1A', 31.95, 4.35, T, 'L2-GND', LAS), V('N$LD1A', 31.95, 4.35, 'L2-GND', L3, LAS)]
DEL_VIAS = [('LED1', 29.8, 6.85)]

# U3 printing outline: south edge cut around R128/R129 (pads >= 0.26 + 0.075 half width from the silk)
SILK_EDITS = [{'from': [30.85, 7.28, 39.15, 7.28], 'to': [[30.85, 7.28, 33.39, 7.28], [35.49, 7.28, 39.15, 7.28]]}]


def trim_silk():
    S = load(os.path.join(HERE, 'silk_orig.json'))
    out = []
    n = 0
    for s in S:
        if s['kind'] == 'track':
            q = s['seg']
            for e in SILK_EDITS:
                f = e['from']
                if all(abs(a - b) < 0.01 for a, b in zip(q[:4], f)):
                    n += 1
                    for t in e['to']:
                        w = q[4]
                        out.append({'kind': 'track', 'seg': [t[0], t[1], t[2], t[3], w],
                                    'box': [min(t[0], t[2]) - w / 2, min(t[1], t[3]) - w / 2, max(t[0], t[2]) + w / 2, max(t[1], t[3]) + w / 2]})
                    break
            else:
                out.append(s)
        else:
            out.append(s)
    assert n == len(SILK_EDITS), n
    return out


def main():
    M, parts = model_parts(r83)
    # line to the long existing L3 LED1 track: replace (26.825,6.85)-(29.8,6.85) by the 27.9 stub
    F = final(extra_del=EXTRA_DEL + [('LED1', (26.825, 6.85), (29.8, 6.85))], extra_add=EXTRA_ADD,
              extra_vias=EXTRA_VIAS, del_vias=DEL_VIAS)
    plan = diff_plan(M, F)
    save(M, os.path.join(HERE, 'model_parts.json'))
    save(plan, os.path.join(HERE, 'plan.json'), 0)
    P = apply(copy.deepcopy(M), plan)
    save(P, os.path.join(HERE, 'model_placed.json'))
    # every south part (round-1 six + R128/R129)
    allp = load(os.path.join(SR, 'merged', 'parts.json')) + parts
    allp.sort(key=lambda q: q['bit'])
    save(allp, os.path.join(HERE, 'parts.json'), 1)
    save([dict(ref='R83', rot=R83['rot'], x=R83['x'], y=R83['y'], pad1=list(P1), pad2=list(P2),
               net1='LED1', net2='N$LD1A', pattern='R0402', was=dict(rot=180, x=34.2, y=6.3, pad1=[34.85, 6.3], pad2=[33.55, 6.3]))],
         os.path.join(HERE, 'moves.json'), 1)
    D = load(os.path.join(SR, 'merged', 'comps_merged.json'))
    refs = {q['ref'] for q in allp}
    D['comps'] = [c for c in D['comps'] if c['ref'] not in refs] + [
        {'ref': q['ref'], 'layer': 'TOP', 'rot': float(q['rot']), 'pattern': 'R0201'} for q in allp]
    save(D, os.path.join(HERE, 'comps_r2.json'))
    S = trim_silk()
    save(S, os.path.join(HERE, 'silk.json'), 0)
    save(SILK_EDITS, os.path.join(HERE, 'silk_edits.json'), 1)
    rv = {vk(v) for v in plan['remove_vias']}
    hv = [dict(v, **{'from': v['span'][0], 'to': v['span'][-1]}) for v in M['vias'] if vk(v) not in rv]
    save({'vias': hv}, os.path.join(HERE, 'hole_in.json'))
    # self-check: model_placed == final
    tk2 = lambda t: (t['net'], t['layer'], frozenset({(round(t['x1'], 3), round(t['y1'], 3)), (round(t['x2'], 3), round(t['y2'], 3))}), round(t['w'], 4))
    vk2 = lambda v: (v['net'], round(v['x'], 3), round(v['y'], 3), tuple(vspan(v)), v['size'], v['hole'])
    print('placed vs final: tracks sym-diff %d, vias sym-diff %d' % (
        len({tk2(t) for t in P['tracks']} ^ {tk2(t) for t in F['tracks']}), len({vk2(v) for v in P['vias']} ^ {vk2(v) for v in F['vias']})))
    print('plan: %d removes, %d via removes, %d tracks, %d vias; placed: %d tracks %d vias %d pads' % (
        len(plan['remove']), len(plan['remove_vias']), len(plan['tracks']), len(plan['vias']), len(P['tracks']), len(P['vias']), len(P['pads'])))


if __name__ == '__main__':
    main()
