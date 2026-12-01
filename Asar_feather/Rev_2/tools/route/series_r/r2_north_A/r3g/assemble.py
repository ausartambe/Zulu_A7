"""Fold a router output into one emit_copper plan relative to model_parts.json, prune dead copper, gloss off-angle
new tracks, prune again.

    python assemble.py <router_out.json> [--out plan.json]

  remove       rip.json tracks (D0-D7 east of U1, D0 whole) + every seed track (the zone copper of the rippable nets;
               what the router kept of it comes back in its 'tracks')
  remove_vias  rip.json vias + every seed via
  tracks       hand.json tracks (SDRAM-Dn stubs, D0's Top piece) + the router's tracks
  vias         hand.json vias (pad-2 stacks) + the router's vias
Writes plan_raw.json (before prune / gloss), plan_g.json (after gloss) and the pruned plan.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from gates import apply, span, new_tracks  # noqa: E402


def run(*a):
    r = subprocess.run([sys.executable] + list(a), cwd=HERE, capture_output=True, text=True)
    print(r.stdout.strip())
    if r.returncode:
        print(r.stderr)
        raise SystemExit('failed: %s' % ' '.join(a))


def main():
    src = sys.argv[1]
    out = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else os.path.join(HERE, 'plan.json')
    R = json.load(open(os.path.join(HERE, 'rip.json')))
    S = json.load(open(os.path.join(HERE, 'seed.json')))
    H = json.load(open(os.path.join(HERE, 'hand.json')))
    O = json.load(open(src))

    def pv(v):
        return dict(net=v['net'], x=v['x'], y=v['y'], size=v['size'], hole=v['hole'], **{'from': span(v)[0]}, to=span(v)[-1])
    plan = {'remove': R['remove'] + S['all_tracks'],
            'remove_vias': R['remove_vias'] + [pv(v) for v in S['all_vias']],
            'tracks': H['tracks'] + O['tracks'],
            'vias': [pv(v) for v in H['vias']] + [pv(v) for v in O['vias']]}
    json.dump(plan, open(os.path.join(HERE, 'plan_raw.json'), 'w'), indent=0)
    print('raw plan: %d removed tracks, %d removed vias, %d tracks, %d vias' % (
        len(plan['remove']), len(plan['remove_vias']), len(plan['tracks']), len(plan['vias'])))
    run('prune.py', 'model_parts.json', 'plan_raw.json', 'plan_p1.json')
    P = json.load(open(os.path.join(HERE, 'plan_p1.json')))
    M = json.load(open(os.path.join(HERE, 'model_parts.json')))
    Mx, um, umv = apply(M, P)
    assert not um and not umv, (len(um), len(umv))
    n0 = len(Mx['tracks']) - len(P['tracks'])
    fresh = {id(t) for t in new_tracks(P)}
    for t, s in zip(Mx['tracks'][n0:], P['tracks']):
        if id(s) in fresh:
            t['new'] = True
    json.dump(Mx, open(os.path.join(HERE, 'model_gloss_in.json'), 'w'))
    run('gloss_new.py', '--model', 'model_gloss_in.json', '--out', 'gloss.json')
    G = json.load(open(os.path.join(HERE, 'gloss.json')))
    key = lambda t: (t['net'], t['layer'], round(t['x1'], 4), round(t['y1'], 4), round(t['x2'], 4), round(t['y2'], 4))  # noqa: E731
    gone = {key(t) for t in G['remove']}
    before = len(P['tracks'])
    P['tracks'] = [t for t in P['tracks'] if key(t) not in gone] + G['tracks']
    print('gloss: %d plan tracks replaced by %d' % (before - len(P['tracks']) + len(G['tracks']), len(G['tracks'])))
    json.dump(P, open(os.path.join(HERE, 'plan_g.json'), 'w'), indent=0)
    run('prune.py', 'model_parts.json', 'plan_g.json', os.path.basename(out))


if __name__ == '__main__':
    main()
