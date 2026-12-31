# -*- coding: utf-8 -*-
"""Stylized top-view illustration of the Zulu_A7_Fab_B Rev 6 board (from Rev 4, 2026-12-11).  READ-ONLY on every input.

    python tools/board_illustration.py [--pcb PCBDOC] [--out PNG]

Ported 2026-11-24 from Zulu_A7_no_pmod/Rev_3/tools/board_illustration.py (same drawing code, same reference-designator
notes); Fab B differs in its 69.85 mm outline (68.58 mm on Rev 4) with the Pmod section, the Pmod socket J1 (drawn here as a black 2x6
female housing with a square socket over each pin), the JTAG pads JP3/JP4 above X3, the STEMMA QT connector X5 (Rev 5 on), the Molex push-push socket at X3 (Rev 6), and
C141/C142/C144/C145 on the Top.

Same visual language as the Asar A7 Feather picture (docs/pin_labels_proposal.png in Asar_feather/Rev_1): dark-green
board, gold pads and plated holes with black drills, black IC bodies, grey switch, coloured LED bodies, a faint green
trace pattern, white bold silk text fitted into the silk's own boxes.

Inputs
  tools/route/illustration/base.json
                                 pads (board mm, origin lower-left), tracks and vias of the board, from
                                 route_model.py (FABB_MODEL=...) on the released board (RELEASED_MD5 below)
  tools/route/illustration/comps.json
                                 side / pattern / rotation per part (and the connector outlines), fed to
                                 body_check.build() for the body boxes, from tools/route/illustration/comps_from_board.py
  Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc
                                 the board (RELEASED_MD5 below; 2026-11-28 LED port); its Texts6 stream gives the
                                 Top Overlay free texts (X2 pin names in the row next to the pins, no pin numbers;
                                 the title, ZULU A7 at (40.30, 3.77) on Rev 4, ZULU A7 2.2 at (37.70, 3.77) on
                                 Rev 2; the 'U1', 'U4' and 'R4' labels) and the visible designators, and the Bottom
                                 Overlay texts for the back (Rev 4 adds REV 2.7 there, mirrored, anchored at
                                 (49.00, 15.125)). Without olefile or the PcbDoc the labels fall back to short names
                                 derived from the X2 nets and the title 'ZULU A7' at (40.30, 3.77); the back then
                                 has no silk.
                                 Fab B Rev 4 (2026-12-11): base.json is tools/route/rev4/j1/final/model_saved_j1.json
                                 (the saved board's route_model extract) and comps.json was re-read from the board
                                 with comps_from_board.py; the Rev 2 inputs and pictures are in
                                 backups/illustration_rev2/.
                                 Fab B Rev 6 (2026-12-16): base.json (route_model.py) and comps.json (comps_from_board.py) re-read from the board.
                                 Fab B Rev 7 (2026-12-24): both read again; the poured areas, teardrops and printed lines and dots are drawn too
                                 (route/expert/regions.py and silk/sk.py read them from the PcbDoc). Same day: base.json read again with the fiducials.
Output
  docs/board_illustration_top.png     (about 2300 px wide, white background)
  docs/board_illustration_bottom.png  the back, seen from below (mirrored left-right, so X2 pin 1 is on the left):
                                      Bottom Layer tracks, the Bottom-side parts, X2's four 1x10 header housings
                                      (mounted from the underside) with the square pins through them, and the
                                      printing Bottom Overlay designators. Grey names on the ICs and the grey X2 pin
                                      numbers are notes, not silk.

What is drawn: Top-side parts and the through-hole parts. Stroke-font silk is drawn in DejaVu Sans Bold stretched
into the stroke text's box. X2 pins that carry no silk label get a red ring and a small red note outside the board
(a note, not silk). The board outline is a plain rectangle; the corners are rounded for the picture only.

Reference-designator notes (2026-11-24, board owner: "add refdes on components on top, like you did on the bottom
with U3, U7, U8 and U10"): every Top-side part with a body carries its designator in grey, inside the body and as
large as fits (up to the back side's 12 pt), or, for parts too small for that (the 0201s), in a small light-grey
note right beside the part where it covers no other body, pad, silk text or note. Chip capacitors on the Top are
drawn with a ceramic body, as on the back. The notes are not silk.
"""
import argparse
import hashlib
import json
import os
import struct
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Circle, FancyBboxPatch, PathPatch, Rectangle
from matplotlib.path import Path
from matplotlib.textpath import TextPath
from matplotlib.transforms import Affine2D

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import body_check  # noqa: E402  (same folder: BODY table and build())
sys.path[:0] = [os.path.join(HERE, 'route', 'expert'), os.path.join(HERE, 'route', 'expert', 'silk')]

