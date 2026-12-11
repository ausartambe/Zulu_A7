"""ld6lib.py -- shared constants and geometry for the Fab B Rev 3 LD6 move (place_ld6.py, gate_ld6.py). Read-only.

The CURRENT board is route/rev3/fix2/model_saved_eco.json (route_model extract of PcbDoc 5482fda2, released
2026-12-10, DRC 0).  LD6 (LED0603, Top) and R136 (R0201) are the only parts that move.

Placement model (Altium, calibrated on this board by calibrate()):
  world pad = origin + R(rot) . (lx, s * ly),   s = +1 on TOP, -1 on BOTTOM (the flip mirrors the footprint's y),
  R(rot) counter-clockwise, rot a multiple of 90.  Pad sizes (w, h) swap at 90 / 270.
  Calibrated against every R0201 / C0201 / LED0603 on the board from Components6 (X, Y, ROTATION, LAYER), including
  the bottom R0201s at rot 0 (R134: pad 1 at -0.30 x), 180 (R123: pad 1 at +0.30 x) and 270 (R125: pad 1 at +0.30 y).
  For these 2-pad parts the pads sit on the footprint's x axis, so the y mirror moves nothing: a bottom R0201 at
  ROTATION r has its pads exactly where a top one at r has them.  (The sign of s only matters for off-axis pads, which
  LD6 and R136 do not have; it is the reflection that the measured bottom pads allow, not separately measured.)
Owned overlay (the LD6 cathode dot, an LD6-owned Top Overlay arc) rides with the part: rotated about the component
origin by the rotation change, then translated (Altium moves a component's primitives with it; seen on Rev 3 for
translations by FabB3_Place / FabB3_Fix1, rotation is inferred).
"""
import hashlib
import json
import math
import struct
import sys

sys.dont_write_bytecode = True

TOOLS = 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_3/tools'
REV3 = TOOLS + '/route/rev3'
LD6DIR = REV3 + '/ld6'
CURRENT = REV3 + '/fix2/model_saved_eco.json'
CURRENT_MD5 = '4fbc32e511e9fcb16f60b62488991d9f'
PCB = TOOLS + '/../Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc'
PCB_MD5 = '5482fda227a01d7fcce53c3bcf4cffd1'
COMPS_REV3 = REV3 + '/silk/comps_rev3.json'
GEOM_PY = TOOLS + '/route/x2_label_swap/geom.py'
EXTRA_CLASSES = TOOLS + '/route/sync/prep/extra_classes.json'
U = 2.54e-6
TOP, BOT = 33, 34                         # Top / Bottom Overlay layer ids

MOVERS = ('LD6', 'R136')
# Components6 of PcbDoc 5482fda2 (checked by calibrate())
CUR_PLACE = {'LD6': {'x': 35.5, 'y': 19.97, 'rot': 180.0, 'layer': 'TOP'},
             'R136': {'x': 35.6, 'y': 19.1, 'rot': 0.0, 'layer': 'TOP'}}
# footprint-local pad offsets (rot 0, Top) and sizes (w along local x, h along local y)
LOCAL = {'LED0603': {'K': (0.8001, 0.0), 'A': (-0.8001, 0.0)},
         'R0201': {'1': (-0.3, 0.0), '2': (0.3, 0.0)},
         'C0201': {'1': (-0.3, 0.0), '2': (0.3, 0.0)}}
SIZE = {'LED0603': (0.9, 0.9), 'R0201': (0.3, 0.3), 'C0201': (0.3, 0.3)}
PATTERN = {'LD6': 'LED0603', 'R136': 'R0201'}
NETS = {('LD6', 'K'): 'FT-RXTX-LED', ('LD6', 'A'): 'NetLD6_A', ('R136', '1'): 'VCC3V3', ('R136', '2'): 'NetLD6_A'}
MOVER_PADS = set(NETS)

