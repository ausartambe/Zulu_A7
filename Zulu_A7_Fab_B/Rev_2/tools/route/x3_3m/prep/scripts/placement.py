"""Fab B Rev 2 X3 swap (2026-12-03): placement plan + body gate on the PREDICTED board.

    python tools/route/x3_3m/prep/scripts/placement.py [--patched-body-check DIR]

Reads prep/base_cur.json, prep/base_new.json (scripts/prep.py), prep/comps_cur.json / comps_new.json (comps.json format:
TARGET parts as read by KiCad from md5 f3a2a8a8; comps_new = X3 footprint 3M-2908-05WB-MG, mech = tools/body_mech.json).
Writes tools/route/x3_3m/placement.json and prep/body_gate.json. Exact Altium numbers (Components6 / Texts6 of md5
f3a2a8a8, tools/sync_altium_read.py) are the constants below.
"""
import argparse
import importlib
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PREP = os.path.dirname(HERE)
X3DIR = os.path.dirname(PREP)
TOOLS = os.path.dirname(os.path.dirname(X3DIR))

FP = {str(k): (5.76 - (8 - k) * 1.10, {2: 3.20, 4: 3.80, 6: 3.80}.get(k, 3.60), 0.80, 1.50) for k in range(1, 9)}
FP.update({'G1': (-6.60, 7.45, 1.40, 1.90), 'G2': (6.55, 6.45, 1.40, 1.90), 'G3': (-0.75, -6.70, 1.80, 1.40),
           'G4': (4.95, -6.70, 1.80, 1.40)})
NETS = {'1': 'SD-DAT2', '2': 'SD-DAT3', '3': 'SD-CMD', '4': 'VCC3V3', '5': 'SD-CLK', '6': 'GND', '7': 'SD-DAT0',
        '8': 'SD-DAT1', 'G1': 'GND', 'G2': 'GND', 'G3': 'GND', 'G4': 'GND'}
X3_ALT = (8.79999764, 12.4750068)        # Altium Components6, md5 f3a2a8a8 (Hirose; the ECO keeps origin + rotation)
X3_NEW = (8.900000, 12.700000)
BTN_ALT = (18.00003004, 12.92002496)
BTN_DX = 0.475
BTN_DESIG = (16.93354754, 9.06775936)    # Texts6, 0.8 mm / 0.1524, rotation 0, manual position
X3_DESIG = (2.6584656, 19.05007874)      # Texts6; after the move it would sit on G2 -> (4.50, 20.20) as on Rev 4
X3_DESIG_NEW = (4.50, 20.20)


def rot90(o, fx, fy):
    return o[0] - fy, o[1] + fx


def box(p):
    return (p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2)