BASE = os.path.join(HERE, 'route', 'illustration', 'base.json')
COMPS = os.path.join(HERE, 'route', 'illustration', 'comps.json')
PCB = os.path.join(ROOT, 'Imported zulu_a7.PrjPcb', 'zulu_a7_fab_b.PcbDoc')
OUT = os.path.join(ROOT, 'docs', 'board_illustration_top.png')
OUT_BOTTOM = os.path.join(ROOT, 'docs', 'board_illustration_bottom.png')
RELEASED_MD5 = '09d078eeb815895f5f555b70fc6203a3'    # Fab B Rev 7 released 2026-12-30, Bottom label REV 2.0 only (2026-12-27 C165 part number: fee381b0; 2026-12-24 with fiducials: 15fb8c95; Rev 6: 5109fff4 2026-12-18 LD5 blue; Rev 4: 4ab7ce28 2026-12-11; Rev 2: e7c1957d 2026-12-07 J1 pin-1 dot, silk only (2026-12-07 Pmod order: 2e0c3b63; 2026-12-03: 4731c5d2; 2026-11-28: f3a2a8a8; 2026-11-24: 0fafba3d; 2026-11-20: 14a06f6d))

# colours as the Asar picture
BOARD, COPPER, PAD, SILK, DRILL = '#14361f', '#2c6b3e', '#c9a94a', '#ffffff', '#0a0a0a'
IC, IC_EDGE, METAL, METAL_EDGE, CREAM = '#1c1c1c', '#555555', '#c3c7cb', '#6d7378', '#efe9d4'
RED_LED, GREEN_LED, NOTE = '#ff4040', '#37e05a', '#c02020'
ORANGE_LED, YELLOW_LED = '#ff9a2e', '#ffe040'   # LD5 DONE (orange until 2026-12-18), LD6 UART (2026-11-28 LED port)
BLUE_LED = '#3a7bff'                            # LD5 DONE since 2026-12-18 (docs/ld5_blue.md)
FP = FontProperties(family='DejaVu Sans', weight='bold')
U = 2.54e-6                       # Altium internal unit (1/10000 mil) in mm
CORNER = 1.5                      # cosmetic corner radius (the real outline is square)
TIGHT = 0.84                      # bold text run length as a fraction of the stroke text's length


# ----------------------------------------------------------------------------------------------- silk text
def read_silk(path, layer=33):
    """Overlay texts that print (layer 33 = Top, 34 = Bottom Overlay): free texts plus the designators whose
    component shows its name."""
    import olefile
    f = olefile.OleFileIO(path)
    comps = []
    for r in f.openstream('Components6/Data').read().decode('latin-1', 'replace').split(chr(0)):
        if 'PATTERN=' in r:
            kv = dict(x.split('=', 1) for x in r.strip('|').split('|') if '=' in x)
            comps.append(kv)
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
        if b[0] != layer:                                 # 33 = Top Overlay, 34 = Bottom Overlay
            continue
        txt = s[1:1 + s[0]].decode('latin-1', 'replace') if s else ''
        comp = struct.unpack('<H', b[7:9])[0]
        if comp != 0xFFFF:
            if not (b[41] == 1 and comp < len(comps) and comps[comp].get('NAMEON') == 'TRUE'):
                continue                                   # hidden designator / comment
            kind = 'designator'
        else:
            kind = 'free'
        out.append(dict(text=txt, kind=kind, x=struct.unpack('<i', b[13:17])[0] * U,
                        y=struct.unpack('<i', b[17:21])[0] * U, h=struct.unpack('<i', b[21:25])[0] * U,
                        rot=round(struct.unpack('<d', b[27:35])[0]) % 360, stroke=struct.unpack('<i', b[36:40])[0] * U))
    return out


SHORT = {'CHAN-CLK': 'CLK', 'VCC3V3': '3V3', 'VCC1V8': '1V8', 'VCC1V0': '1V0', 'ANALOG-IO0': 'AI0',
         'ANALOG-IO1': 'AI1', 'RST#': 'RST', 'GND': 'GND', 'VU': 'VU'}


def short(net):
    if net in SHORT:
        return SHORT[net]
    if net.startswith('CHAN'):
        return 'C' + net[4:]
    return net


def fallback_silk(pads):
    """No PcbDoc: one label per X2 pin from its net, just inside the board, plus the title."""
    out = []
    for p in pads:
        if p['ref'] != 'X2':
            continue
        top = p['y'] > 12.7
        s = short(p['net'])
        h = 0.8
        w = (len(s) - 1) * h + 0.667 * h
        out.append(dict(text=s, kind='free', x=p['x'] - w / 2, y=p['y'] - 3.19 if top else p['y'] + 2.39, h=h, rot=0,
                        stroke=0.15))
    # Rev 4 title (Top Overlay, 1.3 mm high, 0.18 mm stroke); Rev 2 was 'ZULU A7 2.2' at (37.7, 3.77)
    out.append(dict(text='ZULU A7', kind='free', x=40.30, y=3.77, h=1.3, rot=0, stroke=0.18))
    return out


