"""r3_final: write altium_apply.json (everything the Altium apply of all 16 DQ series resistors needs) and plan_emit.json
(plan.json + the R83 move in tools/emit_copper.py's 'moves' form).  Board-relative mm = Altium PcbDoc coordinates
(origin = board lower-left; R83 X=1346.4572 mil = 34.200 mm in Components6, = model).  Reads the PcbDoc READ-ONLY
(olefile) to pin the start state: md5, R83 place, no R119-R134 yet, SDRAM_DATA members, 0201/0402 designator flags,
current microvia count.
    python altium_apply.py"""
import hashlib, json, os, re, sys
from collections import Counter, defaultdict
from common import HERE, SR, TOOLS, vspan, load, save
import body_check

PCB = os.path.normpath(os.path.join(TOOLS, '..', 'Asar_feather.PrjPcb', 'asar_feather.PcbDoc'))
BALL = {0: 'A8', 1: 'B9', 2: 'B8', 3: 'C9', 4: 'C8', 5: 'D9', 6: 'D8', 7: 'E9',
        8: 'E1', 9: 'D2', 10: 'D1', 11: 'C2', 12: 'C1', 13: 'B2', 14: 'B1', 15: 'A2'}
J = lambda f: load(os.path.join(HERE, f))
parts, moves, plan, edits = J('parts.json'), J('moves.json'), J('plan.json'), J('silk_edits.json')
MP, F = J('model_parts.json'), J('model_placed.json')
LASER_CLASSES = [(0.30, 0.15), (0.25, 0.10)]
LASER_PAIRS = {('Top Layer', 'L2-GND'), ('L2-GND', 'L3-SIG'), ('L4-SIG', 'L5-VCC3V3'), ('L5-VCC3V3', 'Bottom Layer')}


def is_laser(v):
    sp = vspan(v)
    return (sp[0], sp[-1]) in LASER_PAIRS and any(abs(v['size'] - a) < 1e-4 and abs(v['hole'] - b) < 1e-4 for a, b in LASER_CLASSES)


# ---------------- start state from the PcbDoc (read only)
pcb = {}
try:
    import olefile
    pcb['md5'] = hashlib.md5(open(PCB, 'rb').read()).hexdigest()
    with olefile.OleFileIO(PCB) as f:
        comp = f.openstream('Components6/Data').read().decode('latin1').split('\x00')
        cls = f.openstream('Classes6/Data').read().decode('latin1').split('\x00')
    g = lambda r, k: (re.search(r'\|%s=([^|]*)' % k, r) or [None, None])[1]
    rows = [r for r in comp if 'PATTERN=' in r]
    pcb['components'] = len(rows)
    r83 = [r for r in rows if g(r, 'SOURCEDESIGNATOR') == 'R83'][0]
    pcb['R83'] = {'x_mil': g(r83, 'X'), 'y_mil': g(r83, 'Y'), 'rotation': g(r83, 'ROTATION')}
    pcb['R119_R134_present'] = sorted(g(r, 'SOURCEDESIGNATOR') for r in rows if re.fullmatch(r'R1(19|2\d|3[0-4])', g(r, 'SOURCEDESIGNATOR') or ''))
    pcb['designator_flags_small_passives'] = {'%s NAMEON=%s COMMENTON=%s' % k: n for k, n in Counter(
        (g(r, 'PATTERN'), g(r, 'NAMEON'), g(r, 'COMMENTON')) for r in rows if g(r, 'PATTERN') in ('R0201', 'C0201', 'R0402', 'C0402')).items()}
    for r in cls:
        if g(r, 'NAME') == 'SDRAM_DATA' and g(r, 'KIND') == '0':
            pcb['SDRAM_DATA_members'] = re.findall(r'\|M\d+=([^|]*)', r)
    sys.path.insert(0, TOOLS)
    import mark_microvias as MV
    _, cand, unmarked, _ = MV.mark_stream(MV.read_stream(PCB, 'Vias6/Data'))
    pcb['microvia_candidates_now'] = cand; pcb['microvia_unmarked_now'] = unmarked
