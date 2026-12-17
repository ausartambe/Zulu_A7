"""jtaglib.py -- shared constants and geometry for the Fab B Rev 4 JTAG-row change (place_jtag.py, gate_jtag.py).
Read-only on the project.

THE CHANGE (owner, 2026-12-10): on Fab B Rev 4 (= the released Fab B Rev 2 board, PcbDoc e7c1957d, DRC 0), move JP3 and
JP4 into one 1x6 through-hole row beside X3, as no-PMOD Rev 4 did on 2026-11-25 (Zulu_A7_no_pmod/Rev_4/docs/jtag_top.md):
JP4 (TDI, TDO, VCC3V3) holes x 1.26 / 3.80 / 6.34 and JP3 (TCK, TMS, GND) holes x 8.88 / 11.42 / 13.96, all at y 21.00;
the bottom parts the row displaces go to the no-PMOD sites (C11 / C12 / R35 +0.95 y, C13 to (2.15, 19.59), R34 turned
+90 to origin (14.42, 17.59)).  X3, BTN, C158, U7, C149 already sit where no-PMOD has them and do not move.

CURRENT board = tools/route/illustration/base.json (route_model extract, copper-identical to the PcbDoc).

Placement model (Altium; proven by calibrate() on every instance of the movers' footprints on this board and by
nopmod_check() against the no-PMOD board where the same parts sit at the target sites):
  world pad = origin + R(rot) . (lx, s * ly),   s = +1 on TOP, -1 on BOTTOM (the flip mirrors the footprint's y),
  R(rot) counter-clockwise in board coordinates on both sides, rot a multiple of 90; pad sizes (w, h) swap at 90 / 270.
  Local offsets (lx, ly) and sizes come from the CURRENT model's pads and the PcbDoc's Components6 origins.
Owned primitives (designator texts) ride with the part: rotated about the origin by the rotation change, then
translated.
"""
# Rev 5 STEMMA harness copy (2026-12-15) of the Rev 4 file of the same name: paths re-pointed to Rev_5 / scratch copies.
import os
import hashlib
import json
import math
import struct
import sys
from collections import defaultdict

sys.dont_write_bytecode = True

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', '..')).replace(chr(92), '/')                        # Rev_5/
TOOLS = ROOT + '/tools'
JTAG = TOOLS + '/route/rev4/jtag'
HARNESS = TOOLS + '/route/rev5/stemma/harness'
CURRENT = TOOLS + '/route/illustration/base.json'
CURRENT_MD5 = 'bb513e6c222d8b51413f0078f785af78'
CURRENT_COUNTS = (902, 5691, 2059)
PCB = None      # Rev 5 harness: always pass a scratch copy
PCB_MD5 = 'e7c1957dae58028baa9ffde699cb468b'
COMPS = TOOLS + '/route/illustration/comps.json'
GEOM_PY = HARNESS + '/geom.py'
EXTRA_CLASSES = HARNESS + '/extra_classes.json'
X3_KEEPOUTS = HARNESS + '/keepouts.json'
NOPMOD = os.path.normpath(ROOT + '/../../Zulu_A7_no_pmod/Rev_4').replace(chr(92), '/')
NOPMOD_PCB = NOPMOD + '/Imported zulu_a7.PrjPcb/Zulu_a7_no_pmod.PcbDoc'
NOPMOD_PCB_MD5 = 'fe2af4f7d7e0307c632c470115b44772'
NOPMOD_MODEL = NOPMOD + '/tools/route/illustration/base.json'   # route_model of the saved no-PMOD board (2026-11-26)
U = 2.54e-6
TOP_OVL, BOT_OVL = 33, 34

STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
LASER_PAIRS = [('Top Layer', 'L2-GND'), ('L2-GND', 'L3-SIG'), ('L4-SIG', 'L5-VCC3V3'), ('L5-VCC3V3', 'Bottom Layer')]
VIA_TYPES = {('Top Layer', 'L2-GND', 0.30, 0.15): 'laser Top-L2', ('L2-GND', 'L3-SIG', 0.30, 0.15): 'laser L2-L3',
             ('L4-SIG', 'L5-VCC3V3', 0.30, 0.15): 'laser L4-L5', ('L5-VCC3V3', 'Bottom Layer', 0.30, 0.15): 'laser L5-Bot',
             ('L3-SIG', 'L4-SIG', 0.27, 0.15): 'buried L3-L4', ('Top Layer', 'Bottom Layer', 0.35, 0.20): 'through'}