def silk_box(t):
    """Box (x0, x1, y0, y1) of an Altium stroke-font text, stroke half-width included."""
    n = len(t['text'])
    h = t['h']
    w = (n - 1) * h + 0.667 * h
    e = t['stroke'] / 2
    x, y = t['x'], t['y']
    if t['rot'] == 0:
        return (x - e, x + w + e, y - e, y + h + e)
    if t['rot'] == 90:                                    # baseline runs up, glyph tops point to -x
        return (x - h - e, x + e, y - e, y + w + e)
    if t['rot'] == 180:
        return (x - w - e, x + e, y - h - e, y + e)
    return (x - e, x + h + e, y - w - e, y + e)           # 270


def text_in_box(ax, s, box, rot=0, color=SILK, z=8):
    """DejaVu Sans Bold stretched to fill box (x0, x1, y0, y1); rot 90 reads bottom-to-top (as the Asar script)."""
    tp = TextPath((0, 0), s, size=1, prop=FP)
    e = tp.get_extents()
    x0, x1, y0, y1 = box
    w, h = x1 - x0, y1 - y0
    tr = Affine2D().translate(-e.x0, -e.y0)
    if rot in (0, 180):
        tr = tr.scale(w / e.width, h / e.height).translate(x0, y0)
    else:
        tr = tr.scale(h / e.width, w / e.height).rotate_deg(90).translate(x1, y0)
    ax.add_patch(PathPatch(tp.transformed(tr), fc=color, lw=0, zorder=z))


# ----------------------------------------------------------------------------------------------- ref notes
NOTE_ON_DARK, NOTE_ON_LIGHT = '#9a9a9a', '#4a4a4a'
NOTE_EM_MAX_PT = 12.0          # the back side's IC notes are 12 pt
NOTE_EM_MIN, NOTE_EM_SMALL = 0.25, 0.30   # mm: smallest em inside a body; em of a note set beside a tiny part
GLYPH_W, GLYPH_H = 0.62, 0.75  # DejaVu Sans: mean advance and cap height per em (letters and digits)


