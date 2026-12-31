"""Fab B Rev 3 (2026-12-09): routing base for the X1 / X4 / X2-10/30 / LD6 / R136 / R84 / R86 moves. MINIMAL rip.

    python -B tools/route/rev3/prep/scripts/prep.py [--x4-dx 2.00] [--r84 X,Y,ROT] [--r86 X,Y,ROT]
                                                    [--r136 X,Y,ROT] [--out DIR] [--quiet]

Owner decisions (final, 2026-12-09)
  X2   pad 10 (CHAN7)  (36.83, 24.13) -> (26.67, 24.13); pad 30 (CHAN20) (36.83, 1.27) -> (26.67, 1.27)  (dx -10.16)
  X1   Molex 105017-0001, every pad (MH1/MH2 PTH, MS1/MS2 plated slots) dx +2.54 exactly (= Fab B Rev 1 geometry)
  X4   JST S2B-PH-SM4-TB dx +2.00 (origin x 31.39 -> 33.39)
  LD6  0603 LED to (35.50, 20.00), rot 180 as now (K west, A east)
  R136 0201 to (35.60, 19.10) rot 0, the owner's alternative (pad 1 VCC3V3 west, pad 2 NetLD6_A east); the first
       spot (37.30, 19.70) rot 180 is legal too, see README
  R84 / R86 (Bottom 0402) off the new X1-MH1: spots chosen by rr_search.py (see README)
Inputs (read-only)
  tools/route/release_gate/model.json   route_model.py extract of the board md5 e7c1957d (copied to base_cur.json)
  prep/board_read.json                  pcbread.py: component origins / rotations from the PcbDoc
Outputs (in --out, default prep/)
  base_cur.json        the board now (= release_gate/model.json)
  base_new.json        moved pads, copper = base_cur (nothing ripped): the route_check / judge 'moved' base
  moves.json           component moves (origin, rotation) and the X2 pad moves, for the Altium placement scripts
  keepouts.json        the predicted USB pair (Rev 2 pair east end +2.54, exact) and its Top / L2 router keepouts
  rip.json             {remove, remove_vias, tracks: kept pieces, vias: [], moves: [], _meta} vs the board copper
  conflicts.json       every ripped object with its reasons, pad-pad / edge / pair checks, the dead copper left
  after_rip_noko.json  base_new - rip (pure board model: route_conn / prune_stubs / judge)
  after_rip.json       after_rip_noko + keepouts as no-net pads (ref 'KO'): THE ROUTER START MODEL
  opens.json           open connections after the rip (islands, pads, planar gaps), and of base_cur / base_new
Rip rules (all measured with the router's own rule set: tools/router.py clearance(), SDRAM-D0..15 added as in
tools/route/sync/A/router_a.py, hole-to-hole 0.24)
  C  conflict   other-net (or no-net pad) copper within clearance of any NEW land on any layer of that land (drilled
                lands: all 6 layers); vias also by hole-to-hole 0.24 to a new drilled land: other net with the drill as
                the toolchain models it (a circle of the model's drill, so the X1 slots count as 1.30 mm circles, as
                judge / router_a see them), same net with the real hole (X1 MS1/MS2 = 0.60 x 1.30 slots; judge skips
                same-net pad holes, Altium's Hole To Hole rule does not); a same-net THROUGH via whose land overlaps a
                new SMD pad (owner rule)
  F  feeder     copper of a moved pad's net that served its OLD land: a track with an end inside the old land, a via
                inside it (plane nets included: GND / VCC3V3 ties of old X1 / X4 lands) -- KEPT when it still reaches
                a new land of its own net (conflicts.json 'kept_with_note')
  D  decision   FT-RXTX-LED Top copper outside U2-54/55 (owner: U2-54/55 microvia-in-pad to L3, under the pair);
                the USB pair's old corner + leg segments (replaced by the predicted pair); other-net Top copper within
                clearance of the predicted pair; non-GND vias whose L2 land void (land + 0.09) is closer than 0.10 mm
                (1 H of the 3313 prepreg) to the predicted pair copper (owner: no non-GND via under the pair);
                UART_FT_RTS#'s L3 run (31.95,18.15)->(36.65,19.275), 31 segments: it walls the U2-54/55 via-in-pad
                in on L3, and FT-RXTX-LED does not route without its removal (router_a trial, README);
                power corridors (only at the decided X4 / LD6 / R136 spots): TDI's Top hop at x 34.35 (+ its L3 stub
                and 2 stacks), CHAN23's 3 Top tracks east of X4-MP2 and C8-1's GND via (37.15, 4.00) for VU; CHAN10's
                Top dogleg + stack (31.725, 22.375) for USB5V0 (router_a: VU / USB5V0 'nopath' without them)
  S  stack     every via at the same net and point as a ripped via
Split (tools/route/rev2/F/minrip.py): a track longer than 0.30 mm ripped by rule C only loses just the stretch within
clearance + 0.01 of the new land(s); the pieces (>= 0.05 mm, each re-checked against every new land) are kept: they are
in after_rip*.json and in rip.json 'tracks' (the original in 'remove'). compose with scripts/compose_rev3.py.
"""
import argparse
import json
import math
import os
import shutil
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
PREP = os.path.dirname(HERE)
TOOLS = os.path.abspath(os.path.join(PREP, '..', '..', '..'))
sys.path.insert(0, TOOLS)
import route_conn as C  # noqa: E402
import router as R  # noqa: E402
import prune_stubs as PS  # noqa: E402

R.SDRAM |= {'SDRAM-D%d' % i for i in range(16)}          # as tools/route/sync/A/router_a.py
STACK = R.STACK
W, H = 69.85, 25.4
SRC_MODEL = os.path.join(TOOLS, 'route', 'release_gate', 'model.json')
SRC_MODEL_MD5 = 'bb513e6c222d8b51413f0078f785af78'
BOARD_MD5 = 'e7c1957dae58028baa9ffde699cb468b'
EDGE_MIN = 0.40
HOLE_HOLE = R.HOLE_HOLE                    # 0.24
L2_UNDER = 0.10                            # non-GND via void (land + 0.09) to pair copper, on L2 (1 H, 3313 = 0.1015)
PLANE_NETS = ('GND', 'VCC3V3')