except Exception as e:  # noqa: BLE001
    pcb['error'] = repr(e)

# ---------------- ECO
eco = []
for q in parts:
    n = q['bit']
    eco += [{'row': 'Add Component %s (R0201, 22R, RC0201FR-0722RL)' % q['ref'], 'apply': True},
            {'row': 'Add Net SDRAM-D%d' % n, 'apply': True},
            {'row': 'Add pin %s-1 to SDRAM-D%d, %s-2 to D%d' % (q['ref'], n, q['ref'], n), 'apply': True},
            {'row': 'Change U3-%s net D%d -> SDRAM-D%d' % (BALL[n], n, n), 'apply': True}]

# ---------------- bodies (same boxes as tools/body_check.py / emit_bodies.py: R0201 0.60 x 0.30 pad-centre box, 0.26 high)
D = J('comps_final.json')
TOP = body_check.build(F, D)['Top']
H = load(os.path.join(TOOLS, 'body_heights.json'))['height_max_mm']
addbody = []
for q in parts:
    b = TOP[q['ref']]['body'][0]
    addbody.append("    AddBody(Brd, '%s', %.4f, %.4f, %.4f, %.4f, %.3f, False);   { %s R0201 }" % (q['ref'], b[0], b[1], b[2], b[3], H['R0201'], q['ref']))

# ---------------- copper per net
per = defaultdict(lambda: Counter())
for t in plan['remove']: per[t['net']]['remove_tracks'] += 1
for v in plan['remove_vias']: per[v['net']]['remove_vias'] += 1
for t in plan['tracks']: per[t['net']]['add_tracks'] += 1
for v in plan['vias']: per[v['net']]['add_vias'] += 1
per_net = {n: dict(per[n]) for n in sorted(per)}
lasers_add = [v for v in plan['vias'] if is_laser(v)]
lasers_rm = [v for v in plan['remove_vias'] if is_laser(v)]
lasers_model = sum(is_laser(v) for v in MP['vias']); lasers_final = sum(is_laser(v) for v in F['vias'])

# ---------------- via-in-pad sites (plan vias whose land touches a same-net SMD pad on an outer layer)
sys.path.insert(0, TOOLS)
import route_conn as C  # noqa: E402
vip = []
for v in plan['vias']:
    sp = vspan(v)
    for L in {sp[0], sp[-1]} & {'Top Layer', 'Bottom Layer'}:
        for p in F['pads']:
            if p['drill'] or L not in (p['layers'] or []): continue
            d = C.pad_point(p, v['x'], v['y'])
            if d < v['size'] / 2:
                vip.append({'pad': '%s-%s' % (p['ref'], p['pad']), 'pad_net': p['net'], 'via_net': v['net'], 'layer': L, 'x': v['x'], 'y': v['y'],
                            'via': '%.2f/%.2f %s-%s' % (v['size'], v['hole'], sp[0], sp[-1]), 'centre_in_pad': d <= 1e-9})
assert all(x['pad_net'] == x['via_net'] for x in vip)

# ---------------- emit form of the plan (moves, as emit_copper.py expects dx/dy/rotation)
emit_moves = [{'ref': m['ref'], 'x': m['x'], 'y': m['y'], 'dx': round(m['x'] - m['was']['x'], 4), 'dy': round(m['y'] - m['was']['y'], 4),
               'rotation': float(m['rot']), 'pad1': m['pad1']} for m in moves]
pe = dict(plan); pe['moves'] = emit_moves
save(pe, os.path.join(HERE, 'plan_emit.json'))

