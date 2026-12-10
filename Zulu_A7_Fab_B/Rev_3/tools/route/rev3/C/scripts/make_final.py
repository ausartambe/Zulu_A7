"""make_final.py -- build the two final plan files of strategy C from the composed plan (work/plan_moved.json).

    python -B tools/route/rev3/C/scripts/make_final.py

  C/final_plan_moved.json  moves []      base = prep/base_new.json (pads already moved, copper = base_cur copper).
                                         The gates run on this file (rev2 final_plan.json / x3 final_plan.json role).
  C/final_plan.json        moves X1/X4/LD6 (emit_copper format: ref, NEW origin x/y, dx/dy; the emitter checks the
                                         part is at x-dx, y-dy first)
                                         base = prep/base_cur.json (pads UNMOVED, as compose_plan.apply expects)
                                         (rev2 final_emit.json role). remove / remove_vias / tracks / vias identical.
R84 / R86 / R136 rotate and X2 pads 10 / 30 move as pads: emit_copper cannot do either, so they are NOT in 'moves';
_meta lists them for the placement script that must run before the emit.
Checks printed: base_cur and base_new carry the same copper; apply(base_cur, final_plan) puts every pad of the
translated refs exactly where base_new has it; the pads that still differ are exactly R84 / R86 / R136 / X2-10 / X2-30.
"""
import json
import os
import sys

C_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REV3 = os.path.dirname(C_DIR)
TOOLS = os.path.dirname(os.path.dirname(REV3))
PREP = os.path.join(REV3, 'prep')
sys.path.insert(0, TOOLS)
import compose_plan as CP  # noqa: E402

TRANSLATE = ('X1', 'X4', 'LD6')


def main():
    P = json.load(open(os.path.join(C_DIR, 'work', 'plan_moved.json')))
    Bc = json.load(open(os.path.join(PREP, 'base_cur.json')))
    Bn = json.load(open(os.path.join(PREP, 'base_new.json')))
    MV = json.load(open(os.path.join(PREP, 'moves.json')))
    rip = json.load(open(os.path.join(C_DIR, 'work', 'rip_c.json')))
    same_copper = (sorted(map(CP.tkey, Bc['tracks'])) == sorted(map(CP.tkey, Bn['tracks'])) and
                   sorted(map(CP.vkey, Bc['vias'])) == sorted(map(CP.vkey, Bn['vias'])))
    moves = []
    for r in TRANSLATE:
        c = MV['components'][r]
        assert not c['rotates'] and c['rot_from'] == c['rot_to']
        moves.append({'ref': r, 'x': c['to'][0], 'y': c['to'][1], 'dx': c['dx'], 'dy': c['dy']})
    rot = {r: MV['components'][r] for r in MV['components'] if MV['components'][r]['rotates']}
    meta = {
        'strategy': 'C: minimum disturbance. prep rip (prep/rip.json) + 12 extra rips / 4 dropped kept pieces / 1 un-rip '
                    '(work/rip_c.json _meta.changes); all copper hand-placed and exact-checked (scripts/hand.py, '
                    'scripts/hc.py); no router run; compose_rev3.py prune (work/plan_moved.json)',
        'base_moved_board': 'zulu_a7_fab_b.PcbDoc md5 e7c1957dae58028baa9ffde699cb468b; model '
                            'tools/route/release_gate/model.json md5 bb513e6c222d8b51413f0078f785af78 (= prep/base_cur.json)',
    }
    common = {k: P[k] for k in ('remove', 'remove_vias', 'tracks', 'vias')}
    moved = {'moves': [], **common, '_meta': dict(meta, **{
        'apply_to': 'tools/route/rev3/prep/base_new.json (md5 b4f2e944): pads moved, copper = base_cur copper',
        'relative_to': 'prep/base_new.json; moves [] because every pad is already in place there',
        'role': 'gate input (rev2 final_plan.json / x3 final_plan.json)',
        'gates': 'tools/route/rev3/C/work/gates/'})}
    emit = {'moves': moves, **common, '_meta': dict(meta, **{
        'apply_to': 'tools/route/rev3/prep/base_cur.json (md5 bb513e6c, pads UNMOVED) with compose_plan.apply; the '
                    'PcbDoc as released (md5 e7c1957d) after the placement step below',
        'relative_to': 'prep/base_cur.json',
        'role': 'emit input (rev2 final_emit.json): python tools/emit_copper.py tools/route/rev3/C/final_plan.json <Name>',
        'moves': 'X1 dx +2.54, X4 dx +2.00, LD6 dx +0.3001 dy -0.4 (rotation 180 unchanged): pure translations, '
                 'emitted by emit_copper (it checks each part at its old origin first)',
        'placement_before_emit': {
            'note': 'emit_copper cannot rotate parts or move single pads: a placement script (FabB_SyncPlace.pas '
                    'pattern for the parts, FabB_Rev2Pads2.pas reversed for the X2 pads) must do these BEFORE the '
                    'emit; Bottom rotation sense is mirrored, check the pad nets land as listed',
            'rotate': {r: {'from': c['from'], 'rot_from': c['rot_from'], 'to': c['to'], 'rot_to': c['rot_to'],
                           'layer': c['layer']} for r, c in rot.items()},
            'x2_pads': MV['x2_pads']},
        'rip_changes_vs_prep': rip.get('_meta', {}).get('changes', [])})}
    json.dump(moved, open(os.path.join(C_DIR, 'final_plan_moved.json'), 'w'), indent=1)
    json.dump(emit, open(os.path.join(C_DIR, 'final_plan.json'), 'w'), indent=1)
    # check apply(base_cur, emit) pads vs base_new
    A = CP.apply(Bc, emit)
    pn = {(p['ref'], p['pad']): p for p in Bn['pads']}
    diff = []
    for p in A['pads']:
        q = pn[(p['ref'], p['pad'])]
        if abs(p['x'] - q['x']) > 1e-4 or abs(p['y'] - q['y']) > 1e-4:
            diff.append('%s-%s' % (p['ref'], p['pad']))
    tr_bad = [d for d in diff if d.split('-')[0] in TRANSLATE]
    print('base_cur copper == base_new copper:', same_copper)
    print('moves:', moves)
    print('apply(base_cur, final_plan) pads differing from base_new: %d %s' % (len(diff), diff))
    print('of them on translated refs (must be 0):', len(tr_bad))
    ok = same_copper and not tr_bad and set(d.split('-')[0] for d in diff) <= set(rot) | {'X2'}
    print('final plans:', 'OK' if ok else 'PROBLEM')


if __name__ == '__main__':
    main()