def gap(a, b):
    dx = max(a[0] - b[2], b[0] - a[2])
    dy = max(a[1] - b[3], b[1] - a[3])
    if dx < 0 and dy < 0:
        return max(dx, dy)
    return math.hypot(max(dx, 0), max(dy, 0))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--patched-body-check', default='', help='folder with body_check.py carrying the Rev 4 extra-box lines')
    a = ap.parse_args()
    bn = json.load(open(os.path.join(PREP, 'base_new.json')))
    bc = json.load(open(os.path.join(PREP, 'base_cur.json')))
    Dn = json.load(open(os.path.join(PREP, 'comps_new.json')))
    Dc = json.load(open(os.path.join(PREP, 'comps_cur.json')))
    rip = json.load(open(os.path.join(PREP, 'rip.json')))
    ko = json.load(open(os.path.join(PREP, 'keepouts.json')))

    # ---- pads: after the ECO (about the Hirose origin) and after FabB_X3Place
    after_eco = {k: [round(c, 6) for c in rot90(X3_ALT, fx, fy)] for k, (fx, fy, sx, sy) in FP.items()}
    after = {k: [round(c, 6) for c in rot90(X3_NEW, fx, fy)] for k, (fx, fy, sx, sy) in FP.items()}
    size = {k: [sy, sx] for k, (fx, fy, sx, sy) in FP.items()}        # board w, h at rotation 90
    newx3 = {p['pad']: p for p in bn['pads'] if p['ref'] == 'X3'}
    for k in FP:
        assert abs(newx3[k]['x'] - after[k][0]) < 1e-3 and abs(newx3[k]['y'] - after[k][1]) < 1e-3, k
    btn_cur = {p['pad']: p for p in bc['pads'] if p['ref'] == 'BTN'}
    btn_new = {p['pad']: p for p in bn['pads'] if p['ref'] == 'BTN'}
    for k in btn_cur:
        assert abs(btn_new[k]['x'] - btn_cur[k]['x'] - BTN_DX) < 1e-3

    # ---- bodies (body_check model, with the extra box added here explicitly)
    sys.path.insert(0, TOOLS)
    import body_check as BC
    parts_new = BC.build(bn, Dn)['Top']
    m = Dn['mech']['X3']
    xs = [b for b in (box(p) for p in newx3.values())]
    ext = (min(b[0] for b in xs), min(b[1] for b in xs), max(b[2] for b in xs), max(b[3] for b in xs))
    o = m['off']
    x3_body = (ext[0] + o[0], ext[1] + o[1], ext[2] + o[2], ext[3] + o[3])
    x3_tab = tuple([ext[0] + m['extra'][0][0], ext[1] + m['extra'][0][1], ext[0] + m['extra'][0][2], ext[1] + m['extra'][0][3]])
    assert all(abs(u - v) < 1e-3 for u, v in zip(x3_body, (1.80, 5.70, 16.00, 19.70))), x3_body
    assert all(abs(u - v) < 1e-3 for u, v in zip(x3_tab, (0.80, 5.70, 1.80, 10.10))), x3_tab
    btn_body = parts_new['BTN']['body'][0]
    near = []
    for ref, P in sorted(parts_new.items()):
        if ref in ('X3', 'BTN'):
            continue
        for who, B in (('X3 body', x3_body), ('X3 lock housing', x3_tab), ('BTN body', btn_body)):
            for b in P['body']:
                g = gap(B, b)
                if g < 3.0:
                    near.append({'what': '%s to %s body' % (who, ref), 'gap_mm': round(g, 3)})
            for pb, p in P['pads']:
                g = gap(B, pb)
                if g < 3.0:
                    near.append({'what': '%s to %s-%s pad' % (who, ref, p['pad']), 'gap_mm': round(g, 3)})
    near.append({'what': 'X3 body to BTN body', 'gap_mm': round(gap(x3_body, btn_body), 3)})
    for k in ('G3', 'G4'):
        near.append({'what': 'BTN body to X3-%s pad' % k, 'gap_mm': round(gap(btn_body, box(newx3[k])), 3)})
    for k in btn_new:
        near.append({'what': 'X3 body to BTN-%s pad' % k, 'gap_mm': round(gap(x3_body, box(btn_new[k])), 3)})
    # copper gaps of the new pads to other parts' Top pads
    cu = []
    for p in list(newx3.values()) + list(btn_new.values()):
        best = (9e9, None)
        for q in bn['pads']:
            if q['ref'] == p['ref'] or not (set(q['layers'] or ['Top Layer']) & {'Top Layer'}):
                continue
            g = gap(box(p), box(q))
            if g < best[0]:
                best = (g, '%s-%s(%s)' % (q['ref'], q['pad'], q['net']))
        cu.append({'pad': '%s-%s(%s)' % (p['ref'], p['pad'], p['net']), 'nearest_other_top_pad': best[1],
                   'gap_mm': round(best[0], 3)})
    edge_cu = min(min(b[0], b[1], 69.85 - b[2], 25.4 - b[3]) for b in (box(p) for p in newx3.values()))

    # ---- body gate: predicted board, stock TARGET body_check and (optional) the Rev 4 extra-box version
    import release_body_gate as G
    gates = {}
    for name, M, D in (('current_board', bc, Dc), ('predicted_stock_body_check', bn, Dn)):
        try:
            f, w = G.judge(M, D, 0.10, name, quiet=True)
            gates[name] = {'fail': f, 'warn': w}
        except RuntimeError as e:
            gates[name] = {'fail': [str(e)], 'warn': []}
    if a.patched_body_check:
        sys.path.insert(0, a.patched_body_check)
        for mod in ('body_check', 'release_body_gate'):
            sys.modules.pop(mod, None)
        BC2 = importlib.import_module('body_check')
        G2 = importlib.import_module('release_body_gate')
        assert os.path.dirname(os.path.abspath(BC2.__file__)) == os.path.abspath(a.patched_body_check)
        try:
            f, w = G2.judge(bn, Dn, 0.10, 'predicted_patched', quiet=True)
            gates['predicted_with_extra_box'] = {'fail': f, 'warn': w}
        except RuntimeError as e:
            gates['predicted_with_extra_box'] = {'fail': [str(e)], 'warn': []}
        pt = BC2.build(bn, Dn)['Top']['X3']['body']
        gates['predicted_with_extra_box']['x3_bodies'] = [[round(c, 4) for c in b] for b in pt]
        sys.path.remove(a.patched_body_check)
    for k, g in gates.items():
        g['new_vs_current'] = sorted(set(g['warn']) - set(gates['current_board']['warn']))
    json.dump(gates, open(os.path.join(PREP, 'body_gate.json'), 'w'), indent=1)

    # ---- placement.json
    pl = {
        '_note': 'Fab B Rev 2 X3 swap (2026-12-03): what FabB_X3Place.pas must produce after the ECO footprint swap '
                 '(X3 DM3D-SF -> 3M-2908-05WB-MG about the Hirose origin, rotation 90 kept). Board frame mm, origin '
                 'lower-left (0,0), y up = Brd.XOrigin/YOrigin + value in the scripts. Source of every X3 number: '
                 'no-PMOD Rev 4 final board (Zulu_a7_no_pmod.PcbDoc md5 f13a8769; X3 (8.89999744, 12.70000762) rot 90; '
                 'BTN (18.47503036, 12.92002496) rot 90) and its zulu_a7.PcbLib (md5 9cf6d3d5).',
        'board_before': 'zulu_a7_fab_b.PcbDoc md5 f3a2a8a86630771a5fa425d7240db874 (= origin/master ef21493)',
        'parts': [
            {'ref': 'X3', 'side': 'Top', 'rot': 90, 'footprint_before': 'DM3D-SF', 'footprint': '3M-2908-05WB-MG',
             'origin_before': list(X3_ALT), 'origin_after_eco': list(X3_ALT), 'x': X3_NEW[0], 'y': X3_NEW[1],
             'dx': round(X3_NEW[0] - X3_ALT[0], 8), 'dy': round(X3_NEW[1] - X3_ALT[1], 8),
             'reasons': [
                 'card mouth WEST at the board edge (rotation 90: footprint +Y -> board -X); the DM3D-SF mouth faced east '
                 'into BTN/LEDs/U2 with its contact tails on the mouth side',
                 'no-PMOD Rev 4 final placement (8.90, 12.70): G1 copper 0.50 mm from the west edge (V-score rule >= 0.40), '
                 'lock-housing face at x 0.80 -> locked card 0.80 mm proud, ejected 4.60 mm proud, pushed-in end 0.10 mm '
                 'inside the edge (TS-2197-02 sheet 2: 0.70 / 1.60 / 5.40 REF from the 15.20 lock-post datum)',
                 'further west is impossible (G1 would break the 0.40 mm edge rule at x < 8.80); TARGET has no JTAG row '
                 'here, and the north/south X2 rows (y 1.27 / 24.13) are clear of the body (y 5.70..19.70)',
                 'y 12.70 as Rev 4: X2 label silk rows (y 2.41..3.56 and 21.88..23.34) clear; the prohibition strip '
                 '(y 19.35..19.95) stays under the shell flange'],
             'pads_after_eco': after_eco, 'pad_xy': after, 'pad_size_board_wh': size, 'pad_nets': NETS,
             'body_mech13': {'main': [1.80, 5.70, 16.00, 19.70], 'lock_housing': [0.80, 5.70, 1.80, 10.10],
                             'height_mm': 1.85, 'note': 'two extruded bodies, Top, standoff 0 (Rev 4 NoPmodX3Body + NoPmodX3Tab)'},
             'designator': {'before': list(X3_DESIG), 'visible_before': True, 'after': list(X3_DESIG_NEW), 'rot': 0,
                            'visible_after': True, 'why': 'the moved designator would sit on G2 (x 1.50..3.40, y 18.55..19.95); '
                            '(4.50, 20.20) is Rev 4\'s anchor: 0.25 mm above the strip, ~0.8 mm below the X2 label row'},
             'comment_visible_after': False},
            {'ref': 'BTN', 'side': 'Top', 'rot': 90, 'footprint': 'PTS810', 'origin_before': list(BTN_ALT),
             'x': round(BTN_ALT[0] + BTN_DX, 8), 'y': BTN_ALT[1], 'dx': BTN_DX, 'dy': 0.0,
             'reasons': [
                 'Rev 4 resolution for the identical local layout (TARGET BTN/C158/LD0-LD5/R135 = Rev 4 before its '
                 '2026-11-25 BTN centring; owner asked for BTN centred between the X3 shell and the LEDs)',
                 'at 18.00 the BTN body (x 16.40) is 0.40 mm from the X3 shell (x 16.00) and 0.10 mm from X3-G3 copper '
                 '(x 16.30): G3 solder fillet under the BTN body edge; at 18.475 both gaps are 0.875 / 0.575 mm',
                 'R135 (20.53) keeps 0.305 mm body gap (Component Clearance 0.254), LD anodes 0.875 mm, C158 1.18 mm'],
             'pad_xy': {k: [btn_new[k]['x'], btn_new[k]['y']] for k in sorted(btn_new)},
             'pads_before': {k: [btn_cur[k]['x'], btn_cur[k]['y']] for k in sorted(btn_cur)},
             'designator': {'before': list(BTN_DESIG), 'after': [round(BTN_DESIG[0] + BTN_DX, 8), BTN_DESIG[1]],
                            'rot': 0, 'visible': True, 'why': 'follows the part (+0.475 x), as Rev 4 NoPmodBtnLabel9'},
             'variant': 'prep.py --keep-btn leaves BTN at 18.00 (26 opens on 12 nets instead of 31 on 15)'}],
        'unchanged_checked': ['C158 (18.10, 16.65) rot 270', 'R135 (20.53, 14.185) rot 90', 'LD0..LD5 (22.20, ...)',
                              'X2 rows y 1.27 / 24.13', 'U2, X4, X1 (x >= 26)', 'bottom parts under X3 (U8, U7, L3, L8, L9, '
                              'C147-C151, C160-C168, R34, R103, R108, R113-R118, C78, C80, C84): Bottom side, no body '
                              'interaction with a Top socket; their GND/VU vias are handled in prep/rip.json'],
        'card': {'width_y': [8.45, 19.45], 'mouth_x_body_edge': 1.80, 'lock_housing_face_x': 0.80, 'board_edge_x': 0.0,
                 'outer_end_x': {'pushed_in': 0.10, 'locked': -0.80, 'ejected': -4.60},
                 'note': 'card 11.0 x 15.0; outer end = 0.80 - (0.70 / 1.60 / 5.40); width band from sheet 2 (card '
                         'centre line 1.25 mm toward +X of the body centre)'},
        'keepouts': ko['keepouts'],
        'clearances': {'near_bodies_and_pads': sorted(near, key=lambda r: r['gap_mm'])[:25],
                       'new_pad_copper_to_other_top_pads': sorted(cu, key=lambda r: r['gap_mm'])[:8],
                       'x3_copper_to_board_edge_mm': round(edge_cu, 3), 'x3_lock_housing_to_board_edge_mm': 0.80},
        'body_gate': {k: {'fail': len(v['fail']), 'warn': len(v['warn']), 'new_warn_vs_current': v['new_vs_current']}
                      for k, v in gates.items()},
        'routing': {'rip_tracks': len(rip['remove']), 'rip_vias': len(rip['remove_vias'])},
    }
    json.dump(pl, open(os.path.join(X3DIR, 'placement.json'), 'w'), indent=1)
    print(json.dumps(pl['clearances'], indent=1)[:3000])
    print(json.dumps(pl['body_gate'], indent=1))


if __name__ == '__main__':
    main()