def ref_notes(ax, parts, pts_per_mm, obstacles, light, where=None):
    """Grey reference-designator notes on the drawn parts (2026-11-24, board owner: "add refdes on components on
    top, like you did on the bottom with U3, U7, U8 and U10"). parts: [(ref, body box (x0, y0, x1, y1))].
    A note goes inside its body, centred, along the body's long axis and as large as fits (up to NOTE_EM_MAX_PT);
    a body too small for a NOTE_EM_MIN em gets a NOTE_EM_SMALL note beside it, left / right / above / below,
    wherever it overlaps no other body, pad, silk text or note (stepping out to 0.9 mm). where: {ref: box} puts a
    note in that part of its body instead (BTN: the band above the actuator). Returns the refs with no place."""
    placed, missed = [], []
    where = where or {}

    def hits(b, own):
        return any(not (b[2] <= o[0] or o[2] <= b[0] or b[3] <= o[1] or o[3] <= b[1])
                   for o in obstacles + placed if o is not own)
    for ref, own in sorted(parts, key=lambda rb: (rb[1][2] - rb[1][0]) * (rb[1][3] - rb[1][1])):
        b = where.get(ref, own)
        w, h = b[2] - b[0], b[3] - b[1]
        rot = 90 if h > 1.4 * w else 0
        L, S = (h, w) if rot else (w, h)
        em = min(NOTE_EM_MAX_PT / pts_per_mm, 0.9 * L / (GLYPH_W * len(ref)), 0.8 * S / GLYPH_H)
        col = NOTE_ON_LIGHT if light(ref) else NOTE_ON_DARK
        if em >= NOTE_EM_MIN:
            ax.text((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, ref, ha='center', va='center', fontsize=em * pts_per_mm,
                    color=col, rotation=rot, zorder=6.5)
            continue
        em = NOTE_EM_SMALL
        tw, th, g = GLYPH_W * len(ref) * em, GLYPH_H * em + 0.06, 0.08
        cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        spots = [s for d in (g, g + 0.4, g + 0.8) for s in
                 ((b[0] - d - tw / 2, cy), (b[2] + d + tw / 2, cy), (cx, b[3] + d + th / 2), (cx, b[1] - d - th / 2))]
        for x, y in spots:
            box = (x - tw / 2, y - th / 2, x + tw / 2, y + th / 2)
            if not hits(box, own):
                ax.text(x, y, ref, ha='center', va='center', fontsize=em * pts_per_mm, color='#bdbdbd', zorder=6.5)
                placed.append(box)
                break
        else:
            missed.append(ref)
    return missed


# ----------------------------------------------------------------------------------------------- drawing
def on_top(p):
    return p['layers'] is None or 'Top Layer' in p['layers']


def areas_and_marks(ax, pcb, side, X=lambda x: x):
    """Rev 7: poured areas and teardrops of one outer layer, and the printed lines and dots of its overlay"""
    import regions
    import sk
    pts_per_mm = 20.0 * 72.0 / 70.58
    R = regions.load(pcb)[0]
    for r in R:
        if r['layer'] == side + ' Layer' and r['net'] and not r['keepout'] and (r['poly'] is None or r['stream'] == 'ShapeBasedRegions6'):
            v, c = [], []
            for q in [r['pts']] + r['holes']:
                v += [(X(x), y) for x, y in q] + [(X(q[0][0]), q[0][1])]
                c += [Path.MOVETO] + [Path.LINETO] * (len(q) - 1) + [Path.CLOSEPOLY]
            ax.add_patch(PathPatch(Path(v, c), fc=COPPER, ec='none', zorder=0.5))
    for q in sk.overlay(pcb)[1]:
        if q['layer'].startswith(side):
            if q['kind'] == 'line':
                ax.plot([X(q['x1']), X(q['x2'])], [q['y1'], q['y2']], color=SILK, lw=q['w'] * pts_per_mm, solid_capstyle='round', zorder=2.5)
            else:
                ax.add_patch(Circle((X(q['x']), q['y']), q['r'], fc=SILK, ec='none', zorder=2.5))


def draw(ax, M, D, silk, pts_per_mm):
    W, H = M['board']['w'], M['board']['h']
    ax.add_patch(FancyBboxPatch((0, 0), W, H, boxstyle='round,pad=0,rounding_size=%g' % CORNER, fc=BOARD, ec='k',
                                lw=1.5, zorder=0))

    # faint trace pattern: Top Layer tracks
    for t in M['tracks']:
        if t['layer'] == 'Top Layer':
            ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color=COPPER, lw=t['w'] * pts_per_mm,
                    solid_capstyle='round', zorder=1)

    bodies = body_check.build(M, D)['Top']
    side = {c['ref']: c['layer'] for c in D['comps']}
    refs = {}
    for p in M['pads']:
        refs.setdefault(p['ref'], []).append(p)

    # SMD pads on Top (under the bodies)
    for p in M['pads']:
        if p['drill'] or not on_top(p) or side.get(p['ref']) != 'TOP':
            continue
        z = 5 if p['ref'] in ('BTN',) else 2
        ax.add_patch(Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], fc=PAD, lw=0, zorder=z))
    # fiducials: free pads FD1 to FD3 (no part)
    for p in M['pads']:
        if not p['ref'] and p['pad'][:2] == 'FD' and 'Top Layer' in p['layers']:
            ax.add_patch(Circle((p['x'], p['y']), p['w'] / 2, fc=PAD, lw=0, zorder=2))

    def box(ref):
        b = bodies.get(ref, {}).get('body') or []
        return b[0] if b else None

    def rect(b, z=4, **kw):
        ax.add_patch(Rectangle((b[0], b[1]), b[2] - b[0], b[3] - b[1], zorder=z, **kw))

    # ICs with a pin-1 dot
    for ref, pin1 in (('U1', 'A1'), ('U2', '1'), ('U4', '1')):
        b = box(ref)
        if not b:
            continue
        rect(b, fc=IC, ec=IC_EDGE, lw=0.6)
        p1 = [p for p in refs[ref] if p['pad'] == pin1]
        if p1:
            m = 0.9
            px = min(max(p1[0]['x'], b[0] + m), b[2] - m)
            py = min(max(p1[0]['y'], b[1] + m), b[3] - m)
            ax.add_patch(Circle((px, py), 0.3, fc='#3a3a3a', ec='none', zorder=5))
    # crystal: metal lid
    if box('Q1'):
        b = box('Q1')
        rect(b, fc=METAL, ec=METAL_EDGE, lw=0.6)
        rect((b[0] + 0.3, b[1] + 0.3, b[2] - 0.3, b[3] - 0.3), z=4.5, fc='#d3d6d9', ec='none')
    # resistors and the resistor array
    for ref in refs:
        if ref.startswith('R') and side.get(ref) == 'TOP' and box(ref):
            rect(box(ref), fc='#111111', ec='#555555', lw=0.3)
    # chip capacitors and inductors, drawn as on the back (2026-11-24: their ref notes need a body to sit on)
    for ref in refs:
        if side.get(ref) == 'TOP' and box(ref) and ref[0] in 'CL' and not ref.startswith('LD'):
            if ref.startswith('C'):
                rect(box(ref), fc=CERAMIC, ec='#6d5636', lw=0.3)
            else:
                rect(box(ref), fc=INDUCTOR, ec='#111111', lw=0.4)
    # LEDs (colours from the part comments since the 2026-11-28 LED port: LD1/LD2 green, LD3/LD4 red, LD5 blue,
    # LD6 yellow, LD0 RGB)
    for ref, c in (('LD1', GREEN_LED), ('LD2', GREEN_LED), ('LD3', RED_LED), ('LD4', RED_LED), ('LD5', BLUE_LED),
                   ('LD6', YELLOW_LED)):
        if box(ref):
            rect(box(ref), fc=c, ec='k', lw=0.4)
    if box('LD0'):
        b = box('LD0')
        rect(b, fc='#f4f4ff', ec='k', lw=0.4)
        ax.add_patch(Circle(((b[0] + b[2]) / 2, (b[1] + b[3]) / 2), 0.5, fc='#c0c8ff', ec='#6070ff', lw=0.6, zorder=5))
    # push button
    if box('BTN'):
        b = box('BTN')
        rect(b, fc='#b9b9b9', ec='#333333', lw=0.5)
        ax.add_patch(Circle(((b[0] + b[2]) / 2, (b[1] + b[3]) / 2), 0.9, fc='#2a2a2a', zorder=5))
    # micro-USB shell (overhangs the north edge as the real receptacle does)
    if box('X1'):
        b = box('X1')
        rect(b, fc=METAL, ec=METAL_EDGE, lw=0.6)
        rect((b[0] + 0.35, b[1] + 0.35, b[2] - 0.35, b[3] - 0.35), z=4.5, fc='none', ec='#9aa0a5', lw=0.6)
        for k in range(1, 4):
            xx = b[0] + (b[2] - b[0]) * k / 4
            ax.plot([xx, xx], [b[1] + 0.9, b[3] - 0.9], color='#a9aeb3', lw=0.8, zorder=4.6)
    # microSD socket shell
    if box('X3'):
        b = box('X3')
        rect(b, fc=METAL, ec=METAL_EDGE, lw=0.6)
        rect((b[0] + 0.5, b[1] + 0.5, b[2] - 0.5, b[3] - 0.5), z=4.5, fc='none', ec='#9aa0a5', lw=0.6)
        for k in range(1, 6):
            yy = b[1] + (b[3] - b[1]) * k / 6
            ax.plot([b[0] + 1.2, b[2] - 1.2], [yy, yy], color='#b0b5ba', lw=0.6, zorder=4.6)
        # the signal pins exit at the back of the shell: keep them visible
        for p in refs['X3']:
            if p['pad'].isdigit():
                ax.add_patch(Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], fc=PAD, lw=0,
                                       zorder=5))
    # battery JST PH S2B-PH-SM4-TB: flat side-entry housing, the cable opening faces the south board edge; the two
    # metal hold-down tabs (MP1/MP2) show at the housing's sides and the signal pads' tails behind it
    if box('X4'):
        b = box('X4')
        rect(b, fc=CREAM, ec='#333333', lw=0.5)
        rect((b[0] + 0.9, b[1], b[2] - 0.9, b[1] + 1.1), z=4.5, fc='#3b3626', ec='#333333', lw=0.4)   # opening
        rect((b[0] + 0.9, b[1] + 2.0, b[2] - 0.9, b[3] - 0.7), z=4.5, fc='#e2dbc1', ec='#8a8470', lw=0.4)
        for p in refs['X4']:
            if p['pad'].startswith('MP'):
                ax.add_patch(Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], fc=METAL,
                                       ec=METAL_EDGE, lw=0.4, zorder=4.6))

    # STEMMA QT JST SH SM04B-SRSS-TB (Rev 3): side-entry housing at the east edge, the cable mouth faces east; the
    # metal hold-down tabs (MP1/MP2) show at its north and south ends, the four signal pads in front of its west face
    if box('X5'):
        b = box('X5')
        rect(b, fc=CREAM, ec='#333333', lw=0.5)
        rect((b[2] - 0.8, b[1] + 0.7, b[2], b[3] - 0.7), z=4.5, fc='#3b3626', ec='#333333', lw=0.4)   # mouth
        rect((b[0] + 0.5, b[1] + 0.9, b[2] - 1.4, b[3] - 0.9), z=4.5, fc='#e2dbc1', ec='#8a8470', lw=0.4)
        for p in refs['X5']:
            if p['pad'].startswith('MP'):
                ax.add_patch(Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], fc=METAL,
                                       ec=METAL_EDGE, lw=0.4, zorder=4.6))

    # Pmod socket J1 (Sullins PPTC062LFBN-RC, 2x6 female, Fab B only): black housing over its pads, a square
    # socket opening above each pin
    if box('J1'):
        b = box('J1')
        rect(b, z=6.2, fc='#151515', ec='#3c3c3c', lw=0.6)
        for p in refs['J1']:
            ax.add_patch(Rectangle((p['x'] - 0.45, p['y'] - 0.45), 0.9, 0.9, fc='#050505', ec='#5a5a5a', lw=0.5,
                                   zorder=6.3))

    # through-hole pads and plated holes on top of everything
    for p in M['pads']:
        if not p['drill']:
            continue
        under = p['ref'] == 'X1'                          # shell legs: hidden under the shell
        z = 3 if under else 6
        r = max(p['w'], p['h']) / 2
        if p['shape'] == 'rect' and p['drill'] > min(p['w'], p['h']):      # slot (X1 MS1/MS2)
            ax.add_patch(FancyBboxPatch((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'],
                                        boxstyle='round,pad=0,rounding_size=0.3', fc=PAD, lw=0, zorder=z))
            ax.add_patch(FancyBboxPatch((p['x'] - 0.3, p['y'] - p['drill'] / 2), 0.6, p['drill'],
                                        boxstyle='round,pad=0,rounding_size=0.29', fc=DRILL, lw=0, zorder=z + 0.1))
            continue
        if p['shape'] == 'rect':
            ax.add_patch(Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], fc=PAD, lw=0, zorder=z))
        else:
            ax.add_patch(Circle((p['x'], p['y']), r, fc=PAD, lw=0, zorder=z))
        ax.add_patch(Circle((p['x'], p['y']), p['drill'] / 2, fc=DRILL, lw=0, zorder=z + 0.1))

    # grey reference-designator notes on every Top-side part with a body (not silk)
    obstacles = [v['body'][0] for r, v in bodies.items() if v['body'] and not r.startswith('X2[')]
    obstacles += [(p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2)
                  for p in M['pads'] if on_top(p)]
    for t in silk:
        if t['text'].strip():
            x0, x1, y0, y1 = silk_box(t)
            obstacles.append((x0, y0, x1, y1))
    obstacles.append((W - 0.05, -9, W + 9, H + 9))                          # keep notes on the board
    obstacles.append((-9, -9, 0.05, H + 9))
    parts = [(r, v['body'][0]) for r, v in bodies.items()
             if v['body'] and not r.startswith('X2[') and side.get(r) == 'TOP']
    light = lambda r: r in ('X1', 'X3', 'X4', 'X5', 'Q1', 'BTN') or r.startswith(('LD', 'C'))   # noqa: E731
    where = {}
    if box('BTN'):                                                          # above the round actuator (r 0.9)
        b = box('BTN')
        where['BTN'] = (b[0] + 0.2, (b[1] + b[3]) / 2 + 0.95, b[2] - 0.2, b[3] - 0.1)
    missed = ref_notes(ax, parts, pts_per_mm, obstacles, light, where)
    print('top ref notes: %d parts%s' % (len(parts), ', no room for ' + ', '.join(missed) if missed else ''))

    # silk
    labelled = set()
    for t in silk:
        if not t['text'].strip():
            continue
        x0, x1, y0, y1 = silk_box(t)
        # bold glyphs are heavier than the stroke font: narrow the run to TIGHT of its length, about its centre,
        # so neighbouring labels (1V0 1V8 3V3 ...) keep a visible gap
        if t['rot'] in (0, 180):
            c, half = (x0 + x1) / 2, (x1 - x0) * TIGHT / 2
            x0, x1 = c - half, c + half
        else:
            c, half = (y0 + y1) / 2, (y1 - y0) * TIGHT / 2
            y0, y1 = c - half, c + half
        text_in_box(ax, t['text'], (x0, x1, y0, y1), t['rot'])
    # an X2 pin counts as labelled when a free silk text with a letter spans its column (+-0.6 mm) and the text box's
    # nearer edge is within 3.0 mm of the pin centre. 2026-11-24: was 4.5 mm, which counted the new 'U4' label
    # (3.86 mm from pin 4) as pin 4's name; the X2 name rows are 1.07 mm (2026-11-24) / 2.32 mm (2026-11-21) away
    for p in refs.get('X2', []):
        for t in silk:
            x0, x1, y0, y1 = silk_box(t)
            if t['kind'] == 'free' and any(c.isalpha() for c in t['text']) and x0 - 0.6 <= p['x'] <= x1 + 0.6 and \
                    min(abs(y0 - p['y']), abs(y1 - p['y'])) < 3.0:
                labelled.add(p['pad'])
    notes = []
    for p in sorted(refs.get('X2', []), key=lambda q: q['x']):
        if p['pad'] in labelled:
            continue
        ax.add_patch(Circle((p['x'], p['y']), 1.0, fc='none', ec='#ff5050', lw=1.6, zorder=7))
        ny = H + 0.75 if p['y'] > H / 2 else -0.75
        ax.text(p['x'], ny, short(p['net']), ha='center', va='center', fontsize=10, color=NOTE, zorder=9)
        notes.append(p['pad'])
    return notes


