"""Fab B Rev 2 (2026-12-03): X3 Hirose DM3D-SF -> 3M 2908-05WB-MG (mouth WEST), placement + routing base.

    python tools/route/x3_3m/prep/scripts/prep.py [--keep-btn]

Inputs (read-only):
  prep/base_cur.json      TARGET zulu_a7_fab_b.PcbDoc md5 f3a2a8a8 as tools/route_model.py reads it (KiCad 10)
  Rev 4 tools/route/release_gate/model.json   no-PMOD Rev 4 board f13a8769: X3 3M pads at (8.90, 12.70) rot 90
Outputs:
  tools/route/x3_3m/placement.json   parts to place (x, y, rot, side, reasons, exact pads after the move)
  prep/base_new.json      base_cur with X3's 14 Hirose pads replaced by the 12 3M pads and BTN's 4 pads +0.475 mm x;
                          copper = base_cur (the board right after the ECO + FabB_X3Place, before any copper change)
  prep/conflicts.json     every existing track / via that conflicts with the new pads or the X3 rules, with reasons
  prep/rip.json           the rip set {remove, remove_vias, tracks: [], vias: [], moves: []} (relative to the board)
  prep/after_rip_noko.json  base_new - rip (pure board model: route_conn / prune_stubs / judge)
  prep/after_rip.json     after_rip_noko + the X3 keepouts as no-net pads (ref 'KO'): THE ROUTER START MODEL
  prep/keepouts.json      the keepout boxes, their layers and why
  prep/opens.json         open connections after the rip (islands, pads, planar gaps) + base_cur / base_new opens
Rules (Fab B, owner + Rev 4 lessons): no THROUGH via whose land overlaps an SMD pad; copper >= 0.40 mm from the
V-scored edge; the 3M copper-prohibition strip copper-free; through vias >= 0.63 mm from G1/G2 (land edge to pad
edge); no copper (Top) under the open contact-spring slots; router clearance 0.09 mm (SDRAM inner 0.10/0.20).
"""
import argparse
import json
import math
import os
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
PREP = os.path.dirname(HERE)
X3DIR = os.path.dirname(PREP)
TOOLS = os.path.dirname(os.path.dirname(X3DIR))
sys.path.insert(0, TOOLS)
import route_conn as C  # noqa: E402
import router as R  # noqa: E402
import prune_stubs as PS  # noqa: E402

R.SDRAM |= {'SDRAM-D%d' % i for i in range(16)}          # as the sync prep / router_a.py (DQ series-R nets)
REV4_MODEL = ('C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_no_pmod/Rev_4/tools/route/release_gate/model.json')
STACK = R.STACK
W, H = 69.85, 25.4

# ------------------------------------------------------------------------------------------------ placement
X3_OLD = (8.799998, 12.475007)          # Hirose origin, Altium Components6 (8.79999764, 12.4750068)
X3_NEW = (8.900, 12.700)                # = no-PMOD Rev 4 final (8.89999744, 12.70000762), rot 90, Top
BTN_OLD = (18.000030, 12.920025)        # Altium (18.00003004, 12.92002496), rot 90, Top
BTN_NEW = (18.475030, 12.920025)        # = no-PMOD Rev 4 final (18.47503036, 12.92002496): +0.475 mm x
# 3M-2908-05WB-MG footprint (NoPmodX3_3M.pas / Rev 4 zulu_a7.PcbLib), origin = body centre, mouth +Y
FP = {str(k): (5.76 - (8 - k) * 1.10, {2: 3.20, 4: 3.80, 6: 3.80}.get(k, 3.60), 0.80, 1.50) for k in range(1, 9)}
FP.update({'G1': (-6.60, 7.45, 1.40, 1.90), 'G2': (6.55, 6.45, 1.40, 1.90), 'G3': (-0.75, -6.70, 1.80, 1.40),
           'G4': (4.95, -6.70, 1.80, 1.40)})
