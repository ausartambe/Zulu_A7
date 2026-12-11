"""j1lib.py -- shared constants and geometry for the Fab B Rev 4 J1-move / board-cut change (place_j1.py, gate_j1.py,
study_j1.py).  Read-only on the project.

THE CHANGE (owner, 2026-12-11): "write ZULU A7 on top layer, and find a place at the bottom layer to write REV 2.7.
Also after JP3/JP4 placement look into move J1 pmod connector to the left and shorten the length of the board. can the
board be shortened to 2.7 inch?"  On top of the JTAG-row change (tools/route/rev4/jtag/, plan C):
  * outline east edge 69.85 -> 68.58 mm (2.75 -> 2.70 in); west edge, y 0 and y 25.40 unchanged;
  * J1 (2X06, Top, rot 90, origin (66.40, 12.70)) moves west by exactly 1.27 mm so its outer column keeps 2.18 mm to the
    east edge; its owned primitives (pin-1 dot arc on Top Overlay, Mechanical 7 outline, hidden designator / comment,
    3D body) ride with it;
  * the parts in J1's new footprint area are re-placed (place_j1.py spec), the affected nets re-routed (twin plan);
  * L2 / L5 polygon east vertices to new_e - 0.25 (the measured pullback, 0.25 on every edge), Mechanical 1 east edge
    track and the Board6 outline / layer-stack board region to the new edge;
  * title: Top 'ZULU A7 2.2' -> 'ZULU A7'; a new Bottom Overlay mirrored 'REV 2.7'.

CURRENT board = the JTAG step's predicted result model (jtag/final/gates/final3/result_model.json, md5 024ff3fc),
i.e. the board after APPLY.md.  Its native records (Components6 / Pads6 / Texts6 / Rules6 / Arcs6) are the pre-JTAG
backup (e7c1957d, read on a SCRATCH COPY) patched with the JTAG movers exactly as gate_jtag.py patches them
(jtag/final/placement.json: rotation, the JP 1.30 Bottom land, designators hidden) -- until jtag/final/APPLIED.txt
exists; then a scratch copy of the saved post-JTAG PcbDoc may be given instead (--pcb on the gate).
"""
import hashlib
import json
import math
import os
import shutil
import sys

sys.dont_write_bytecode = True

ROOT = 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_4'
TOOLS = ROOT + '/tools'
J1DIR = TOOLS + '/route/rev4/j1'
HARNESS = J1DIR + '/harness'
SCRATCH = J1DIR + '/scratch'
JTAG = TOOLS + '/route/rev4/jtag'
JTAG_HARNESS = JTAG + '/harness'
JTAG_FINAL = JTAG + '/final'
CURRENT = JTAG_FINAL + '/gates/final3/result_model.json'
CURRENT_MD5 = '024ff3fce62585df47be5ccb7775f362'
CURRENT_COUNTS = (902, 5733, 2070)
JTAG_PLACEMENT = JTAG_FINAL + '/placement.json'
JTAG_COMPS = JTAG_FINAL + '/gates/final3/comps_jtag.json'       # comps.json with the JTAG movers' rot / layer
JTAG_SPOTS = JTAG_FINAL + '/spots.json'
JTAG_APPLIED = JTAG_FINAL + '/APPLIED.txt'
BACKUP = ROOT + '/backups/zulu_a7_fab_b.PcbDoc.pre-jtag'
BACKUP_MD5 = 'e7c1957dae58028baa9ffde699cb468b'
PCB_SCRATCH = SCRATCH + '/pre_jtag.PcbDoc'                     # scratch copy of BACKUP (made by scratch_pcb())
LIVE_PCB = ROOT + '/Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc'  # NEVER read unless APPLIED.txt exists (copy it)
MATING_BOARD_CUR = JTAG_FINAL + '/mating/board_cur.json'        # KiCad dump of e7c1957d (mating_gate --read)
MATING_JSON = TOOLS + '/mating.json'

W_OLD, H = 69.85, 25.40
W_NEW = 68.58
PLANE_PULLBACK = 0.25            # Polygons6: L2_GND_PLANE / L5_VCC3V3_PLANE vertices 9.8425 mil from every edge
J1_OLD = {'x': 66.40, 'y': 12.70, 'rot': 90.0, 'layer': 'TOP'}
J1_DX = -1.27
J1_EDGE_REL = 2.18               # outer (pin 7-12) column centre to the east edge, Rev 2: 69.85 - 67.67
HAND_GAP = 0.50                  # owner: SMD pad copper >= 0.50 from J1's pads (hand soldering)
EDGE_NEW = 0.40
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
TITLE_FROM, TITLE_TO, TITLE_AT = 'ZULU A7 2.2', 'ZULU A7', (37.70, 3.77)
REV_TEXT = 'REV 2.7'
TOP_OVL, BOT_OVL = 33, 34
PMOD_NETS = tuple('PMOD-%d' % k for k in (1, 2, 3, 4, 7, 8, 9, 10))