out = {
    'coords': 'board-relative mm = Altium PcbDoc coordinates (origin lower-left board corner); y up',
    'start_board_readonly': pcb,
    'order': [
        '1 ECO (Design > Update PCB): apply every row below; untick Add Room / component-class rows only. Validate the ECO preview first.',
        '2 Place R119-R134 at x/y/rotation (Top); designator + comment hidden like every other 0201/0402 (NAMEON/COMMENTON FALSE).',
        '3 Net class SDRAM_DATA: add SDRAM-D0..SDRAM-D15 (keep D0..D15).',
        '4 Copper: python tools/emit_copper.py tools/route/series_r/r3_final/plan_emit.json SeriesR3 -> FeatherCopper_SeriesR3.pas. '
        'Its board guard string is \\Rev_1\\Asar_feather.PrjPcb\\asar_feather.PcbDoc; this board is Rev_2, so change that guard to \\Rev_2\\ '
        'or the script refuses (r3_final/FeatherCopper_SeriesR3.pas/.PrjScr is that output, guard already set to Rev_2, not yet run). It moves R83 (pad-1 check), removes %d tracks + %d vias (all-or-nothing; each entry matches exactly one '
        'board object, checked against model_parts) and adds %d tracks + %d vias.' % (len(plan['remove']), len(plan['remove_vias']), len(plan['tracks']), len(plan['vias'])),
        '5 U3 silk (both edits below) as U3 component primitives; mirror them in the PcbLib footprint or never Update-from-library U3.',
        '6 3D bodies: run the 16 AddBody lines (AddBody procedure from tools/AsarBodies3D.pas) in a one-off script; R83 keeps its own body (it '
        'moves with the component). PlaceBodies itself refuses on a board that already has bodies.',
        '7 Save, close Altium, python tools/mark_microvias.py <PcbDoc> --expect %d, then --verify --expect %d.' % (lasers_final, lasers_final),
        '8 Reopen; Altium DRC incl. Component Clearance + release body gate; dump the copper (AsarDumpCopper) and compare with model_placed.json.'],
    'eco_rows': eco,
    'parts': [{'ref': q['ref'], 'bit': q['bit'], 'net_pad1': q['net1'], 'net_pad2': q['net2'], 'layer': 'Top', 'x_mm': q['cx'],
               'y_mm': q['cy'], 'rotation': q['rot'], 'pad1': q['pad1'], 'pad2': q['pad2'], 'footprint': 'R0201', 'value': '22R',
               'mpn': 'RC0201FR-0722RL', 'designator_shown': False, 'comment_shown': False} for q in parts],
    'rotation_convention': 'R0201 / R0402 pad 1 at -x at rotation 0 (R6 rot 0, R135 rot 90 in model_base); rot 90 = pad 1 south, 270 = pad 1 north',
    'moves': [{'ref': m['ref'], 'from': {'x_mm': m['was']['x'], 'y_mm': m['was']['y'], 'rotation': m['was']['rot']},
               'to': {'x_mm': m['x'], 'y_mm': m['y'], 'rotation': m['rot']}, 'pad1': m['pad1'], 'pad2': m['pad2'],
               'net_pad1': m['net1'], 'net_pad2': m['net2']} for m in moves],
    'not_moved': 'every other part (U1, U3, caps, R84 ...)',
    'silk_edits_U3': [{'primitive': 'U3 Top Overlay track, width 0.15', 'from': e['from'], 'to': e['to']} for e in edits],
    'silk_how': ['south: set the track (30.85,7.28)-(39.15,7.28) end X 39.15 -> 31.65 (keeps 30.85-31.65 with the pin-1 chamfer); '
                 'add a U3 Top Overlay track (35.87,7.28)-(39.15,7.28) w 0.15',
                 'north: set the track (30.85,15.58)-(33.90,15.58) end X 33.90 -> 31.00 (a 0.15 mm NW corner tick remains; deleting it is optional)',
                 'untouched: west edge (30.85,7.28)-(30.85,15.58), chamfer (30.85,8.08)-(31.65,7.28), east edge (39.15,7.28)-(39.15,15.56), '
                 'all text/arcs; unlock U3 primitives for the edit, relock after'],
    'copper_totals': {'remove_tracks': len(plan['remove']), 'remove_vias': len(plan['remove_vias']), 'add_tracks': len(plan['tracks']),
                      'add_vias': len(plan['vias']),
                      'add_tracks_by_layer': dict(Counter(t['layer'] for t in plan['tracks'])),
                      'remove_tracks_by_layer': dict(Counter(t['layer'] for t in plan['remove'])),
                      'add_vias_by_type': dict(Counter('%s-%s %.2f/%.2f' % (vspan(v)[0], vspan(v)[-1], v['size'], v['hole']) for v in plan['vias'])),
                      'remove_vias_by_type': dict(Counter('%s-%s %.2f/%.2f' % (vspan(v)[0], vspan(v)[-1], v['size'], v['hole']) for v in plan['remove_vias'])),
                      'through_vias_added': sum(1 for v in plan['vias'] if vspan(v)[0] == 'Top Layer' and vspan(v)[-1] == 'Bottom Layer')},
    'copper_per_net': per_net,
    'microvias': {'laser_objects_added': len(lasers_add), 'laser_objects_removed': len(lasers_rm),
                  'model_laser_objects_before_after': [lasers_model, lasers_final],
                  'mark_microvias_expect_after_apply': lasers_final,
                  'added_lasers': [{'net': v['net'], 'x': v['x'], 'y': v['y'], 'from': v['from'], 'to': v['to'], 'size': v['size'], 'hole': v['hole']} for v in lasers_add]},
    'buried_L3_L4_added': [{'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole']} for v in plan['vias'] if vspan(v)[0] == 'L3-SIG'],
    'via_in_pad_new': vip,
    'via_in_pad_note': 'all are laser microvias in SMD/BGA pads: copper-filled and planarised (VIPPO) - confirm in the PCBWay HDI notes',
    'net_class': {'SDRAM_DATA add': ['SDRAM-D%d' % q['bit'] for q in parts], 'SDRAM_DATA keeps': ['D%d' % n for n in range(16)]},
    'bodies_3d': {'layer': 'Mechanical 13', 'height_mm': H['R0201'], 'projection': 'Top', 'addbody_lines': addbody,
                  'R83': 'existing body (33.70,6.05)-(34.70,6.55) h 0.40 belongs to R83 and moves with it to (28.75,4.50)-(29.75,5.00)'},
    'designators': 'every R0201/C0201/R0402/C0402 on the board has NAMEON=FALSE and COMMENTON=FALSE; set R119-R134 the same',
}
save(out, os.path.join(HERE, 'altium_apply.json'), 1)
print('PcbDoc (read-only): %s' % json.dumps(pcb))
print('eco rows %d (all apply); parts %d; moves %s' % (len(eco), len(parts), [(m['ref'], m['dx'], m['dy'], m['rotation']) for m in emit_moves]))
print('copper: remove %d tracks / %d vias, add %d tracks / %d vias, through vias added %d' % (
    len(plan['remove']), len(plan['remove_vias']), len(plan['tracks']), len(plan['vias']), out['copper_totals']['through_vias_added']))
print('add vias by type:', out['copper_totals']['add_vias_by_type'])
print('remove vias by type:', out['copper_totals']['remove_vias_by_type'])
print('lasers: +%d -%d; model laser objects %d -> %d (PcbDoc now %s) -> mark_microvias --expect %d' % (
    len(lasers_add), len(lasers_rm), lasers_model, lasers_final, pcb.get('microvia_candidates_now'), lasers_final))
print('buried L3-L4 added: %d' % len(out['buried_L3_L4_added']))
print('via-in-pad (new): %d  %s' % (len(vip), [(x['pad'], 'centred' if x['centre_in_pad'] else 'edge') for x in vip]))
print('per net (remove_tracks/remove_vias/add_tracks/add_vias):')
for n, c in per_net.items():
    print('   %-10s %3d %3d %3d %3d' % (n, c.get('remove_tracks', 0), c.get('remove_vias', 0), c.get('add_tracks', 0), c.get('add_vias', 0)))
print('bodies: %d AddBody lines (Mech 13, h %.2f)' % (len(addbody), H['R0201']))
for l in addbody: print(l)
