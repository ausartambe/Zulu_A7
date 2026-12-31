"""place_j1.py -- relocate J1 and any re-placed parts' pads in the post-JTAG route model exactly as Altium places them,
and cut the outline (Fab B Rev 4, J1 move + 2.70 in board).  Read-only on the project; writes only into <out_dir>.

    python -B tools/route/rev4/j1/place_j1.py <spec.json> <out_dir> [--base <model.json>] [--pcb <PcbDoc scratch copy>]

spec.json (harness/specs/*.json):
    {"outline_east": 68.58,                                   new east edge x (mm); 69.85 = no cut
     "parts": {"J1":  {"x": 65.13, "y": 12.70, "rot": 90},    component ORIGINS (Components6 X / Y), mm; rot CCW deg,
               "R26": {"x": 61.10, "y": 3.80, "rot": 0, "layer": "BOTTOM"}, ...}}   a multiple of 90; layer optional
                                                              (= current side; a side change is refused)
  Any part may be named; a part left out keeps its placement.  parts {} and outline_east 69.85 = the null placement.
--base   default: the JTAG step's result model (jtag/final/gates/final3/result_model.json, md5 024ff3fc) = CURRENT.
--pcb    default: a scratch copy of the pre-JTAG backup (e7c1957d) with the JTAG movers patched in (j1lib.placements_post);
         give a scratch copy of the saved post-JTAG PcbDoc only once jtag/final/APPLIED.txt exists.  The live PcbDoc is
         refused.

Writes into <out_dir>:
  base_moved.json  base with only the movers' pads relocated (x, y, w, h, layers), board.w = outline_east, and an
                   "outline" block: the native records after the cut (Board6 vertices, the layer-stack board region,
                   the Mechanical 1 edge tracks, the L2 / L5 polygon vertices at the measured pullback 0.25 from the new
                   edge, the pullback per edge before / after).  Tracks / vias untouched.  <base_moved> of gate_j1.py and
                   the base a twin plan ("moves": []) applies to.
  model.json       base_moved + the X3 keep-outs as no-net obstacle pads (ref "KO") -- ROUTER input; the gate strips them.
  placement.json   current / new placement of every mover, pads before / after, the calibration, the expected Pads6
                   rotations, the owned primitives that ride along (study_native), J1's edge relation.
  comps_j1.json    the JTAG step's comps (comps_jtag.json) with the movers' rot / layer set (body_check input).
Placement model (jtaglib): pad = origin + R(rot) . (lx, s*ly), s = -1 on BOTTOM, sizes swap at 90 / 270; local offsets
from the base model and Components6; every instance of a mover's footprint on the board is predicted from Components6
first (> 0.0002 mm refuses), and each mover's placement is round-tripped from its new pads.
"""
import json
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'harness'))
import j1lib as L  # noqa: E402

JL = L._jl()


def die(msg):
    print('REFUSED: ' + msg)
    sys.exit(2)