# ------------------------------------------------------------------------------------------------ decisions
X1_DX = 2.54
X4_DX = 2.00
LD6_TO = (35.50, 20.00, 180.0)
# R136: the owner's alternative (35.60, 19.10) rot 0 is used -- measured better (site_check.py, README 'LD6 / R136'):
# pad 1 VCC3V3 lands next to the VCC3V3 stack (35.575, 19.6) instead of 1.8 mm from any VCC3V3 copper (no new 4-level
# microvia stack beside an 0201), pad 2 is 0.2 mm from the kept LD6-A feeder, worst other-net gap 0.137 vs 0.105
R136_TO = (35.60, 19.10, 0.0)
R136_ALT = (37.30, 19.70, 180.0)      # the owner's first spot, kept for the comparison
# R84 / R86: rr_search.py 'chosen' (README 'R84 / R86'): no copper ripped, both re-use their old feeder
R84_TO = (32.15, 20.15, 180.0)     # pad 2 N$LD2A west (31.50, 20.15) on the kept N$LD2A feeder, pad 1 LED2 east (32.80)
R86_TO = (31.75, 22.95, 270.0)     # pad 2 N$BTN south (31.75, 22.30) on the kept R85 run, pad 1 GND north (31.75, 23.60)
RTS_L3_BOX = (31.9, 18.1, 36.7, 19.9)        # UART_FT_RTS# L3 run between its vias (31.95,18.15) and (36.65,19.275)
PAD_MOVES = {('X2', '10'): (-10.16, 0.0), ('X2', '30'): (-10.16, 0.0)}
X2_NEW = {'10': (26.67, 24.13), '30': (26.67, 1.27)}

# the USB pair's east end on the board now (tools/route/release_gate/model.json), replaced by the same copper +2.54
USB_OLD_EAST = {
    'USB_D_P': [(30.5879, 19.85, 30.65, 19.9121), (30.65, 19.9121, 30.65, 20.85)],
    'USB_D_N': [(30.7121, 19.55, 30.95, 19.7879), (30.95, 19.7879, 30.95, 20.85)],
}
USB_W = 0.15


def usb_predicted(dx=X1_DX):
    """Rev 2 corner + leg shifted dx, joined to the kept runs by a straight extension of each run: both legs grow by dx
    exactly, so the P/N match is kept; the legs end inside the moved X1-3 / X1-2 as they do now."""
    out = []
    for net, segs in USB_OLD_EAST.items():
        x0, y0 = segs[0][0], segs[0][1]
        out.append({'net': net, 'layer': 'Top Layer', 'w': USB_W, 'x1': x0, 'y1': y0, 'x2': round(x0 + dx, 4), 'y2': y0})
        for (a, b, c, d) in segs:
            out.append({'net': net, 'layer': 'Top Layer', 'w': USB_W, 'x1': round(a + dx, 4), 'y1': b,
                        'x2': round(c + dx, 4), 'y2': d})
    return out


# ------------------------------------------------------------------------------------------------ geometry
def tseg(t):
    return (t['x1'], t['y1'], t['x2'], t['y2'])


def tlen(t):
    return math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1'])


def pad_layers(p):
    return p['layers'] or (STACK if p['drill'] else [])


def clr(n1, n2, layer):
    return max(R.clearance(n1 or '', layer), R.clearance(n2 or '', layer))


def gap_pad_track(p, t):
    return C.pad_seg(p, tseg(t)) - t['w'] / 2


def gap_pad_via(p, v):
    return C.pad_point(p, v['x'], v['y']) - v['size'] / 2


def gap_pad_pad(a, b):
    ra, rb = C.pad_round(a), C.pad_round(b)
    if ra and rb:
        return math.hypot(a['x'] - b['x'], a['y'] - b['y']) - min(a['w'], a['h']) / 2 - min(b['w'], b['h']) / 2
    if ra:
        return C.pad_point(b, a['x'], a['y']) - min(a['w'], a['h']) / 2
    if rb:
        return C.pad_point(a, b['x'], b['y']) - min(b['w'], b['h']) / 2
    dx = max(abs(a['x'] - b['x']) - (a['w'] + b['w']) / 2, 0)
    dy = max(abs(a['y'] - b['y']) - (a['h'] + b['h']) / 2, 0)
    return math.hypot(dx, dy) if (dx or dy) else -min((a['w'] + b['w']) / 2 - abs(a['x'] - b['x']),
                                                      (a['h'] + b['h']) / 2 - abs(a['y'] - b['y']))


def gap_track_track(a, b):
    return C.seg_seg(tseg(a), tseg(b)) - a['w'] / 2 - b['w'] / 2


def gap_track_via(t, v):
    return C.seg_dist(t['x1'], t['y1'], t['x2'], t['y2'], v['x'], v['y']) - t['w'] / 2 - v['size'] / 2


def is_through(v):
    return v['span'][0] == 'Top Layer' and v['span'][-1] == 'Bottom Layer'


def hole_gap_pad_via(p, v):
    """the toolchain's model (router_a.via_ok, judge.drc): the drill as a circle"""
    return math.hypot(p['x'] - v['x'], p['y'] - v['y']) - p['drill'] / 2 - v['hole'] / 2


SLOT = {'MS1': (0.60, 1.30), 'MS2': (0.60, 1.30)}       # X1 plated slots, width x length (vertical), PcbDoc / fab notes


def hole_gap_real(p, v):
    """the real hole geometry: the X1 slots as 0.60 x 1.30 stadiums (long axis y), every other drill a circle"""
    if p['ref'] == 'X1' and p['pad'] in SLOT:
        w, L = SLOT[p['pad']]
        h = (L - w) / 2
        d = C.seg_dist(p['x'], p['y'] - h, p['x'], p['y'] + h, v['x'], v['y'])
        return d - w / 2 - v['hole'] / 2
    return hole_gap_pad_via(p, v)


def edge_gap_box(x0, y0, x1, y1):
    return min(x0, y0, W - x1, H - y1)


def pbox(p):
    return (p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2)


def tbox(t):
    r = t['w'] / 2
    return (min(t['x1'], t['x2']) - r, min(t['y1'], t['y2']) - r, max(t['x1'], t['x2']) + r, max(t['y1'], t['y2']) + r)


def vbox(v):
    r = v['size'] / 2
    return (v['x'] - r, v['y'] - r, v['x'] + r, v['y'] + r)


def box_gap(a, b):
    dx = max(a[0] - b[2], b[0] - a[2])
    dy = max(a[1] - b[3], b[1] - a[3])
    if dx < 0 and dy < 0:
        return max(dx, dy)
    return math.hypot(max(dx, 0), max(dy, 0))


def koPad(box, name, layers):
    return {'ref': 'KO', 'pad': name, 'net': '', 'x': round((box[0] + box[2]) / 2, 4), 'y': round((box[1] + box[3]) / 2, 4),
            'shape': 'rect', 'w': round(box[2] - box[0], 4), 'h': round(box[3] - box[1], 4), 'layers': list(layers),
            'drill': 0.0, 'plated': False}


