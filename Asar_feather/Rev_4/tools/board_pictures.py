# -*- coding: utf-8 -*-
"""Asar A7 Rev 3 top and bottom pictures, to scale, from the saved board. 2026-11-18; Rev 2 with the top designator
notes 2026-12-01 (board 9909beed: the sixteen 22 ohm SDRAM DQ series resistors R119-R134 around U3, R83 moved,
U3's north silk edge gone and its south edge cut back to x 30.85-31.65 and 35.87-39.15, a 4.22 mm gap over the inner
pads of R127-R130 and R132); Rev 3 (2026-12-16): X3 is the push-push Molex 503398-1892, whose housing stands 0.20 mm
past the east edge, so the bottom view shows it overhanging. READ-ONLY on every input.

    "C:/Program Files/KiCad/10.0/bin/python.exe" -u tools/picture_dump.py     (refresh after any board change)
    python tools/board_pictures.py [--notes]
        -> docs/pin_labels_proposal.png   top side: the silk as placed, red rings on X2 pins without a label, a grey
                                          note on every part (230 dpi, so the 0.21-0.30 mm notes stay legible)
        -> docs/pin_labels_bottom.png     bottom side seen from below (mirrored): which pin names fit on the bottom silk
    --notes lists where each top designator note went. The run fails (exit 1) when a Top-side part has no note, and
    then writes neither picture (both are saved only after every check has passed).

Replaces the 2026-11-06/08 scratch scripts (pic_labels2.py and the bottom one), which drew a routing-stage model
from before the micro-B X1, the side-entry X4 and the LTC3556 block. Same visual language: dark-green board, gold
pads, black drills, black IC bodies, coloured LEDs, grey switches, a faint trace pattern, white bold silk fitted into
the stroke text's own ink box. Grey text is a note (part names, designators), never silk; red names are notes too.

Inputs
  tools/picture_dump.json   pads as copper polygons, tracks, vias with the outer layers they reach, overlay lines,
                            Mechanical 3 bodies, X1's Mechanical 7 flange
  the PcbDoc's Texts6       the silk texts (anchor, height, stroke, rotation), read here with olefile because KiCad
                            redraws Altium's stroke font in its own font (labels came out up to 0.41 mm east). The
                            PcbDoc's md5 must equal the dump's.
  the PcbDoc's Arcs6        the overlay circles (the pin-1 / polarity dots: 16 on the top, U7's on the bottom), which
                            the dump skips; drawn white like the overlay lines (2026-12-01 review: the pictures had
                            left them out since they were added on 2026-11-20)
  the PcbDoc's Board6       DATE, the board's own save date, for the captions (a file date changes on a checkout)
  vivado/asar_feather_pins.xdc  X2's CHAN nets -> Feather names; the other X2 names are checked against their nets

Altium stroke font ink (checked against fabrication/..._2026-11-17_PROVISIONAL.zip asar_feather.GTO): every glyph
advances one text height except '1' and 'I' (5/6); the last glyph's ink is 2/3 of the height wide (1/3 for '1' and
'I'); the ink box adds half the stroke on every side.

Bodies: Mechanical 3 where the footprint has a real one (this board's body layer); the ICs and Q1 from their package
size (PKG) centred on their pads (Q1's Mechanical 3 holds copies of its lands); the R34 array (742C083, no Mechanical
3) from its 3.2 x 1.6 mm package, drawn under its pads like the other passives; X5 from its silk lines (6.0 mm wide,
front at its silk front line, 4.25 mm deep per JST's SM04B-SRSS-TB drawing); two-pad passives without one from
their pads. X1 adds its Mechanical 7 flange; in the bottom view the part of X1 past the west edge shows too. X3 must
have its Mechanical 3 body with the size X3_BODY and its front on or past the east edge, or the run stops.

Bottom silk fit (the proposal, nothing is placed on the board): each Feather name at the top labels' size, in the
same row as the top labels, centred on its pin, may slide up to 0.6 mm sideways and 1.5 mm toward the board centre.
It must keep 0.15 mm from every copper pad on the bottom (through-hole rings and holes included), 0.10 mm from
bottom part bodies, 0.30 mm from the board edge and 0.15 mm from the names already placed (west to east), and no
other pad or body may sit between the name and its pin. Vias are not obstacles (tented). A pin whose name finds no
spot gets a red ring.

Top designator notes (2026-12-01, as the sister boards' ref_notes; board owner 2026-11-24: "add refdes on components
on top, like you did on the bottom with U3, U7, U8 and U10"): every Top-side part carries a grey note, a note and
never silk. The parts in TOP_NOTES keep their part-name note (U3 / SDRAM, X4 / S2B-PH-SM4-TB, ...) and get no second
one. U10, BTN and RESET take their designator inside the body, as large as fits up to the bottom view's 0.62 mm (BTN
and RESET above the actuator). Every other part (0201, 0402, 0603, the LEDs) and X2 (beside its pin 1) gets a small
light-grey note beside it: 0.30 mm em (X2 0.45), smaller down to 0.21 mm only where nothing larger fits (on board
9909beed: R122-R125 at 0.21 between U3 and R35, R16 at 0.27 against U1), on one of the part's four sides and facing
it (the note's centre within the part's span), 0.04-0.38 mm from it (GAPS), 0.05 mm clear of every other body, pad,
silk text, silk line, silk dot and red ring, 0.07 mm from other notes, 0.20 mm inside the board edge, and nearer its
own part than any other part (the next part at least 1.3 times and 0.05 mm farther, searched as far out as that
needs). The most constrained part goes first and takes its best spot (larger, nearer, roomier, centred, off the vias)
that still leaves each neighbour a spot. A part with no such spot gets a note up to 2.6 mm out with a thin grey leader
line that crosses nothing (none needed on board 9909beed); one with no note at all fails the run before either
picture is written.
"""
import argparse
import collections
import hashlib
import json
import math
import os
import re
import struct
import time

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.font_manager import FontProperties  # noqa: E402
from matplotlib.path import Path as MplPath  # noqa: E402
from matplotlib.patches import Circle, FancyBboxPatch, PathPatch, Polygon, Rectangle  # noqa: E402
from matplotlib.textpath import TextPath  # noqa: E402
from matplotlib.transforms import Affine2D  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DUMP = os.path.join(HERE, 'picture_dump.json')
PCB = os.path.join(ROOT, 'Asar_feather.PrjPcb', 'asar_feather.PcbDoc')
XDC = os.path.join(ROOT, 'vivado', 'asar_feather_pins.xdc')
OUT_TOP = os.path.join(ROOT, 'docs', 'pin_labels_proposal.png')
OUT_BOTTOM = os.path.join(ROOT, 'docs', 'pin_labels_bottom.png')

BOARD, COPPER, PAD, SILK, DRILL, VIA = '#14361f', '#2c6b3e', '#c9a94a', '#ffffff', '#0a0a0a', '#3a7f4f'
IC, IC_EDGE, METAL, METAL_EDGE, CREAM = '#1c1c1c', '#555555', '#c3c7cb', '#6d7378', '#efe9d4'
PART, PART_EDGE, BUTTON = '#161616', '#4a4a4a', '#b9b9b9'
RED_LED, GREEN_LED, NOTE, RING, GREY = '#ff4040', '#37e05a', '#c02020', '#ff5050', '#a9a9a9'
ORANGE_LED, YELLOW_LED, BLUE_LED = '#ff9a2e', '#ffe040', '#3f7dff'
FB = FontProperties(family='DejaVu Sans', weight='bold')
FN = FontProperties(family='DejaVu Sans')
U = 2.54e-6                                   # Altium internal unit (1/10000 mil) in mm
LAYER = {33: 'top', 34: 'bottom'}             # Texts6 layer byte: Top / Bottom Overlay
ADV, INK = {'1': 5 / 6, 'I': 5 / 6}, {'1': 1 / 3, 'I': 1 / 3}

