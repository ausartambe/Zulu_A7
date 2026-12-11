"""place_ld6.py -- relocate LD6 / R136 pads in a route model exactly as Altium would place them (Fab B Rev 3, LD6 move).
Read-only on the project; writes only into <out_dir>.

    python -B tools/route/rev3/ld6/place_ld6.py <spec.json> <base_model.json> <out_dir>

spec.json:
    {"LD6":  {"x": 27.70, "y": 20.95, "rot": 0},                      (layer optional, must be "TOP")
     "R136": {"x": 27.10, "y": 21.60, "rot": 0, "layer": "TOP"}}     (layer "TOP" or "BOTTOM"; default TOP)
  x, y = the component ORIGIN in mm (LD6 and R136: the midpoint of their two pads), rot in degrees CCW, a multiple
  of 90.  A part left out of the spec keeps its current placement.
base_model.json: normally route/rev3/fix2/model_saved_eco.json (the CURRENT board; warned if it is not).

Writes into <out_dir>:
  base_moved.json   base_model with only LD6-K/A and R136-1/2 relocated (x, y, w, h, layers); tracks / vias untouched.
                    This is the <base_moved> of gate_ld6.py and the base a twin plan (moves []) applies to.
  placement.json    current and new placement, the four new pads, the moved LD6 cathode dot (centre, r, width,
                    outer radius), the free "LD6" label as it is now (text, h, stroke, font), and the calibration.
  comps_ld6.json    silk/comps_rev3.json with LD6 / R136 rot and layer set to the new placement (body_check input).

Pad model (harness/ld6lib.py): pad = origin + R(rot) . (lx, s*ly), s = -1 on BOTTOM; local offsets from the current
board: LD6-K (+0.8001, 0), LD6-A (-0.8001, 0) (so at rot 180 K is at -0.8001 x), R136-1 (-0.30, 0), R136-2 (+0.30, 0).
Before writing, every R0201 / C0201 / LED0603 pad on the board is predicted from Components6 and compared with the
base model (bottom R0201s at rot 0 / 180 / 270 included); a mismatch over 0.0002 mm refuses.
"""
import json
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'harness'))
import ld6lib as L  # noqa: E402


def die(msg):
    print('REFUSED: ' + msg)
    sys.exit(2)