def tdesc(t):
    return '%s %s w%.4f (%.4f,%.4f)-(%.4f,%.4f)' % (t['net'], t['layer'], t['w'], t['x1'], t['y1'], t['x2'], t['y2'])


def vdesc(v):
    return '%s (%.4f,%.4f) %s>%s %.2f/%.2f' % (v['net'], v['x'], v['y'], v['span'][0], v['span'][-1], v['size'], v['hole'])


def pdesc(p):
    return '%s-%s(%s)@(%.4f,%.4f)' % (p['ref'], p['pad'], p['net'], p['x'], p['y'])


# ------------------------------------------------------------------------------------------------ inputs
def load_base():
    import hashlib
    raw = open(SRC_MODEL, 'rb').read()
    md5 = hashlib.md5(raw).hexdigest()
    if md5 != SRC_MODEL_MD5:
        sys.exit('REFUSED: %s md5 %s, expected %s (the e7c1957d extract)' % (SRC_MODEL, md5, SRC_MODEL_MD5))
    M = json.loads(raw)
    for v in M['vias']:
        v['span'] = list(v['span'])
    return M


def load_board_read():
    p = os.path.join(PREP, 'board_read.json')
    if not os.path.exists(p):
        sys.exit('run scripts/pcbread.py first (writes prep/board_read.json)')
    B = json.load(open(p))
    if B['md5'] != BOARD_MD5:
        sys.exit('REFUSED: board_read.json is of md5 %s' % B['md5'])
    return B


def rot_pt(dx, dy, deg):
    a = math.radians(deg)
    c, s = round(math.cos(a), 12), round(math.sin(a), 12)
    return dx * c - dy * s, dx * s + dy * c


def place_pads(base, comps, ref, to):
    """the part's pads after moving its origin to (x, y) and turning it to rot (rigid, about the origin)"""
    c = comps[ref]
    tx, ty, trot = to
    d = (trot - c['rot']) % 360
    if round(d) % 90:
        raise ValueError('only 90-degree turns: %s %s -> %s' % (ref, c['rot'], trot))
    out = []
    for p in base['pads']:
        if p['ref'] != ref:
            continue
        ox, oy = rot_pt(p['x'] - c['x'], p['y'] - c['y'], d)
        q = dict(p, x=round(tx + ox, 4), y=round(ty + oy, 4))
        if round(d) % 180 == 90:
            q['w'], q['h'] = p['h'], p['w']
        out.append((p, q))
    if not out:
        raise ValueError('no pads for %s' % ref)
    return out


def build_moves(base, comps, x4_dx=X4_DX, r84=R84_TO, r86=R86_TO, r136=R136_TO, ld6=LD6_TO, parked=()):
    """-> (moves dict ref -> {from, to, rot_from, rot_to}, pad_moves list, moved [(old, new)])"""
    targets = {
        'X1': (comps['X1']['x'] + X1_DX, comps['X1']['y'], comps['X1']['rot']),
        'X4': (round(comps['X4']['x'] + x4_dx, 4), comps['X4']['y'], comps['X4']['rot']),
        'LD6': ld6, 'R136': r136, 'R84': r84, 'R86': r86,
    }
    moved, moves = [], {}
    for ref, to in targets.items():
        if ref in parked:
            continue
        c = comps[ref]
        moves[ref] = {'ref': ref, 'layer': c['layer'], 'pattern': c['pattern'], 'from': [c['x'], c['y']], 'rot_from': c['rot'],
                      'to': [round(to[0], 4), round(to[1], 4)], 'rot_to': to[2], 'dx': round(to[0] - c['x'], 4),
                      'dy': round(to[1] - c['y'], 4), 'rotates': round((to[2] - c['rot']) % 360) != 0}
        moved += place_pads(base, comps, ref, to)
    pad_moves = []
    for (ref, pad), (dx, dy) in PAD_MOVES.items():
        p = [q for q in base['pads'] if q['ref'] == ref and q['pad'] == pad]
        assert len(p) == 1, (ref, pad)
        p = p[0]
        q = dict(p, x=round(p['x'] + dx, 4), y=round(p['y'] + dy, 4))
        assert abs(q['x'] - X2_NEW[pad][0]) < 1e-3 and abs(q['y'] - X2_NEW[pad][1]) < 1e-3, (pad, q['x'], q['y'])
        pad_moves.append({'ref': ref, 'pad': pad, 'net': p['net'], 'from': [p['x'], p['y']], 'to': [q['x'], q['y']],
                          'dx': dx, 'dy': dy})
        moved.append((p, q))
    return moves, pad_moves, moved


def model_with(base, moved, parked=()):
    key = {(o['ref'], o['pad']): n for o, n in moved}
    M = dict(base)
    M['pads'] = [key.get((p['ref'], p['pad']), p) for p in base['pads'] if p['ref'] not in parked]
    return M


# ------------------------------------------------------------------------------------------------ rip
class Rip:
    def __init__(self, T, V):
        self.T, self.V = T, V
        self.rt, self.rv = defaultdict(list), defaultdict(list)
        self.notes = defaultdict(list)          # via index -> kept-with-note
        self.kept_feeders = []                  # feeder copper kept because it still reaches a same-net new land
        self.pieces = {}                        # track index -> kept pieces of a split track

    def t(self, i, why):
        self.rt[i].append(why)

    def v(self, i, why):
        self.rv[i].append(why)

    def note(self, i, why):
        self.notes[i].append(why)


def grid_index(objs, boxf, cell=1.0):
    g = defaultdict(list)
    for i, o in enumerate(objs):
        b = boxf(o)
        for gx in range(int(math.floor(b[0] / cell)), int(math.floor(b[2] / cell)) + 1):
            for gy in range(int(math.floor(b[1] / cell)), int(math.floor(b[3] / cell)) + 1):
                g[(gx, gy)].append(i)
    return g


def near(g, box, m=0.6, cell=1.0):
    out = set()
    for gx in range(int(math.floor((box[0] - m) / cell)), int(math.floor((box[2] + m) / cell)) + 1):
        for gy in range(int(math.floor((box[1] - m) / cell)), int(math.floor((box[3] + m) / cell)) + 1):
            out.update(g.get((gx, gy), ()))
    return out


