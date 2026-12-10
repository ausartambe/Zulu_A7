"""LD6 / R136 site legality and the FT-RXTX-LED via-in-pad question. READ-ONLY.

    python -B tools/route/rev3/prep/scripts/site_check.py        -> prep/site_check.json

Needs prep/ outputs (base_new.json, after_rip_noko.json, keepouts.json) and prep/board_read.json.
LD6 (LED0603, 0.9 x 0.9 pads at +-0.80) at (35.50, 20.00) rot 180; R136 (R0201, 0.3 x 0.3 pads at +-0.30) at the
prep spot (prep.R136_TO, 'decided') and at the other owner spot (prep.R136_ALT, 'r136_alternative'). Checks
  pads    against every Top / through pad of another part (other net >= 0.09; same net listed), the predicted USB
          pair copper (>= 0.09) and the after-rip Top copper of other nets (>= 0.09);
  bodies  tools/body_check.build on the moved board (LD6 1.60 x 0.80, R136 0.60 x 0.30 nominal): body-body >= 0.254
          (Component Clearance), max bodies not overlapping, body-pad >= 0.10;
  edge    pads >= 0.40 from the board edge;
  silk    LD6's own pin-1 dot (Top Overlay arc, moves with the part) against every Top mask opening (pad + 0.05) and
          every printing Top silk (>= 0.254); the free 'LD6' label (36.8, 20.0) against the new pads; candidate dot
          spots next to LD6-K when the moved dot fails;
  VIP     a Top-L2 + L2-L3 laser stack (0.30 / 0.15, the router's stack_top, as on U2-61 / U2-63) inside U2-54 and
          U2-55, and one at LD6-K, scanned along the pad: Top land vs other-net pads / copper >= 0.09, L2 / L3 lands
          vs after-rip copper >= 0.09 (SDRAM inner 0.10), hole-to-hole >= 0.24 to every via sharing a layer, and the
          L2 void (land + 0.09) >= 0.10 from the predicted USB pair copper.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import prep as P  # noqa: E402

C, R = P.C, P.R
sys.path.insert(0, P.TOOLS)
import body_check as BC  # noqa: E402

MASK = 0.05
SILK = 0.254
STACK_TOP = [('Top Layer', 'L2-GND', 0.30, 0.15), ('L2-GND', 'L3-SIG', 0.30, 0.15)]


def J(n):
    M = json.load(open(os.path.join(P.PREP, n)))
    for v in M.get('vias', []):
        v['span'] = list(v['span'])
    return M


def mbox(p):
    b = P.pbox(p)
    return (b[0] - MASK, b[1] - MASK, b[2] + MASK, b[3] + MASK)


def pad_report(pads, BN, AR, pair):
    out = []
    for p in pads:
        rows = []
        for q in BN['pads']:
            if q['ref'] == p['ref'] or not set(P.pad_layers(q)) & set(P.pad_layers(p)):
                continue
            g = P.gap_pad_pad(p, q)
            if g < 0.6:
                rows.append((round(g, 4), 'pad ' + P.pdesc(q), q['net'] == p['net']))
        for t in AR['tracks']:
            if t['layer'] in P.pad_layers(p) and t['net'] != p['net']:
                g = P.gap_pad_track(p, t)
                if g < 0.4:
                    rows.append((round(g, 4), 'track ' + P.tdesc(t), False))
        for v in AR['vias']:
            if set(v['span']) & set(P.pad_layers(p)) and v['net'] != p['net']:
                g = P.gap_pad_via(p, v)
                if g < 0.4:
                    rows.append((round(g, 4), 'via ' + P.vdesc(v), False))
        for s in pair:
            g = P.gap_pad_track(p, s)
            if g < 0.8:
                rows.append((round(g, 4), 'predicted ' + P.tdesc(s), False))
        rows.sort()
        worst_other = min((r[0] for r in rows if not r[2]), default=None)
        out.append({'pad': P.pdesc(p), 'edge_mm': round(P.edge_gap_box(*P.pbox(p)), 4),
                    'min_gap_other_net': worst_other, 'ok': (worst_other is None or worst_other >= 0.09 - 1e-4) and
                    P.edge_gap_box(*P.pbox(p)) >= P.EDGE_MIN, 'nearest': rows[:6]})
    return out


def body_report(BN, D, refs):
    MM = dict(BN)
    MM['pads'] = [p for p in BN['pads'] if p['ref'] != 'X2']
    parts = BC.build(MM, D)
    res = BC.check(parts, set(refs), 0.10)
    top = parts['Top']
    near = []
    for r in refs:
        for b in top[r]['body']:
            for o, v in top.items():
                if o == r:
                    continue
                for c in v['body']:
                    near.append((round(BC.gap(b, c), 4), r, o))
                for pb, q in v['pads']:
                    near.append((round(BC.gap(b, pb), 4), r, '%s-%s pad' % (o, q['pad'])))
    near.sort()
    comp = [n for n in near if 'pad' not in n[2]]
    return {'body_check_findings_gap_0.10': [list(x) for x in res],
            'component_clearance_0.254_fail': [list(n) for n in comp if n[0] < 0.254 - 1e-4],
            'nearest': [list(n) for n in near[:10]], 'bodies': {r: top[r]['body'] for r in refs}}


def via_ok(x, y, net, BN, AR, pair, vias_all):
    """the router's stack_top at (x, y) for net: -> (ok, worst margin, why)"""
    worst, why = 9.0, ''
    for frm, to, size, hole in STACK_TOP:
        span = P.STACK[P.STACK.index(frm):P.STACK.index(to) + 1]
        v = {'net': net, 'x': x, 'y': y, 'size': size, 'hole': hole, 'span': span}
        for l in span:
            for q in BN['pads']:
                if l in P.pad_layers(q) and q['net'] != net:
                    g = P.gap_pad_via(q, v) - P.clr(q['net'], net, l)
                    if g < worst:
                        worst, why = g, '%s land to pad %s' % (l, P.pdesc(q))
            for t in AR['tracks']:
                if t['layer'] == l and t['net'] != net:
                    g = P.gap_track_via(t, v) - P.clr(t['net'], net, l)
                    if g < worst:
                        worst, why = g, '%s land to %s' % (l, P.tdesc(t))
            for o in AR['vias']:
                if l in o['span'] and o['net'] != net:
                    g = math.hypot(o['x'] - x, o['y'] - y) - o['size'] / 2 - size / 2 - P.clr(o['net'], net, l)
                    if g < worst:
                        worst, why = g, '%s land to via %s' % (l, P.vdesc(o))
        for o in vias_all:
            if set(o['span']) & set(span):
                d = math.hypot(o['x'] - x, o['y'] - y)
                if d < 1e-6 and o['net'] == net:
                    continue
                g = d - o['hole'] / 2 - hole / 2 - P.HOLE_HOLE
                if g < worst:
                    worst, why = g, 'hole-to-hole to via %s' % P.vdesc(o)
        for q in BN['pads']:
            if q['drill'] and set(P.pad_layers(q)) & set(span):
                g = P.hole_gap_pad_via(q, v) - P.HOLE_HOLE
                if g < worst:
                    worst, why = g, 'hole-to-hole to pad %s' % P.pdesc(q)
    for s in pair:                       # L2 void (land + 0.09) to the pair copper
        g = P.gap_track_via(s, {'x': x, 'y': y, 'size': 0.30}) - R.CLEAR - P.L2_UNDER
        if g < worst:
            worst, why = g, 'L2 void to predicted %s' % s['net']
    return worst >= -1e-4, round(worst, 4), why