def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


def scratch_pcb():
    """the pre-JTAG backup as a scratch copy (md5-checked); never the live PcbDoc"""
    os.makedirs(SCRATCH, exist_ok=True)
    if not os.path.exists(PCB_SCRATCH) or md5(PCB_SCRATCH) != BACKUP_MD5:
        if md5(BACKUP) != BACKUP_MD5:
            raise SystemExit('backup %s md5 %s != %s' % (BACKUP, md5(BACKUP), BACKUP_MD5))
        shutil.copyfile(BACKUP, PCB_SCRATCH)
    assert md5(PCB_SCRATCH) == BACKUP_MD5
    return PCB_SCRATCH


# ------------------------------------------------------------------------------------------------ exact pad shapes
def octagon(x, y, w, h):
    """Altium octagon (chamfer = min(w, h) / 4, as its Gerber macro / sliver.py)"""
    c = min(w, h) / 4.0
    hw, hh = w / 2.0, h / 2.0
    return [(x - hw + c, y - hh), (x + hw - c, y - hh), (x + hw, y - hh + c), (x + hw, y + hh - c),
            (x + hw - c, y + hh), (x - hw + c, y + hh), (x - hw, y + hh - c), (x - hw, y - hh + c)]


def rect(x, y, w, h):
    return [(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2), (x - w / 2, y + h / 2)]


def pt_seg(px, py, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = dx * dx + dy * dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - a[0]) * dx + (py - a[1]) * dy) / L))
    return math.hypot(px - a[0] - t * dx, py - a[1] - t * dy)


def _inside(p, poly):
    s = None
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        c = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
        if abs(c) < 1e-12:
            continue
        if s is None:
            s = c > 0
        elif s != (c > 0):
            return False
    return True


def poly_gap(A, B):
    """edge gap between two convex polygons (0 when they touch or overlap)"""
    if any(_inside(p, B) for p in A) or any(_inside(p, A) for p in B):
        return 0.0
    d = 9e9
    for i in range(len(A)):
        a1, a2 = A[i], A[(i + 1) % len(A)]
        for q in B:
            d = min(d, pt_seg(q[0], q[1], a1, a2))
    for i in range(len(B)):
        b1, b2 = B[i], B[(i + 1) % len(B)]
        for q in A:
            d = min(d, pt_seg(q[0], q[1], b1, b2))
    return d


def poly_circle_gap(A, cx, cy, r):
    if _inside((cx, cy), A):
        return 0.0
    return max(0.0, min(pt_seg(cx, cy, A[i], A[(i + 1) % len(A)]) for i in range(len(A))) - r)


def j1_poly(p, shape_code):
    """J1 pad copper as Altium has it: pad 1 square (shape 2 rect), the others octagons (shape 3)"""
    return rect(p['x'], p['y'], p['w'], p['h']) if shape_code == 2 else octagon(p['x'], p['y'], p['w'], p['h'])


def smd_poly(p, rec=None):
    """an SMD pad's copper outline; a rounded rectangle is modelled by its bounding rectangle (conservative)"""
    if p['shape'] in ('circle', 'round') and abs(p['w'] - p['h']) < 1e-6:
        return None
    return rect(p['x'], p['y'], p['w'], p['h'])


def hand_gap(j1pads, j1shape, smd):
    """[(gap, j1 pad, smd pad)] copper-to-copper, exact J1 shapes; SMD pads as their (bounding) rectangles; same side"""
    rows = []
    for q in smd:
        side = q['layers'][0]
        for p in j1pads:
            if side not in p['layers'] and p['layers']:
                continue
            A = j1_poly(p, j1shape.get(p['pad'], 3))
            B = smd_poly(q)
            g = poly_circle_gap(A, q['x'], q['y'], q['w'] / 2) if B is None else poly_gap(A, B)
            rows.append((round(g, 4), 'J1-%s' % p['pad'], '%s-%s' % (q['ref'], q['pad']), side, q['net']))
    rows.sort()
    return rows


def shift_pad(p, dx, dy=0.0):
    q = dict(p)
    q['x'], q['y'] = round(p['x'] + dx, 4), round(p['y'] + dy, 4)
    return q


# ------------------------------------------------------------------------------------------------ JTAG step state
def _jl():
    """the JTAG harness's jtaglib (read-only import; its PCB default is the LIVE PcbDoc: always pass a path)"""
    if JTAG_HARNESS not in sys.path:
        sys.path.insert(1, JTAG_HARNESS)
    import jtaglib
    return jtaglib