# copper the change may remove (the old LD6 / R136 hook-up), exactly as on the CURRENT board
OLD_TRACKS = [
    ('FT-RXTX-LED', 'L3-SIG', 0.0762, (31.75, 19.1), (32.05, 19.8)),
    ('FT-RXTX-LED', 'L3-SIG', 0.0762, (32.05, 19.8), (32.4, 19.8)),
    ('FT-RXTX-LED', 'L3-SIG', 0.0762, (32.4, 19.8), (33.6, 19.4)),
    ('FT-RXTX-LED', 'L3-SIG', 0.0762, (33.6, 19.4), (34.15, 19.4)),
    ('FT-RXTX-LED', 'L3-SIG', 0.0762, (34.15, 19.4), (34.45, 19.7)),
    ('NetLD6_A', 'Top Layer', 0.1, (35.9, 19.1), (35.9, 19.45)),
    ('NetLD6_A', 'Top Layer', 0.0762, (35.9, 19.45), (35.9, 20.05)),
    ('VCC3V3', 'Top Layer', 0.1, (35.3, 19.1), (35.575, 19.175)),
    ('VCC3V3', 'Top Layer', 0.0762, (35.575, 19.175), (35.575, 19.6)),
]
OLD_VIAS = [   # net, x, y, size, hole, from, to
    ('FT-RXTX-LED', 34.45, 19.7, 0.3, 0.15, 'Top Layer', 'L2-GND'),
    ('FT-RXTX-LED', 34.45, 19.7, 0.3, 0.15, 'L2-GND', 'L3-SIG'),
    ('VCC3V3', 35.575, 19.6, 0.3, 0.15, 'Top Layer', 'L2-GND'),
    ('VCC3V3', 35.575, 19.6, 0.3, 0.15, 'L2-GND', 'L3-SIG'),
    ('VCC3V3', 35.575, 19.6, 0.27, 0.15, 'L3-SIG', 'L4-SIG'),
    ('VCC3V3', 35.575, 19.6, 0.3, 0.15, 'L4-SIG', 'L5-VCC3V3'),
]
# kept on purpose (the FT-RXTX-LED source at U2-54, and the U2 VCC3V3 feed): must survive unchanged
KEEP_VIAS = [
    ('FT-RXTX-LED', 31.75, 19.1, 0.3, 0.15, 'Top Layer', 'L2-GND'),
    ('FT-RXTX-LED', 31.75, 19.1, 0.3, 0.15, 'L2-GND', 'L3-SIG'),
    ('VCC3V3', 34.0, 19.7, 0.3, 0.15, 'Top Layer', 'L2-GND'),
    ('VCC3V3', 34.0, 19.7, 0.3, 0.15, 'L2-GND', 'L3-SIG'),
    ('VCC3V3', 34.0, 19.7, 0.27, 0.15, 'L3-SIG', 'L4-SIG'),
    ('VCC3V3', 34.0, 19.7, 0.3, 0.15, 'L4-SIG', 'L5-VCC3V3'),
]
ALLOWED_NETS = ('FT-RXTX-LED', 'NetLD6_A', 'VCC3V3')
# pads that new copper may touch: the movers, plus the FT-RXTX-LED source pads on U2 (same net, already tied)
SOURCE_PADS = {'FT-RXTX-LED': {('U2', '54'), ('U2', '55')}}

STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
LASER_PAIRS = [('Top Layer', 'L2-GND'), ('L2-GND', 'L3-SIG'), ('L4-SIG', 'L5-VCC3V3'), ('L5-VCC3V3', 'Bottom Layer')]
USB_HASH = '5d6a7101e77d43830ff03f6fe53fffd4'
USB_LEN = 14.7263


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


def old_track_keys():
    return [(n, l, round(w, 4), tuple(sorted(((round(a[0], 4), round(a[1], 4)), (round(b[0], 4), round(b[1], 4))))))
            for n, l, w, a, b in OLD_TRACKS]


def old_via_keys():
    return [(n, round(x, 4), round(y, 4), round(s, 4), round(h, 4), f, t) for n, x, y, s, h, f, t in OLD_VIAS]


def keep_via_keys():
    return [(n, round(x, 4), round(y, 4), round(s, 4), round(h, 4), f, t) for n, x, y, s, h, f, t in KEEP_VIAS]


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