# X2 pads whose name comes from a fixed net; the CHAN nets are named by the XDC
FIXED = {1: ('RST', 'RST#'), 2: ('3V3', 'VCC3V3'), 3: ('AREF', 'AREF'), 4: ('GND', 'GND'), 5: ('A0', 'ANALOG-IO0'),
         6: ('A1', 'ANALOG-IO1'), 17: ('BAT', 'VBATT'), 18: ('EN', 'EN'), 19: ('USB', 'USB5V0')}
XDC_SHORT = {'MOSI': 'MO', 'MISO': 'MI'}
SILK_ALIAS = {'RS': 'RST'}                    # the reset pin's top label reads RS
# package body (long, short) from the datasheets (see footprints.py); the long side follows the longer pad spread
PKG = {'XC7A35T-CPG236': (10.0, 10.0), 'QFN-64-9X9-P0.5-EP4.35': (9.0, 9.0), 'FBGA-54-8X8-P0.8': (8.0, 8.0),
       'WSON-8-6X5-P1.27': (6.0, 5.0), 'QFN28-UFD-4X5': (5.0, 4.0), 'TDFN-8-2X3-P0.5': (3.0, 2.0),
       '32X25': (3.2, 2.5)}
ARRAY = {'742C083': (3.2, 1.6)}               # resistor arrays without a Mechanical 3 body (CTS 742C, 0603 x 4)
PIN1 = {'U1': 'A1', 'U2': '1', 'U3': 'A1', 'U4': '1', 'U8': '1', 'U10': '1'}
X5_DEPTH = 4.25
REVISION = 'Asar A7 Rev 3'
X3_BODY = (14.05, 13.10)                        # depth (x), width (y) of the Molex 503398-1892 housing at 270 degrees
TOP_NOTES = {'U1': ('U1', 'XC7A35T'), 'U2': ('U2', 'FT2232HQ'), 'U3': ('U3', 'SDRAM'), 'U4': ('U4', 'FLASH'),
             'X1': ('X1', 'micro-B'), 'X4': ('X4', 'S2B-PH-SM4-TB'), 'X5': ('X5', 'STEMMA QT'), 'Q1': ('Q1',)}
CLR_PAD, CLR_BODY, CLR_EDGE, CLR_LABEL, SLIDE_X, SLIDE_Y = 0.15, 0.10, 0.30, 0.15, 0.6, 1.5
# top designator notes (ref_notes): sizes are the em in mm
BIG_TOP = ('U10', 'BTN', 'RESET')                 # opaque bodies that take a note inside
NOTE_IN_MAX, NOTE_IN_MIN = 0.62, 0.30              # inside a body: as large as fits, at most the bottom view's notes
NOTE_SMALL = (0.30, 0.27, 0.24, 0.21)              # beside a small part: the largest that finds a clear spot
NOTE_X2 = (0.45, 0.40, 0.35, 0.30)                 # the header's note, beside pin 1
NOTE_SMALL_COLOUR, NOTE_ON_LIGHT, LEADER_COLOUR = '#bdbdbd', '#4a4a4a', '#8c8c8c'
CLR_INK, CLR_NOTES, CLR_RIM = 0.05, 0.07, 0.20     # mm a note keeps from other ink, from other notes, from the edge
CLR_OWN = 0.04                                     # mm a note keeps from its own part
GAPS = (0.04, 0.06, 0.09, 0.13, 0.18, 0.24, 0.31, 0.38)  # mm from the part tried for a note beside it
NEAR, LEADER_MAX = 0.40, 2.6                       # mm: farthest note beside a part (above GAPS) / end of a leader
STEP, REACH = 0.02, 2.0                            # mm: spot step along a part's side; obstacle search radius
ROOM, ROOM_NOTES = 0.25, 0.15                      # mm: a spot nearer than this to another part / note scores worse
VIA_COST = 0.05                                    # score per top via dot under a note (it dims the grey text)
TOP_DPI = 230                                      # the top picture's resolution (0.21-0.30 mm notes stay legible)


# ----------------------------------------------------------------------------------------------- data
def pin_names(D):
    chan = {}
    for line in open(XDC):
        m = re.search(r'get_ports \{F_(\w+)\}\]\s*;#\s*(\S+)', line)
        if m:
            chan[m.group(2)] = XDC_SHORT.get(m.group(1), m.group(1))
    names = {}
    for p in D['pads']:
        if p['ref'] != 'X2' or not p['pad']:
            continue
        n = int(p['pad'])
        if n in FIXED:
            assert p['net'] == FIXED[n][1], ('X2-%d' % n, p['net'], FIXED[n][1])
            names[n] = FIXED[n][0]
        else:
            names[n] = chan[p['net']]
    assert sorted(names) == list(range(1, 29)), sorted(names)
    return names


def ink_width(s, h):
    return (sum(ADV.get(c, 1.0) for c in s[:-1]) + INK.get(s[-1], 2 / 3)) * h


def ink_box(t):
    """Ink box (x0, x1, y0, y1) of an Altium stroke text, stroke included."""
    h, e, w, x, y = t['h'], t['stroke'] / 2, ink_width(t['text'], t['h']), t['x'], t['y']
    return {0: [x - e, x + w + e, y - e, y + h + e], 90: [x - h - e, x + e, y - e, y + w + e],
            180: [x - w - e, x + e, y - h - e, y + e], 270: [x - e, x + h + e, y - w - e, y + e]}[t['rot']]


def read_texts(path, md5):
    """Overlay texts that print: free texts, plus designators / comments whose component shows them."""
    import olefile
    if hashlib.md5(open(path, 'rb').read()).hexdigest() != md5:
        raise SystemExit('%s changed since picture_dump.json: re-run tools/picture_dump.py' % path)
    f = olefile.OleFileIO(path)
    comps = []
    for r in f.openstream('Components6/Data').read().decode('latin-1', 'replace').split(chr(0)):
        if 'PATTERN=' in r:
            comps.append(dict(x.split('=', 1) for x in r.strip('|').split('|') if '=' in x))
    d = f.openstream('Texts6/Data').read()
    out, i = [], 0
    while i + 5 <= len(d):
        i += 1                                            # object id (5 = text)
        subs = []
        for _ in range(2):
            n = struct.unpack('<I', d[i:i + 4])[0]
            subs.append(d[i + 4:i + 4 + n])
            i += 4 + n
        b, s = subs
        if b[0] not in LAYER:
            continue
        txt = s[1:1 + s[0]].decode('latin-1', 'replace') if s else ''
        comp = struct.unpack('<H', b[7:9])[0]
        owner = ''
        if comp != 0xFFFF:
            c = comps[comp]
            if c.get('NAMEON' if b[41] == 1 else 'COMMENTON') != 'TRUE':
                continue
            owner = c.get('SOURCEDESIGNATOR', '?')
        if not txt.strip():
            continue
        if LAYER[b[0]] == 'bottom':
            raise NotImplementedError('Bottom Overlay text %r: add mirrored-text support' % txt)
        out.append(dict(text=txt, side=LAYER[b[0]], owner=owner, x=struct.unpack('<i', b[13:17])[0] * U,
                        y=struct.unpack('<i', b[17:21])[0] * U, h=struct.unpack('<i', b[21:25])[0] * U,
                        rot=round(struct.unpack('<d', b[27:35])[0]) % 360, stroke=struct.unpack('<i', b[36:40])[0] * U))
    for t in out:
        t['box'] = ink_box(t)
    return out


