"""make_final_plan.py -- writes tools/route/rev3/final_plan.json (judge stage, 2026-12-10).

Winner: strategy B. final_plan.json = B/work/plan_routed.json copper (the gated twin) with moves [] -- it applies to the
board AFTER FabB3_X2Pads + FabB3_Place have put every pad where prep/base_new.json has it (x3_3m precedent:
placement script + emit_delta of a moves-[] plan; compare_saved prep/base_new.json final_plan.json model_saved.json).
Refuses unless the inputs are the gated md5s and B's emit file carries the same copper.
"""
import collections
import hashlib
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
R3 = os.path.dirname(HERE)
SRC = os.path.join(R3, 'B', 'work', 'plan_routed.json')
EMIT_B = os.path.join(R3, 'B', 'final_plan.json')
OUT = os.path.join(R3, 'final_plan.json')
MD5 = {SRC: '3e65f45f', EMIT_B: 'f75cd759', os.path.join(R3, 'prep', 'base_new.json'): 'b4f2e944',
       os.path.join(R3, 'prep', 'base_cur.json'): 'bb513e6c'}


def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


def main():
    for p, m in MD5.items():
        assert md5(p).startswith(m), ('md5 changed', p, md5(p))
    P, E = json.load(open(SRC)), json.load(open(EMIT_B))
    assert P.get('moves') == []
    for k in ('remove', 'remove_vias', 'tracks', 'vias'):
        assert collections.Counter(json.dumps(o, sort_keys=True) for o in P[k]) == \
            collections.Counter(json.dumps(o, sort_keys=True) for o in E[k]), k
    pb = E['_meta']['placement_before_emit']
    out = {'moves': [], 'remove': P['remove'], 'remove_vias': P['remove_vias'], 'tracks': P['tracks'], 'vias': P['vias'],
           '_meta': {
               'winner': 'strategy B (hand-first), judge stage 2026-12-10; see tools/route/rev3/DECISION.md',
               'source': 'tools/route/rev3/B/work/plan_routed.json md5 %s (copper identical to B/final_plan.json md5 %s)'
                         % (md5(SRC), md5(EMIT_B)),
               'apply_to': 'prep/base_new.json (md5 %s): every pad already in its Rev 3 place. On the PcbDoc that is '
                           'zulu_a7_fab_b.PcbDoc md5 e7c1957d AFTER tools/FabB3_X2Pads.pas (X2-10/30 -10.16) and '
                           'tools/FabB3_Place.pas (X1 +2.54, X4 +2.00, LD6, R136, R84, R86); copper there is still the '
                           'released copper = prep/base_cur.json (md5 %s)' % (md5(os.path.join(R3, 'prep', 'base_new.json')),
                                                                               md5(os.path.join(R3, 'prep', 'base_cur.json'))),
               'emit': 'python -B tools/route/rev3/final/emit_rev3_copper.py  (wraps tools/emit_delta.py <this> Rev3 -> '
                       'tools/FabBCopper_Rev3.pas / .PrjScr, procedure PlaceRev3, guard tightened to ends-with)',
               'counts': {'remove_tracks': len(P['remove']), 'remove_vias': len(P['remove_vias']),
                          'add_tracks': len(P['tracks']), 'add_vias': len(P['vias'])},
               'placement_before_emit': pb,
               'placement_translate': {'X1': [33.02, 21.2585, 2.54, 0.0], 'X4': [33.39, 4.9, 2.0, 0.0],
                                       'LD6': [35.5, 20.0, 0.3001, -0.4]},
               'gates': 'independent re-gate 2026-12-10 (tools/route/rev3/final/gates/B): all PASS; see DECISION.md',
           }}
    json.dump(out, open(OUT, 'w', newline='\n'), indent=1)
    print('wrote', OUT, md5(OUT), out['_meta']['counts'])


if __name__ == '__main__':
    main()
