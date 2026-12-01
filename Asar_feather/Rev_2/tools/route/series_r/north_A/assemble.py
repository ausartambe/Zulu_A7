"""Turn the final routed model into an emit_copper plan, as the difference from model_parts.json (base with bits 0-7
re-netted + the 16 resistor pads, no copper changed).

    python assemble.py <final_model.json>  -> plan.json, model_placed.json (= final model), model_gloss.json
                                              (final model with every added track flagged "new", for gloss_new.py)
Duplicate vias (the same via twice) are merged.  Tracks are matched by net, layer and ends rounded to 1 um (either
direction), vias by net, position, hole and span."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def tkey(t):
    a, b = (round(t['x1'], 3), round(t['y1'], 3)), (round(t['x2'], 3), round(t['y2'], 3))
    return (t['net'], t['layer'], round(t['w'], 4), min(a, b), max(a, b))


def vkey(v):
    return (v['net'], round(v['x'], 3), round(v['y'], 3), round(v['hole'], 3), round(v['size'], 3), v['span'][0], v['span'][-1])


def pv(v):
    return {'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole'], 'from': v['span'][0],
            'to': v['span'][-1]}


def main():
    S = json.load(open(os.path.join(HERE, 'model_parts.json')))
    F = json.load(open(sys.argv[1]))
    seen = set()
    vias = []
    for v in F['vias']:
        k = vkey(v)
        if k not in seen:
            seen.add(k)
            vias.append(v)
    F['vias'] = vias
    tseen, tracks = set(), []
    for t in F['tracks']:
        k = tkey(t)
        if k not in tseen and (t['x1'], t['y1']) != (t['x2'], t['y2']):
            tseen.add(k)
            tracks.append({kk: t[kk] for kk in ('net', 'layer', 'w', 'x1', 'y1', 'x2', 'y2')})
    F['tracks'] = tracks
    st, sv = {tkey(t) for t in S['tracks']}, {vkey(v) for v in S['vias']}
    ft, fv = {tkey(t) for t in F['tracks']}, {vkey(v) for v in F['vias']}
    plan = {'remove': [t for t in S['tracks'] if tkey(t) not in ft],
            'remove_vias': [pv(v) for v in S['vias'] if vkey(v) not in fv],
            'tracks': [t for t in F['tracks'] if tkey(t) not in st],
            'vias': [pv(v) for v in F['vias'] if vkey(v) not in sv]}
    json.dump(plan, open(os.path.join(HERE, 'plan.json'), 'w'), indent=0)
    json.dump(F, open(os.path.join(HERE, 'model_placed.json'), 'w'))
    G = dict(F)
    G['tracks'] = [dict(t, new=1) if tkey(t) not in st else t for t in F['tracks']]
    json.dump(G, open(os.path.join(HERE, 'model_gloss.json'), 'w'))
    from collections import Counter
    print('plan: remove %d tracks %d vias, add %d tracks %d vias' % (len(plan['remove']), len(plan['remove_vias']),
                                                                     len(plan['tracks']), len(plan['vias'])))
    print('nets touched:', dict(Counter(o['net'] for o in plan['remove'] + plan['remove_vias'] + plan['tracks'] +
                                        plan['vias'])))


if __name__ == '__main__':
    main()
