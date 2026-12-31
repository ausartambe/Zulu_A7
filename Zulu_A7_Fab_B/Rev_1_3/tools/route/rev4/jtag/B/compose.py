"""compose.py -- planner B: stage-1 plan (rip + transplant + hand copper) + router JTAG branches -> twin plan.

    python -B compose.py <router_plan.json> [out=plan.json]

Prunes dead copper to a fixpoint (compose_plan logic), checks every removal matches exactly one board object of
place/base_moved.json, and prints quick numbers plus per-net JTAG lengths (CURRENT vs result).
"""
import json
import math
import os
import sys
from collections import Counter

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import blib as B  # noqa: E402
import build  # noqa: E402

L, J, C, CP = B.L, B.J, B.C, B.CP


def netlen(M, net):
    return sum(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) for t in M['tracks'] if t['net'] == net)


def main():
    rp = json.load(open(sys.argv[1]))
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, 'plan.json')
    Bm = B.load(B.BASE_MOVED)
    Bc = B.load(L.CURRENT)
    s1 = json.load(open(os.path.join(HERE, 'stage1_plan.json')))
    plan = {'moves': [], 'remove': list(s1['remove']) + [B.plan_obj(t) for t in rp.get('remove', [])],
            'remove_vias': list(s1['remove_vias']), 'tracks': list(s1['tracks']) + list(rp['tracks']),
            'vias': list(s1['vias']) + [{k: v[k] for k in ('net', 'x', 'y', 'size', 'hole', 'from', 'to')} for v in rp['vias']]}
    log = []
    build.prune(Bm, plan, log)
    for k, o in log:
        print('  prune', k, J.desc('t' if k != 'v' else 'v', o))
    # removals must each match exactly one board object
    tc = Counter(CP.tkey(t) for t in Bm['tracks'])
    vc = Counter(CP.vkey(v) for v in Bm['vias'])
    bad = [t for t in plan['remove'] if tc[CP.tkey(t)] != 1] + [v for v in plan['remove_vias'] if vc[CP.vkey(v)] != 1]
    print('removals not matching exactly one board object:', len(bad), bad[:5])
    span_c = Counter((v['from'], v['to']) if 'from' in v else (v['span'][0], v['span'][-1]) for v in plan['vias'])
    plan['vias'] = [B.plan_via(v, True) for v in plan['vias']]
    json.dump(plan, open(out, 'w', newline='\n'), indent=1)
    M, oc, (dt, dv), newd = B.quick(Bm, plan, 'composed', show=30)
    nv = [dict(v, span=L.span(v)) for v in plan['vias']]
    print('hole-hole (new vias):', B.hole_hole_new(M, nv))
    span_r = Counter(tuple(v['span'][i] for i in (0, -1)) if 'span' in v else (v['from'], v['to']) for v in plan['remove_vias'])
    print('vias added by span', dict(span_c))
    print('vias removed by span', dict(span_r))
    print('tracks: remove %d add %d; vias: remove %d add %d' % (len(plan['remove']), len(plan['tracks']),
                                                                 len(plan['remove_vias']), len(plan['vias'])))
    for n in L.JTAG_NETS:
        rt = [t for t in rp['tracks'] if t['net'] == n]
        print('  %s: CURRENT %.2f mm -> %.2f mm (delta %+.2f); router branch %.2f mm, %d vias' % (
            n, netlen(Bc, n), netlen(M, n), netlen(M, n) - netlen(Bc, n),
            sum(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) for t in rt), sum(1 for v in rp['vias'] if v['net'] == n)))


if __name__ == '__main__':
    main()