def place_pads(base_pads, ref, x, y, rot, layer):
    """pads of ref at (x, y, rot, layer), as Altium places them; other fields copied from base_pads[(ref, pad)]"""
    pat = PATTERN[ref]
    w0, h0 = SIZE[pat]
    out = []
    for pad, (lx, ly) in LOCAL[pat].items():
        b = base_pads[(ref, pad)]
        px, py = pad_world(lx, ly, x, y, rot, layer)
        w, h = (w0, h0) if int(round(rot / 90.0)) % 2 == 0 else (h0, w0)
        q = dict(b)
        q.update(x=round(px, 4), y=round(py, 4), w=w, h=h, layers=['Top Layer' if layer == 'TOP' else 'Bottom Layer'])
        out.append(q)
    return out


def derive(M):
    """{ref: {x, y, rot, layer}} of LD6 / R136 from their pads in model M (origin = pad midpoint; the rotation from
    the direction of LD6-K (local +x) / R136-1 (local -x); the side from the pad layer)."""
    P = {(p['ref'], p['pad']): p for p in M['pads'] if p['ref'] in MOVERS}
    out = {}
    for ref, (pk, sgn) in (('LD6', ('K', 1.0)), ('R136', ('1', -1.0))):
        ps = [P[(ref, n)] for n in LOCAL[PATTERN[ref]]]
        x = sum(p['x'] for p in ps) / 2
        y = sum(p['y'] for p in ps) / 2
        k = P[(ref, pk)]
        ang = math.degrees(math.atan2(sgn * (k['y'] - y), sgn * (k['x'] - x))) % 360.0
        rot = (round(ang / 90.0) * 90) % 360
        lay = {tuple(p['layers']) for p in ps}
        assert len(lay) == 1, ('%s pads on different layers' % ref, lay)
        lay = lay.pop()
        assert lay in (('Top Layer',), ('Bottom Layer',)), (ref, lay)
        out[ref] = {'x': round(x, 4), 'y': round(y, 4), 'rot': float(rot), 'layer': 'TOP' if lay == ('Top Layer',) else 'BOTTOM',
                    'angle_off_quarter': round(abs(ang - rot) if abs(ang - rot) < 180 else 360 - abs(ang - rot), 6)}
    return out


def owned_move(px, py, ref, new_place, cur_place=CUR_PLACE):
    """position of a point owned by ref after the part moves from cur_place to new_place (TOP -> TOP only)"""
    c, n = cur_place[ref], new_place[ref]
    assert c['layer'] == n['layer'] == 'TOP', 'owned overlay of a part that changes side is not modelled'
    dx, dy = rot90(px - c['x'], py - c['y'], n['rot'] - c['rot'])
    return n['x'] + dx, n['y'] + dy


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
    return {'x': round(_mil(c['X']), 4), 'y': round(_mil(c['Y']), 4), 'rot': float(c.get('ROTATION', '0').strip()) % 360.0,
            'layer': c['LAYER'], 'pattern': c['PATTERN'], 'ref': c.get('SOURCEDESIGNATOR')}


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