def read_circles(path, md5):
    """Overlay circles (the pin-1 / polarity dots), which the dump skips: [dict(side, owner, x, y, r, w)].
    Arcs6 record: layer byte, component index at 7, centre x / y at 13 / 17, radius at 21, start / end angle
    (doubles) at 25 / 33, width at 41; this board's origin is 0, 0, so these are board mm as the dump's."""
    import olefile
    if hashlib.md5(open(path, 'rb').read()).hexdigest() != md5:
        raise SystemExit('%s changed since picture_dump.json: re-run tools/picture_dump.py' % path)
    f = olefile.OleFileIO(path)
    comps = []
    for r in f.openstream('Components6/Data').read().decode('latin-1', 'replace').split(chr(0)):
        if 'PATTERN=' in r:
            comps.append(dict(x.split('=', 1) for x in r.strip('|').split('|') if '=' in x))
    d = f.openstream('Arcs6/Data').read()
    f.close()
    out, i = [], 0
    while i + 5 <= len(d):
        n = struct.unpack('<I', d[i + 1:i + 5])[0]
        b = d[i + 5:i + 5 + n]
        i += 5 + n
        if b[0] not in LAYER:
            continue
        comp = struct.unpack('<H', b[7:9])[0]
        x, y, r, w = (struct.unpack('<i', b[k:k + 4])[0] * U for k in (13, 17, 21, 41))
        a0, a1 = struct.unpack('<d', b[25:33])[0], struct.unpack('<d', b[33:41])[0]
        owner = comps[comp].get('SOURCEDESIGNATOR', '?') if comp != 0xFFFF else ''
        if abs(abs(a1 - a0) - 360) > 1e-6:                  # only full circles on this board
            raise NotImplementedError('%s overlay arc %s (%g-%g deg): add partial-arc support' % (
                LAYER[b[0]], owner, a0, a1))
        out.append(dict(side=LAYER[b[0]], owner=owner, x=x, y=y, r=r, w=w))
    return out


def board_saved(path):
    """The board's own save date (Board6 DATE, written M/D/YYYY by this Altium) as YYYY-MM-DD; the file's date when
    the field is missing."""
    import olefile
    f = olefile.OleFileIO(path)
    b6 = f.openstream('Board6/Data').read().decode('latin-1', 'replace')
    f.close()
    m = re.search(r'\|DATE=(\d{1,2})/(\d{1,2})/(\d{4})\|', b6)
    if m:
        return '%s-%02d-%02d' % (m.group(3), int(m.group(1)), int(m.group(2)))
    print('WARNING: no DATE in Board6; the caption uses the file date')
    return time.strftime('%Y-%m-%d', time.localtime(os.path.getmtime(path)))


def extent(polys):
    xs = [q[0] for poly in polys for q in poly]
    ys = [q[1] for poly in polys for q in poly]
    return [min(xs), max(xs), min(ys), max(ys)]


def parts_and_bodies(D):
    W, H = D['board']['w'], D['board']['h']
    pads = collections.defaultdict(list)
    for p in D['pads']:
        pads[p['ref']].append(p)
    silk = collections.defaultdict(list)
    for s in D['silk']:
        silk[s['owner']].append(s)
    parts = {}
    for c in D['parts']:
        ref = c['ref']
        if not pads[ref] or not (0 <= c['x'] <= W and 0 <= c['y'] <= H):
            continue                                    # the CC logos sit off the board and have no pads
        ps = pads[ref]
        body, poly = None, c['body_poly']
        if c['footprint'] in PKG:
            a, b = PKG[c['footprint']]
            cs = [q for q in ps if not (len(ps) > 8 and q['pad'] == str(len(ps)))] or ps   # exposed pad last
            xs, ys = [q['x'] for q in cs], [q['y'] for q in cs]
            cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
            if (max(xs) - min(xs) >= max(ys) - min(ys)) != (a >= b):
                a, b = b, a
            body, poly = [cx - a / 2, cx + a / 2, cy - b / 2, cy + b / 2], None
        elif ref == 'X5':
            ls = silk['X5']
            ys = [s['y1'] for s in ls if s['y1'] == s['y2'] and s['x1'] != s['x2']]
            front = max(max(s['x1'], s['x2']) for s in ls)
            body = [front - X5_DEPTH, front, min(ys), max(ys)]
        elif c['body']:
            body = c['body']
        elif len(ps) == 2 and c['footprint'][:1] in 'RCIL':
            x0, x1, y0, y1 = extent([pl for q in ps for pl in q['poly']])
            if x1 - x0 >= y1 - y0:
                m = (y1 - y0) * 0.1
                body = [x0 + 0.03, x1 - 0.03, y0 + m, y1 - m]
            else:
                m = (x1 - x0) * 0.1
                body = [x0 + m, x1 - m, y0 + 0.03, y1 - 0.03]
        elif c['footprint'] in ARRAY:
            a, b = ARRAY[c['footprint']]
            xs, ys = [q['x'] for q in ps], [q['y'] for q in ps]
            cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
            if (max(xs) - min(xs) >= max(ys) - min(ys)) != (a >= b):
                a, b = b, a
            body = [cx - a / 2, cx + a / 2, cy - b / 2, cy + b / 2]
        parts[ref] = dict(c, body=body, body_poly=poly, pads=ps, flange=c['flange'] if ref == 'X1' else None)
    return parts


# ----------------------------------------------------------------------------------------------- drawing helpers
def text_in_box(ax, s, box, rot=0, color=SILK, z=8, font=FB):
    """Text stretched to fill box (x0, x1, y0, y1); rot 90 reads bottom-to-top."""
    tp = TextPath((0, 0), s, size=1, prop=font)
    e = tp.get_extents()
    x0, x1, y0, y1 = box
    tr = Affine2D().translate(-e.x0, -e.y0)
    if rot in (0, 180):
        tr = tr.scale((x1 - x0) / e.width, (y1 - y0) / e.height).translate(x0, y0)
    else:
        tr = tr.scale((y1 - y0) / e.width, (x1 - x0) / e.height).rotate_deg(90).translate(x1, y0)
    ax.add_patch(PathPatch(tp.transformed(tr), fc=color, lw=0, zorder=z))