MOVERS = ('JP3', 'JP4', 'C11', 'C12', 'C13', 'R34', 'R35')
TH_MOVERS = ('JP3', 'JP4')
# the owner's placement (component ORIGINS, Components6 X / Y / ROTATION / LAYER), = no-PMOD Rev 4's final sites
TARGET = {'JP4': {'x': 3.80, 'y': 21.00, 'rot': 0.0, 'layer': 'TOP'},
          'JP3': {'x': 11.42, 'y': 21.00, 'rot': 0.0, 'layer': 'TOP'},
          'C11': {'x': 5.2999, 'y': 22.34, 'rot': 0.0, 'layer': 'BOTTOM'},
          'C12': {'x': 7.5998, 'y': 22.34, 'rot': 0.0, 'layer': 'BOTTOM'},
          'R35': {'x': 9.8998, 'y': 22.34, 'rot': 0.0, 'layer': 'BOTTOM'},
          'C13': {'x': 2.15, 'y': 19.59, 'rot': 0.0, 'layer': 'BOTTOM'},
          'R34': {'x': 14.42, 'y': 17.59, 'rot': 90.0, 'layer': 'BOTTOM'}}
JP_BOTTOM_LAND = 1.30            # board-only local pad stack (NoPmodJtagFix.pas): Bottom 1.30, Top + inner 1.524
HEADER_PADS = {('JP3', '1'): 'TCK', ('JP3', '2'): 'TMS', ('JP3', '3'): 'GND',
               ('JP4', '1'): 'TDI', ('JP4', '2'): 'TDO', ('JP4', '3'): 'VCC3V3'}
JTAG_NETS = ('TCK', 'TMS', 'TDI', 'TDO')
TCK_STUB_WARN = 30.0             # mm: FT2232H edges ~1-2 ns, a stub under ~30 mm is electrically fine
# nets the no-PMOD change ripped / re-routed in the row area, plus the JTAG nets and the movers' own nets
EXPECTED_NETS = set(JTAG_NETS) | {'SD-CMD', 'SD-CLK', 'SD-DAT0', 'SD-DAT1', 'SD-DAT2', 'SD-DAT3', 'VCC1V0', 'VU', 'GND',
                                  'VCC3V3'}
USB_NETS = ('USB_D_P', 'USB_D_N')
HIDE_REQUIRED = ('X3', 'R34', 'JP3', 'JP4')
TITLE_FROM, TITLE_TO, TITLE_AT = 'ZULU A7 2.2', 'ZULU A7 2.7', (37.70, 3.77)
X2_LABELS = ('1V0', '1V8', '3V3', 'GND', 'C13', 'C12', 'C11')
X2_LABEL_Y = 22.189
# no-PMOD prep.py KEEP list (Zulu_A7_no_pmod/Rev_4/tools/route/jtag_top/prep.py) with X3_DX = -1.70 applied: X3's
# datasheet prohibition strip and the G1 bands; this board's X3 already sits at that shifted position
X3_DX = -1.70
NOPMOD_KEEP = [('NP_STRIP', (5.10 + X3_DX, 19.35, 18.00 + X3_DX, 19.95)),
               ('NP_G1N', (2.00 + X3_DX, 6.80, 4.30 + X3_DX, 7.30)),
               ('NP_G1E', (4.10 + X3_DX, 5.00, 4.60 + X3_DX, 7.30)),
               ('NP_G1S', (2.00 + X3_DX, 4.90, 4.60 + X3_DX, 5.40))]
G_RING = 0.63                    # through-via land edge to X3 G1 / G2 copper (keepouts.json g_ring_mm)


def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


def span(v):
    if 'span' in v:
        return list(v['span'])
    return STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def tk(t):
    a = (round(t['x1'], 4), round(t['y1'], 4))
    b = (round(t['x2'], 4), round(t['y2'], 4))
    return (t['net'], t['layer'], round(t['w'], 4), tuple(sorted((a, b))))