def overlay(pcb=PCB):
    """overlay primitives of the PcbDoc (geom.py's offsets) + the free texts with their font fields"""
    f = _ole(pcb)
    comps = [c.get('SOURCEDESIGNATOR') for c in components(pcb)]

    def ref(ci):
        return None if ci == 0xFFFF else comps[ci]

    def I(b, o):
        return struct.unpack('<i', b[o:o + 4])[0] * U
    out = {'texts': [], 'arcs': [], 'tracks': []}
    for k, (t, (b, s)) in enumerate(_recs(f.openstream('Texts6/Data').read(), 2)):
        if b[0] not in (TOP, BOT):
            continue
        ci = struct.unpack('<H', b[7:9])[0]
        out['texts'].append(dict(idx=k, layer=b[0], text=s[1:1 + s[0]].decode('latin-1', 'replace') if s else '',
                                 ref=ref(ci), x=I(b, 13), y=I(b, 17), h=I(b, 21),
                                 stroke_font_type=struct.unpack('<H', b[25:27])[0],
                                 rot=round(struct.unpack('<d', b[27:35])[0], 3) % 360, mirrored=b[35],
                                 stroke=I(b, 36), font_kind=('stroke' if b[43] == 0 else 'truetype' if b[43] == 1 else b[43]),
                                 free=(ci == 0xFFFF)))
    for t, (b,) in _recs(f.openstream('Arcs6/Data').read(), 1):
        if b[0] in (TOP, BOT):
            out['arcs'].append(dict(layer=b[0], ref=ref(struct.unpack('<H', b[7:9])[0]), cx=I(b, 13), cy=I(b, 17),
                                    r=I(b, 21), a0=struct.unpack('<d', b[25:33])[0], a1=struct.unpack('<d', b[33:41])[0],
                                    w=I(b, 41)))
    for t, (b,) in _recs(f.openstream('Tracks6/Data').read(), 1):
        if b[0] in (TOP, BOT):
            out['tracks'].append(dict(layer=b[0], ref=ref(struct.unpack('<H', b[7:9])[0]), x1=I(b, 13), y1=I(b, 17),
                                      x2=I(b, 21), y2=I(b, 25), w=I(b, 29)))
    f.close()
    return out


def ld6_silk(pcb=PCB):
    """the LD6 cathode dot (its one LD6-owned overlay arc), the free 'LD6' label, and any other visible overlay the
    movers own (expected none)"""
    O = overlay(pcb)
    dots = [a for a in O['arcs'] if a['ref'] == 'LD6']
    assert len(dots) == 1 and dots[0]['layer'] == TOP, ('expected one LD6-owned Top Overlay arc', dots)
    labels = [t for t in O['texts'] if t['free'] and t['text'] == 'LD6']
    assert len(labels) == 1, ('expected one free LD6 text', labels)
    other = [('track', t) for t in O['tracks'] if t['ref'] in MOVERS] + \
            [('arc', a) for a in O['arcs'] if a['ref'] == 'R136']
    return dots[0], labels[0], other


def calibrate(M, pcb=PCB):
    """predict every R0201 / C0201 / LED0603 pad from Components6 and compare with model M -> report dict"""
    pads = {(p['ref'], p['pad']): p for p in M['pads']}
    rows, worst, n = [], 0.0, 0
    by_side = {}
    for c in components(pcb):
        cp = comp_place(c)
        if cp['pattern'] not in LOCAL or not is_quarter(cp['rot']):
            continue
        w0, h0 = SIZE[cp['pattern']]
        for pad, (lx, ly) in LOCAL[cp['pattern']].items():
            p = pads.get((cp['ref'], pad))
            if p is None:
                continue
            px, py = pad_world(lx, ly, cp['x'], cp['y'], cp['rot'], cp['layer'])
            w, h = (w0, h0) if int(round(cp['rot'] / 90.0)) % 2 == 0 else (h0, w0)
            e = max(abs(px - p['x']), abs(py - p['y']))
            es = max(abs(w - p['w']), abs(h - p['h']))
            lay_ok = p['layers'] == ['Top Layer' if cp['layer'] == 'TOP' else 'Bottom Layer']
            worst = max(worst, e)
            n += 1
            k = (cp['pattern'], cp['layer'], int(round(cp['rot'])) % 360)
            d = by_side.setdefault('%s %s rot %d' % k, [0, 0.0])
            d[0] += 1
            d[1] = max(d[1], e)
            if e > 2e-4 or es > 2e-4 or not lay_ok:
                rows.append((cp['ref'], pad, cp, (round(px, 4), round(py, 4)), (p['x'], p['y']), round(e, 5), round(es, 5), lay_ok))
    return {'pads_checked': n, 'max_pos_err_mm': round(worst, 6), 'mismatches': rows,
            'by_pattern_side_rot': {k: {'pads': v[0], 'max_err': round(v[1], 6)} for k, v in sorted(by_side.items())}}