def main():
    if len(sys.argv) != 4:
        print(__doc__)
        sys.exit(2)
    spec_p, base_p, out = sys.argv[1], sys.argv[2], sys.argv[3]
    spec = json.load(open(spec_p))
    unknown = set(spec) - set(L.MOVERS) - {'_comment', '_note'}
    if unknown:
        die('spec names parts that do not move: %s' % sorted(unknown))
    M = json.load(open(base_p))
    base_md5 = L.md5(base_p)
    warn = []
    if base_md5 != L.CURRENT_MD5:
        warn.append('base model %s is not the CURRENT board model (%s); the gate compares against CURRENT'
                    % (base_md5, L.CURRENT_MD5))
    pcb_md5 = L.md5(L.PCB)
    if pcb_md5 != L.PCB_MD5:
        warn.append('PcbDoc md5 %s, expected %s (dot / label / calibration read from it)' % (pcb_md5, L.PCB_MD5))

    # current placement: from the base pads, cross-checked with Components6
    cur = L.derive(M)
    comps = {c.get('SOURCEDESIGNATOR'): L.comp_place(c) for c in L.components()}
    for ref in L.MOVERS:
        c = comps[ref]
        d = cur[ref]
        if abs(c['x'] - d['x']) > 2e-4 or abs(c['y'] - d['y']) > 2e-4 or abs((c['rot'] - d['rot'] + 180) % 360 - 180) > 1e-3 \
                or c['layer'] != d['layer']:
            warn.append('%s in the base model %s differs from the PcbDoc Components6 %s' % (ref, d, c))
    cal = L.calibrate(M)
    if cal['mismatches'] or cal['max_pos_err_mm'] > 2e-4:
        die('pad model does not reproduce the board: %s' % cal['mismatches'][:5])

    # new placement
    new = {}
    for ref in L.MOVERS:
        s = dict(spec.get(ref, {}))
        n = {'x': float(s.get('x', cur[ref]['x'])), 'y': float(s.get('y', cur[ref]['y'])),
             'rot': float(s.get('rot', cur[ref]['rot'])) % 360.0, 'layer': str(s.get('layer', cur[ref]['layer'])).upper()}
        if not L.is_quarter(n['rot']):
            die('%s rot %.3f is not a multiple of 90' % (ref, n['rot']))
        n['rot'] = float(int(round(n['rot'] / 90.0)) * 90 % 360)
        if n['layer'] not in ('TOP', 'BOTTOM'):
            die('%s layer %r' % (ref, n['layer']))
        if ref == 'LD6' and n['layer'] != 'TOP':
            die('LD6 must stay on TOP (an activity LED has to be visible from the top)')
        new[ref] = n

    base_pads = {(p['ref'], p['pad']): p for p in M['pads']}
    for k, net in L.NETS.items():
        if base_pads[k]['net'] != net:
            die('%s-%s is on net %s, expected %s' % (k[0], k[1], base_pads[k]['net'], net))
    moved = {}
    for ref in L.MOVERS:
        for q in L.place_pads(base_pads, ref, new[ref]['x'], new[ref]['y'], new[ref]['rot'], new[ref]['layer']):
            moved[(q['ref'], q['pad'])] = q
    Bm = dict(M)
    Bm['pads'] = [moved.get((p['ref'], p['pad']), p) for p in M['pads']]
    # round trip: the pads must give back the placement
    back = L.derive(Bm)
    for ref in L.MOVERS:
        b = back[ref]
        if abs(b['x'] - round(new[ref]['x'], 4)) > 2e-4 or abs(b['y'] - round(new[ref]['y'], 4)) > 2e-4 or \
                b['rot'] != new[ref]['rot'] or b['layer'] != new[ref]['layer']:
            die('round trip of %s gave %s, not %s' % (ref, b, new[ref]))

    # cathode dot + label (PcbDoc)
    dot, label, other = L.ld6_silk()
    if other:
        warn.append('movers own other overlay: %s (not moved here)' % other)
    dx, dy = L.owned_move(dot['cx'], dot['cy'], 'LD6', new, cur)
    outer = dot['r'] + dot['w'] / 2
    os.makedirs(out, exist_ok=True)
    json.dump(Bm, open(os.path.join(out, 'base_moved.json'), 'w', newline='\n'))
    D = json.load(open(L.COMPS_REV3))
    for c in D['comps']:
        if c['ref'] in new:
            c['rot'] = new[c['ref']]['rot']
            c['layer'] = new[c['ref']]['layer']
    json.dump(D, open(os.path.join(out, 'comps_ld6.json'), 'w', newline='\n'))
    rep = {
        'spec': os.path.abspath(spec_p), 'base_model': os.path.abspath(base_p), 'base_model_md5': base_md5,
        'pcb_md5': pcb_md5, 'current': cur, 'new': new,
        'pads': {'%s-%s' % k: {f: moved[k][f] for f in ('net', 'x', 'y', 'w', 'h', 'layers')} for k in sorted(moved)},
        'pads_before': {'%s-%s' % k: {f: base_pads[k][f] for f in ('net', 'x', 'y', 'w', 'h', 'layers')} for k in sorted(moved)},
        'dot': {'from': [round(dot['cx'], 4), round(dot['cy'], 4)], 'x': round(dx, 4), 'y': round(dy, 4),
                'r': round(dot['r'], 4), 'width': round(dot['w'], 4), 'outer_radius': round(outer, 4),
                'layer': 'Top Overlay', 'owner': 'LD6',
                'rule': 'rotated about the LD6 origin by %+.0f deg, then translated with it' % (new['LD6']['rot'] - cur['LD6']['rot'])},
        'label_now': {k: (round(label[k], 4) if isinstance(label[k], float) else label[k])
                      for k in ('text', 'x', 'y', 'rot', 'h', 'stroke', 'font_kind', 'stroke_font_type', 'mirrored')},
        'calibration': {k: v for k, v in cal.items() if k != 'mismatches'},
        'warnings': warn,
    }
    json.dump(rep, open(os.path.join(out, 'placement.json'), 'w', newline='\n'), indent=1)
    for w in warn:
        print('WARNING: ' + w)
    print('calibration: %d R0201/C0201/LED0603 pads predicted from Components6, max error %.4f mm'
          % (cal['pads_checked'], cal['max_pos_err_mm']))
    for ref in L.MOVERS:
        c, n = cur[ref], new[ref]
        print('%-5s (%.4f, %.4f) rot %3.0f %-6s -> (%.4f, %.4f) rot %3.0f %s' % (ref, c['x'], c['y'], c['rot'], c['layer'],
                                                                             n['x'], n['y'], n['rot'], n['layer']))
    for k in sorted(moved):
        p, q = base_pads[k], moved[k]
        print('   %s-%-2s %-12s (%.4f, %.4f) -> (%.4f, %.4f) %.2fx%.2f %s' % (k[0], k[1], q['net'], p['x'], p['y'], q['x'], q['y'],
                                                                         q['w'], q['h'], q['layers'][0]))
    print('LD6 dot (%.4f, %.4f) -> (%.4f, %.4f), r %.4f width %.4f (outer radius %.4f)'
          % (dot['cx'], dot['cy'], dx, dy, dot['r'], dot['w'], outer))
    print('LD6 label now (%.4f, %.4f) rot %.0f, h %.4f stroke %.4f, %s font' % (label['x'], label['y'], label['rot'], label['h'],
                                                                         label['stroke'], label['font_kind']))
    print('wrote %s/{base_moved.json, placement.json, comps_ld6.json}' % out)


if __name__ == '__main__':
    main()