NETS = {'1': 'SD-DAT2', '2': 'SD-DAT3', '3': 'SD-CMD', '4': 'VCC3V3', '5': 'SD-CLK', '6': 'GND', '7': 'SD-DAT0',
        '8': 'SD-DAT1', 'G1': 'GND', 'G2': 'GND', 'G3': 'GND', 'G4': 'GND'}


def rot90(o, fx, fy):
    """footprint point -> board point, rotation 90 (CCW) about origin o"""
    return o[0] - fy, o[1] + fx


# ------------------------------------------------------------------------------------------------ keepouts
STRIP = (3.40, 19.35, 16.30, 19.95)     # TS-2197-02 sheet 3 'pattern prohibition area' X 6.65..7.25, Y -7.40..5.50
STRIP_BOARD = (3.50, 19.35, 16.30, 19.95)   # the board keepout fill: 0.10 off G2 (x <= 3.40), clearance rule 0.09
# contact-spring slots, measured on the sheet 2 bottom view (vector raster at 2400 dpi, 7.414 pt/mm from the 14.00 body
# width and the 1.10 slot pitch, rear edge = footprint Y -7.10): outline 0.60-0.62 wide, footprint Y -0.59 .. -4.02
# (pin 2: -4.43), centred on the contact X -> board x 9.49 .. 12.92 (13.33), y = contact y +- 0.31. Keepout = that
# outline + ~0.03 for the drawing tolerance; Altium's 0.09 clearance rule applies around it.
SLOT_HALF = 0.33
SLOT_X = (9.45, 12.95)     # as run; review 2026-12-03: on 3M's 405.06 pt datum the mouths are at x 9.356 and the
                           # tip caps end at 12.75 (slot 2: 13.15) -> a re-route starts the boxes at 9.30 (SLOT_CORRECTION)
SLOT2_X = (9.45, 13.35)
G_RING = 0.63                           # through-via land edge to G1/G2 copper (Rev 4 pass 3)
# written into keepouts.json so a re-run keeps it (fix check 2026-12-03); geometry above stays as run: the owner accepted
# the released board on 2026-12-03 (docs/x3_3m.md "Slot keep-outs: decided")
SLOT_CORRECTION = ("Review 2026-12-03 and its fix check (docs/x3_3m.md 'Review'): measured against 3M's own rear datum "
                   'on TS-2197-02 sheet 2 (y 405.06 pt, where the 12.90 REF, 13.90 REF + 1.30 and 14.20 / 15.20 '
                   "dimensions start; prep.py took the 403.92 pt shell line), each slot's closed outline runs from its "
                   'mouth (spring-root) line at 355.80 pt = board x 9.356 (not 9.45) to the apex of its rounded inner '
                   '(spring-tip) cap at 380.94 pt = board x 12.75 (slot 2: 383.94 pt = 13.15). The boxes (x '
                   '9.45..12.95, slot 2 to 13.35) are therefore 0.09 mm short at the mouth and over-cover the tip end '
                   'by about 0.20 mm. Nominal Top copper at the mouth on the released board (md5 4731c5d2): SD-CLK '
                   'Top-L2 via (9.175, 11.575) 0.031 mm from slot 2, LD4_A Top-L2 via (9.175, 14.375) 0.032 mm from '
                   'slot 4, SD-CMD Top-L2 via (9.150, 16.400) 0.056 mm from slot 6, three 0.076 mm tracks 0.074-0.083 '
                   'mm, SD-DAT2 Top-L2 via (9.125, 12.250) 0.098 mm; nothing overlaps a slot. DECIDED 2026-12-03: the '
                   'owner accepted the board as released (no re-route; the mouth end is the spring root, which barely '
                   'moves, and the copper is tented). A re-route with the boxes from x 9.30 (9.356 - 0.05 drawing '
                   'tolerance) puts 8 Top objects inside the 0.09 mm clearance (the SD-CLK, LD4_A, SD-CMD and SD-DAT2 '
                   'via lands; SD-DAT3, SD-CLK and LD4_A tracks near x 9.1-9.4), so FabB_X3Keepout2 refuses until those '
                   'nets are re-routed there.')