def note(ax, lines, box, hmax=0.9, hmin=0.32, color=GREY, z=9, rot=0):
    """Grey note lines centred in box (x0, x1, y0, y1), font size at most hmax, shrunk to fit 88 % of the box;
    skipped (False) when that is below hmin. rot 90 reads bottom-to-top."""
    x0, x1, y0, y1 = box
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    bw, bh = (x1 - x0, y1 - y0) if not rot else (y1 - y0, x1 - x0)
    paths = [TextPath((0, 0), s, size=1, prop=FN) for s in lines]
    wid = max(tp.get_extents().width for tp in paths)
    cap = TextPath((0, 0), 'H', size=1, prop=FN).get_extents().height
    gap, n = 0.45, len(lines)
    h = min(hmax, 0.88 * bw / wid, 0.85 * bh / (cap * (n + gap * (n - 1))))
    if h < hmin:
        return False
    total = h * cap * (n + gap * (n - 1))
    for k, tp in enumerate(paths):
        e = tp.get_extents()
        base = total / 2 - h * cap * (k + 1) - h * cap * gap * k
        tr = Affine2D().scale(h).translate(-h * (e.x0 + e.width / 2), base)
        if rot:
            tr = tr.rotate_deg(90)
        ax.add_patch(PathPatch(tp.transformed(tr.translate(cx, cy)), fc=color, lw=0, zorder=z))
    return True


# ----------------------------------------------------------------------------------------------- top designator notes
def ink(s, em, rot=0):
    """Note s at em (mm) as a path whose ink box starts at the origin: (path, ink width, ink height). rot 90 reads
    bottom-to-top."""
    tp = TextPath((0, 0), s, size=1, prop=FN)
    e = tp.get_extents()
    tr = Affine2D().translate(-e.x0, -e.y0).scale(em)
    w, h = e.width * em, e.height * em
    if rot:
        tr = tr.rotate_deg(90).translate(h, 0)
        w, h = h, w
    return tp.transformed(tr), w, h


def gap(a, b):
    """Distance between boxes (x0, x1, y0, y1); 0 when they touch or overlap."""
    dx = b[0] - a[1] if b[0] > a[1] else a[0] - b[1] if a[0] > b[1] else 0.0
    dy = b[2] - a[3] if b[2] > a[3] else a[2] - b[3] if a[2] > b[3] else 0.0
    return dx + dy if not (dx and dy) else math.hypot(dx, dy)


def seg_gap(box, p, q):
    """Distance from box (x0, x1, y0, y1) to the segment p-q; 0 when the segment enters the box."""
    x0, x1, y0, y1 = box
    dx, dy = q[0] - p[0], q[1] - p[1]
    t0, t1 = 0.0, 1.0                                    # Liang-Barsky clip: does the segment enter the box?
    for pp, qq in ((-dx, p[0] - x0), (dx, x1 - p[0]), (-dy, p[1] - y0), (dy, y1 - p[1])):
        if pp == 0:
            if qq < 0:
                break
        else:
            t = qq / pp
            if pp < 0:
                t0 = max(t0, t)
            else:
                t1 = min(t1, t)
    else:
        if t0 <= t1:
            return 0.0
    ll = dx * dx + dy * dy

    def to_seg(x, y):
        t = 0.0 if ll == 0 else min(1.0, max(0.0, ((x - p[0]) * dx + (y - p[1]) * dy) / ll))
        return math.hypot(x - p[0] - t * dx, y - p[1] - t * dy)
    return min(gap(box, (p[0], p[0], p[1], p[1])), gap(box, (q[0], q[0], q[1], q[1])),
               *(to_seg(x, y) for x in (x0, x1) for y in (y0, y1)))


def seg_seg(p, q, a, b):
    """Distance between the segments p-q and a-b; 0 when they cross."""
    def orient(u, v, w):
        return (v[0] - u[0]) * (w[1] - u[1]) - (v[1] - u[1]) * (w[0] - u[0])
    d1, d2, d3, d4 = orient(a, b, p), orient(a, b, q), orient(p, q, a), orient(p, q, b)
    if ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)) and d1 and d2 and d3 and d4:
        return 0.0
    return min(seg_gap((x, x, y, y), u, v) for (x, y), (u, v) in ((p, (a, b)), (q, (a, b)), (a, (p, q)), (b, (p, q))))


def nearest(box, x, y):
    """Point of box (x0, x1, y0, y1) nearest to (x, y)."""
    return min(max(x, box[0]), box[1]), min(max(y, box[2]), box[3])


