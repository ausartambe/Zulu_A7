"""make_final.py <plan_a.json> <final_plan.json>

final_plan.json = plan_a.json's copper (remove / remove_vias / tracks / vias, unchanged) + 'moves' for the emitter,
following the Rev 2 precedent (tools/route/rev2/final_plan.json had moves [] for the gates on the moved base,
final_emit.json carried the part moves for emit_copper.py):

  plan_a.json     moves []  -- applies to prep/base_new.json (pads ALREADY moved); every gate ran on it
  final_plan.json moves [6] -- applies to the board as it is today (e7c1957d, pads UNMOVED, = prep/base_cur.json);
                               emit_copper.py guards each part at (x - dx, y - dy), removes, moves by (dx, dy), adds.

The moves are prep/moves.json 'components' in emit_copper's format {ref, x, y, dx, dy} (x, y = the NEW origin) plus
rot_from / rot_to / rotates / layer for the placement script. emit_copper.py and compose_plan.apply translate only:
R84 (0 -> 180), R86 (0 -> 270) and R136 (90 -> 0) also rotate, so their Rotation must be set by a placement script
(FabB_SyncPlace.pas pattern) and Bottom pad nets checked; X2 pads 10 / 30 are PAD moves (FabB_Rev2Pads2.pas reversed,
labels C7 / C20 with them) that must run BEFORE the copper script; they are listed in _meta.x2_pad_moves, not in
'moves' (a 'moves' entry for X2 would shift the whole 40-pin header)."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
A = os.path.dirname(HERE)
PREP = os.path.join(os.path.dirname(A), 'prep')


def main():
    src, out = sys.argv[1], sys.argv[2]
    P = json.load(open(src))
    MV = json.load(open(os.path.join(PREP, 'moves.json')))
    moves = []
    for ref in ('X1', 'X4', 'LD6', 'R136', 'R84', 'R86'):
        c = MV['components'][ref]
        moves.append({'ref': ref, 'x': c['to'][0], 'y': c['to'][1], 'dx': c['dx'], 'dy': c['dy'],
                      'rot_from': c['rot_from'], 'rot_to': c['rot_to'], 'rotates': c['rotates'], 'layer': c['layer']})
    meta = dict(P.get('_meta', {}))
    meta.update({
        'file': 'final_plan.json (emit file, moves for the emitter)',
        'apply_to': 'zulu_a7_fab_b.PcbDoc md5 e7c1957dae58028baa9ffde699cb468b as it is (pads UNMOVED = prep/base_cur.json), '
                    'after the X2 pad script; the emitter applies moves (dx, dy) after the removals, before the new copper',
        'gated_as': 'plan_a.json (identical copper, moves []) applied to prep/base_new.json (pads moved)',
        'moves_note': 'emit_copper / compose_plan.apply translate only: R84 0->180, R86 0->270, R136 90->0 also need '
                      'Rotation set by a placement script (FabB_SyncPlace.pas pattern), Bottom pad nets checked',
        'x2_pad_moves': MV['x2_pads'],
        'x2_pad_moves_note': 'pad-level moves, NOT in moves (a moves entry would shift all of X2): run the X2 pad script '
                             '(FabB_Rev2Pads2.pas reversed, C7/C20 labels) BEFORE the copper script',
        'source_plan': os.path.basename(src)})
    F = {'moves': moves, 'remove': P['remove'], 'remove_vias': P['remove_vias'], 'tracks': P['tracks'],
         'vias': P['vias'], '_meta': meta}
    json.dump(F, open(out, 'w', newline='\n'), indent=1)
    print('final_plan: %d moves, remove %d tracks + %d vias, add %d tracks + %d vias -> %s' % (
        len(moves), len(F['remove']), len(F['remove_vias']), len(F['tracks']), len(F['vias']), out))


if __name__ == '__main__':
    main()