KO_RING = 0.54                          # router KO: box grown by 0.54; the router keeps 0.09 (+raster) -> >= 0.63
EDGE_MIN = 0.40                         # PCBWay V-score
CLR = 0.09                              # board Clearance rule (All, All) 3.5433 mil; also applies to keepout objects


def slot_boxes():
    out = []
    for k in range(1, 9):
        fx = 5.76 - (8 - k) * 1.10
        y = X3_NEW[1] + fx
        x0, x1 = SLOT2_X if k == 2 else SLOT_X
        out.append(('SLOT%d' % k, (x0, round(y - SLOT_HALF, 4), x1, round(y + SLOT_HALF, 4))))
    return out


# ------------------------------------------------------------------------------------------------ geometry
def box_of(p):
    return (p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2)


def boxpad(b, ref='KO', pad='', layers=('Top Layer',)):
    return {'ref': ref, 'pad': pad, 'net': '', 'x': round((b[0] + b[2]) / 2, 4), 'y': round((b[1] + b[3]) / 2, 4),
            'shape': 'rect', 'w': round(b[2] - b[0], 4), 'h': round(b[3] - b[1], 4), 'layers': list(layers),
            'drill': 0.0, 'plated': False}


def grow(b, d):
    return (b[0] - d, b[1] - d, b[2] + d, b[3] + d)


def tseg(t):
    return (t['x1'], t['y1'], t['x2'], t['y2'])


def gap_pad_track(p, t):
    return C.pad_seg(p, tseg(t)) - t['w'] / 2


def gap_pad_via(p, v):
    return C.pad_point(p, v['x'], v['y']) - v['size'] / 2


def is_through(v):
    return v['span'][0] == 'Top Layer' and v['span'][-1] == 'Bottom Layer'


def edge_gap_track(t):
    r = t['w'] / 2
    return min(min(x - r, y - r, W - x - r, H - y - r) for x, y in ((t['x1'], t['y1']), (t['x2'], t['y2'])))


def edge_gap_via(v):
    r = v['size'] / 2
    return min(v['x'] - r, v['y'] - r, W - v['x'] - r, H - v['y'] - r)


def tkey(t):
    a, b = (round(t['x1'], 4), round(t['y1'], 4)), (round(t['x2'], 4), round(t['y2'], 4))
    return (t['net'], t['layer'], round(t['w'], 4)) + tuple(sorted((a, b)))


def vkey(v):
    return (v['net'], round(v['x'], 4), round(v['y'], 4), v['span'][0], v['span'][-1])


def tdesc(t):
    return '%s %s w%.4f (%.4f,%.4f)-(%.4f,%.4f)' % (t['net'], t['layer'], t['w'], t['x1'], t['y1'], t['x2'], t['y2'])


def vdesc(v):
    return '%s (%.4f,%.4f) %s>%s %.2f/%.2f' % (v['net'], v['x'], v['y'], v['span'][0], v['span'][-1], v['size'], v['hole'])


