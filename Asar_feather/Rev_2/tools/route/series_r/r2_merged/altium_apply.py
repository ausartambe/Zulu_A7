"""Write altium_apply.json: everything an Altium apply of r2_merged needs (board-relative mm = Altium coordinates;
the PcbDoc origin is the board's lower-left corner: R6 X=1187.7953mil=30.170 mm = model centre, R136 likewise)."""
import json, os
from collections import Counter
H = os.path.dirname(os.path.abspath(__file__)); ld = lambda f: json.load(open(os.path.join(H, f)))
parts, moves, plan, edits = ld('parts.json'), ld('moves.json'), ld('plan.json'), ld('silk_edits.json')
BALL = {0: 'A8', 1: 'B9', 2: 'B8', 3: 'C9', 4: 'C8', 5: 'D9', 6: 'D8', 7: 'E9', 8: 'E1', 9: 'D2', 10: 'D1', 11: 'C2', 12: 'C1', 13: 'B2', 14: 'B1', 15: 'A2'}
placed = {q['ref'] for q in parts}
eco = []
for n in range(16):
    r = 'R%d' % (119 + n); ok = r in placed
    eco += [{'row': 'Add Component %s (R0201, 22R, RC0201FR-0722RL)' % r, 'apply': ok},
            {'row': 'Add Net SDRAM-D%d' % n, 'apply': ok},
            {'row': 'Add pin %s-1 to SDRAM-D%d, %s-2 to D%d' % (r, n, r, n), 'apply': ok},
            {'row': 'Change U3-%s net D%d -> SDRAM-D%d' % (BALL[n], n, n), 'apply': ok}]
lasers = [v for v in plan['vias'] if (v['from'], v['to']) in (('Top Layer', 'L2-GND'), ('L2-GND', 'L3-SIG'))]
out = {
    'coords': 'board-relative mm = Altium PcbDoc coordinates (origin lower-left board corner); y up',
    'eco_rows': eco,
    'eco_note': 'untick every row with apply=false, plus Add Room / component-class rows; the schematic has all 16 R and SDRAM-D0..D15, so a partial apply leaves the PCB out of sync (ECO preview will keep listing the north rows)',
    'parts': [{'ref': q['ref'], 'net_pad1': q['net1'], 'net_pad2': q['net2'], 'layer': 'Top', 'x_mm': q['cx'], 'y_mm': q['cy'],
               'rotation': q['rot'], 'pad1': q['pad1'], 'pad2': q['pad2'], 'footprint': 'R0201', 'designator_shown': False,
               'comment_shown': False} for q in parts],
    'moves': [{'ref': m['ref'], 'from': {'x_mm': m['was']['x'], 'y_mm': m['was']['y'], 'rotation': m['was']['rot']},
               'to': {'x_mm': m['x'], 'y_mm': m['y'], 'rotation': m['rot']}, 'pad1': m['pad1'], 'pad2': m['pad2'],
               'net_pad1': m['net1'], 'net_pad2': m['net2']} for m in moves],
    'not_moved': ['R84'],
    'silk_edits_U3': [{'primitive': 'U3 Top Overlay track, width 0.15', 'from': e['from'], 'to': e['to']} for e in edits],
    'silk_how': 'U3 component: unlock primitives; set the south track X2 39.15 -> 31.65 (keeps 30.85-31.65 with the chamfer); add a U3 Top Overlay track 35.87,7.28 -> 39.15,7.28 w 0.15; relock. Edit FBGA-54-8X8-P0.8 in the PcbLib the same way or never Update-from-library U3.',
    'copper': {'remove_tracks': len(plan['remove']), 'remove_vias': len(plan['remove_vias']), 'add_tracks': len(plan['tracks']),
               'add_vias': len(plan['vias']), 'add_tracks_by_layer': dict(Counter(t['layer'] for t in plan['tracks'])),
               'remove_tracks_by_layer': dict(Counter(t['layer'] for t in plan['remove'])),
               'add_vias_by_type': dict(Counter('%s-%s %.2f/%.2f' % (v['from'], v['to'], v['size'], v['hole']) for v in plan['vias']))},
    'microvias_to_mark': [{'net': v['net'], 'x': v['x'], 'y': v['y'], 'from': v['from'], 'to': v['to']} for v in lasers],
    'buried_L3_L4': [{'net': v['net'], 'x': v['x'], 'y': v['y']} for v in plan['vias'] if v['from'] == 'L3-SIG'],
    'net_class': {'SDRAM_DATA': ['SDRAM-D%d' % (int(q['ref'][1:]) - 119) for q in parts]},
    'designators': 'all 86 R0201/C0201/R0402/C0402 on the board have NAMEON=FALSE and COMMENTON=FALSE (designator and comment hidden); set R119-R134 the same',
}
json.dump(out, open(os.path.join(H, 'altium_apply.json'), 'w'), indent=1)
print('eco rows apply %d / untick %d; parts %d; moves %d; microvias %d; buried %d' % (
    sum(r['apply'] for r in eco), sum(not r['apply'] for r in eco), len(out['parts']), len(out['moves']), len(lasers), len(out['buried_L3_L4'])))