def conflicts_of_pad(p, T, V, gT, gV, rip, tag=None):
    """rule C for one new land p"""
    tag = tag or 'new %s' % pdesc(p)
    pl = set(pad_layers(p))
    bx = pbox(p)
    for i in near(gT, bx):
        t = T[i]
        if t['layer'] not in pl or (p['net'] and t['net'] == p['net']):
            continue
        g = gap_pad_track(p, t)
        need = clr(t['net'], p['net'], t['layer'])
        if g < need - 1e-4:
            rip.t(i, 'C: %s %.4f < %.2f to %s' % (t['layer'], g, need, tag))
    for i in near(gV, bx):
        v = V[i]
        sh = pl & set(v['span'])
        if not sh:
            continue
        if not (p['net'] and v['net'] == p['net']):
            for l in STACK:
                if l in sh:
                    g = gap_pad_via(p, v)
                    need = clr(v['net'], p['net'], l)
                    if g < need - 1e-4:
                        rip.v(i, 'C: %s land %.4f < %.2f to %s' % (l, g, need, tag))
                        break
        if p['drill']:
            # other net: the toolchain's circle model (what judge / router_a check); same net: the real geometry
            # (judge skips same-net pad holes; Altium's Hole To Hole rule does not)
            same = bool(p['net']) and v['net'] == p['net']
            hg = hole_gap_real(p, v) if same else hole_gap_pad_via(p, v)
            if hg < HOLE_HOLE - 1e-4:
                rip.v(i, 'C: hole-to-hole %.4f < %.2f to %s%s' % (hg, HOLE_HOLE, tag, ' (same net, real hole shape)'
                                                                   if same else ''))
            elif same and hole_gap_pad_via(p, v) < HOLE_HOLE - 1e-4:
                rip.note(i, 'kept: same-net hole-to-hole %.4f to %s is a slot artefact of the circle model (%.4f)'
                         % (hg, tag, hole_gap_pad_via(p, v)))
        elif p['net'] and v['net'] == p['net'] and is_through(v) and C.pad_point(p, v['x'], v['y']) < v['size'] / 2 - 1e-4:
            rip.v(i, 'C: same-net THROUGH via land in new SMD pad %s (owner rule)' % tag)


def feeders_of_pad(o, n, T, V, gT, gV, rip, newlands):
    """rule F: copper of the pad's net serving the OLD land o and no longer reaching a NEW land of that net
    (newlands: every moved pad at its new place; copper that still touches one of its own net is kept, unless rule
    C / D rips it)"""
    if not o['net']:
        return
    pl = set(pad_layers(o))
    tag = 'old %s' % pdesc(o)
    mine = [q for q in newlands if q['net'] == o['net']]
    for i in near(gT, pbox(o), 0.2):
        t = T[i]
        if t['net'] != o['net'] or t['layer'] not in pl:
            continue
        if C.pad_point(o, t['x1'], t['y1']) <= 1e-4 or C.pad_point(o, t['x2'], t['y2']) <= 1e-4:
            if any(t['layer'] in pad_layers(q) and C.pad_seg(q, tseg(t)) <= t['w'] / 2 + 1e-4 for q in mine):
                rip.kept_feeders.append((i, tag))
                continue
            rip.t(i, 'F: end in %s' % tag)
    for i in near(gV, pbox(o), 0.2):
        v = V[i]
        if v['net'] == o['net'] and pl & set(v['span']) and C.pad_point(o, v['x'], v['y']) <= 1e-4:
            if any(set(v['span']) & set(pad_layers(q)) and C.pad_point(q, v['x'], v['y']) <= 1e-4 for q in mine):
                rip.kept_feeders.append((-1 - i, tag))
                continue
            rip.v(i, 'F: in %s' % tag)


SPLIT_MIN = 0.30          # tracks longer than this, ripped only by rule C, are split (minrip.py): only the stretch
SPLIT_MARGIN = 0.01       # closer than clearance + SPLIT_MARGIN to a new land goes; pieces under PIECE_MIN are dropped
PIECE_MIN = 0.05


def bad_interval(t, p, need):
    """minrip.bad_interval: [s_lo, s_hi] of the track parameter where its copper is closer than need to pad p"""
    L = tlen(t)

    def g(s):
        return C.pad_point(p, t['x1'] + (t['x2'] - t['x1']) * s, t['y1'] + (t['y2'] - t['y1']) * s) - t['w'] / 2
    if gap_pad_track(p, t) >= need:
        return None
    if L < 1e-9:
        return (0.0, 1.0)
    n = max(4, int(L / 0.002))
    ss = [k / n for k in range(n + 1)]
    gs = [g(s) for s in ss]
    bad = [k for k in range(n + 1) if gs[k] < need] or [min(range(n + 1), key=lambda k: gs[k])]
    lo, hi = bad[0], bad[-1]

    def bis(a, b):
        for _ in range(40):
            m = (a + b) / 2
            if g(m) < need:
                b = m
            else:
                a = m
        return a
    return (0.0 if lo == 0 else bis(ss[lo - 1], ss[lo]), 1.0 if hi == n else bis(ss[hi + 1], ss[hi]))


def split_tracks(rip, T, newlands):
    """C-only rips of long tracks keep the pieces that clear every new land (rip.pieces)"""
    for i, rs in list(rip.rt.items()):
        t = T[i]
        if any(not r.startswith('C:') for r in rs) or tlen(t) <= SPLIT_MIN:
            continue
        cuts = []
        for p in newlands:
            if t['layer'] not in pad_layers(p) or (p['net'] and p['net'] == t['net']):
                continue
            need = clr(t['net'], p['net'], t['layer'])
            if gap_pad_track(p, t) >= need - 1e-4:
                continue
            iv = bad_interval(t, p, need + SPLIT_MARGIN)
            if iv:
                cuts.append(iv)
        cuts.sort()
        merged = []
        for a, b in cuts:
            if merged and a <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(merged[-1][1], b))
            else:
                merged.append((a, b))
        free, s = [], 0.0
        for a, b in merged:
            if a > s:
                free.append((s, a))
            s = max(s, b)
        if s < 1.0:
            free.append((s, 1.0))
        L = tlen(t)
        pcs = []
        for a, b in free:
            if (b - a) * L < PIECE_MIN:
                continue
            pc = dict(t)
            if a > 0:
                pc['x1'], pc['y1'] = round(t['x1'] + (t['x2'] - t['x1']) * a, 4), round(t['y1'] + (t['y2'] - t['y1']) * a, 4)
            if b < 1:
                pc['x2'], pc['y2'] = round(t['x1'] + (t['x2'] - t['x1']) * b, 4), round(t['y1'] + (t['y2'] - t['y1']) * b, 4)
            if all(gap_pad_track(p, pc) >= clr(t['net'], p['net'], t['layer']) + 1e-4 for p in newlands
                   if t['layer'] in pad_layers(p) and not (p['net'] and p['net'] == t['net'])):
                pcs.append(pc)
        if pcs:
            rip.pieces[i] = pcs


