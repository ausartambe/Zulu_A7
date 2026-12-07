"""gl.py <plan.json> <out_plan.json> [--protect work/manual.json] -- octilinear clean-up of the NEW copper of a composed X3 keep-out plan.

Rev 4's tools/route/gloss/gloss.py (2026-11-27 clean-up) run on base - plan + plan, with the 9 X3 keep-out boxes as
obstacle pads (KO-*, net '') and R.EDGE = 0.40, on chains made ONLY of the plan's added tracks (base copper is never
touched, so no old defect elsewhere on these nets is swept into this change). Chain ends stay put, so connectivity
cannot change; every connector is checked with exact geometry. Rebuilt chains replace their tracks in the plan.
--protect: chains holding any track of that plan (the hand VU copper) are left as drawn."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, TOOLS)
sys.path.insert(0, os.path.join(TOOLS, 'route', 'gloss'))
import router as R  # noqa: E402
import compose_plan as CP  # noqa: E402
import gloss as G  # noqa: E402

R.EDGE = 0.40


def ukey(t):
    a, b = (round(t['x1'], 4), round(t['y1'], 4)), (round(t['x2'], 4), round(t['y2'], 4))
    return (t['net'], t['layer'], round(t['w'], 4)) + tuple(sorted((a, b)))


def main():
    args = sys.argv[1:]
    prot = set()
    if '--protect' in args:
        k = args.index('--protect')
        prot = {ukey(t) for t in json.load(open(args[k + 1]))['tracks']}
        args = args[:k] + args[k + 2:]
    plan = json.load(open(args[0]))
    base = json.load(open(os.path.join(HERE, 'base_model.json')))
    for v in base['vias']:
        v['span'] = list(CP.vspan(v))
    M = CP.apply(base, plan)
    M['pads'] = M['pads'] + [p for p in json.load(open(os.path.join(HERE, 'after_rip.json')))['pads']
                             if p['ref'].startswith('KO')]
    newk = {ukey(t) for t in plan['tracks']}
    nets = {t['net'] for t in plan['tracks']}
    space = G.Space(M)
    rem, add, n = set(), [], 0
    for net, layer, w, seq, pts in list(G.chains(M)):
        mine = [ukey(M['tracks'][i]) for i in seq]
        if net in G.EXCLUDE_NETS or net not in nets or not all(k in newk for k in mine) or any(k in prot for k in mine):
            continue
        if not G.defects(pts, w):
            continue
        new = G.rebuild(space, net, layer, w, pts, {space.track_ids[i] for i in seq})
        if new is None:
            continue
        old_len = sum(G.seglen(a, b) for a, b in zip(pts, pts[1:]))
        new_len = sum(G.seglen(a, b) for a, b in zip(new, new[1:]))
        if (G.defects(new, w) and set(G.defects(new, w)) - {'micro'}) or new_len > old_len * 1.10 + 1e-6 \
                or new_len > old_len + 0.5:
            continue
        for i in seq:
            space.remove(space.track_ids.pop(i))
            rem.add(ukey(M['tracks'][i]))
        for a, b in zip(new, new[1:]):
            t = {'net': net, 'layer': layer, 'w': w, 'x1': round(a[0], 4), 'y1': round(a[1], 4),
                 'x2': round(b[0], 4), 'y2': round(b[1], 4)}
            add.append(t)
            space.add_track(t)
        n += 1
        print('  %-9s %-12s %d seg %.2f mm -> %d seg %.2f mm' % (net, layer, len(seq), old_len, len(new) - 1, new_len))
    before = len(plan['tracks'])
    plan['tracks'] = [t for t in plan['tracks'] if ukey(t) not in rem] + add
    plan.setdefault('_meta', {})['gloss'] = 'gl.py: %d chains of new copper rebuilt octilinear' % n
    json.dump(plan, open(args[1], 'w'), indent=1)
    print('gloss: %d chains rebuilt; plan tracks %d -> %d' % (n, before, len(plan['tracks'])))


if __name__ == '__main__':
    main()