def vk(v):
    s = span(v)
    return (v['net'], round(v['x'], 4), round(v['y'], 4), round(v['size'], 4), round(v['hole'], 4), s[0], s[-1])


def pk(p):
    """full identity of a pad as the model stores it (layer_wh included)"""
    lw = tuple(sorted((k, tuple(round(x, 4) for x in v)) for k, v in (p.get('layer_wh') or {}).items()))
    return (p['ref'], p['pad'], p['net'], round(p['x'], 4), round(p['y'], 4), round(p['w'], 4), round(p['h'], 4),
            tuple(p['layers']), round(p['drill'], 4), p['shape'], lw)


def vtype(v):
    s = span(v)
    return VIA_TYPES.get((s[0], s[-1], round(v['size'], 4), round(v['hole'], 4)))


def tlen(t):
    return math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1'])


def strip_ko(M):
    """model without the router's keep-out obstacle pads (ref KO) -> (model, number stripped)"""
    ko = [p for p in M['pads'] if p.get('ref') == 'KO']
    if not ko:
        return M, 0
    out = dict(M)
    out['pads'] = [p for p in M['pads'] if p.get('ref') != 'KO']
    return out, len(ko)


def pad_on_layer(p, layer):
    """the pad as it is on one copper layer: a board-only local pad stack ('layer_wh') changes its size there"""
    lw = (p.get('layer_wh') or {}).get(layer)
    if not lw:
        return p
    q = dict(p)
    q['w'], q['h'] = float(lw[0]), float(lw[1])
    return q


# ------------------------------------------------------------------------------------------------ transform
def rot90(dx, dy, deg):
    k = int(round(deg / 90.0)) % 4
    return [(dx, dy), (-dy, dx), (-dx, -dy), (dy, -dx)][k]


def is_quarter(deg):
    return abs(deg / 90.0 - round(deg / 90.0)) < 1e-6


def pad_world(lx, ly, x, y, rot, layer):
    if layer == 'BOTTOM':
        ly = -ly
    dx, dy = rot90(lx, ly, rot)
    return x + dx, y + dy


def pad_local(px, py, x, y, rot, layer):
    """inverse of pad_world"""
    lx, ly = rot90(px - x, py - y, -rot)
    if layer == 'BOTTOM':
        ly = -ly
    return lx, ly


def owned_point(px, py, cur, new):
    """a point owned by a part that moves from cur to new placement (same side): rotated about the origin by the
    rotation change, then translated (Altium moves a component's primitives with it)"""
    assert cur['layer'] == new['layer'], 'owned primitives of a part that changes side are not modelled'
    dx, dy = rot90(px - cur['x'], py - cur['y'], new['rot'] - cur['rot'])
    return new['x'] + dx, new['y'] + dy


# ------------------------------------------------------------------------------------------------ PcbDoc reading
def _ole(path):
    import olefile
    return olefile.OleFileIO(path)


def components(pcb=PCB):
    f = _ole(pcb)
    out = []
    for r in f.openstream('Components6/Data').read().decode('latin-1', 'replace').split(chr(0)):
        if 'PATTERN=' in r:
            out.append(dict(x.split('=', 1) for x in r.strip('|').split('|') if '=' in x))
    f.close()
    return out


def _mil(v):
    v = v.strip()
    return float(v[:-3]) * 0.0254 if v.endswith('mil') else float(v)


def comp_place(c):
    return {'x': round(_mil(c['X']), 5), 'y': round(_mil(c['Y']), 5), 'rot': float(c.get('ROTATION', '0').strip()) % 360.0,
            'layer': c['LAYER'], 'pattern': c['PATTERN'], 'ref': c.get('SOURCEDESIGNATOR'),
            'nameon': c.get('NAMEON') == 'TRUE', 'commenton': c.get('COMMENTON') == 'TRUE'}


def placements(pcb=PCB):
    return {c.get('SOURCEDESIGNATOR'): comp_place(c) for c in components(pcb)}


def _recs(data, nsub):
    i = 0
    while i + 5 <= len(data):
        t = data[i]
        i += 1
        subs = []
        for _ in range(nsub):
            n = struct.unpack('<I', data[i:i + 4])[0]
            subs.append(data[i + 4:i + 4 + n])
            i += 4 + n
        yield t, subs