def jtag_state():
    """the JTAG step as applied (jtag/final): movers' current / new placements, the JP Bottom lands, the spot file"""
    PL = json.load(open(JTAG_PLACEMENT))
    SP = json.load(open(JTAG_SPOTS))
    lands = {tuple(k.split('-', 1)): tuple(v['layer_wh']['Bottom Layer']) for k, v in PL['pads'].items() if v.get('layer_wh')}
    return {'cur': PL['current'], 'new': PL['new'], 'lands': lands, 'spots': SP,
            'md5': {'placement': md5(JTAG_PLACEMENT), 'spots': md5(JTAG_SPOTS)}}


def placements_post(pcb):
    """Components6 placements of the post-JTAG board -> (place, mode): mode 'patched' = pre-JTAG file with the JTAG
    movers set to their new sites (and NAMEON of the hidden designators cleared); 'saved' = the file already holds them"""
    JL = _jl()
    place = JL.placements(pcb)
    js = jtag_state()
    at_cur = all(abs(place[r]['x'] - c['x']) < 2e-3 and abs(place[r]['y'] - c['y']) < 2e-3 for r, c in js['cur'].items())
    at_new = all(abs(place[r]['x'] - c['x']) < 2e-3 and abs(place[r]['y'] - c['y']) < 2e-3 and
                 abs((place[r]['rot'] - c['rot'] + 180) % 360 - 180) < 1e-3 for r, c in js['new'].items())
    if at_new:
        return place, 'saved'
    if not at_cur:
        raise SystemExit('Components6 of %s holds the JTAG movers neither at their old nor at their new sites' % pcb)
    for r, c in js['new'].items():
        place[r] = dict(place[r], x=c['x'], y=c['y'], rot=float(c['rot']), layer=c['layer'])
    for r in js['spots'].get('hide_designators', []):
        place[r] = dict(place[r], nameon=False)
    return place, 'patched'


def post_pad_records(pcb, mode):
    """sliver.read_pcb() of pcb with the JTAG movers' Pads6 records patched (rotation, JP Bottom land) when mode is
    'patched' -- exactly gate_jtag.py's patch"""
    if JTAG_HARNESS not in sys.path:
        sys.path.insert(1, JTAG_HARNESS)
    import sliver as SL
    import silk_jtag as SK
    P0 = SL.read_pcb(pcb)
    if mode == 'saved':
        return P0, P0
    js = jtag_state()
    moved = {r for r in js['new'] if (abs(js['new'][r]['x'] - js['cur'][r]['x']) > 2e-4 or abs(js['new'][r]['y'] - js['cur'][r]['y']) > 2e-4
                                     or js['new'][r]['rot'] != js['cur'][r]['rot'])}
    return P0, SK.patch_pcb(P0, js['cur'], {r: js['new'][r] for r in moved}, js['lands'])


# ------------------------------------------------------------------------------------------------ generic footprint model
def local_model(M, place, refs):
    JL = _jl()
    out = {}
    for ref in refs:
        c = place[ref]
        d = {}
        for p in M['pads']:
            if p['ref'] != ref:
                continue
            lx, ly = JL.pad_local(p['x'], p['y'], c['x'], c['y'], c['rot'], c['layer'])
            w0, h0 = (p['w'], p['h']) if int(round(c['rot'] / 90.0)) % 2 == 0 else (p['h'], p['w'])
            d[p['pad']] = (lx, ly, w0, h0)
        if not d:
            raise SystemExit('%s has no pads in the model' % ref)
        out[ref] = d
    return out


def calibrate(M, place, refs):
    """every instance on the board of the refs' footprints predicted from Components6 with the refs' local offsets,
    against model M -> (report, LOC)"""
    from collections import defaultdict
    JL = _jl()
    LOC = local_model(M, place, refs)
    pads = defaultdict(dict)
    for p in M['pads']:
        pads[p['ref']][p['pad']] = p
    by_pat = {}
    for ref in refs:
        by_pat.setdefault(place[ref]['pattern'], ref)
    rows, worst, n, cover = [], 0.0, 0, {}
    for ref, c in place.items():
        src = by_pat.get(c['pattern'])
        if src is None or not JL.is_quarter(c['rot']) or not pads.get(ref):
            continue
        if set(pads[ref]) != set(LOC[src]):
            rows.append((ref, 'pad names differ from %s' % src))
            continue
        for pad, (lx, ly, w0, h0) in LOC[src].items():
            p = pads[ref][pad]
            px, py = JL.pad_world(lx, ly, c['x'], c['y'], c['rot'], c['layer'])
            w, h = (w0, h0) if int(round(c['rot'] / 90.0)) % 2 == 0 else (h0, w0)
            e = max(abs(px - p['x']), abs(py - p['y']))
            es = max(abs(w - p['w']), abs(h - p['h']))
            worst = max(worst, e, es)
            n += 1
            k = '%s %s rot %d' % (c['pattern'], c['layer'], int(round(c['rot'])) % 360)
            d = cover.setdefault(k, [0, 0.0, set()])
            d[0] += 1
            d[1] = max(d[1], e, es)
            d[2].add(ref)
            if e > 2e-4 or es > 2e-4:
                rows.append((ref, pad, (round(px, 4), round(py, 4)), (p['x'], p['y']), round(e, 5), round(es, 5)))
    return {'pads_checked': n, 'max_err_mm': round(worst, 6), 'mismatches': rows,
            'by_pattern_side_rot': {k: {'pads': v[0], 'max_err': round(v[1], 6), 'parts': sorted(v[2])}
                                    for k, v in sorted(cover.items())}}, LOC