# ------------------------------------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--keep-btn', action='store_true', help='leave BTN at (18.00, 12.92) (variant; not the default)')
    ap.add_argument('--out', default=PREP, help='output folder (default: prep/)')
    a = ap.parse_args()
    OUT = a.out
    os.makedirs(OUT, exist_ok=True)
    move_btn = not a.keep_btn
    base = json.load(open(os.path.join(PREP, 'base_cur.json')))
    for v in base['vias']:
        v['span'] = list(v['span'])
    rev4 = json.load(open(REV4_MODEL))

    # ---- new X3 pads: Rev 4's board pads verbatim, checked against the footprint geometry and against TARGET nets
    r4 = {p['pad']: p for p in rev4['pads'] if p['ref'] == 'X3'}
    assert sorted(r4) == sorted(FP), sorted(r4)
    old_x3 = [p for p in base['pads'] if p['ref'] == 'X3']
    assert len(old_x3) == 14, len(old_x3)
    tnet = {p['pad']: p['net'] for p in old_x3}
    new_x3 = []
    for k, (fx, fy, sx, sy) in FP.items():
        bx, by = rot90(X3_NEW, fx, fy)
        q = dict(r4[k])
        assert abs(q['x'] - bx) < 1e-3 and abs(q['y'] - by) < 1e-3, (k, q['x'], q['y'], bx, by)
        assert abs(q['w'] - sy) < 1e-3 and abs(q['h'] - sx) < 1e-3, (k, q['w'], q['h'], sx, sy)
        assert q['net'] == NETS[k], (k, q['net'])
        if k in tnet:
            assert tnet[k] == NETS[k], ('TARGET Hirose pad net differs', k, tnet[k], NETS[k])
        new_x3.append(q)
    # ---- BTN: rigid +0.475 mm x (TARGET pads == Rev 4 pads - 0.475, checked)
    r4btn = {p['pad']: p for p in rev4['pads'] if p['ref'] == 'BTN'}
    old_btn = [p for p in base['pads'] if p['ref'] == 'BTN']
    dxb = round(BTN_NEW[0] - BTN_OLD[0], 4) if move_btn else 0.0
    new_btn = []
    for p in old_btn:
        q = dict(p, x=round(p['x'] + dxb, 4))
        if move_btn:
            assert abs(q['x'] - r4btn[p['pad']]['x']) < 2e-3 and abs(q['y'] - r4btn[p['pad']]['y']) < 2e-3, (p, r4btn[p['pad']])
        new_btn.append(q)
    new_pads = new_x3 + (new_btn if move_btn else [])
    old_pads = old_x3 + (old_btn if move_btn else [])
    bn = dict(base)
    bn['pads'] = [p for p in base['pads'] if p['ref'] != 'X3' and (p['ref'] != 'BTN' or not move_btn)] + new_pads
    json.dump(bn, open(os.path.join(OUT, 'base_new.json'), 'w'))

    # ---- keepouts
    g1 = box_of([p for p in new_x3 if p['pad'] == 'G1'][0])
    g2 = box_of([p for p in new_x3 if p['pad'] == 'G2'][0])
    KO = [{'name': 'X3STRIP', 'box': STRIP_BOARD, 'layers': ['Top Layer'], 'board_keepout': True,
           'why': '3M pattern prohibition area (TS-2197-02 sheet 3, x 3.40..16.30), under the shell GND flange; the '
                  'fill starts 0.10 east of G2 so the 0.09 clearance rule does not hit G2'}]
    for n, b in slot_boxes():
        KO.append({'name': n, 'box': b, 'layers': ['Top Layer'], 'board_keepout': True,
                   'why': 'open contact-spring slot (sheet 2 bottom view, measured): no Top copper, no via with a Top '
                          'land (owner rule, Rev 4 lesson)'})
    for n, g in (('G1RING', g1), ('G2RING', g2)):
        KO.append({'name': n, 'box': tuple(round(c, 4) for c in grow(g, KO_RING)), 'layers': ['L5-VCC3V3'],
                   'board_keepout': False,
                   'why': 'through vias >= %.2f mm from %s (load-bearing lock joint, solder wicking); on L5 only, so '
                   'Top-L2 microvias in/near the pad stay allowed and Top GND copper can reach the pad' % (G_RING, n[:2])})
    json.dump({'_note': 'X3 keepouts (board frame, mm, x0 y0 x1 y1). Router: no-net pads with ref KO in after_rip.json. '
               'Judge: copper of any net must not overlap a Top box; through vias >= 0.63 mm (land edge) from G1/G2. '
               'Router EDGE must be set to 0.40 (router.py default 0.30).',
               '_correction_2026_12_03': SLOT_CORRECTION, 'keepouts': KO, 'edge_min_mm': EDGE_MIN,
               'g_ring_mm': G_RING, 'g1': g1, 'g2': g2}, open(os.path.join(OUT, 'keepouts.json'), 'w', newline='\n'), indent=1)

    # ---- conflicts
    T, V = base['tracks'], base['vias']
    reasons_t, reasons_v = defaultdict(list), defaultdict(list)
    for p in new_pads:
        pl = set(p['layers'])
        tag = '%s-%s(%s)' % (p['ref'], p['pad'], p['net'])
        for i, t in enumerate(T):
            if t['layer'] not in pl:
                continue
            g = gap_pad_track(p, t)
            clr = max(R.clearance(t['net'], t['layer']), R.clearance(p['net'], t['layer']))
            if t['net'] != p['net'] and g < clr - 1e-4:
                reasons_t[i].append('clearance %.4f < %.2f to new pad %s' % (g, clr, tag))
        for i, v in enumerate(V):
            if not pl & set(v['span']):
                continue
            g = gap_pad_via(p, v)
            clr = max(R.clearance(v['net'], 'Top Layer'), R.clearance(p['net'], 'Top Layer'))
            if v['net'] != p['net'] and g < clr - 1e-4:
                reasons_v[i].append('clearance %.4f < %.2f to new pad %s' % (g, clr, tag))
            elif v['net'] == p['net'] and is_through(v) and C.pad_point(p, v['x'], v['y']) < v['size'] / 2 - 1e-4:
                reasons_v[i].append('same-net THROUGH via land overlaps new SMD pad %s' % tag)
    for k in KO:
        if not k['board_keepout']:
            continue
        kp = boxpad(k['box'])
        for i, t in enumerate(T):
            if t['layer'] == 'Top Layer':
                g = gap_pad_track(kp, t)
                if g < CLR - 1e-4:
                    reasons_t[i].append('Top copper %.3f from %s (< %.2f clearance to the keepout)' % (g, k['name'], CLR))
        for i, v in enumerate(V):
            if 'Top Layer' in v['span']:
                g = gap_pad_via(kp, v)
                if g < CLR - 1e-4:
                    reasons_v[i].append('via Top land %.3f from %s (< %.2f clearance to the keepout)' % (g, k['name'], CLR))
    for gname, g in (('G1', g1), ('G2', g2)):
        gp = boxpad(g)
        for i, v in enumerate(V):
            if is_through(v):
                d = gap_pad_via(gp, v)
                if d < G_RING - 1e-4:
                    reasons_v[i].append('through via land %.3f mm from %s (< %.2f)' % (d, gname, G_RING))
    # edge: the 0.40 mm rule binds NEW copper (router EDGE 0.40); pre-existing copper below 0.40 that nothing else
    # rips (X2 breakouts along the long edges, 0.262 mm min) is reported, not ripped
    pre_edge = []
    for i, t in enumerate(T):
        e = edge_gap_track(t)
        if e < EDGE_MIN - 1e-4:
            if i in reasons_t:
                reasons_t[i].append('edge %.3f < %.2f' % (e, EDGE_MIN))
            else:
                pre_edge.append({'kind': 'track', 'edge_mm': round(e, 3), 'obj': t})
    for i, v in enumerate(V):
        e = edge_gap_via(v)
        if e < EDGE_MIN - 1e-4:
            if i in reasons_v:
                reasons_v[i].append('edge %.3f < %.2f' % (e, EDGE_MIN))
            else:
                pre_edge.append({'kind': 'via', 'edge_mm': round(e, 3), 'obj': v})
    for p in base['pads']:
        e = min(p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, W - p['x'] - p['w'] / 2, H - p['y'] - p['h'] / 2)
        if e < EDGE_MIN - 1e-4 and p['ref'] not in ('X3',):
            pre_edge.append({'kind': 'pad', 'edge_mm': round(e, 3), 'obj': {k: p[k] for k in ('ref', 'pad', 'net', 'x', 'y', 'w', 'h', 'layers')}})
    conflict_t, conflict_v = sorted(reasons_t), sorted(reasons_v)

    # ---- feeders: copper that served an old pad (Hirose X3, old BTN) on that pad's layers
    feed_t, feed_v = defaultdict(list), defaultdict(list)
    for p in old_pads:
        if not p['net']:
            continue
        tag = 'old %s-%s(%s)' % (p['ref'], p['pad'], p['net'])
        for i, t in enumerate(T):
            if t['layer'] in p['layers'] and t['net'] == p['net'] and (
                    C.pad_point(p, t['x1'], t['y1']) <= 1e-4 or C.pad_point(p, t['x2'], t['y2']) <= 1e-4):
                # a track that also ends on the SAME pad after the move (BTN overlap) is still a feeder of the old place
                feed_t[i].append('fed %s' % tag)
        for i, v in enumerate(V):
            if set(v['span']) & set(p['layers']) and v['net'] == p['net'] and C.pad_point(p, v['x'], v['y']) <= 1e-4:
                feed_v[i].append('in %s' % tag)
    # ---- rip = conflicts + feeders; a ripped via takes its stack partners (same net, same point)
    rip_t = set(conflict_t) | set(feed_t)
    rip_v = set(conflict_v) | set(feed_v)
    partner = defaultdict(list)
    for i, v in enumerate(V):
        partner[(v['net'], round(v['x'], 4), round(v['y'], 4))].append(i)
    for i in list(rip_v):
        v = V[i]
        for j in partner[(v['net'], round(v['x'], 4), round(v['y'], 4))]:
            if j not in rip_v:
                rip_v.add(j)
                feed_v[j].append('stack partner of %s' % vdesc(v))
    rip = {'_meta': {'board': 'zulu_a7_fab_b.PcbDoc md5 f3a2a8a86630771a5fa425d7240db874',
                     'apply_to': 'the board after the ECO footprint swap + FabB_X3Place (copper = base_cur); match keys '
                                 'as emit_copper / emit_delta', 'btn_moved': move_btn},
           'remove': [T[i] for i in sorted(rip_t)], 'remove_vias': [V[i] for i in sorted(rip_v)],
           'tracks': [], 'vias': [], 'moves': []}
    json.dump(rip, open(os.path.join(OUT, 'rip.json'), 'w'), indent=1)
    ar = dict(bn)
    ar['tracks'] = [t for i, t in enumerate(T) if i not in rip_t]
    ar['vias'] = [v for i, v in enumerate(V) if i not in rip_v]
    json.dump(ar, open(os.path.join(OUT, 'after_rip_noko.json'), 'w'))
    model = dict(ar)
    model['pads'] = ar['pads'] + [boxpad(k['box'], 'KO', k['name'], k['layers']) for k in KO]
    json.dump(model, open(os.path.join(OUT, 'after_rip.json'), 'w'))

    # ---- after-rip audits: anything left in a keepout / ring / pad, dead copper, opens
    left = []
    for k in KO:
        kp = boxpad(k['box'], 'KO', k['name'], k['layers'])
        lim = CLR if k['board_keepout'] else 0.0
        for t in ar['tracks']:
            if t['layer'] in k['layers'] and gap_pad_track(kp, t) < lim - 1e-4:
                left.append('track at %s: %s' % (k['name'], tdesc(t)))
        for v in ar['vias']:
            if set(v['span']) & set(k['layers']) and gap_pad_via(kp, v) < lim - 1e-4 and (k['board_keepout'] or is_through(v)):
                left.append('via at %s: %s' % (k['name'], vdesc(v)))
    dt, dv, _, _ = PS.analyse(ar)
    isl_cur = C.islands(base)
    isl_new = C.islands(bn)
    isl = C.islands(ar)
    oc = C.open_count(isl)
    opens = []
    for net, gs in sorted(isl.items()):
        if len(gs) < 2:
            continue
        desc = []
        for g in gs:
            pads = ['%s-%s' % (ar['pads'][i]['ref'], ar['pads'][i]['pad']) for i in g['pads']]
            pts = [(ar['pads'][i]['x'], ar['pads'][i]['y']) for i in g['pads']]
            for i in g['tracks']:
                t = ar['tracks'][i]
                pts += [(t['x1'], t['y1']), (t['x2'], t['y2'])]
            for i in g['vias']:
                pts.append((ar['vias'][i]['x'], ar['vias'][i]['y']))
            xs, ys = [q[0] for q in pts], [q[1] for q in pts]
            desc.append({'pads': pads, 'tracks': len(g['tracks']), 'vias': len(g['vias']), 'plane': g['plane'],
                         'bbox': [round(min(xs), 3), round(min(ys), 3), round(max(xs), 3), round(max(ys), 3)], '_pts': pts})
        # planar gap between each island and the nearest other island (point sets)
        for d in desc:
            best = 99.0
            for e in desc:
                if e is d:
                    continue
                for (x1, y1) in d['_pts'][:400]:
                    for (x2, y2) in e['_pts'][:400]:
                        best = min(best, math.hypot(x1 - x2, y1 - y2))
            d['gap_to_nearest_island_mm'] = round(best, 3)
        for d in desc:
            d.pop('_pts')
        opens.append({'net': net, 'open_connections': len(gs) - 1, 'islands': desc})
    json.dump({'_note': 'route_conn.islands on after_rip_noko.json (planes L2 GND / L5 VCC3V3 join every via reaching '
               'them). open = islands - 1 per net.',
               'base_cur_open': sum(C.open_count(isl_cur).values()), 'base_new_open': sum(C.open_count(isl_new).values()),
               'base_new_open_by_net': C.open_count(isl_new),
               'after_rip_open': sum(oc.values()), 'after_rip_open_by_net': oc, 'nets_to_route': sorted(oc),
               'opens': opens}, open(os.path.join(OUT, 'opens.json'), 'w'), indent=1)

    # ---- conflicts.json
    items = []
    for i in sorted(set(reasons_t) | set(feed_t)):
        items.append({'kind': 'track', 'obj': T[i], 'conflict': reasons_t.get(i, []), 'feeder': feed_t.get(i, [])})
    for i in sorted(set(reasons_v) | set(feed_v)):
        items.append({'kind': 'via', 'obj': V[i], 'conflict': reasons_v.get(i, []), 'feeder': feed_v.get(i, [])})
    why = Counter()
    for it in items:
        for r in it['conflict'] + it['feeder']:
            why[r.split(' ')[0] if not r.startswith('clearance') else 'clearance'] += 1
    by_net = Counter(it['obj']['net'] for it in items)
    summ = {'conflict_tracks': len(conflict_t), 'conflict_vias': len(conflict_v),
            'feeder_tracks_only': len(set(feed_t) - set(reasons_t)), 'feeder_vias_only': len(set(feed_v) - set(reasons_v)),
            'rip_tracks': len(rip_t), 'rip_vias': len(rip_v), 'rip_by_net': dict(sorted(by_net.items())),
            'rip_through_vias': sum(1 for i in rip_v if is_through(V[i])),
            'left_in_keepouts_after_rip': left, 'dead_after_rip': {'tracks': len(dt), 'vias': len(dv)},
            'pre_existing_edge_below_0.40_outside_rip': len(pre_edge),
            'pre_existing_edge_min_mm': min((e['edge_mm'] for e in pre_edge), default=None)}
    json.dump({'_note': 'Existing copper (base_cur, md5 f3a2a8a8) against the new X3 / BTN pads and the X3 rules. '
               '"conflict" = must go (clearance with the router rule set, same-net through via in a new SMD pad, '
               'keepouts, G1/G2 through-via ring, edge); "feeder" = copper that only served a removed/moved pad '
               '(Rev 4 rule) or a stack partner of a ripped via.', 'summary': summ, 'items': items,
               'dead_after_rip': {'tracks': dt, 'vias': dv},
               'pre_existing_edge_below_0.40': sorted(pre_edge, key=lambda e: e['edge_mm'])},
              open(os.path.join(OUT, 'conflicts.json'), 'w'), indent=1)
    print(json.dumps(summ, indent=1))
    print('opens after rip: %d on %d nets: %s' % (sum(oc.values()), len(oc), dict(oc)))
    print('base_cur open %d, base_new open %d' % (sum(C.open_count(isl_cur).values()), sum(C.open_count(isl_new).values())))


if __name__ == '__main__':
    main()