def keepout_fills(pcb=PCB):
    """keep-out fills (Fills6, flags2 == 2) as {name, layer id, box} in board mm (unrotated only)"""
    f = _ole(pcb)
    out = []
    for t, (b,) in _recs(f.openstream('Fills6/Data').read(), 1):
        if b[2] != 2:
            continue

        def I(o):
            return struct.unpack('<i', b[o:o + 4])[0] * U
        rot = struct.unpack('<d', b[29:37])[0]
        assert abs(rot) < 1e-9, ('rotated keep-out fill not modelled', rot)
        x1, y1, x2, y2 = I(13), I(17), I(21), I(25)
        out.append({'layer_id': b[0], 'box': (round(min(x1, x2), 4), round(min(y1, y2), 4), round(max(x1, x2), 4),
                                              round(max(y1, y2), 4))})
    f.close()
    return out


def texts(pcb=PCB):
    """overlay texts with their font fields and owner"""
    f = _ole(pcb)
    comps = [c.get('SOURCEDESIGNATOR') for c in components(pcb)]

    def I(b, o):
        return struct.unpack('<i', b[o:o + 4])[0] * U
    out = []
    for k, (t, (b, s)) in enumerate(_recs(f.openstream('Texts6/Data').read(), 2)):
        if b[0] not in (TOP_OVL, BOT_OVL):
            continue
        ci = struct.unpack('<H', b[7:9])[0]
        out.append(dict(idx=k, layer=b[0], text=s[1:1 + s[0]].decode('latin-1', 'replace') if s else '',
                        ref=None if ci == 0xFFFF else comps[ci], x=I(b, 13), y=I(b, 17), h=I(b, 21),
                        stroke_font_type=struct.unpack('<H', b[25:27])[0],
                        rot=round(struct.unpack('<d', b[27:35])[0], 3) % 360, mirrored=b[35],
                        stroke=I(b, 36), font_kind=('stroke' if b[43] == 0 else 'truetype' if b[43] == 1 else b[43]),
                        free=(ci == 0xFFFF)))
    f.close()
    return out


def x3_keepouts(pcb=PCB):
    """every X3 keep-out the change must honour, as [{name, box, layers, source, rule}]:
      * the PcbDoc's own Top keep-out fills (FabB_X3Keepout2: X3STRIP + SLOT1-8), named from keepouts.json;
      * keepouts.json's L5 G-rings (through vias >= 0.63 mm from G1 / G2);
      * no-PMOD prep.py's KEEP list shifted with X3 (the datasheet strip from x 3.40 and the three G1 bands)."""
    K = json.load(open(X3_KEEPOUTS))
    named = {tuple(round(v, 4) for v in k['box']): k for k in K['keepouts']}
    out = []
    for i, f in enumerate(keepout_fills(pcb)):
        assert f['layer_id'] == 1, ('keep-out fill on a layer other than Top not modelled', f)
        k = named.get(f['box'])
        out.append({'name': k['name'] if k else 'FILL%d' % i, 'box': list(f['box']), 'layers': ['Top Layer'],
                    'source': 'PcbDoc keep-out fill' + ('' if k else ' (not in keepouts.json)'), 'clearance': 0.09})
    fills = {tuple(o['box']) for o in out}
    for k in K['keepouts']:
        if k['layers'] == ['Top Layer'] and tuple(round(v, 4) for v in k['box']) not in fills:
            out.append({'name': k['name'], 'box': list(k['box']), 'layers': ['Top Layer'],
                        'source': 'keepouts.json only (NOT a fill on the PcbDoc)', 'clearance': 0.09})
        elif k['layers'] != ['Top Layer']:
            out.append({'name': k['name'], 'box': list(k['box']), 'layers': list(k['layers']),
                        'source': 'keepouts.json G-ring (through vias only)', 'clearance': 0.0})
    for name, b in NOPMOD_KEEP:
        out.append({'name': name, 'box': [round(v, 4) for v in b], 'layers': ['Top Layer'],
                    'source': 'no-PMOD prep.py KEEP (X3_DX -1.70)', 'clearance': 0.09})
    return out, K


