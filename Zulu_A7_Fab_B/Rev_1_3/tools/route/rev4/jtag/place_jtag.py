"""place_jtag.py -- relocate the JTAG-row movers' pads in a route model exactly as Altium places them (Fab B Rev 4).
Read-only on the project; writes only into <out_dir>.

    python -B tools/route/rev4/jtag/place_jtag.py <spec.json> <base_model.json> <out_dir>

spec.json (harness/specs/target.json is the owner's placement, harness/specs/null.json moves nothing):
    {"parts": {"JP4": {"x": 3.80,  "y": 21.00, "rot": 0},               component ORIGINS (Components6 X / Y), mm;
               "JP3": {"x": 11.42, "y": 21.00, "rot": 0},               rot in degrees CCW, a multiple of 90;
               "C11": {"x": 5.2999, "y": 22.34, "rot": 0, "layer": "BOTTOM"},   layer optional (= current side; a
               ...                                                       side change is refused)
               "R34": {"x": 14.42, "y": 17.59, "rot": 90}},
     "jp_bottom_land": 1.30}         JP3 / JP4 board-only Bottom land (mm, round / square as the pad); null = none
  Movers: JP3, JP4, C11, C12, C13, R34, R35.  A mover left out keeps its current placement.  JP3 / JP4 stay TOP.
base_model.json: normally tools/route/illustration/base.json (the CURRENT board; warned if it is not).

Writes into <out_dir>:
  base_moved.json   base_model with only the movers' pads relocated (x, y, w, h, layers), JP3 / JP4 pads carrying
                    "layer_wh": {"Bottom Layer": [land, land]} (the gates read the Bottom land from it; every other
                    layer keeps w / h = 1.524); tracks / vias untouched, NO keep-out pads.  This is the <base_moved>
                    of gate_jtag.py and the base a twin plan ("moves": []) applies to.
  model.json        base_moved + the X3 keep-outs as no-net obstacle pads (ref "KO", as no-PMOD prep.py and Fab B's
                    x3_3m prep did): the PcbDoc's Top keep-out fills (X3STRIP, SLOT1-8), keepouts.json's L5 G-rings
                    (through vias >= 0.63 from G1 / G2) and no-PMOD's KEEP list (strip from x 3.40, G1 bands).  ROUTER
                    input; gate_jtag.py strips KO pads if it is given this file.
  placement.json    current / new placement, pads before / after, the calibration, the no-PMOD comparison, the
                    patched pad records vs no-PMOD's, the keep-outs.
  comps_jtag.json   tools/route/illustration/comps.json with the movers' rot / layer set (body_check input).

Placement model (harness/jtaglib.py): pad = origin + R(rot) . (lx, s*ly), s = -1 on BOTTOM, sizes swap at 90 / 270;
local offsets from the CURRENT model and the PcbDoc's Components6.  Before writing:
  1. every pad of every instance of the movers' footprints on the board (1X03-NOSILK, C0402, C0603, R0402, 742C083 at
     rot 0 / 90 / 180 / 270, both sides) is predicted from Components6 and compared with the base model: > 0.0002 mm
     refuses;
  2. the no-PMOD board, where the same parts sit at the target sites: its pads are predicted from its own
     Components6 with THIS board's offsets, and (for each spec part at a no-PMOD site) from the spec, against the
     no-PMOD saved-board model: > 0.001 mm refuses;
  3. the movers' Pads6 records patched as the gate patches them (rotation, Bottom land) are compared with no-PMOD's
     records (rotation, per-side size and shape): a difference refuses when the spec part is at the no-PMOD site.
"""
import json
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'harness'))
import jtaglib as L  # noqa: E402


def die(msg):
    print('REFUSED: ' + msg)
    sys.exit(2)