# ----------------------------------------------------------------------------------------------- back side
CERAMIC, INDUCTOR, HOUSING = '#b8976a', '#3a3a3a', '#161616'


def draw_bottom(ax, M, D, silk, pts_per_mm):
    """The back seen from below: every x is mirrored about the board centre (x' = W - x)."""
    W, H = M['board']['w'], M['board']['h']

    def X(x):
        return W - x

    def mb(b):
        return (X(b[2]), b[1], X(b[0]), b[3])

    def rect(b, z=4, **kw):
        ax.add_patch(Rectangle((b[0], b[1]), b[2] - b[0], b[3] - b[1], zorder=z, **kw))

    def padbox(p):
        return (X(p['x']) - p['w'] / 2, p['y'] - p['h'] / 2, X(p['x']) + p['w'] / 2, p['y'] + p['h'] / 2)

    ax.add_patch(FancyBboxPatch((0, 0), W, H, boxstyle='round,pad=0,rounding_size=%g' % CORNER, fc=BOARD, ec='k',
                                lw=1.5, zorder=0))
    for t in M['tracks']:
        if t['layer'] == 'Bottom Layer':
            ax.plot([X(t['x1']), X(t['x2'])], [t['y1'], t['y2']], color=COPPER,
                    lw=t['w'] * pts_per_mm, solid_capstyle='round', zorder=1)
    side = {c['ref']: c['layer'] for c in D['comps']}
    pat = {c['ref']: c['pattern'] for c in D['comps']}
    bodies = body_check.build(M, D)['Bottom']
    refs = {}
    for p in M['pads']:
        refs.setdefault(p['ref'], []).append(p)

    # SMD pads of the Bottom-side parts
    for p in M['pads']:
        if p['drill'] or side.get(p['ref']) != 'BOTTOM' or (p['layers'] and 'Bottom Layer' not in p['layers']):
            continue
        rect(padbox(p), z=2, fc=PAD, lw=0)
    # fiducials: free pads FD4 to FD6 (no part)
    for p in M['pads']:
        if not p['ref'] and p['pad'][:2] == 'FD' and 'Bottom Layer' in p['layers']:
            ax.add_patch(Circle((X(p['x']), p['y']), p['w'] / 2, fc=PAD, lw=0, zorder=2))
    # bodies
    for ref, v in bodies.items():
        if ref.startswith('X2[') or not v['body'] or side.get(ref) != 'BOTTOM':
            continue
        b = mb(v['body'][0])
        if ref.startswith('U'):
            rect(b, fc=IC, ec=IC_EDGE, lw=0.6)
            p1 = [p for p in refs[ref] if p['pad'] == '1']
            if p1:
                m = min(0.9, (b[2] - b[0]) / 4, (b[3] - b[1]) / 4)
                px = min(max(X(p1[0]['x']), b[0] + m), b[2] - m)
                py = min(max(p1[0]['y'], b[1] + m), b[3] - m)
                ax.add_patch(Circle((px, py), min(0.3, m * 0.6), fc='#3a3a3a', ec='none', zorder=5))
            ax.text((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, ref, ha='center', va='center', fontsize=12,
                    color='#9a9a9a', zorder=6, rotation=90 if b[3] - b[1] > 2 * (b[2] - b[0]) else 0)
        elif ref.startswith('L'):
            rect(b, fc=INDUCTOR, ec='#111111', lw=0.4)
        elif ref.startswith('C'):
            rect(b, fc=CERAMIC, ec='#6d5636', lw=0.3)
        elif ref.startswith('R'):
            rect(b, fc='#111111', ec='#555555', lw=0.3)
            if pat.get(ref, '').startswith('742C'):                    # resistor array: its terminations show
                for p in refs[ref]:
                    rect(padbox(p), z=4.5, fc=PAD, lw=0)
        else:
            rect(b, fc=IC, ec=IC_EDGE, lw=0.4)
    # through-hole pads other than X2 (JTAG pads JP3/JP4, X1's shell legs)
    for p in M['pads']:
        if not p['drill'] or p['ref'] == 'X2':
            continue
        x = X(p['x'])
        if p['shape'] == 'rect' and p['drill'] > min(p['w'], p['h']):         # slot (X1 MS1/MS2)
            ax.add_patch(FancyBboxPatch((x - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'],
                                        boxstyle='round,pad=0,rounding_size=0.3', fc=PAD, lw=0, zorder=6))
            ax.add_patch(FancyBboxPatch((x - 0.3, p['y'] - p['drill'] / 2), 0.6, p['drill'],
                                        boxstyle='round,pad=0,rounding_size=0.29', fc=DRILL, lw=0, zorder=6.1))
            continue
        if p['shape'] == 'rect':
            rect(padbox(p), z=6, fc=PAD, lw=0)
        else:
            ax.add_patch(Circle((x, p['y']), max(p['w'], p['h']) / 2, fc=PAD, lw=0, zorder=6))
        ax.add_patch(Circle((x, p['y']), p['drill'] / 2, fc=DRILL, lw=0, zorder=6.1))
    # X2: four 1x10 housings on the underside, square pins through them
    for ref, v in bodies.items():
        if ref.startswith('X2['):
            b = mb(v['body'][0])
            ax.add_patch(FancyBboxPatch((b[0] + 0.05, b[1] + 0.05), b[2] - b[0] - 0.1, b[3] - b[1] - 0.1,
                                        boxstyle='round,pad=0,rounding_size=0.25', fc=HOUSING, ec='#3c3c3c', lw=0.6,
                                        zorder=7))
    for p in refs.get('X2', []):
        x = X(p['x'])
        ax.add_patch(Rectangle((x - 0.32, p['y'] - 0.32), 0.64, 0.64, fc=PAD, ec='#8a7030', lw=0.4, zorder=8))
        ax.text(x, -0.75 if p['y'] < H / 2 else H + 0.75, p['pad'], ha='center', va='center', fontsize=10,
                color='#777777', zorder=9)
    # Bottom Overlay silk: Altium stores it mirrored (the ink runs -x from the anchor), so from below it reads
    # left to right starting at the mirrored anchor
    for t in silk:
        if not t['text'].strip():
            continue
        assert t['rot'] == 0, ('Bottom Overlay text at %d deg: add support' % t['rot'], t['text'])
        h, e = t['h'], t['stroke'] / 2
        w = (len(t['text']) - 1) * h + 0.667 * h
        x0 = X(t['x']) - e
        text_in_box(ax, t['text'], (x0, x0 + w + 2 * e, t['y'] - e, t['y'] + h + e), 0, z=9)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pcb', default=PCB)
    ap.add_argument('--out', default=OUT)
    ap.add_argument('--out-bottom', default=OUT_BOTTOM)
    a = ap.parse_args()
    M = json.load(open(BASE))
    D = json.load(open(COMPS))
    try:
        md5 = hashlib.md5(open(a.pcb, 'rb').read()).hexdigest()
        if md5 != RELEASED_MD5:
            print('note: %s md5 %s is not the released board %s' % (a.pcb, md5[:8], RELEASED_MD5[:8]))
        silk = read_silk(a.pcb)
        src = 'PcbDoc Texts6 (%d Top Overlay texts)' % len(silk)
    except Exception as e:                                # noqa: BLE001  (no olefile / no PcbDoc)
        silk = fallback_silk(M['pads'])
        src = 'net-derived fallback (%s)' % e

    W, H = M['board']['w'], M['board']['h']
    xr, yr = (-1.0, W + 1.0), (-1.9, H + 1.9)
    fig_w = 20.0
    fig_h = fig_w * (yr[1] - yr[0]) / (xr[1] - xr[0])
    fig = plt.figure(figsize=(fig_w, fig_h), dpi=100, facecolor='white')
    ax = fig.add_axes([0, 0, 1, 1])
    pts_per_mm = fig_w * 72.0 / (xr[1] - xr[0])
    areas_and_marks(ax, a.pcb, 'Top')
    notes = draw(ax, M, D, silk, pts_per_mm)
    ax.text(xr[0] + 0.3, yr[0] + 0.45, ('Red rings: X2 pins with no silk label (red names are notes, not silk). '
            if notes else '') + 'Grey names on and beside the parts are reference designators (notes, not silk).',
            ha='left', va='center', fontsize=10, color='#555555')
    ax.set_xlim(*xr)
    ax.set_ylim(*yr)
    ax.set_aspect('equal')
    ax.axis('off')
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    fig.savefig(a.out, facecolor='white')
    print('silk from', src)
    print('unlabelled X2 pins:', ', '.join(notes) or 'none')
    print(a.out)

    # the back, seen from below
    try:
        bsilk = read_silk(a.pcb, 34)
    except Exception as e:                                # noqa: BLE001
        bsilk = []
        print('no Bottom Overlay silk (%s)' % e)
    fig = plt.figure(figsize=(fig_w, fig_h), dpi=100, facecolor='white')
    ax = fig.add_axes([0, 0, 1, 1])
    areas_and_marks(ax, a.pcb, 'Bottom', lambda x: W - x)
    draw_bottom(ax, M, D, bsilk, pts_per_mm)
    ax.text(xr[0] + 0.3, yr[0] + 0.45, 'Bottom side seen from below (mirrored left-right). Grey names and X2 pin '
            'numbers are notes, not silk.', ha='left', va='center', fontsize=10, color='#555555')
    ax.set_xlim(*xr)
    ax.set_ylim(*yr)
    ax.set_aspect('equal')
    ax.axis('off')
    fig.savefig(a.out_bottom, facecolor='white')
    print('bottom silk texts:', ' '.join(t['text'] for t in bsilk) or 'none')
    print(a.out_bottom)


if __name__ == '__main__':
    main()