def main():
    BN, AR = J('base_new.json'), J('after_rip_noko.json')
    KO = json.load(open(os.path.join(P.PREP, 'keepouts.json')))
    pair = KO['usb_pair_predicted']
    B = P.load_board_read()
    comps = B['components']
    base = P.load_base()
    D = json.load(open(os.path.join(P.TOOLS, 'route', 'release_gate', 'comps.json')))
    out = {'_note': __doc__.split('\n\n')[0]}
    # ---- decided site
    ld6 = [p for p in BN['pads'] if p['ref'] == 'LD6']
    r136 = [p for p in BN['pads'] if p['ref'] == 'R136']
    D2 = json.loads(json.dumps(D))
    for c in D2['comps']:
        if c['ref'] == 'LD6':
            c['rot'] = P.LD6_TO[2]
        if c['ref'] == 'R136':
            c['rot'] = P.R136_TO[2]
    out['decided'] = {'LD6': {p['pad']: [p['x'], p['y']] for p in ld6}, 'R136': {p['pad']: [p['x'], p['y']] for p in r136},
                      'pads': pad_report(ld6 + r136, BN, AR, pair), 'bodies': body_report(BN, D2, ('LD6', 'R136'))}
    # ---- the other R136 spot (prep.R136_ALT): same model with R136 replaced
    alt = [n for _, n in P.place_pads(base, comps, 'R136', P.R136_ALT)]
    BN2 = dict(BN)
    BN2['pads'] = [p for p in BN['pads'] if p['ref'] != 'R136'] + alt
    D3 = json.loads(json.dumps(D2))
    for c in D3['comps']:
        if c['ref'] == 'R136':
            c['rot'] = P.R136_ALT[2]
    out['r136_alternative'] = {'R136': {p['pad']: [p['x'], p['y']] for p in alt}, 'pads': pad_report(alt, BN2, AR, pair),
                               'bodies': body_report(BN2, D3, ('LD6', 'R136'))}
    # ---- silk
    masks = [(P.pdesc(q), mbox(q)) for q in BN['pads'] if 'Top Layer' in P.pad_layers(q)]
    silk = [o for o in B['overlay'] if o['layer'] == 'Top Overlay' and (o['kind'] != 'text' or o['prints'])]
    dot = [o for o in B['overlay'] if o['owner'] == 'LD6' and o['kind'] == 'arc'][0]
    mv = next(m for m in json.load(open(os.path.join(P.PREP, 'moves.json')))['components'].values() if m['ref'] == 'LD6')
    ddx, ddy = mv['dx'], mv['dy']
    nb = [dot['box'][0] + ddx, dot['box'][1] + ddy, dot['box'][2] + ddx, dot['box'][3] + ddy]
    others = [o for o in silk if o is not dot and not (o['owner'] is None and o['kind'] == 'text' and o['text'] == 'LD6')
              and o['owner'] not in ('LD6',)]

    def silk_gaps(box):
        gm = min(((BC.gap(box, m), n) for n, m in masks), key=lambda z: z[0])
        gs = min(((BC.gap(box, o['box']), '%s %s %s' % (o['kind'], o.get('text', ''), o['owner'])) for o in others),
                 key=lambda z: z[0])
        return gm, gs
    gm, gs = silk_gaps(nb)
    lab = [o for o in silk if o['owner'] is None and o['kind'] == 'text' and o['text'] == 'LD6'][0]
    lab_m = min(((BC.gap(lab['box'], mbox(q)), P.pdesc(q)) for q in ld6 + r136), key=lambda z: z[0])
    top_bodies = [b for r, v in BC.build(dict(BN, pads=[p for p in BN['pads'] if p['ref'] != 'X2']), D2)['Top'].items()
                  for b in v['body']]
    K = [p for p in ld6 if p['pad'] == 'K'][0]
    cands = []
    for ix in range(-40, 41):
        for iy in range(-40, 41):
            cx, cy = round(K['x'] + ix * 0.025, 4), round(K['y'] + iy * 0.025, 4)
            if cx > K['x']:
                continue                                # the dot goes on the cathode side
            bx = (cx - 0.2, cy - 0.2, cx + 0.2, cy + 0.2)
            if min(bx[0], bx[1], P.W - bx[2], P.H - bx[3]) < 0.3:
                continue
            if any(BC.gap(bx, b) < 0.0 for b in top_bodies):
                continue
            a, b2 = silk_gaps(bx)
            if a[0] < SILK - 1e-4 or b2[0] < SILK - 1e-4:
                continue
            over_pair = min(P.gap_track_track({'x1': cx, 'y1': cy, 'x2': cx, 'y2': cy, 'w': 0.4}, s) for s in pair)
            d = math.hypot(cx - K['x'], cy - K['y'])
            cands.append({'centre': [cx, cy], 'dist_to_K': round(d, 3), 'mask_gap': round(a[0], 3), 'silk_gap': round(b2[0], 3),
                          'gap_to_pair_copper': round(over_pair, 3)})
    cands.sort(key=lambda c: (c['gap_to_pair_copper'] < 0, c['dist_to_K']))
    out['silk'] = {'ld6_dot_moved': {'from_box': dot['box'], 'to_box': [round(v, 4) for v in nb],
                                     'mask_gap': [round(gm[0], 4), gm[1]], 'silk_gap': [round(gs[0], 4), gs[1]],
                                     'ok': gm[0] >= SILK - 1e-4 and gs[0] >= SILK - 1e-4},
                   'ld6_dot_candidates_r0.2': cands[:8],
                   'free_label_LD6': {'box': lab['box'], 'gap_to_new_LD6_R136_masks': [round(lab_m[0], 4), lab_m[1]],
                                      'ok': lab_m[0] >= SILK - 1e-4,
                                      'note': 're-place with tools/route/led_labels/find_spots.py on the routed board'}}
    # ---- via-in-pad scans
    vias_all = AR['vias']
    vip = {}
    for ref, pad in (('U2', '54'), ('U2', '55'), ('LD6', 'K')):
        p = [q for q in BN['pads'] if q['ref'] == ref and q['pad'] == pad][0]
        rows = []
        n = 0
        for ix in range(-8, 9):
            for iy in range(-16, 17):
                x, y = round(p['x'] + ix * 0.025, 4), round(p['y'] + iy * 0.025, 4)
                if C.pad_point(p, x, y) > 1e-4:
                    continue
                n += 1
                ok, m, why = via_ok(x, y, p['net'], BN, AR, pair, vias_all)
                rows.append({'at': [x, y], 'ok': ok, 'margin': m, 'limit': why})
        rows.sort(key=lambda r: -r['margin'])
        vip['%s-%s' % (ref, pad)] = {'pad': P.pdesc(p), 'positions_tried': n, 'legal': sum(r['ok'] for r in rows),
                                     'best': rows[:5], 'centre': next(r for r in rows if r['at'] == [p['x'], p['y']])}
    out['via_in_pad'] = vip
    json.dump(out, open(os.path.join(P.PREP, 'site_check.json'), 'w', newline='\n'), indent=1)
    for k in ('decided', 'r136_alternative'):
        print('==', k)
        for r in out[k]['pads']:
            print('  %-34s ok %s min other-net gap %s edge %.2f; nearest %s' % (r['pad'], r['ok'], r['min_gap_other_net'],
                                                                              r['edge_mm'], r['nearest'][:3]))
        print('  bodies: findings %s; comp-clearance fails %s; nearest %s' % (
            out[k]['bodies']['body_check_findings_gap_0.10'], out[k]['bodies']['component_clearance_0.254_fail'],
            out[k]['bodies']['nearest'][:4]))
    print('== silk', json.dumps(out['silk'], indent=1)[:2500])
    for k, v in vip.items():
        print('== VIP %s: %d/%d legal; centre %s; best %s' % (k, v['legal'], v['positions_tried'], v['centre'], v['best'][:2]))


if __name__ == '__main__':
    main()