def main():
    if len(sys.argv) != 4:
        print(__doc__)
        sys.exit(2)
    spec_p, base_p, out = sys.argv[1], sys.argv[2], sys.argv[3]
    spec = json.load(open(spec_p))
    parts = spec.get('parts', {})
    unknown = set(parts) - set(L.MOVERS)
    if unknown:
        die('spec names parts that are not JTAG-row movers: %s (movers: %s)' % (sorted(unknown), list(L.MOVERS)))
    land = spec.get('jp_bottom_land')
    M = json.load(open(base_p))
    M, nko = L.strip_ko(M)
    if nko:
        die('base model carries %d KO keep-out pads: give the board model, not a router model' % nko)
    warn = []
    base_md5 = L.md5(base_p)
    if base_md5 != L.CURRENT_MD5:
        warn.append('base model %s is not the CURRENT board model (%s); the gate compares against CURRENT'
                    % (base_md5, L.CURRENT_MD5))
    pcb_md5 = L.md5(L.PCB)
    if pcb_md5 != L.PCB_MD5:
        warn.append('PcbDoc md5 %s, expected %s (Components6 / Pads6 / fills read from it)' % (pcb_md5, L.PCB_MD5))

    # 1. footprint model, calibrated on the board
    cal, LOC, place = L.calibrate(M)
    if cal['mismatches'] or cal['max_err_mm'] > 2e-4:
        die('pad model does not reproduce the board: %s' % cal['mismatches'][:5])
    cur = {r: {k: place[r][k] for k in ('x', 'y', 'rot', 'layer')} for r in L.MOVERS}
    back = L.derive(M, LOC)
    for r in L.MOVERS:
        if abs(back[r]['x'] - cur[r]['x']) > 2e-4 or abs(back[r]['y'] - cur[r]['y']) > 2e-4 or back[r]['rot'] != cur[r]['rot'] \
                or back[r]['layer'] != cur[r]['layer']:
            die('%s: the base pads give %s, Components6 says %s' % (r, back[r], cur[r]))

    # new placement
    new = {}
    for r in L.MOVERS:
        s = dict(parts.get(r, {}))
        n = {'x': float(s.get('x', cur[r]['x'])), 'y': float(s.get('y', cur[r]['y'])),
             'rot': float(s.get('rot', cur[r]['rot'])) % 360.0, 'layer': str(s.get('layer', cur[r]['layer'])).upper()}
        if not L.is_quarter(n['rot']):
            die('%s rot %.3f is not a multiple of 90' % (r, n['rot']))
        n['rot'] = float(int(round(n['rot'] / 90.0)) * 90 % 360)
        if n['layer'] != cur[r]['layer']:
            die('%s: a side change (%s -> %s) is not part of this change and not modelled' % (r, cur[r]['layer'], n['layer']))
        new[r] = n
    moved_refs = [r for r in L.MOVERS if abs(new[r]['x'] - cur[r]['x']) > 2e-4 or abs(new[r]['y'] - cur[r]['y']) > 2e-4
                  or new[r]['rot'] != cur[r]['rot']]

    base_pads = {(p['ref'], p['pad']): p for p in M['pads']}
    moved = {}
    for r in L.MOVERS:
        for q in L.place_pads(base_pads, LOC, r, new[r]['x'], new[r]['y'], new[r]['rot'], new[r]['layer']):
            if land is not None and r in L.TH_MOVERS:
                if not (q['drill'] > 0.0 and land > q['drill'] + 0.15):
                    die('Bottom land %.3f on %s-%s (drill %.3f) is not a land' % (land, r, q['pad'], q['drill']))
                q['layer_wh'] = {'Bottom Layer': [round(float(land), 4), round(float(land), 4)]}
            moved[(q['ref'], q['pad'])] = q
    Bm = dict(M)
    Bm['pads'] = [moved.get((p['ref'], p['pad']), p) for p in M['pads']]
    back = L.derive(Bm, LOC)
    for r in L.MOVERS:
        b = back[r]
        if abs(b['x'] - round(new[r]['x'], 4)) > 2e-4 or abs(b['y'] - round(new[r]['y'], 4)) > 2e-4 or \
                b['rot'] != new[r]['rot'] or b['layer'] != new[r]['layer'] or b['err'] > 2e-4:
            die('round trip of %s gave %s, not %s' % (r, b, new[r]))

    # 2. no-PMOD board
    npc = L.nopmod_check(LOC, new)
    if npc['max_err_mm'] > 1e-3:
        die('the footprint model misses the no-PMOD board by %.4f mm (> 0.001): %s' % (
            npc['max_err_mm'], {r: (v.get('own_place_max_err'), v.get('spec_max_err')) for r, v in npc['parts'].items()}))
    at_np = [r for r in L.MOVERS if npc['parts'][r].get('spec_is_nopmod_site')]
    not_np = [r for r in moved_refs if r not in at_np]
    if not_np:
        warn.append('moved parts NOT at their no-PMOD site (no 0.001 mm cross-check for them): %s' % not_np)

    # 3. patched pad records vs no-PMOD's
    import silk_jtag as SK
    import sliver as SL
    P0 = SL.read_pcb(L.PCB)
    lands = {k: tuple(v['layer_wh']['Bottom Layer']) for k, v in moved.items() if v.get('layer_wh')}
    Pn = SK.patch_pcb(P0, cur, new, lands)
    NR = L.nopmod_pad_records()
    rec_rows, rec_bad = [], []
    for k in sorted(moved):
        if k[0] not in at_np:
            continue
        a, b = Pn['pads'][k], NR[k]
        ra = (round(a['rot'] % 360, 3), tuple(a['on']), tuple((s, round(a['per'][s]['sx'], 4), round(a['per'][s]['sy'], 4),
                                                                a['per'][s]['shape']) for s in ('Top', 'Bottom')))
        rb = (round(b['rot'] % 360, 3), tuple(b['on']), tuple((s, round(b['per'][s]['sx'], 4), round(b['per'][s]['sy'], 4),
                                                                b['per'][s]['shape']) for s in ('Top', 'Bottom')))
        rec_rows.append(('%s-%s' % k, ra, rb, ra == rb))
        if ra != rb:
            rec_bad.append('%s-%s patched %s, no-PMOD %s' % (k[0], k[1], ra, rb))
    if rec_bad:
        die('patched pad records differ from no-PMOD\'s: %s' % rec_bad[:4])
    O, sw, _ = SL.build(Bm, Pn)
    if sw:
        die('model pads disagree with the patched pad records: %s' % sw[:4])

    # keep-outs -> router model
    kos, K = L.x3_keepouts()
    os.makedirs(out, exist_ok=True)
    json.dump(Bm, open(os.path.join(out, 'base_moved.json'), 'w', newline='\n'))
    Rm = dict(Bm)
    Rm['pads'] = Bm['pads'] + L.ko_pads(kos)
    json.dump(Rm, open(os.path.join(out, 'model.json'), 'w', newline='\n'))
    D = json.load(open(L.COMPS))
    for c in D['comps']:
        if c['ref'] in new:
            c['rot'], c['layer'] = new[c['ref']]['rot'], new[c['ref']]['layer']
    json.dump(D, open(os.path.join(out, 'comps_jtag.json'), 'w', newline='\n'))
    rep = {
        'spec': os.path.abspath(spec_p), 'base_model': os.path.abspath(base_p), 'base_model_md5': base_md5,
        'pcb_md5': pcb_md5, 'current': cur, 'new': new, 'moved': moved_refs, 'jp_bottom_land': land,
        'jp_bottom_ring': round((land - 1.016) / 2, 4) if land is not None else None,
        'pads': {'%s-%s' % k: {f: moved[k].get(f) for f in ('net', 'x', 'y', 'w', 'h', 'layers', 'layer_wh')} for k in sorted(moved)},
        'pads_before': {'%s-%s' % k: {f: base_pads[k][f] for f in ('net', 'x', 'y', 'w', 'h', 'layers')} for k in sorted(moved)},
        'calibration': {k: v for k, v in cal.items() if k != 'mismatches'},
        'nopmod': npc, 'pad_records_vs_nopmod': rec_rows, 'keepouts': kos,
        'warnings': warn,
    }
    json.dump(rep, open(os.path.join(out, 'placement.json'), 'w', newline='\n'), indent=1)
    for w in warn:
        print('WARNING: ' + w)
    print('calibration: %d pads of %s predicted from Components6, max error %.5f mm' % (
        cal['pads_checked'], ', '.join(sorted(cal['by_pattern_side_rot'])), cal['max_err_mm']))
    print('no-PMOD board: max error %.5f mm (own placement + spec at no-PMOD sites: %s); pad records patched == '
          'no-PMOD\'s for %d pads' % (npc['max_err_mm'], at_np or 'none', len(rec_rows)))
    for r in L.MOVERS:
        c, n = cur[r], new[r]
        print('%-4s (%.4f, %.4f) rot %3.0f %-6s -> (%.4f, %.4f) rot %3.0f %s%s' % (
            r, c['x'], c['y'], c['rot'], c['layer'], n['x'], n['y'], n['rot'], n['layer'], '' if r in moved_refs else '  (unmoved)'))
    for k in sorted(moved):
        p, q = base_pads[k], moved[k]
        if (p['x'], p['y'], p['w'], p['h']) != (q['x'], q['y'], q['w'], q['h']) or q.get('layer_wh'):
            print('   %s-%-2s %-8s (%.4f, %.4f) -> (%.4f, %.4f) %.4fx%.4f%s' % (
                k[0], k[1], q['net'], p['x'], p['y'], q['x'], q['y'], q['w'], q['h'],
                ' Bottom land %s' % q['layer_wh']['Bottom Layer'] if q.get('layer_wh') else ''))
    print('keep-outs in model.json: %s' % ', '.join('%s %s' % (k['name'], k['layers'][0].split('-')[0]) for k in kos))
    print('wrote %s/{base_moved.json, model.json, placement.json, comps_jtag.json}' % out)


if __name__ == '__main__':
    main()