def ref_notes(ax, D, parts, mine, labels, rings, named):
    """Grey reference-designator notes on every Top-side part not in named (the parts that already carry a
    part-name note), as the sister boards' ref_notes (2026-11-24, board owner: "add refdes on components on top, like
    you did on the bottom with U3, U7, U8 and U10"). The rule is in the module docstring.
    Returns ([(ref, how, box, em)], [refs with no note])."""
    W, H = D['board']['w'], D['board']['h']
    board = MplPath(D['board']['outline'])
    hard, ext, feats = [], collections.defaultdict(list), collections.defaultdict(list)   # (box, owner)
    for r, c in mine.items():
        if c['body']:
            hard.append((c['body'], r))
            ext[r].append(c['body'])
        if c.get('flange'):
            hard.append((c['flange'], r))
            ext[r].append(c['flange'])
    for p in D['pads']:
        if p['ref'] not in parts or not (p['side'] in ('top', 'both') or p['drill']):
            continue
        r = p['drill'] / 2
        b = extent(p['poly']) if p['poly'] else [p['x'] - r, p['x'] + r, p['y'] - r, p['y'] + r]
        hard.append((b, p['ref']))
        ext[p['ref']].append(b)
    for t in labels:                                     # silk texts
        hard.append((t['box'], None))
    for x, y in rings:                                   # red rings (radius 1.0, 1.6 pt line)
        hard.append(([x - 1.06, x + 1.06, y - 1.06, y + 1.06], 'X2'))
    lines = [((s['x1'], s['y1']), (s['x2'], s['y2']), s['w'] / 2) for s in D['silk'] if s['side'] == 'top']
    lines += [((c['x'], c['y']), (c['x'], c['y']), c['r'] + c['w'] / 2) for c in D['circles'] if c['side'] == 'top']
    vias =[[v['x'] - v['size'] * 0.36, v['x'] + v['size'] * 0.36, v['y'] - v['size'] * 0.36,
             v['y'] + v['size'] * 0.36] for v in D['vias'] if v['top']]
    for r, c in mine.items():                            # what is drawn inside a body
        b = c['body']
        if not b:
            continue
        p1 = [p for p in c['pads'] if p['pad'] == PIN1.get(r)]
        if p1 and c['footprint'] in PKG:                 # pin-1 dot (as draw_side)
            m = min(0.9, (b[1] - b[0]) / 4, (b[3] - b[2]) / 4)
            px, py = min(max(p1[0]['x'], b[0] + m), b[1] - m), min(max(p1[0]['y'], b[2] + m), b[3] - m)
            rr = min(0.3, m * 0.6)
            feats[r].append([px - rr, px + rr, py - rr, py + rr])
        if r in ('BTN', 'RESET'):                        # actuator, radius 0.8
            cx, cy = (b[0] + b[1]) / 2, (b[2] + b[3]) / 2
            feats[r].append([cx - 0.8, cx + 0.8, cy - 0.8, cy + 0.8])
    placed, leaders, out = [], [], {}

    def on_board(b):
        m = CLR_RIM
        if b[0] < m or b[1] > W - m or b[2] < m or b[3] > H - m:
            return False
        if (b[0] >= 3 and b[1] <= W - 3) or (b[2] >= 3 and b[3] <= H - 3):   # clear of the rounded corners
            return True
        return all(board.contains_point(q) for q in ((b[0] - m, b[2] - m), (b[1] + m, b[2] - m), (b[0] - m, b[3] + m),
                                                     (b[1] + m, b[3] + m)))

    def near(b, pool, reach=3.0):
        return [o for o in pool if gap(b, o[0]) < reach]

    def static_ok(b, ref, skip_own=False, local=None):
        """Clear of every hard obstacle (bodies, pads, silk) and the board edge; its own part's body and pads by
        CLR_OWN, or not at all with skip_own (a note inside the body)."""
        if not on_board(b):
            return False
        x0, x1, y0, y1 = b[0] - CLR_INK, b[1] + CLR_INK, b[2] - CLR_INK, b[3] + CLR_INK
        for o, owner in (local if local is not None else hard):
            if o[0] >= x1 or o[1] <= x0 or o[2] >= y1 or o[3] <= y0:          # far: no need to measure
                continue
            if owner == ref and (skip_own or gap(b, o) > CLR_OWN - 1e-6):
                continue
            if gap(b, o) < CLR_INK - 1e-6:
                return False
        return all(seg_gap(b, p, q) >= CLR_INK + hw for p, q, hw in lines if gap(b, [min(p[0], q[0]), max(p[0], q[0]),
                   min(p[1], q[1]), max(p[1], q[1])]) < CLR_INK + hw + 0.01)

    def dynamic_ok(b):
        return all(gap(b, o) > CLR_NOTES - 1e-6 for o in placed) and \
            all(seg_gap(b, p, q) >= CLR_INK for p, q in leaders)

    def unambiguous(b, ref, own, others):
        """Nearer its own part than any other part (others: [(box, owner)] near it), by a clear margin:
        (distance to its own part, to the nearest other part capped at ROOM for the score), or None. The other
        parts are searched out to the margin itself (up to 1.3 * NEAR), not just ROOM (2026-12-01 review: capped at
        ROOM, no spot past 0.19 mm could ever pass)."""
        d = min(gap(b, o) for o in own)
        if d > NEAR:
            return None
        lim = max(1.3 * d, d + 0.05) - 1e-6
        m = max(ROOM, lim) + 0.01
        x0, x1, y0, y1 = b[0] - m, b[1] + m, b[2] - m, b[3] + m
        dmin = min([gap(b, o) for o, r2 in others if not (o[0] >= x1 or o[1] <= x0 or o[2] >= y1 or o[3] <= y0)],
                   default=math.inf)
        return None if dmin < lim else (d, min(dmin, ROOM))

    def put(ref, how, box, em, rot, colour, leader=None):
        path, w, h = ink(ref, em, rot)
        ax.add_patch(PathPatch(path.transformed(Affine2D().translate(box[0], box[2])), fc=colour, lw=0, zorder=9))
        if leader:
            ax.plot([leader[0][0], leader[1][0]], [leader[0][1], leader[1][1]], color=LEADER_COLOUR, lw=0.5,
                    solid_capstyle='butt', zorder=8.9)
            ax.add_patch(Circle(leader[0], 0.045, fc=LEADER_COLOUR, lw=0, zorder=8.9))
            leaders.append(leader)
        placed.append(box)
        out[ref] = (ref, how, [round(v, 3) for v in box], em)

    todo = sorted(r for r in mine if r not in named)

    # 1. inside: a part drawn with an opaque body that fits a note of NOTE_IN_MIN (U10, the buttons); else beside
    inside = [r for r in todo if mine[r]['body'] and r in BIG_TOP]
    for r in inside:
        b = mine[r]['body']
        bw, bh = b[1] - b[0], b[3] - b[2]
        rot = 90 if bh > 1.4 * bw else 0
        cx, cy = (b[0] + b[1]) / 2, (b[2] + b[3]) / 2
        local = near(b, hard)
        best = None
        em = NOTE_IN_MAX
        while em >= NOTE_IN_MIN - 1e-9 and not best:
            _, w, h = ink(r, em, rot)
            ni, nj = int(bw / 0.1) + 1, int(bh / 0.1) + 1
            for i in range(-ni, ni + 1):
                for j in range(-nj, nj + 1):
                    x0, y0 = cx - w / 2 + i * 0.05, cy - h / 2 + j * 0.05
                    nb = [x0, x0 + w, y0, y0 + h]
                    if nb[0] < b[0] + 0.12 or nb[1] > b[1] - 0.12 or nb[2] < b[2] + 0.12 or nb[3] > b[3] - 0.12:
                        continue
                    if any(gap(nb, f) < CLR_INK for f in feats[r]) or not static_ok(nb, r, True, local) or \
                            not dynamic_ok(nb):
                        continue
                    score = math.hypot(i, j) - (0.5 if j > 0 else 0)     # centred; above an actuator before below
                    if not best or score < best[0]:
                        best = (score, nb)
            if not best:
                em = round(em - 0.02, 3)
        if best:
            put(r, 'inside', best[1], em, rot, NOTE_ON_LIGHT if r in ('BTN', 'RESET') else GREY)

    # 2. beside: a small note next to the part, facing it (its centre within the part's span) and nearer to it than
    #    to any other part; the most constrained part first, each taking its best spot that leaves its neighbours one
    cands, owns, boxes = {}, {}, {}
    for r in todo:
        if r in out:
            continue
        c = mine[r]
        if r == 'X2':                                    # the header: beside pin 1
            own = [extent(p['poly']) for p in c['pads'] if p['pad'] == '1']
            ems = NOTE_X2
        else:
            own = ext[r]
            ems = NOTE_SMALL
        owns[r] = own
        u = [min(o[0] for o in own), max(o[1] for o in own), min(o[2] for o in own), max(o[3] for o in own)]
        cx, cy = (u[0] + u[1]) / 2, (u[2] + u[3]) / 2
        local = near(u, hard, REACH)
        others = [(o, r2) for r2, bx in ext.items() if r2 != r for o in bx if gap(u, o) < REACH]
        lv = near(u, [(v, None) for v in vias], REACH)
        cs = []
        for k, em in enumerate(ems):
            for rot in (0, 90):
                _, w, h = ink(r, em, rot)
                xs = [u[0] + STEP * i - w / 2 for i in range(int((u[1] - u[0]) / STEP) + 1)] + [cx - w / 2]
                ys = [u[2] + STEP * i - h / 2 for i in range(int((u[3] - u[2]) / STEP) + 1)] + [cy - h / 2]
                for d in GAPS:
                    spots = [('W', u[0] - d - w, y0) for y0 in ys] + [('E', u[1] + d, y0) for y0 in ys] + \
                            [('N', x0, u[3] + d) for x0 in xs] + [('S', x0, u[2] - d - h) for x0 in xs]
                    for side, x0, y0 in spots:
                        nb = [x0, x0 + w, y0, y0 + h]
                        if not static_ok(nb, r, False, local):
                            continue
                        dd = unambiguous(nb, r, own, others)
                        if dd is None:
                            continue
                        off = abs((x0 + w / 2 - cx) if side in 'NS' else (y0 + h / 2 - cy))
                        score = 0.12 * k + dd[0] + 0.5 * (ROOM - dd[1]) + 0.06 * (rot == 90) + 0.1 * off + \
                            VIA_COST * sum(gap(nb, v[0]) == 0 for v in lv)
                        cs.append((round(score, 4), side, nb, em, rot))
        cands[r] = sorted(cs, key=lambda q: (q[0], q[1], q[2]))
        boxes[r] = u
    alive = dict(cands)
    stuck = set()                                        # no spot beside: a leader (step 3)
    while alive:
        r = min(alive, key=lambda q: (len(alive[q]), q))
        if not alive[r]:
            stuck.add(r)
            del alive[r]
            continue
        hood = [o for o in alive if o != r and alive[o] and gap(alive[r][0][2], alive[o][0][2]) < 3]
        near_notes = [o for o in placed if gap(o, boxes[r]) < 2]
        alive[r].sort(key=lambda q: q[0] + 0.5 * max(0.0, ROOM_NOTES - min([gap(q[2], o) for o in near_notes] +
                                                                           [ROOM_NOTES])))
        pick = alive[r][0]
        for q in alive[r]:                               # the best spot that leaves every neighbour a spot
            if all(any(gap(q[2], s[2]) > CLR_NOTES - 1e-6 for s in alive[o]) for o in hood):
                pick = q
                break
        put(r, 'beside', pick[2], pick[3], pick[4], NOTE_SMALL_COLOUR)
        del alive[r]
        for o in alive:
            if alive[o] and gap(boxes[o], pick[2]) < 2.5:
                alive[o] = [s for s in alive[o] if gap(s[2], pick[2]) > CLR_NOTES - 1e-6]
    left = stuck

    # 3. leader: a note further out with a thin grey line to the part; note and line cross nothing
    for r in sorted(left):
        own = owns[r]
        u = boxes[r]
        cx, cy = (u[0] + u[1]) / 2, (u[2] + u[3]) / 2
        local = near(u, hard, LEADER_MAX + 2)
        others = [(o, r2) for r2, bx in ext.items() if r2 != r for o in bx if gap(u, o) < LEADER_MAX + 2]
        best = None
        for k, em in enumerate((NOTE_X2 if r == 'X2' else NOTE_SMALL)[:2]):
            for rot in (0, 90):
                _, w, h = ink(r, em, rot)
                for a in range(0, 360, 10):
                    for dist in (0.5, 0.7, 0.9, 1.2, 1.5, 1.9, 2.3, LEADER_MAX):
                        x, y = cx + dist * math.cos(math.radians(a)), cy + dist * math.sin(math.radians(a))
                        nb = [x - w / 2, x + w / 2, y - h / 2, y + h / 2]
                        if gap(nb, u) < 0.3 or not static_ok(nb, r, False, local) or not dynamic_ok(nb):
                            continue
                        if any(gap(nb, o) < 0.1 for o, r2 in others):
                            continue
                        p0 = nearest(u, x, y)
                        q0 = nearest(nb, *p0)
                        if not all(seg_gap(o, p0, q0) >= 0.03 for o, owner in local if owner != r) or \
                                not all(seg_gap(o, p0, q0) >= 0.03 for o in placed) or \
                                not all(seg_seg(p0, q0, a0, b0) >= 0.03 + hw for a0, b0, hw in lines) or \
                                not all(seg_seg(p0, q0, a0, b0) >= 0.05 for a0, b0 in leaders):
                            continue
                        score = math.hypot(q0[0] - p0[0], q0[1] - p0[1]) + 0.3 * k + 0.1 * (rot == 90)
                        if not best or score < best[0]:
                            best = (score, nb, em, rot, (p0, q0))
        if best:
            put(r, 'leader', best[1], best[2], best[3], NOTE_SMALL_COLOUR, best[4])
            left.discard(r)
    return [out[r] for r in sorted(out)], sorted(left | (set(todo) - set(out)))