# ------------------------------------------------------------------------------------------------ native outline
def native_outline(pcb):
    """Board6 outline, the layer-stack board region, the Mechanical 1 edge tracks and the two plane polygons of pcb
    (read-only), in mm"""
    sys.path.insert(0, J1DIR)
    import study_native as SN
    import olefile
    import struct
    f = olefile.OleFileIO(pcb)
    b6 = f.openstream('Board6/Data').read().decode('latin-1')
    bp = {}
    for rec in b6.split(chr(0)):
        if '=' in rec:
            for k, v in SN.props(rec).items():
                bp.setdefault(k, v)
    board6 = [[q[1], q[2]] for q in SN.verts(bp)]
    kinds = sorted({q[0] for q in SN.verts(bp)})
    regs = []
    for t, (b,) in SN.records(f.openstream('BoardRegions/Data').read()):
        layer, keep, net, poly, comp, holes, pr, o = SN.region_props(b)
        regs.append({'name': pr.get('NAME'), 'cutout': pr.get('ISBOARDCUTOUT'), 'points': [list(p) for p in SN.region_pts(b, o, False)]})
    mech1 = []
    for t, (b,) in SN.records(f.openstream('Tracks6/Data').read()):
        if b[0] == 57:
            ci = struct.unpack('<H', b[7:9])[0]
            mech1.append({'free': ci == 0xFFFF, 'geom': [round(SN.i32(b, o) * SN.U, 4) for o in (13, 17, 21, 25, 29)]})
    pols = {}
    for p in SN.kvs(f, 'Polygons6/Data', 'POLYGONTYPE='):
        name = ''.join(chr(int(c)) for c in p.get('NAME', '').split(',') if c.strip().isdigit())
        v = SN.verts(p)
        pols[name] = {'layer': p.get('LAYER'), 'vertices': [[q[1], q[2]] for q in v], 'kinds': sorted({q[0] for q in v})}
    f.close()
    return {'board6': board6, 'board6_kinds': kinds, 'board_regions': regs, 'mech1_tracks': mech1, 'polygons': pols}


def pullback(vertices, w, h):
    xs, ys = [v[0] for v in vertices], [v[1] for v in vertices]
    return {'W': round(min(xs), 4), 'S': round(min(ys), 4), 'E': round(w - max(xs), 4), 'N': round(h - max(ys), 4)}


def planned_outline(nat, w_old, w_new):
    """the native outline records after the cut: every x on the old east line (board6, region, Mech 1 tracks) -> w_new,
    every polygon vertex on the old east pullback line -> w_new - that pullback"""
    def mv(x, line, to):
        return round(to, 4) if abs(x - line) < 1e-3 else x
    out = {'east_old': w_old, 'east': w_new, 'h': H,
           'board6': [[mv(x, w_old, w_new), y] for x, y in nat['board6']],
           'board_regions': [dict(r, points=[[mv(x, w_old, w_new), y] for x, y in r['points']]) for r in nat['board_regions']],
           'mech1_tracks': [dict(t, geom=[mv(t['geom'][0], w_old, w_new), t['geom'][1], mv(t['geom'][2], w_old, w_new),
                                          t['geom'][3], t['geom'][4]]) for t in nat['mech1_tracks']],
           'polygons': {}, 'plane_pullback_old': {}, 'plane_pullback': {}}
    for name, p in nat['polygons'].items():
        pb = pullback(p['vertices'], w_old, H)
        out['plane_pullback_old'][name] = pb
        vs = [[mv(x, w_old - pb['E'], w_new - pb['E']), y] for x, y in p['vertices']]
        out['polygons'][name] = {'layer': p['layer'], 'vertices': vs}
        out['plane_pullback'][name] = pullback(vs, w_new, H)
    return out
