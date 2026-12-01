"""Finish a routed variant into the deliverables in this directory:

    python finalize.py <variant dir>      (reads <dir>/final.json, <dir>/model_parts.json, <dir>/parts.json)

1. merge duplicate vias / tracks of final.json;
2. octilinear clean-up of the added copper: gloss_new.py (copy of tools/route/led_port/gloss_new.py, rebuilds only
   chains made entirely of added tracks) on the model with every added track flagged "new"; its plan is applied;
3. writes plan.json (difference from model_parts.json: remove / remove_vias / tracks / vias, emit_copper format),
   model_placed.json (base + parts + plan applied), model_parts.json and parts.json here, gloss.json (the clean-up).
"""
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import assemble as A  # noqa: E402
import merge  # noqa: E402


def dedupe(F):
    seen, vias = set(), []
    for v in F['vias']:
        k = A.vkey(v)
        if k not in seen:
            seen.add(k)
            vias.append(v)
    tseen, tracks = set(), []
    for t in F['tracks']:
        k = A.tkey(t)
        if k not in tseen and (t['x1'], t['y1']) != (t['x2'], t['y2']):
            tseen.add(k)
            tracks.append({kk: t[kk] for kk in ('net', 'layer', 'w', 'x1', 'y1', 'x2', 'y2')})
    F['vias'], F['tracks'] = vias, tracks
    return F


def diff(S, F):
    st, sv = {A.tkey(t) for t in S['tracks']}, {A.vkey(v) for v in S['vias']}
    ft, fv = {A.tkey(t) for t in F['tracks']}, {A.vkey(v) for v in F['vias']}
    return {'remove': [t for t in S['tracks'] if A.tkey(t) not in ft],
            'remove_vias': [A.pv(v) for v in S['vias'] if A.vkey(v) not in fv],
            'tracks': [t for t in F['tracks'] if A.tkey(t) not in st],
            'vias': [A.pv(v) for v in F['vias'] if A.vkey(v) not in sv]}


def main():
    D = os.path.abspath(sys.argv[1])
    S = json.load(open(os.path.join(D, 'model_parts.json')))
    F = dedupe(json.load(open(os.path.join(D, 'final.json'))))
    st = {A.tkey(t) for t in S['tracks']}
    G = dict(F)
    G['tracks'] = [dict(t, new=1) if A.tkey(t) not in st else t for t in F['tracks']]
    gm = os.path.join(D, 'model_gloss.json')
    json.dump(G, open(gm, 'w'))
    out = subprocess.run([sys.executable, os.path.join(HERE, 'gloss_new.py'), '--model', gm, '--out',
                          os.path.join(D, 'gloss.json')], capture_output=True, text=True)
    print(out.stdout + out.stderr)
    gp = json.load(open(os.path.join(D, 'gloss.json')))
    F = dedupe(merge.apply(F, gp))
    plan = diff(S, F)
    json.dump(plan, open(os.path.join(HERE, 'plan.json'), 'w'), indent=0)
    json.dump(F, open(os.path.join(HERE, 'model_placed.json'), 'w'))
    shutil.copy(os.path.join(D, 'model_parts.json'), os.path.join(HERE, 'model_parts.json'))
    shutil.copy(os.path.join(D, 'parts.json'), os.path.join(HERE, 'parts.json'))
    shutil.copy(os.path.join(D, 'gloss.json'), os.path.join(HERE, 'gloss.json'))
    from collections import Counter
    print('plan: remove %d tracks %d vias, add %d tracks %d vias' % (len(plan['remove']), len(plan['remove_vias']),
                                                                     len(plan['tracks']), len(plan['vias'])))
    c = Counter(o['net'] for o in plan['remove'] + plan['remove_vias'] + plan['tracks'] + plan['vias'])
    print('nets touched (%d):' % len(c), dict(sorted(c.items())))


if __name__ == '__main__':
    main()