def ko_pads(kos):
    """the keep-outs as no-net obstacle pads (ref KO) for router.py / in-process route_check"""
    return [{'ref': 'KO', 'pad': k['name'], 'net': '', 'x': round((k['box'][0] + k['box'][2]) / 2, 4),
             'y': round((k['box'][1] + k['box'][3]) / 2, 4), 'shape': 'rect', 'w': round(k['box'][2] - k['box'][0], 4),
             'h': round(k['box'][3] - k['box'][1], 4), 'layers': list(k['layers']), 'drill': 0.0, 'plated': False}
            for k in kos]


# ------------------------------------------------------------------------------------------------ footprint model
def local_model(M, place):
    """{ref: {pad: (lx, ly, w0, h0)}} for the movers, from model M's pads and the Components6 placement"""
    out = {}
    for ref in MOVERS:
        c = place[ref]
        d = {}
        for p in M['pads']:
            if p['ref'] != ref:
                continue
            lx, ly = pad_local(p['x'], p['y'], c['x'], c['y'], c['rot'], c['layer'])
            w0, h0 = (p['w'], p['h']) if int(round(c['rot'] / 90.0)) % 2 == 0 else (p['h'], p['w'])
            d[p['pad']] = (lx, ly, w0, h0)
        out[ref] = d
    return out


def place_pads(base_pads, LOC, ref, x, y, rot, layer):
    """pads of ref at (x, y, rot, layer), as Altium places them; other fields from base_pads[(ref, pad)]"""
    out = []
    for pad, (lx, ly, w0, h0) in sorted(LOC[ref].items()):
        b = base_pads[(ref, pad)]
        px, py = pad_world(lx, ly, x, y, rot, layer)
        w, h = (w0, h0) if int(round(rot / 90.0)) % 2 == 0 else (h0, w0)
        q = dict(b)
        q.update(x=round(px, 4), y=round(py, 4), w=round(w, 4), h=round(h, 4))
        if not b['drill']:
            q['layers'] = ['Top Layer' if layer == 'TOP' else 'Bottom Layer']
        out.append(q)
    return out


def derive(M, LOC, refs=MOVERS):
    """{ref: {x, y, rot, layer, err}}: the placement that reproduces the pads of ref in M best (every quarter turn,
    the side from an SMD pad's layer; through-hole parts TOP)"""
    P = defaultdict(dict)
    for p in M['pads']:
        if p['ref'] in refs:
            P[p['ref']][p['pad']] = p
    out = {}
    for ref in refs:
        ps = P[ref]
        th = any(p['drill'] for p in ps.values())
        if th:
            sides = ['TOP']
        else:
            lay = {tuple(p['layers']) for p in ps.values()}
            assert len(lay) == 1, (ref, lay)
            sides = ['TOP' if lay.pop() == ('Top Layer',) else 'BOTTOM']
        best = None
        for side in sides:
            for rot in (0.0, 90.0, 180.0, 270.0):
                ox = oy = 0.0
                for pad, (lx, ly, _, _) in LOC[ref].items():
                    wx, wy = pad_world(lx, ly, 0.0, 0.0, rot, side)
                    ox += ps[pad]['x'] - wx
                    oy += ps[pad]['y'] - wy
                n = len(LOC[ref])
                ox, oy = ox / n, oy / n
                err = 0.0
                for pad, (lx, ly, w0, h0) in LOC[ref].items():
                    wx, wy = pad_world(lx, ly, ox, oy, rot, side)
                    w, h = (w0, h0) if int(round(rot / 90.0)) % 2 == 0 else (h0, w0)
                    err = max(err, abs(wx - ps[pad]['x']), abs(wy - ps[pad]['y']), abs(w - ps[pad]['w']), abs(h - ps[pad]['h']))
                if best is None or err < best['err'] - 1e-9:
                    best = {'x': round(ox, 4), 'y': round(oy, 4), 'rot': rot, 'layer': side, 'err': round(err, 6)}
        out[ref] = best
    return out


