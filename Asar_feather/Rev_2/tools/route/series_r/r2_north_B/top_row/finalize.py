"""plan.json + model_parts.json -> model_placed.json (exact apply, verified), parts.json, moves.json, comps_north.json,
hole_in.json (model_parts vias minus the plan's remove_vias, for hole_gate).   python finalize.py [plan.json]"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SR = os.path.normpath(os.path.join(HERE, '..'))
sys.path.insert(0, HERE)
import design  # noqa: E402
from gates import apply  # noqa: E402
import geo  # noqa: E402


def main():
    plan = sys.argv[1] if len(sys.argv) > 1 else 'plan.json'
    M = json.load(open(os.path.join(HERE, 'model_parts.json')))
    P = json.load(open(os.path.join(HERE, plan)))
    Mx, um, umv = apply(M, P)
    assert not um and not umv, ('unmatched removes', len(um), len(umv))
    json.dump(Mx, open(os.path.join(HERE, 'model_placed.json'), 'w'))
    Q, a, b = geo.plan_apply(M, P)                 # second, independent apply (exact keys at 1e-4)
    key = lambda t: (t['net'], t['layer'], frozenset({(round(t['x1'], 3), round(t['y1'], 3)), (round(t['x2'], 3), round(t['y2'], 3))}))  # noqa: E731
    vk = lambda v: (v['net'], round(v['x'], 3), round(v['y'], 3), tuple(v['span']))  # noqa: E731
    from collections import Counter
    same = Counter(map(key, Mx['tracks'])) == Counter(map(key, Q['tracks'])) and Counter(map(vk, Mx['vias'])) == Counter(map(vk, Q['vias']))
    print('model_placed: %d tracks, %d vias, %d pads; independent re-apply identical: %s (unmatched %d/%d)' % (
        len(Mx['tracks']), len(Mx['vias']), len(Mx['pads']), same, a, b))
    json.dump(design.parts_json(), open(os.path.join(HERE, 'parts.json'), 'w'), indent=1)
    json.dump([], open(os.path.join(HERE, 'moves.json'), 'w'))
    rmv = {(v['net'], round(v['x'], 3), round(v['y'], 3), v['from'], v['to']) for v in P.get('remove_vias', [])}
    hv = [dict(v, **{'from': v['span'][0], 'to': v['span'][-1]}) for v in M['vias']
          if (v['net'], round(v['x'], 3), round(v['y'], 3), v['span'][0], v['span'][-1]) not in rmv]
    json.dump({'vias': hv, 'tracks': []}, open(os.path.join(HERE, 'hole_in.json'), 'w'))
    comps = json.load(open(os.path.join(SR, 'south_A', 'comps.json')))
    refs = set(design.PARTS)
    comps['comps'] = [c for c in comps['comps'] if c['ref'] not in refs] + [
        {'ref': r, 'layer': 'TOP', 'rot': float(v[1]), 'pattern': 'R0201'} for r, v in sorted(design.PARTS.items())]
    json.dump(comps, open(os.path.join(HERE, 'comps_north.json'), 'w'))


if __name__ == '__main__':
    main()