def compute(base, comps, x4_dx=X4_DX, r84=R84_TO, r86=R86_TO, r136=R136_TO, ld6=LD6_TO, parked=(), decisions=True,
            split=True):
    """-> dict with base_new, moves, pad_moves, moved, rip (Rip), keepouts, after-rip model and checks"""
    moves, pad_moves, moved = build_moves(base, comps, x4_dx, r84, r86, r136, ld6, parked)
    bn = model_with(base, moved, parked)
    T, V = base['tracks'], base['vias']
    gT, gV = grid_index(T, tbox), grid_index(V, vbox)
    rip = Rip(T, V)
    newlands = [n for _, n in moved]
    for o, n in moved:
        conflicts_of_pad(n, T, V, gT, gV, rip)
        feeders_of_pad(o, n, T, V, gT, gV, rip, newlands)
    pair = usb_predicted()
    ko = []
    if decisions:
        u2 = [p for p in base['pads'] if p['ref'] == 'U2' and p['pad'] in ('54', '55')]

        def in_u2(x, y):
            for p in u2:
                if C.pad_point(p, x, y) <= 1e-4:
                    return p['pad']
            return None
        for i, t in enumerate(T):
            if t['net'] != 'FT-RXTX-LED':
                continue
            a, b = in_u2(t['x1'], t['y1']), in_u2(t['x2'], t['y2'])
            if a and b and a != b:
                continue                       # the U2-54 / U2-55 joiner stays
            rip.t(i, 'D: FT-RXTX-LED Top copper outside the U2-54/55 joiner (owner: U2-54/55 laser via-in-pad to '
                     'L3, under the USB pair, stacked microvia up at LD6-K)')
        for i, v in enumerate(V):
            if v['net'] == 'FT-RXTX-LED':
                rip.v(i, 'D: FT-RXTX-LED via (owner: new L3 route)')
        # the L3 escape: UART_FT_RTS#'s L3 run from its L3-L4 via (31.95, 18.15) to its Top-L2-L3 stack (36.65, 19.275)
        # walls U2-54/55 in on L3 (with CHAN19, FT-PWREN# and the VCC3V3 stack at (30.825, 18.675): every exit is
        # 0.127..0.224 mm wide, a 0.076 track needs 0.256). Measured: router_a cannot route FT-RXTX-LED on that base
        # (any layer, 3 M expansions); with this run ripped it routes both nets (README 'FT-RXTX-LED').
        n_rts = 0
        for i, t in enumerate(T):
            if t['net'] == 'UART_FT_RTS#' and t['layer'] == 'L3-SIG' and \
                    all(RTS_L3_BOX[0] <= x <= RTS_L3_BOX[2] for x in (t['x1'], t['x2'])) and \
                    all(RTS_L3_BOX[1] <= y <= RTS_L3_BOX[3] for y in (t['y1'], t['y2'])):
                rip.t(i, 'D: UART_FT_RTS# L3 run (31.95,18.15)-(36.65,19.275) walls the U2-54/55 via-in-pad in on L3 '
                         '(FT-RXTX-LED unroutable without it: router_a trial); re-routed by the router')
                n_rts += 1
        assert n_rts == 31, ('UART_FT_RTS# L3 run', n_rts)
        if abs(x4_dx - X4_DX) < 1e-9 and r136 == R136_TO and ld6 == LD6_TO:
            # power-net corridors (measured with router_a on the C/F/D rip, README 'Power corridors'): VU and USB5V0
            # have no legal path ('nopath') without these; with them both route on Top at 0.20, 0 vias
            def tr(net, layer, a, b):
                hit = [i for i, t in enumerate(T) if t['net'] == net and t['layer'] == layer and
                       {(round(t['x1'], 4), round(t['y1'], 4)), (round(t['x2'], 4), round(t['y2'], 4))} == {a, b}]
                assert len(hit) == 1, (net, layer, a, b, hit)
                return hit[0]

            def vi(net, x, y):
                hit = [i for i, v in enumerate(V) if v['net'] == net and abs(v['x'] - x) < 1e-4 and abs(v['y'] - y) < 1e-4]
                assert hit, (net, x, y)
                return hit
            why_vu = ('D: VU corridor under X4 (the new X4-2 / X4-MP2 lands took the old VU path; VU nopath without '
                      'this): ')
            for net, layer, a, b, what in (
                    ('TDI', 'Top Layer', (34.35, 4.2), (34.35, 5.575), 'TDI Top hop walls x 34.35 from CHAN19 to X4-2'),
                    ('TDI', 'L3-SIG', (34.35, 4.0), (34.35, 4.2), 'TDI L3 stub of the hop'),
                    ('CHAN23', 'Top Layer', (36.8, 3.9), (36.8, 4.0), 'CHAN23 Top wall east of X4-MP2'),
                    ('CHAN23', 'Top Layer', (36.8, 4.0), (37.0, 6.65), 'CHAN23 Top wall east of X4-MP2'),
                    ('CHAN23', 'Top Layer', (37.35, 3.65), (38.2, 4.5), 'CHAN23 Top diagonal across the X4-MP2 neck')):
                rip.t(tr(net, layer, a, b), why_vu + what)
            for net, x, y, what in (('TDI', 34.35, 4.2, 'TDI hop stack'), ('TDI', 34.35, 5.575, 'TDI hop stack'),
                                    ('GND', 37.15, 4.0, 'C8-1 GND plane tie in the 0.65 mm neck X4-MP2 / SD-CMD via')):
                for i in vi(net, x, y):
                    rip.v(i, why_vu + what)
            why_5v = ('D: USB5V0 corridor north of the new X1-2..5 (USB5V0 nopath without this): CHAN10 Top dogleg and '
                      'its Top-L2-L3 stack at (31.725, 22.375) block the way to the kept USB5V0 run (31.425, 22.15)')
            for a, b in (((31.35, 22.85), (31.7, 22.5)), ((31.7, 22.5), (31.725, 22.375))):
                rip.t(tr('CHAN10', 'Top Layer', a, b), why_5v)
            for i in vi('CHAN10', 31.725, 22.375):
                rip.v(i, why_5v)
        old = {(n, s) for n, segs in USB_OLD_EAST.items() for s in segs}
        for i, t in enumerate(T):
            if (t['net'], (t['x1'], t['y1'], t['x2'], t['y2'])) in old:
                rip.t(i, 'D: USB pair corner/leg at the old X1 (replaced by the same copper +%.2f)' % X1_DX)
        found = sum(1 for i in rip.rt if any(r.startswith('D: USB pair') for r in rip.rt[i]))
        assert found == 4, ('USB east-end segments not found', found)
        for s in pair:
            b = tbox(s)
            for i in near(gT, b):
                t = T[i]
                if t['layer'] != 'Top Layer' or t['net'] in ('USB_D_P', 'USB_D_N'):
                    continue
                g = gap_track_track(s, t)
                need = clr(t['net'], s['net'], 'Top Layer')
                if g < need - 1e-4:
                    rip.t(i, 'D: Top %.4f < %.2f to the predicted %s' % (g, need, s['net']))
            for i in near(gV, b):
                v = V[i]
                if v['net'] in ('USB_D_P', 'USB_D_N'):
                    continue
                if 'Top Layer' in v['span']:
                    g = gap_track_via(s, v)
                    need = clr(v['net'], s['net'], 'Top Layer')
                    if g < need - 1e-4:
                        rip.v(i, 'D: Top land %.4f < %.2f to the predicted %s' % (g, need, s['net']))
                if 'L2-GND' in v['span'] and v['net'] != 'GND':
                    g = gap_track_via(s, v) - R.CLEAR
                    if g < L2_UNDER - 1e-4:
                        rip.v(i, 'D: non-GND via, L2 void %.4f mm (< %.2f) from the predicted %s copper (owner: no '
                                 'non-GND via under the pair)' % (g, L2_UNDER, s['net']))
        # router keepouts: the predicted pair on Top (router keeps its 0.09 from them), and on L2 grown so a router
        # via's land + 0.09 void stays >= L2_UNDER from the pair copper
        for k, s in enumerate(pair):
            b = tbox(s)
            ko.append({'name': 'USB_TOP_%d' % k, 'box': [round(c, 4) for c in b], 'layers': ['Top Layer'],
                       'why': 'predicted %s copper (the hand-route draws it; the router must leave it free)' % s['net']})
            g = L2_UNDER
            ko.append({'name': 'USB_L2_%d' % k, 'box': [round(b[0] - g, 4), round(b[1] - g, 4), round(b[2] + g, 4),
                                                         round(b[3] + g, 4)], 'layers': ['L2-GND'],
                       'why': 'L2 reference under the predicted %s: no via land (router adds its 0.09) within %.2f + 0.09'
                              % (s['net'], g)})
    # stacks
    partner = defaultdict(list)
    for i, v in enumerate(V):
        partner[(v['net'], round(v['x'], 4), round(v['y'], 4))].append(i)
    for i in list(rip.rv):
        v = V[i]
        for j in partner[(v['net'], round(v['x'], 4), round(v['y'], 4))]:
            if j not in rip.rv:
                rip.v(j, 'S: stack partner of %s' % vdesc(v))
    if split:
        split_tracks(rip, T, newlands)
    ar = dict(bn)
    ar['tracks'] = [t for i, t in enumerate(T) if i not in rip.rt] + [pc for i in sorted(rip.pieces) for pc in rip.pieces[i]]
    ar['vias'] = [v for i, v in enumerate(V) if i not in rip.rv]
    return {'moves': moves, 'pad_moves': pad_moves, 'moved': moved, 'base_new': bn, 'rip': rip, 'after': ar,
            'pair': pair, 'ko': ko, 'x4_dx': x4_dx}