# ----------------------------------------------------------------------------------------------- one side
def draw_side(ax, D, parts, names, side, labels, pts_per_mm):
    W, H = D['board']['w'], D['board']['h']
    vx = (lambda x: x) if side == 'top' else (lambda x: W - x)

    def vbox(b):
        x0, x1 = sorted((vx(b[0]), vx(b[1])))
        return [x0, x1, b[2], b[3]]

    def vpoly(poly):
        return [(vx(x), y) for x, y in poly]

    def rect(b, z=4, **kw):
        b = vbox(b)
        ax.add_patch(Rectangle((b[0], b[2]), b[1] - b[0], b[3] - b[2], zorder=z, **kw))

    def outline(c, z=4, **kw):                           # the Mechanical 3 outline when it closes, else the box
        if c.get('body_poly'):
            ax.add_patch(Polygon(vpoly(c['body_poly']), closed=True, zorder=z, **kw))
        else:
            rect(c['body'], z=z, **kw)

    def micro_b(c, z):
        b = c['body']
        outline(c, z=z, fc=METAL, ec=METAL_EDGE, lw=0.6)
        rect((b[0] + 0.35, b[1] - 0.35, b[2] + 0.35, b[3] - 0.35), z=z + 0.5, fc='none', ec='#9aa0a5', lw=0.6)
        for k in range(1, 4):
            yy = b[2] + (b[3] - b[2]) * k / 4
            ax.plot([vx(b[0] + 0.9), vx(b[1] - 0.9)], [yy, yy], color='#a9aeb3', lw=0.8, zorder=z + 0.6)
        if c['flange']:                                  # front flange, wider than the shell
            rect(c['flange'], z=z + 0.7, fc=METAL, ec=METAL_EDGE, lw=0.6)

    ax.add_patch(Polygon(vpoly(D['board']['outline']), closed=True, fc=BOARD, ec='k', lw=1.5, zorder=0))
    for t in D['tracks']:
        if t['layer'] == side:
            ax.plot([vx(t['x1']), vx(t['x2'])], [t['y1'], t['y2']], color=COPPER, lw=max(0.5, t['w'] * 7),
                    solid_capstyle='round', zorder=1)
    for v in D['vias']:                                  # only the vias that reach this face (tented dots)
        if v[side]:
            ax.add_patch(Circle((vx(v['x']), v['y']), v['size'] * 0.36, fc=VIA, lw=0, zorder=1.5))

    mine = {r: c for r, c in parts.items() if c['side'] == side}
    big = {r for r, c in mine.items() if c['footprint'] in PKG or r[0] in 'XQ' or r in ('BTN', 'RESET', 'U7')
           or r.startswith('LD')}

    if side == 'bottom' and parts['X1']['side'] == 'top':   # X1 overhangs the west edge: that part shows from below
        micro_b(parts['X1'], z=-1)                           # (drawn under the board, so only the overhang shows)

    # passive bodies under their pads (they show between the pads)
    for r, c in mine.items():
        if r not in big and c['body']:
            rect(c['body'], z=1.8, fc=PART, ec=PART_EDGE, lw=0.3)
    # SMD pads of this side
    for p in D['pads']:
        if p['drill'] or p['side'] != side or p['ref'] not in parts:
            continue
        z = 5.5 if p['ref'] == 'X3' else 2              # microSD contacts show through the cage
        for poly in p['poly']:
            ax.add_patch(Polygon(vpoly(poly), closed=True, fc=PAD, lw=0, zorder=z))

    for r, c in mine.items():
        b = c['body']
        if r not in big or not b:
            continue
        fp = c['footprint']
        if r == 'Q1':                                    # crystal: metal lid
            rect(b, fc=METAL, ec=METAL_EDGE, lw=0.6)
            rect((b[0] + 0.3, b[1] - 0.3, b[2] + 0.3, b[3] - 0.3), z=4.5, fc='#d3d6d9', ec='none')
        elif fp in PKG or fp == 'SOT23-5':
            outline(c, fc=IC, ec=IC_EDGE, lw=0.6)
            p1 = [p for p in c['pads'] if p['pad'] == PIN1.get(r)]
            if p1 and fp in PKG:
                m = min(0.9, (b[1] - b[0]) / 4, (b[3] - b[2]) / 4)
                px = min(max(p1[0]['x'], b[0] + m), b[1] - m)
                py = min(max(p1[0]['y'], b[2] + m), b[3] - m)
                ax.add_patch(Circle((vx(px), py), min(0.3, m * 0.6), fc='#3a3a3a', lw=0, zorder=5))
        elif r == 'X1':                                  # micro-B shell overhanging the west edge
            micro_b(c, z=4)
        elif r == 'X3':                                  # microSD socket
            outline(c, fc=IC, ec=IC_EDGE, lw=0.6)
        elif r == 'X4':                                  # JST PH side entry: housing, mouth toward the north edge
            outline(c, fc=CREAM, ec='#333333', lw=0.5)
            rect((b[0] + 0.9, b[1] - 0.9, b[3] - 3.2, b[3] - 0.25), z=4.5, fc='#ddd5ba', ec='#8a8470', lw=0.5)
        elif r == 'X5':
            rect(b, fc=CREAM, ec='#333333', lw=0.5)
        elif r in ('BTN', 'RESET'):
            outline(c, fc=BUTTON, ec='#333333', lw=0.5)
            ax.add_patch(Circle((vx((b[0] + b[1]) / 2), (b[2] + b[3]) / 2), 0.8, fc='#2a2a2a', zorder=5))
        elif r == 'LD0':
            outline(c, fc='#f4f4ff', ec='k', lw=0.4)
            ax.add_patch(Circle((vx((b[0] + b[1]) / 2), (b[2] + b[3]) / 2), 0.45, fc='#c0c8ff', ec='#6070ff',
                                lw=0.6, zorder=5))
        elif r.startswith('LD'):
            v = c['value'].lower()   # the PCB comment: red / green / blue (LD5, DONE; orange until 2026-12-16) / yellow (LD6, UART)
            colour = RED_LED if 'red' in v else ORANGE_LED if 'orange' in v else BLUE_LED if 'blue' in v else YELLOW_LED if 'yellow' in v else GREEN_LED
            xs = [q['x'] for q in c['pads']]
            cx, cy = sum(xs) / len(xs), sum(q['y'] for q in c['pads']) / len(xs)
            w, h = (1.6, 0.8) if max(xs) - min(xs) > 0.5 else (0.8, 1.6)
            rect((cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2), fc=colour, ec='k', lw=0.4)

    # through-hole pads, mounting holes and slots on top of everything
    for p in D['pads']:
        if not p['drill']:
            continue
        x, y = vx(p['x']), p['y']
        if not p['plated'] or (p['ref'] == 'X2' and not p['pad']):
            ax.add_patch(Circle((x, y), p['drill'] / 2, fc=DRILL, ec=PAD, lw=0.5, zorder=6))
            continue
        for poly in p['poly']:
            ax.add_patch(Polygon(vpoly(poly), closed=True, fc=PAD, lw=0, zorder=6))
        if p['slot']:
            x0, x1, y0, y1 = extent(p['poly'])
            ln, wd = max(p['slot']), min(p['slot'])
            w, h = (ln, wd) if x1 - x0 >= y1 - y0 else (wd, ln)
            ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h,
                                        boxstyle='round,pad=0,rounding_size=%g' % (wd / 2 - 0.01), fc=DRILL, lw=0,
                                        zorder=6.1))
        else:
            ax.add_patch(Circle((x, y), p['drill'] / 2, fc=DRILL, lw=0, zorder=6.1))

    # silk: overlay lines as placed, then the texts
    for s in D['silk']:
        if s['side'] == side:
            ax.plot([vx(s['x1']), vx(s['x2'])], [s['y1'], s['y2']], color=SILK, lw=s['w'] * pts_per_mm,
                    solid_capstyle='round', zorder=8)
    for c in D['circles']:                               # pin-1 dots: a ring whose stroke fills it is a dot
        if c['side'] == side:
            if c['w'] >= 2 * c['r']:
                ax.add_patch(Circle((vx(c['x']), c['y']), c['r'] + c['w'] / 2, fc=SILK, lw=0, zorder=8))
            else:
                ax.add_patch(Circle((vx(c['x']), c['y']), c['r'], fc='none', ec=SILK, lw=c['w'] * pts_per_mm,
                                    zorder=8))
    for t in labels:
        text_in_box(ax, t['text'], vbox(t['box']), t['rot'])

    # notes
    done = {t['pin'] for t in labels if t.get('pin')}
    refs = None
    if side == 'top':
        named = set()                                    # parts whose part-name note was drawn
        for r, lines in TOP_NOTES.items():
            if r in mine and mine[r]['body']:
                b = vbox(mine[r]['body'])
                if r == 'X4':                            # between the pad notch and the mouth
                    b = [b[0], b[1], b[2] + 1.75, b[3] - 3.3]
                if r == 'X5':
                    ok = note(ax, lines, b, hmax=0.75, rot=90)
                else:
                    ok = note(ax, lines, b, hmax=0.95 if r[0] == 'U' else 0.7)
                if ok:
                    named.add(r)
        rings = [(p['x'], p['y']) for p in parts['X2']['pads'] if p['pad'] and int(p['pad']) not in done]
        refs = ref_notes(ax, D, parts, mine, labels, rings, named) + (named,)
    else:
        for r, c in mine.items():
            if c['body']:
                b = vbox(c['body'])
                if max(b[1] - b[0], b[3] - b[2]) < 1.4:
                    continue
                note(ax, (r,), b, hmax=0.62, hmin=0.4, rot=0 if b[1] - b[0] >= b[3] - b[2] else 90)

    # red rings on X2 pins without a label on this side
    missing = []
    for p in sorted((q for q in parts['X2']['pads'] if q['pad']), key=lambda q: vx(q['x'])):
        n = int(p['pad'])
        if n in done:
            continue
        ax.add_patch(Circle((vx(p['x']), p['y']), 1.0, fc='none', ec=RING, lw=1.6, zorder=7))
        ny = H + 0.75 if p['y'] > H / 2 else -0.75
        ax.text(vx(p['x']), ny, names[n], ha='center', va='center', fontsize=9, color=NOTE, zorder=9)
        missing.append(names[n])
    return missing, refs