def calibrate(M, pcb=PCB):
    """the footprint model against the board: every instance of the movers' footprints is predicted from its
    Components6 placement with the movers' local offsets and compared with model M (all rotations / sides there are)"""
    place = placements(pcb)
    LOC = local_model(M, place)
    pads = defaultdict(dict)
    for p in M['pads']:
        pads[p['ref']][p['pad']] = p
    by_pat = {}
    for ref in MOVERS:
        by_pat.setdefault(place[ref]['pattern'], ref)
    rows, worst, n, cover = [], 0.0, 0, {}
    for ref, c in place.items():
        src = by_pat.get(c['pattern'])
        if src is None or not is_quarter(c['rot']) or not pads.get(ref):
            continue
        if set(pads[ref]) != set(LOC[src]):
            rows.append((ref, 'pad names differ from %s' % src))
            continue
        for pad, (lx, ly, w0, h0) in LOC[src].items():
            p = pads[ref][pad]
            px, py = pad_world(lx, ly, c['x'], c['y'], c['rot'], c['layer'])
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
                                    for k, v in sorted(cover.items())}}, LOC, place


def nopmod_check(LOC, spec_new=None):
    """the Fab B footprint model on the no-PMOD board, where the movers sit at the target sites: (1) predict each mover's
    pads from no-PMOD's own Components6 placement; (2) predict them from spec_new (the placement under test, when it
    is within 0.001 mm of no-PMOD's); both against the no-PMOD saved-board model, tolerance 0.001 mm"""
    NM = json.load(open(NOPMOD_MODEL))
    npl = placements(NOPMOD_PCB)
    pads = defaultdict(dict)
    for p in NM['pads']:
        pads[p['ref']][p['pad']] = p
    rep = {'nopmod_model': NOPMOD_MODEL, 'nopmod_model_md5': md5(NOPMOD_MODEL), 'nopmod_pcb_md5': md5(NOPMOD_PCB),
           'parts': {}}
    worst = 0.0
    for ref in MOVERS:
        c = npl[ref]
        r = {'nopmod_place': {k: c[k] for k in ('x', 'y', 'rot', 'layer')}}
        for tag, pl in (('own_place', c), ('spec', (spec_new or {}).get(ref))):
            if pl is None:
                continue
            if tag == 'spec':
                same = abs(pl['x'] - c['x']) <= 1e-3 and abs(pl['y'] - c['y']) <= 1e-3 and \
                    abs((pl['rot'] - c['rot'] + 180) % 360 - 180) < 1e-6 and pl['layer'] == c['layer']
                r['spec_is_nopmod_site'] = same
                if not same:
                    continue
            e = 0.0
            rows = []
            for pad, (lx, ly, w0, h0) in LOC[ref].items():
                q = pads[ref][pad]
                px, py = pad_world(lx, ly, pl['x'], pl['y'], pl['rot'], pl['layer'])
                w, h = (w0, h0) if int(round(pl['rot'] / 90.0)) % 2 == 0 else (h0, w0)
                d = max(abs(px - q['x']), abs(py - q['y']), abs(w - q['w']), abs(h - q['h']))
                e = max(e, d)
                rows.append((pad, round(px, 4), round(py, 4), round(w, 4), round(h, 4), q['x'], q['y'], q['w'], q['h'], round(d, 5)))
            r[tag + '_max_err'] = round(e, 6)
            r[tag + '_pads'] = rows
            worst = max(worst, e)
        rep['parts'][ref] = r
    rep['max_err_mm'] = round(worst, 6)
    return rep


def nopmod_pad_records():
    """no-PMOD's Pads6 records of the movers (rotation, per-side sizes / shapes) -- the target of patch_pads()"""
    sys.path.insert(0, HARNESS)
    import sliver as SL
    P = SL.read_pcb(NOPMOD_PCB)
    return {k: v for k, v in P['pads'].items() if k[0] in MOVERS}


# ------------------------------------------------------------------------------------------------ nets
def sdram_nets(M):
    """SDRAM nets from the board: U3's signal nets, plus the far side of every 2-pad series part (R119-R134) on one"""
    power = {'', 'GND', 'VCC3V3'} | set(M['planes'].values())
    s = {p['net'] for p in M['pads'] if p['ref'] == 'U3'} - power
    byref = defaultdict(list)
    for p in M['pads']:
        byref[p['ref']].append(p)
    series = []
    for ref, ps in sorted(byref.items()):
        if len(ps) != 2 or not ref.startswith('R'):
            continue
        a, b = ps
        for x, y in ((a, b), (b, a)):
            if x['net'] in s and y['net'] not in power and y['net'] not in s:
                series.append((ref, x['net'], y['net']))
    return sorted(s | {r[2] for r in series}), series