# ------------------------------------------------------------------------------------------------ checks
def pad_checks(M, moved):
    """new lands against every other pad (other net / no net, sharing a layer): clearance and hole-to-hole; edge"""
    out = []
    newkeys = {(n['ref'], n['pad']) for _, n in moved}
    pads = M['pads']
    for _, n in moved:
        for p in pads:
            if (p['ref'], p['pad']) == (n['ref'], n['pad']):
                continue
            if p['ref'] == n['ref'] and p['ref'] != 'X2':
                continue
            if (p['ref'], p['pad']) in newkeys and (p['ref'], p['pad']) < (n['ref'], n['pad']):
                continue
            sh = set(pad_layers(p)) & set(pad_layers(n))
            if not sh:
                continue
            g = gap_pad_pad(n, p)
            if n['net'] and n['net'] == p['net']:
                need = -9
            else:
                need = max(clr(n['net'], p['net'], l) for l in sh)
            if g < need + 0.15:
                out.append({'a': pdesc(n), 'b': pdesc(p), 'gap': round(g, 4), 'rule': need if need > -9 else None,
                            'ok': g >= need - 1e-4})
            if n['drill'] and p['drill']:
                hg = math.hypot(n['x'] - p['x'], n['y'] - p['y']) - n['drill'] / 2 - p['drill'] / 2
                if hg < HOLE_HOLE + 0.3:
                    out.append({'a': pdesc(n), 'b': pdesc(p), 'hole_gap': round(hg, 4), 'rule': HOLE_HOLE,
                                'ok': hg >= HOLE_HOLE - 1e-4})
    edge = []
    for _, n in moved:
        e = edge_gap_box(*pbox(n))
        if e < 0.6:
            edge.append({'pad': pdesc(n), 'edge_mm': round(e, 4)})
    return out, edge


def pair_checks(M, pair):
    """predicted pair segments against every pad and the after-rip copper (Top), and L2 vias near it"""
    out = []
    for s in pair:
        for p in M['pads']:
            if 'Top Layer' not in pad_layers(p) or p['net'] == s['net']:
                continue
            g = gap_pad_track(p, s)
            if g < 0.30:
                out.append({'seg': tdesc(s), 'obj': 'pad ' + pdesc(p), 'gap': round(g, 4), 'ok': g >= clr(p['net'], s['net'], 'Top Layer') - 1e-4})
        for t in M['tracks']:
            if t['layer'] != 'Top Layer' or t['net'] in ('USB_D_P', 'USB_D_N'):
                continue
            g = gap_track_track(s, t)
            if g < 0.20:
                out.append({'seg': tdesc(s), 'obj': 'track ' + tdesc(t), 'gap': round(g, 4), 'ok': g >= 0.09 - 1e-4})
        for v in M['vias']:
            if v['net'] in ('USB_D_P', 'USB_D_N'):
                continue
            if 'Top Layer' in v['span'] or 'L2-GND' in v['span']:
                g = gap_track_via(s, v)
                if g < 0.35:
                    out.append({'seg': tdesc(s), 'obj': 'via ' + vdesc(v), 'gap': round(g, 4),
                                'l2_void_gap': round(g - R.CLEAR, 4) if 'L2-GND' in v['span'] and v['net'] != 'GND' else None,
                                'ok': (g >= 0.09 - 1e-4 or 'Top Layer' not in v['span']) and
                                      not ('L2-GND' in v['span'] and v['net'] != 'GND' and g - R.CLEAR < L2_UNDER - 1e-4)})
    return out


def usb_lengths(M, pair):
    """P / N length of the kept pair + the predicted segments"""
    res = {}
    for net in ('USB_D_P', 'USB_D_N'):
        kept = [t for t in M['tracks'] if t['net'] == net]
        res[net] = {'kept_mm': round(sum(map(tlen, kept)), 4),
                    'predicted_added_mm': round(sum(tlen(s) for s in pair if s['net'] == net), 4)}
        res[net]['total_mm'] = round(res[net]['kept_mm'] + res[net]['predicted_added_mm'], 4)
    res['mismatch_mm'] = round(abs(res['USB_D_P']['total_mm'] - res['USB_D_N']['total_mm']), 4)
    return res


