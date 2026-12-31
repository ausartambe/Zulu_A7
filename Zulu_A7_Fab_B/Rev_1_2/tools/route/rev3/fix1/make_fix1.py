"""make_fix1.py -- Fab B Rev 3 fix 1 (solder-mask slivers at LD6 / R84 vs X1), 2026-12-10. Read-only on the board.

    python -B tools/route/rev3/fix1/make_fix1.py

Input: tools/route/rev3/final/model_saved.json (route_model extract of the saved Rev 3 board, PcbDoc 704a641b).
Writes, beside this file:
  fix1_plan.json   emit format against final/model_saved.json: one pure translation (LD6), NO copper delta
                   (remove / remove_vias / tracks / vias all empty), plus 'mask_rules' (two new SolderMaskExpansion
                   rules) that sliver.py --rules and FabB3_Fix1.pas use.
  twin_plan.json   moves [] and the same (empty) copper -- applies to base_moved.json (gates, judge, route_check).
  base_moved.json  final/model_saved.json with LD6's two pads translated, copper untouched.
  model_fix1.json  compose_plan.apply(final/model_saved.json, fix1_plan.json): the board after the fix.

Why this and not a bigger translation (numbers in FIX1.md, scan in explore.py):
  LD6 sits in a vertical slot between U2-49 (above, mask +0.035) and X1-1 / X1-MH2 (below).  With LD6's mask at the
  board default +0.05 the two webs add up to 0.1485 mm whatever LD6's y is, so no translation of LD6 alone gives both
  >= 0.11 (best 0.074); X1 / U2 must not move (USB geometry, QFN fan-out).  Opening LD6 1:1 (expansion 0, as U1 already
  is on this board) adds 0.10 to that sum; a 0.03 mm nudge down then balances it (X1-1 0.1135, U2-49 0.135).
  R84 (Bottom 0402): expansion 0 lifts its X1-MH1 web 0.0657 -> 0.1364 (rect corner vs circle) and its R81/R82 webs
  0.1001 -> 0.1501 without moving it, so the CLK-12M-FT via stack between its pads stays where it is.
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
R3 = os.path.dirname(HERE)
TOOLS = os.path.abspath(os.path.join(R3, '..', '..'))
sys.path.insert(0, TOOLS)
import compose_plan as CP  # noqa: E402

SAVED = os.path.join(R3, 'final', 'model_saved.json')
SAVED_MD5 = 'fe25541bffca51b27d6d7b42d31b00ae'
PCB_MD5 = '704a641bb742b2581d059ae0d5f79ad3'

# LD6 component origin (PcbDoc Components6, as FabB3_Place.pas left it: (35.50, 20.00) rot 180) -> new origin
MOVES = [{'ref': 'LD6', 'x': 35.5, 'y': 19.97, 'dx': 0.0, 'dy': -0.03}]
LD6_PADS = {'K': ('FT-RXTX-LED', 34.6999, 20.0), 'A': ('NetLD6_A', 36.3001, 20.0)}
MASK_RULES = [
    {'name': 'SolderMaskExpansion_LD6', 'scope': "InComponent('LD6')", 'expansion_mm': 0.0,
     'pads': ['LD6-K', 'LD6-A']},
    {'name': 'SolderMaskExpansion_R84', 'scope': "InComponent('R84')", 'expansion_mm': 0.0,
     'pads': ['R84-1', 'R84-2']},
]


def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


def main():
    assert md5(SAVED) == SAVED_MD5, ('model_saved.json changed', md5(SAVED))
    pcb = os.path.join(TOOLS, '..', 'Imported zulu_a7.PrjPcb', 'zulu_a7_fab_b.PcbDoc')
    if md5(pcb) != PCB_MD5:
        print('WARNING: the PcbDoc is no longer 704a641b (%s); the plan applies to 704a641b only' % md5(pcb))
    M = json.load(open(SAVED))
    pads = {(p['ref'], p['pad']): p for p in M['pads']}
    for n, (net, x, y) in LD6_PADS.items():
        p = pads[('LD6', n)]
        assert p['net'] == net and abs(p['x'] - x) < 1e-4 and abs(p['y'] - y) < 1e-4, p
    assert sum(1 for p in M['pads'] if p['ref'] == 'LD6') == 2
    empty = {'remove': [], 'remove_vias': [], 'tracks': [], 'vias': []}
    plan = dict(moves=MOVES, **empty)
    plan['mask_rules'] = MASK_RULES
    plan['_meta'] = {
        'stage': 'Fab B Rev 3 fix 1 (solder-mask slivers LD6 / R84 vs X1), 2026-12-10',
        'apply_to': 'tools/route/rev3/final/model_saved.json md5 %s (PcbDoc %s) with compose_plan.apply; on the PcbDoc: '
                    'FabB3_Fix1.pas (LD6 translation + the two mask rules + mask-cache refresh); no copper script '
                    '(the copper delta is empty)' % (SAVED_MD5, PCB_MD5),
        'moves_note': 'pure translation, rotation 180 kept; x/y = NEW origin; LD6 owns its cathode dot (Top Overlay arc) '
                      'and its hidden designator/comment, which ride along; the free LD6 label text stays',
        'mask_rules_note': 'new SolderMaskExpansion rules, scope1 InComponent, scope2 All, AnyNet, SameLayer, '
                           'expansion 0 (1:1 openings, as SolderMaskExpansion_U1); a script-created rule lands at '
                           'priority 1, above SolderMaskExpansion (All, 0.05)',
    }
    json.dump(plan, open(os.path.join(HERE, 'fix1_plan.json'), 'w', newline='\n'), indent=1)
    twin = dict(moves=[], **empty)
    json.dump(twin, open(os.path.join(HERE, 'twin_plan.json'), 'w', newline='\n'), indent=1)
    Bm = CP.apply(M, dict(moves=MOVES, **empty))
    json.dump(Bm, open(os.path.join(HERE, 'base_moved.json'), 'w', newline='\n'))
    Res = CP.apply(M, plan)
    json.dump(Res, open(os.path.join(HERE, 'model_fix1.json'), 'w', newline='\n'))
    for p in Res['pads']:
        if p['ref'] == 'LD6':
            q = pads[(p['ref'], p['pad'])]
            print('  %s-%s (%.4f, %.4f) -> (%.4f, %.4f)' % (p['ref'], p['pad'], q['x'], q['y'], p['x'], p['y']))
    print('fix1_plan.json: %d move, %d mask rules, copper delta empty; result %d pads %d tracks %d vias'
          % (len(MOVES), len(MASK_RULES), len(Res['pads']), len(Res['tracks']), len(Res['vias'])))
    for n in ('fix1_plan.json', 'twin_plan.json', 'base_moved.json', 'model_fix1.json'):
        print('  %-16s %s' % (n, md5(os.path.join(HERE, n))))


if __name__ == '__main__':
    main()