# ----------------------------------------------------------------------------------------------- labels
def top_labels(texts, names):
    by_name = {v: k for k, v in names.items()}
    return [dict(t, pin=by_name.get(SILK_ALIAS.get(t['text'], t['text'])) if not t['owner'] else None)
            for t in texts if t['side'] == 'top']


def bottom_labels(D, parts, names, top):
    """The proposal: which Feather names fit on the bottom silk (rule in the module docstring)."""
    W, H = D['board']['w'], D['board']['h']
    obstacles = []                                       # (box, clearance, what)
    for p in D['pads']:
        if p['ref'] not in parts:
            continue
        r = p['drill'] / 2
        hole = [p['x'] - r, p['x'] + r, p['y'] - r, p['y'] + r]
        if p['side'] in ('bottom', 'both'):
            obstacles.append((extent(p['poly']) if p['poly'] else hole, CLR_PAD, p['ref'] + '-' + p['pad']))
        elif p['drill']:                                 # an unplated hole is open on the bottom too
            obstacles.append((hole, CLR_PAD, p['ref'] + '-' + p['pad']))
    for c in parts.values():
        if c['side'] == 'bottom' and c['body']:
            obstacles.append((c['body'], CLR_BODY, c['ref']))

    template = [t for t in top if t['text'] == 'BAT']
    assert len(template) == 1
    h, stroke = template[0]['h'], template[0]['stroke']
    rows = collections.defaultdict(list)                 # the top labels' rows: ink y0 per row
    for t in top:
        if t['pin'] and t['rot'] == 0:
            rows[t['pin'] >= 17].append(t['box'][2])
    row = {k: sorted(v)[len(v) // 2] for k, v in rows.items()}

    def clear(b, o, c):
        return b[1] + c <= o[0] or o[1] + c <= b[0] or b[3] + c <= o[2] or o[3] + c <= b[2]

    placed, out = [], []
    pins = sorted((q for q in parts['X2']['pads'] if q['pad']), key=lambda q: (int(q['pad']) >= 17, q['x']))
    steps = [k / 10 for k in range(0, int(SLIDE_X * 10) + 1)]
    cands = sorted(((dx, dy / 10) for dx in steps for dy in range(0, int(SLIDE_Y * 10) + 1) for dx in {dx, -dx}),
                   key=lambda q: (2 * abs(q[0]) + q[1], abs(q[0]), q[0]))
    for p in pins:
        n = int(p['pad'])
        own = 'X2-%d' % n
        north = n >= 17
        w = ink_width(names[n], h) + stroke
        ring = extent(p['poly'])
        for dx, dy in cands:
            y0 = row[north] + (-dy if north else dy)
            b = [p['x'] - w / 2 + dx, p['x'] + w / 2 + dx, y0, y0 + h + stroke]
            if b[0] < CLR_EDGE or b[1] > W - CLR_EDGE or b[2] < CLR_EDGE or b[3] > H - CLR_EDGE:
                continue
            if not (all(clear(b, o, c) for o, c, _ in obstacles) and all(clear(b, o, CLR_LABEL) for o in placed)):
                continue
            # nothing else between the name and its own pin
            gap = [b[0], b[1], b[3], ring[2]] if north else [b[0], b[1], ring[3], b[2]]
            if gap[3] > gap[2] and not all(clear(gap, o, 0) for o, _, what in obstacles if what != own):
                continue
            placed.append(b)
            out.append(dict(text=names[n], box=b, rot=0, pin=n, dx=round(dx, 2), dy=round(dy, 2)))
            break
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dump', default=DUMP)
    ap.add_argument('--pcb', default=PCB)
    ap.add_argument('--notes', action='store_true', help='list where each top designator note went')
    a = ap.parse_args()
    D = json.load(open(a.dump))
    texts = read_texts(a.pcb, D['board']['md5'])
    D['circles'] = read_circles(a.pcb, D['board']['md5'])
    saved = board_saved(a.pcb)
    names = pin_names(D)
    parts = parts_and_bodies(D)
    md5 = D['board']['md5'][:8]
    W, H = D['board']['w'], D['board']['h']
    x3 = parts['X3']                                     # Rev 3: without this body the socket would just be missing
    b = extent([x3['body_poly']]) if x3['body_poly'] else [0, 0, 0, 0]
    if abs(b[1] - b[0] - X3_BODY[0]) > 0.02 or abs(b[3] - b[2] - X3_BODY[1]) > 0.02 or b[1] < W - 0.001:
        raise SystemExit('FAIL: X3 (%s) has no closed Mechanical 3 body of %.2f x %.2f mm with its front on or past the '
                         'east edge: %s (no picture written)' % ((x3['footprint'],) + X3_BODY + (b,)))

    def figure(xr, yr, dpi=115):
        fig = plt.figure(figsize=(13, 6.6), dpi=dpi, facecolor='white')
        ax = fig.add_axes([0.01, 0.01, 0.98, 0.91])
        for s in ax.spines.values():
            s.set_visible(False)
        ax.set_xlim(*xr)
        ax.set_ylim(*yr)
        ax.set_aspect('equal')
        ax.set_xticks([])
        ax.set_yticks([])
        fig.canvas.draw()
        bb = ax.get_window_extent()                      # after the equal-aspect squeeze
        return fig, ax, bb.width / fig.dpi * 72 / (xr[1] - xr[0])

    top = top_labels(texts, names)
    fig_top, ax, ppm = figure((-1.6, W + 0.9), (-1.5, H + 0.9), TOP_DPI)
    miss_top, (notes, no_note, named) = draw_side(ax, D, parts, names, 'top', top, ppm)
    ax.set_title('%s top, to scale (board %s, Altium %s). White: silk as placed. Red rings: pins with no '
                 'label (red names are notes). Grey: part names and designators, notes, not silk.' % (REVISION, md5, saved),
                 fontsize=9.5, loc='left')

    print('board', D['board']['md5'], 'saved', saved)
    print('top: %d silk texts, %d silk dots; unlabelled X2 pins: %s' % (
        len(top), sum(c['side'] == 'top' for c in D['circles']), ' '.join(miss_top) or 'none'))
    tops = sorted(r for r, c in parts.items() if c['side'] == 'top')
    how = collections.Counter(n[1] for n in notes)
    print('top: %d parts: %d with a part-name note (%s), %d designator notes (%s)' % (
        len(tops), len(named), ' '.join(sorted(named)), len(notes),
        ', '.join('%d %s' % (v, k) for k, v in sorted(how.items()))))
    if a.notes:
        for r, h, b, em in notes:
            print('  %-6s %-7s em %.2f  x %.3f-%.3f  y %.3f-%.3f' % (r, h, em, b[0], b[1], b[2], b[3]))
    unlabelled = sorted((set(tops) - named - {n[0] for n in notes}) | set(no_note))
    if unlabelled:                                       # before any picture is written
        plt.close(fig_top)
        raise SystemExit('FAIL: top parts without a note: %s (no picture written)' % ' '.join(unlabelled))

    bot = bottom_labels(D, parts, names, top)
    fig_bot, ax, ppm = figure((-0.9, W + 1.6), (-1.5, H + 1.5))
    miss_bot, _ = draw_side(ax, D, parts, names, 'bottom', bot, ppm)
    ax.set_title('%s bottom from below (mirrored), to scale (board %s, Altium %s). White: pin names that fit '
                 '(proposal only); U7 dot, U8, JP4 ticks: real silk. Red rings: no room. Grey: designators.'
                 % (REVISION, md5, saved), fontsize=9, loc='left')
    print('bottom: names that fit:', ' '.join('%s(%+.1f,%.1f)' % (t['text'], t['dx'], t['dy']) for t in bot))
    print('bottom: no room:', ' '.join(miss_bot) or 'none')

    for fig, out in ((fig_top, OUT_TOP), (fig_bot, OUT_BOTTOM)):   # both drawn and checked: now write them
        fig.savefig(out, facecolor='white')
        plt.close(fig)
        print(out)


if __name__ == '__main__':
    main()