def island_report(M):
    isl = C.islands(M)
    oc = C.open_count(isl)
    opens = []
    for net, gs in sorted(isl.items()):
        if len(gs) < 2:
            continue
        desc = []
        for g in gs:
            pads = ['%s-%s' % (M['pads'][i]['ref'], M['pads'][i]['pad']) for i in g['pads']]
            pts = [(M['pads'][i]['x'], M['pads'][i]['y']) for i in g['pads']]
            for i in g['tracks']:
                t = M['tracks'][i]
                pts += [(t['x1'], t['y1']), (t['x2'], t['y2'])]
            for i in g['vias']:
                pts.append((M['vias'][i]['x'], M['vias'][i]['y']))
            xs, ys = [q[0] for q in pts], [q[1] for q in pts]
            layers = sorted({M['tracks'][i]['layer'] for i in g['tracks']} |
                            {l for i in g['pads'] for l in pad_layers(M['pads'][i])}, key=STACK.index)
            desc.append({'pads': pads, 'tracks': len(g['tracks']), 'vias': len(g['vias']), 'plane': g['plane'],
                         'layers': layers,
                         'bbox': [round(min(xs), 3), round(min(ys), 3), round(max(xs), 3), round(max(ys), 3)] if pts else None,
                         '_pts': pts})
        for d in desc:
            best = 99.0
            for e in desc:
                if e is d:
                    continue
                for (x1, y1) in d['_pts'][:600]:
                    for (x2, y2) in e['_pts'][:600]:
                        best = min(best, math.hypot(x1 - x2, y1 - y2))
            d['gap_to_nearest_island_mm'] = round(best, 3) if best < 99 else None
        for d in desc:
            d.pop('_pts')
        opens.append({'net': net, 'open_connections': len(gs) - 1, 'islands': desc})
    return oc, opens


def rip_summary(res):
    rip, T, V = res['rip'], res['rip'].T, res['rip'].V
    by = defaultdict(lambda: {'tracks': 0, 'vias': 0, 'through_vias': 0, 'track_mm': 0.0})
    cat = Counter()
    for i, rs in rip.rt.items():
        b = by[T[i]['net']]
        b['tracks'] += 1
        b['track_mm'] += tlen(T[i])
        b['track_mm_net_of_kept_pieces'] = b.get('track_mm_net_of_kept_pieces', 0.0) + tlen(T[i]) - sum(
            tlen(pc) for pc in rip.pieces.get(i, []))
        b['split'] = b.get('split', 0) + (i in rip.pieces)
        for r in {r.split(':')[0] for r in rs}:
            cat['track ' + r] += 1
    for i, rs in rip.rv.items():
        b = by[V[i]['net']]
        b['vias'] += 1
        b['through_vias'] += is_through(V[i])
        for r in {r.split(':')[0] for r in rs}:
            cat['via ' + r] += 1
    for b in by.values():
        b['track_mm'] = round(b['track_mm'], 3)
        if 'track_mm_net_of_kept_pieces' in b:
            b['track_mm_net_of_kept_pieces'] = round(b['track_mm_net_of_kept_pieces'], 3)
    sd = sorted({V[i]['net'] for i in rip.rv if V[i]['net'] in R.SDRAM} | {T[i]['net'] for i in rip.rt if T[i]['net'] in R.SDRAM})
    lost = [tlen(T[i]) - sum(tlen(pc) for pc in rip.pieces.get(i, [])) for i in rip.rt]
    return {'tracks': len(rip.rt), 'vias': len(rip.rv), 'through_vias': sum(is_through(V[i]) for i in rip.rv),
            'split_tracks': len(rip.pieces), 'kept_pieces': sum(len(v) for v in rip.pieces.values()),
            'ripped_copper_mm_net_of_pieces': round(sum(lost), 3),
            'longest_whole_ripped_track_mm': round(max((tlen(T[i]) for i in rip.rt if i not in rip.pieces), default=0), 3),
            'by_category': dict(sorted(cat.items())), 'sdram_nets_touched': sd,
            'sdram_vias': sorted(vdesc(V[i]) for i in rip.rv if V[i]['net'] in R.SDRAM),
            'by_net': {k: dict(v) for k, v in sorted(by.items())}}


