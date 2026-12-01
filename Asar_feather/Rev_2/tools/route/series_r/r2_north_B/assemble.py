"""Fold router output(s) into one emit_copper plan relative to model_parts.json, prune, gloss, prune.

    python assemble.py <router_out.json>[,<more.json>] [--out plan.json] [--hand hand.json]

  remove       rip.json tracks + every seed track (what the router kept of the seeds comes back in its 'tracks')
  remove_vias  rip.json vias + every seed via
  tracks/vias  fixed.json (stubs, pad-2 stacks, FLASH-D01 run) + hand.json (optional hand copper) + router copper
then prune.py (dead ends / one-layer stacks) -> gloss_new.py on the new copper -> prune again.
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


def pv(v):
    return dict(net=v['net'], x=v['x'], y=v['y'], size=v['size'], hole=v['hole'], **{'from': span(v)[0]}, to=span(v)[-1])


def main():
    srcs = sys.argv[1].split(',')
    out = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else os.path.join(HERE, 'plan.json')
    hand = sys.argv[sys.argv.index('--hand') + 1] if '--hand' in sys.argv else ''
    R = json.load(open(os.path.join(HERE, 'rip.json')))
    S = json.load(open(os.path.join(HERE, 'seed.json')))
    F = json.load(open(os.path.join(HERE, 'fixed.json')))
    H = json.load(open(hand)) if hand else {'tracks': [], 'vias': [], 'remove': [], 'remove_vias': []}
    tracks, vias = list(F['tracks']) + H.get('tracks', []), list(F['vias']) + H.get('vias', [])
    for s in srcs:
        O = json.load(open(s))
        tracks += O['tracks']
        vias += [pv(v) for v in O['vias']]
    plan = {'remove': R['remove'] + S['all_tracks'] + H.get('remove', []),
            'remove_vias': R['remove_vias'] + S['all_vias'] + H.get('remove_vias', []),
            'tracks': tracks, 'vias': vias}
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
    for t, src in zip(Mx['tracks'][n0:], P['tracks']):
        if id(src) in fresh:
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