def main():
    args = sys.argv[1:]
    opt = {}
    for k in ('--base', '--pcb'):
        if k in args:
            i = args.index(k)
            opt[k] = args[i + 1]
            del args[i:i + 2]
    if len(args) != 2:
        print(__doc__)
        sys.exit(2)
    spec_p, out = args
    spec = json.load(open(spec_p))
    east = float(spec.get('outline_east', L.W_OLD))
    parts = spec.get('parts', {})
    base_p = opt.get('--base', L.CURRENT)
    pcb = opt.get('--pcb') or L.scratch_pcb()
    if os.path.abspath(pcb).replace('\\', '/').lower() == os.path.abspath(L.LIVE_PCB).replace('\\', '/').lower():
        die('the live PcbDoc may not be read: give a scratch copy')
    if '--pcb' in opt and not os.path.exists(L.JTAG_APPLIED):
        die('--pcb given but %s does not exist: the JTAG move is not saved yet; use the default (backup + patch)' % L.JTAG_APPLIED)
    warn = []
    M = json.load(open(base_p))
    M, nko = JL.strip_ko(M)
    if nko:
        die('base model carries %d KO keep-out pads: give the board model, not a router model' % nko)
    base_md5 = L.md5(base_p)
    if base_md5 != L.CURRENT_MD5:
        warn.append('base model %s is not CURRENT (%s); the gate compares against CURRENT' % (base_md5, L.CURRENT_MD5))
    if not (L.W_NEW - 1e-6 <= east <= L.W_OLD + 1e-6) and east != L.W_OLD:
        warn.append('outline_east %.4f is not 68.58 or 69.85' % east)
    place, mode = L.placements_post(pcb)
    refs = sorted(parts)
    unknown = [r for r in refs if r not in place]
    if unknown:
        die('spec names parts that are not on the board: %s' % unknown)
    cur = {r: {k: place[r][k] for k in ('x', 'y', 'rot', 'layer')} for r in refs}
    cal, LOC = L.calibrate(M, place, refs) if refs else ({'pads_checked': 0, 'max_err_mm': 0.0, 'mismatches': [],
                                                          'by_pattern_side_rot': {}}, {})
    if cal['mismatches'] or cal['max_err_mm'] > 2e-4:
        die('pad model does not reproduce the board: %s' % cal['mismatches'][:5])
    back = JL.derive(M, LOC, refs) if refs else {}
    for r in refs:
        b = back[r]
        if abs(b['x'] - cur[r]['x']) > 2e-4 or abs(b['y'] - cur[r]['y']) > 2e-4 or b['rot'] != cur[r]['rot'] or b['layer'] != cur[r]['layer']:
            die('%s: the base pads give %s, Components6 (post-JTAG) says %s' % (r, b, cur[r]))
    new = {}
    for r in refs:
        s = parts[r]
        n = {'x': float(s.get('x', cur[r]['x'])), 'y': float(s.get('y', cur[r]['y'])),
             'rot': float(s.get('rot', cur[r]['rot'])) % 360.0, 'layer': str(s.get('layer', cur[r]['layer'])).upper()}
        if not JL.is_quarter(n['rot']):
            die('%s rot %.3f is not a multiple of 90' % (r, n['rot']))
        n['rot'] = float(int(round(n['rot'] / 90.0)) * 90 % 360)
        if n['layer'] != cur[r]['layer']:
            die('%s: a side change (%s -> %s) is not modelled' % (r, cur[r]['layer'], n['layer']))
        new[r] = n
    moved_refs = [r for r in refs if abs(new[r]['x'] - cur[r]['x']) > 2e-4 or abs(new[r]['y'] - cur[r]['y']) > 2e-4
                  or new[r]['rot'] != cur[r]['rot']]
    base_pads = {(p['ref'], p['pad']): p for p in M['pads']}
    moved = {}
    for r in refs:
        for q in JL.place_pads(base_pads, LOC, r, new[r]['x'], new[r]['y'], new[r]['rot'], new[r]['layer']):
            moved[(q['ref'], q['pad'])] = q
    Bm = dict(M)
    Bm['pads'] = [moved.get((p['ref'], p['pad']), p) for p in M['pads']]
    back = JL.derive(Bm, LOC, refs) if refs else {}
    for r in refs:
        b = back[r]
        if abs(b['x'] - round(new[r]['x'], 4)) > 2e-4 or abs(b['y'] - round(new[r]['y'], 4)) > 2e-4 or \
                b['rot'] != new[r]['rot'] or b['layer'] != new[r]['layer'] or b['err'] > 2e-4:
            die('round trip of %s gave %s, not %s' % (r, b, new[r]))
    # outline: the model's board rectangle and the native records after the cut
    nat = L.native_outline(pcb)
    if [[round(x, 4), round(y, 4)] for x, y in nat['board6'][:4]] != [[0.0, 0.0], [L.W_OLD, 0.0], [L.W_OLD, L.H], [0.0, L.H]]:
        die('Board6 outline is not the 69.85 x 25.40 rectangle: %s' % nat['board6'])
    if M['board'] != {'w': L.W_OLD, 'h': L.H}:
        die('base board %s is not 69.85 x 25.40' % M['board'])
    Bm['board'] = {'w': round(east, 4), 'h': L.H}
    Bm['outline'] = L.planned_outline(nat, L.W_OLD, round(east, 4))
    # pad records after the move (what Altium will hold): rotation of each mover's pads
    P_pre, P_post = L.post_pad_records(pcb, mode)
    import silk_jtag as SK
    P_res = SK.patch_pcb(P_post, cur, {r: new[r] for r in moved_refs}, {})
    rec_rot = {'%s-%s' % k: round(P_res['pads'][k]['rot'], 3) for k in sorted(moved) if k in P_res['pads']}
    # owned primitives that ride along (study_native on the same file)
    import study_native as SN  # noqa: F401  (imported by native_outline)
    owned = []
    if moved_refs:
        import olefile  # noqa: F401
        inv_dir = os.path.join(out, 'native')
        os.makedirs(inv_dir, exist_ok=True)
        import subprocess
        subprocess.run([sys.executable, '-B', os.path.join(HERE, 'study_native.py'), pcb, inv_dir], capture_output=True, text=True,
                       env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
        try:
            inv = json.load(open(os.path.join(inv_dir, 'native_inventory.json')))
            J1own = inv.get('j1_owned', [])
            owned = [{'ref': 'J1', 'kind': p['kind'], 'layer': p['layer_name'], 'geom': p.get('geom'), 'box': p['box'],
                      'text': p.get('text')} for p in J1own] if 'J1' in moved_refs else []
        except (OSError, ValueError) as e:
            warn.append('owned primitive inventory failed: %s' % e)
    j1rel = None
    if 'J1' in place:
        jx = new.get('J1', cur.get('J1') or {k: place['J1'][k] for k in ('x', 'y', 'rot', 'layer')})
        outer = max(p['x'] for p in Bm['pads'] if p['ref'] == 'J1')
        j1rel = {'origin': [jx['x'], jx['y']], 'outer_column_x': outer, 'outer_to_edge': round(east - outer, 4),
                 'rev2_outer_to_edge': L.J1_EDGE_REL, 'pad_copper_to_edge': round(east - outer - 1.8796 / 2, 4)}
    kos, _ = JL.x3_keepouts(pcb)
    os.makedirs(out, exist_ok=True)
    json.dump(Bm, open(os.path.join(out, 'base_moved.json'), 'w', newline='\n'))
    Rm = dict(Bm)
    Rm['pads'] = Bm['pads'] + JL.ko_pads(kos)
    json.dump(Rm, open(os.path.join(out, 'model.json'), 'w', newline='\n'))
    D = json.load(open(L.JTAG_COMPS))
    for c in D['comps']:
        if c['ref'] in new:
            c['rot'], c['layer'] = new[c['ref']]['rot'], new[c['ref']]['layer']
    json.dump(D, open(os.path.join(out, 'comps_j1.json'), 'w', newline='\n'))
    rep = {'spec': os.path.abspath(spec_p), 'spec_md5': L.md5(spec_p), 'base_model': os.path.abspath(base_p), 'base_model_md5': base_md5,
           'pcb': pcb, 'pcb_md5': L.md5(pcb), 'pcb_mode': mode, 'outline_east': round(east, 4), 'current': cur, 'new': new,
           'moved': moved_refs, 'pads': {'%s-%s' % k: {f: moved[k].get(f) for f in ('net', 'x', 'y', 'w', 'h', 'layers')} for k in sorted(moved)},
           'pads_before': {'%s-%s' % k: {f: base_pads[k][f] for f in ('net', 'x', 'y', 'w', 'h', 'layers')} for k in sorted(moved)},
           'pad_record_rot_after': rec_rot, 'calibration': {k: v for k, v in cal.items() if k != 'mismatches'},
           'owned_primitives_ride_along': owned, 'j1_edge_relation': j1rel, 'outline': Bm['outline'], 'keepouts': kos,
           'warnings': warn}
    json.dump(rep, open(os.path.join(out, 'placement.json'), 'w', newline='\n'), indent=1)
    for w in warn:
        print('WARNING: ' + w)
    print('pcb %s (%s, %s); calibration: %d pads of %s, max error %.5f mm' % (
        os.path.basename(pcb), rep['pcb_md5'][:8], mode, cal['pads_checked'], ', '.join(sorted(cal['by_pattern_side_rot'])) or '-',
        cal['max_err_mm']))
    print('outline east %.4f (%.4f in); polygons %s; pullback %s' % (
        east, east / 25.4, {k: v['vertices'] for k, v in Bm['outline']['polygons'].items()}, Bm['outline']['plane_pullback']))
    for r in refs:
        c, n = cur[r], new[r]
        print('%-5s (%.4f, %.4f) rot %3.0f %-6s -> (%.4f, %.4f) rot %3.0f %s%s' % (
            r, c['x'], c['y'], c['rot'], c['layer'], n['x'], n['y'], n['rot'], n['layer'], '' if r in moved_refs else '  (unmoved)'))
    if j1rel:
        print('J1 outer column x %.4f, to the east edge %.4f (Rev 2: %.2f)' % (j1rel['outer_column_x'], j1rel['outer_to_edge'], L.J1_EDGE_REL))
    print('wrote %s/{base_moved.json, model.json, placement.json, comps_j1.json}' % out)


if __name__ == '__main__':
    main()