# ------------------------------------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--x4-dx', type=float, default=X4_DX)
    ap.add_argument('--r84', default='')
    ap.add_argument('--r86', default='')
    ap.add_argument('--r136', default='')
    ap.add_argument('--out', default=PREP)
    ap.add_argument('--quiet', action='store_true')
    a = ap.parse_args()

    def trip(s, d):
        return tuple(float(x) for x in s.split(',')) if s else d
    r84, r86, r136 = trip(a.r84, R84_TO), trip(a.r86, R86_TO), trip(a.r136, R136_TO)
    OUT = os.path.abspath(a.out)
    os.makedirs(OUT, exist_ok=True)
    base = load_base()
    B = load_board_read()
    comps = B['components']
    # the model's pads must sit where the PcbDoc says the parts are (origin = pad centroid for the small parts)
    for ref in ('LD6', 'R136', 'R84', 'R86'):
        ps = [p for p in base['pads'] if p['ref'] == ref]
        cx, cy = sum(p['x'] for p in ps) / len(ps), sum(p['y'] for p in ps) / len(ps)
        assert abs(cx - comps[ref]['x']) < 2e-3 and abs(cy - comps[ref]['y']) < 2e-3, (ref, cx, cy, comps[ref])
    if os.path.abspath(OUT) == os.path.abspath(PREP):
        shutil.copyfile(SRC_MODEL, os.path.join(OUT, 'base_cur.json'))
    res = compute(base, comps, a.x4_dx, r84, r86, r136)
    bn, ar, rip = res['base_new'], res['after'], res['rip']
    T, V = base['tracks'], base['vias']
    json.dump(bn, open(os.path.join(OUT, 'base_new.json'), 'w'))
    json.dump(ar, open(os.path.join(OUT, 'after_rip_noko.json'), 'w'))
    model = dict(ar)
    model['pads'] = ar['pads'] + [koPad(k['box'], k['name'], k['layers']) for k in res['ko']]
    json.dump(model, open(os.path.join(OUT, 'after_rip.json'), 'w'))
    # moves.json
    newpads = {}
    for o, n in res['moved']:
        newpads.setdefault(n['ref'], []).append({'pad': n['pad'], 'net': n['net'], 'from': [o['x'], o['y']],
                                                 'to': [n['x'], n['y']], 'w': n['w'], 'h': n['h']})
    json.dump({'_note': 'Component origins / rotations are the PcbDoc Components6 values (prep/board_read.json). '
               'emit_copper.py "moves" carries dx/dy only; R136 (and any part with rotates=true) needs a placement '
               'script that also sets Rotation (FabB_SyncPlace.pas pattern). X2 pads 10/30 move as PADS '
               '(FabB_Rev2Pads2.pas reversed), with labels C7/C20.',
               'x1_dx': X1_DX, 'x4_dx': a.x4_dx, 'components': res['moves'], 'x2_pads': res['pad_moves'],
               'pads_after': newpads}, open(os.path.join(OUT, 'moves.json'), 'w', newline='\n'), indent=1)
    # keepouts.json
    json.dump({'_note': 'Router keepouts (no-net pads ref KO in after_rip.json) and the predicted USB pair. The '
               'predicted pair is the Rev 2 east end (corner + leg) shifted +%.2f, joined to the kept runs by straight '
               'extensions; both legs grow %.2f mm, so the Rev 2 P/N match holds. It is the hand-route proposal, '
               'not yet copper: judge it with usb_metrics.' % (X1_DX, X1_DX),
               'usb_pair_predicted': res['pair'], 'usb_pair_remove': [
                   {'net': n, 'layer': 'Top Layer', 'w': USB_W, 'x1': s[0], 'y1': s[1], 'x2': s[2], 'y2': s[3]}
                   for n, segs in USB_OLD_EAST.items() for s in segs],
               'usb_lengths': usb_lengths(ar, res['pair']), 'keepouts': res['ko'], 'edge_min_mm': EDGE_MIN,
               'l2_under_mm': L2_UNDER}, open(os.path.join(OUT, 'keepouts.json'), 'w', newline='\n'), indent=1)
    # rip.json
    json.dump({'_meta': {'board': 'zulu_a7_fab_b.PcbDoc md5 %s (Rev_3 byte copy of Rev 2)' % BOARD_MD5,
                         'model': 'tools/route/release_gate/model.json md5 %s' % SRC_MODEL_MD5,
                         'apply_to': 'the board after the placement scripts (X2 pads, X1/X4/LD6/R136/R84/R86 moved); '
                                     'match keys as emit_copper / emit_delta; copper = base_cur',
                         'x4_dx': a.x4_dx, 'r84': r84, 'r86': r86, 'r136': r136, 'ld6': LD6_TO},
               '_tracks_note': "'tracks' = the kept pieces of split long tracks (rule C only): the board's original "
                               "track is in 'remove' and the pieces are re-added. compose with scripts/compose_rev3.py "
                               "(tools/compose_plan.py ignores rip['tracks'] and would lose them).",
               'remove': [T[i] for i in sorted(rip.rt)], 'remove_vias': [V[i] for i in sorted(rip.rv)],
               'tracks': [pc for i in sorted(rip.pieces) for pc in rip.pieces[i]], 'vias': [], 'moves': []},
              open(os.path.join(OUT, 'rip.json'), 'w', newline='\n'), indent=1)
    # checks
    pc, edge = pad_checks(bn, res['moved'])
    prc = pair_checks(ar, res['pair'])
    dt, dv, _, _ = PS.analyse(ar)
    oc_cur, _ = island_report(base)
    oc_new, _ = island_report(bn)
    oc, opens = island_report(ar)
    summ = rip_summary(res)
    summ['pad_pad_violations'] = [c for c in pc if not c['ok']]
    summ['pair_check_violations'] = [c for c in prc if not c['ok']]
    summ['dead_after_rip'] = {'tracks': len(dt), 'vias': len(dv)}
    summ['opens_after_rip'] = sum(oc.values())
    summ['open_nets'] = len(oc)
    items = []
    for i in sorted(rip.rt):
        items.append({'kind': 'track', 'obj': T[i], 'why': rip.rt[i], 'kept_pieces': rip.pieces.get(i, [])})
    for i in sorted(rip.rv):
        items.append({'kind': 'via', 'obj': V[i], 'why': rip.rv[i]})
    kept = [{'kind': 'track' if i >= 0 else 'via', 'obj': T[i] if i >= 0 else V[-1 - i], 'why': 'feeder of %s kept: it still '
             'reaches a new land of its net' % tag} for i, tag in rip.kept_feeders
            if (i >= 0 and i not in rip.rt) or (i < 0 and -1 - i not in rip.rv)]
    kept += [{'kind': 'via', 'obj': V[i], 'why': w} for i, ws in rip.notes.items() if i not in rip.rv for w in ws]
    json.dump({'_note': 'Ripped objects with their reasons (C conflict, F feeder of an old land, D owner decision, '
               'S stack partner); pad checks of the new lands (gap within rule + 0.15 listed); pair checks of the '
               'predicted USB copper against the after-rip board; dead copper left (compose_plan prunes it).',
               'summary': summ, 'pad_checks': pc, 'pad_edge': edge, 'pair_checks': prc, 'items': items,
               'kept_with_note': kept, 'dead_after_rip': {'tracks': dt, 'vias': dv}},
              open(os.path.join(OUT, 'conflicts.json'), 'w', newline='\n'), indent=1)
    json.dump({'_note': 'route_conn.islands on after_rip_noko.json (L2 pour joins GND vias / PTH reaching L2, L5 pour '
               'VCC3V3). open = islands - 1 per net. gap = planar distance between island points.',
               'base_cur_open': sum(oc_cur.values()), 'base_new_open': sum(oc_new.values()),
               'base_new_open_by_net': oc_new, 'after_rip_open': sum(oc.values()), 'after_rip_open_by_net': oc,
               'nets_to_route': sorted(oc), 'opens': opens}, open(os.path.join(OUT, 'opens.json'), 'w', newline='\n'), indent=1)
    if not a.quiet:
        print(json.dumps({k: v for k, v in summ.items() if k != 'by_net'}, indent=1))
        for n, b in summ['by_net'].items():
            print('  %-14s tracks %3d (%.2f mm, %.2f mm net of kept pieces, %d split) vias %3d (through %d)' % (
                n, b['tracks'], b['track_mm'], b.get('track_mm_net_of_kept_pieces', 0.0), b.get('split', 0), b['vias'],
                b['through_vias']))
        print('opens after rip: %d on %d nets: %s' % (sum(oc.values()), len(oc), dict(oc)))
        print('base_cur open %d, base_new open %d' % (sum(oc_cur.values()), sum(oc_new.values())))
        print('USB lengths', json.dumps(usb_lengths(ar, res['pair'])))


if __name__ == '__main__':
    main()
