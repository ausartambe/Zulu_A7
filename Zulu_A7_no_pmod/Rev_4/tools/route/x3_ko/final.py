"""final.py <plan.json> <out_plan.json> -- last step before check.py: drop the single-layer vias THIS plan creates.

After the rip a base via can be left with copper on only one layer of its span (its other-layer track went with the
dead copper), e.g. PWR_CHRG's buried via at (19.425,18.15): the new L3 route passes through it, nothing on L4. Such a
via joins nothing. It is removed when its tracks on that one layer still form one chain through shared end points
(so the removal cannot open anything), it is not part of a stack (no other via of the net at the same point) and it
touches no pad. Vias that were already single-layer on the f13a8769 board are left alone (listed as pre-existing):
they are not part of this change. route_conn re-checks the whole board afterwards (check.py G4)."""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, TOOLS)
import compose_plan as CP  # noqa: E402
import route_conn as C  # noqa: E402


def ends(t):
    return ((t['x1'], t['y1']), (t['x2'], t['y2']))


def single(M, nets):
    """vias of these nets with copper on one layer only, whose tracks there stay one chain without them"""
    out = []
    for v in M['vias']:
        if v['net'] not in nets:
            continue
        if any(u is not v and u['net'] == v['net'] and abs(u['x'] - v['x']) < 1e-4 and abs(u['y'] - v['y']) < 1e-4
               for u in M['vias']):
            continue
        if any(p['net'] == v['net'] and C.pad_point(p, v['x'], v['y']) < v['size'] / 2 + 1e-4 for p in M['pads']):
            continue
        lay = {}
        for t in M['tracks']:
            if t['net'] == v['net'] and t['layer'] in v['span'] and \
                    any(math.hypot(x - v['x'], y - v['y']) < v['size'] / 2 for x, y in ends(t)):
                lay.setdefault(t['layer'], []).append(t)
        if len(lay) != 1:
            continue
        ts = list(lay.values())[0]
        comp, grow = {0}, True
        while grow:
            grow = False
            for j, t in enumerate(ts):
                if j not in comp and any(math.hypot(a[0] - b[0], a[1] - b[1]) < 1e-4
                                         for i in comp for a in ends(ts[i]) for b in ends(t)):
                    comp.add(j)
                    grow = True
        if len(ts) >= 2 and len(comp) == len(ts):
            out.append(v)
    return out


def main():
    plan = json.load(open(sys.argv[1]))
    base = json.load(open(os.path.join(HERE, 'base_model.json')))
    for v in base['vias']:
        v['span'] = list(CP.vspan(v))
    nets = {o['net'] for o in plan['tracks'] + plan['vias'] + plan['remove'] + plan['remove_vias']} - {'VU'}
    pre = {CP.vkey(v) for v in single(base, nets)}
    M = CP.apply(base, plan)
    found = single(M, nets)
    drop = [v for v in found if CP.vkey(v) not in pre]
    for v in found:
        print('%s single-layer via %s (%.3f,%.3f) %s-%s' % ('pre-existing, kept:' if CP.vkey(v) in pre else 'drop',
                                                            v['net'], v['x'], v['y'], v['span'][0], v['span'][-1]))
    key = {CP.vkey(v) for v in drop}
    added = {CP.vkey(v) for v in plan['vias']} & key
    plan['vias'] = [v for v in plan['vias'] if CP.vkey(v) not in key]
    have = {CP.vkey(u) for u in plan['remove_vias']}
    plan['remove_vias'] += [{'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole'],
                             'span': list(v['span'])} for v in drop if CP.vkey(v) not in added | have]
    plan.setdefault('_meta', {})['final'] = 'final.py: %d single-layer vias this plan creates dropped' % len(drop)
    json.dump(plan, open(sys.argv[2], 'w'), indent=1)


if __name__ == '__main__':
    main()
