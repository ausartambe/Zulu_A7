"""crop.py -- picture of one spot of the saved board, one copper layer (read-only).

    python -B crop.py LAYER X Y [HALF_mm] [NAME]      -> SCR/crop_NAME.png  (0.005 mm/px, y up, 2x upscale)
colours: poured area dark green, teardrops cyan, tracks orange, pads yellow, vias grey (hole black), mask openings of pads
outlined white, other-net copper red tint, fiducial openings magenta, outline blue.
"""
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
import rd  # noqa: E402

L = {'T': 'Top Layer', 'B': 'Bottom Layer', '2': 'L2-GND', '3': 'L3-SIG', '4': 'L4-SIG', '5': 'L5-VCC3V3'}[sys.argv[1]]
x, y = float(sys.argv[2]), float(sys.argv[3])
hw = float(sys.argv[4]) if len(sys.argv) > 4 else 0.75
name = sys.argv[5] if len(sys.argv) > 5 else '%s_%.2f_%.2f' % (sys.argv[1], x, y)
C = 0.005 if hw <= 1.5 else 0.01
Bd = rd.load(sys.argv[6] if len(sys.argv) > 6 else rd.SAVED)
R = rd.Raster(C, (x - hw, y - hw, x + hw, y + hw))
img = Image.new('RGB', (R.nx, R.ny), (20, 20, 20))
dr = ImageDraw.Draw(img)


def P(pts):
    return R.px(pts)


for r in Bd['regions']:
    if r['layer'] == L and r['kind'] in ('0', '') and not r['keepout']:
        col = (0, 110, 40) if r['pname'] else (0, 170, 170)
        if r['pname'] in ('L2_GND_FEATHER', 'L5_VCC3V3_FEATHER'):
            col = (0, 80, 30)
        if r['pname'] == 'V1_MID':
            col = (90, 60, 150)
        dr.polygon(P(r['pts']), fill=col)
        for h in r['holes']:
            dr.polygon(P(h), fill=(20, 20, 20))
for t in Bd['tracks']:
    if t['layer'] == L:
        dr.polygon(P(rd.capsule(t['x1'], t['y1'], t['x2'], t['y2'], t['w'] / 2)), fill=(230, 130, 0) if t['net'] == 'GND' else (200, 80, 60))
for p in Bd['pads']:
    q = rd.pad_poly(p, L)
    if q:
        dr.polygon(P(q), fill=(230, 210, 0) if p['net'] == 'GND' else (200, 170, 0))
for v in Bd['vias']:
    if L in v['span']:
        dr.polygon(P(rd.capsule(v['x'], v['y'], v['x'], v['y'], v['size'] / 2)), fill=(150, 150, 150) if v['net'] == 'GND' else (150, 100, 100))
        dr.polygon(P(rd.capsule(v['x'], v['y'], v['x'], v['y'], v['hole'] / 2)), fill=(0, 0, 0))
for p in Bd['pads']:
    if L in ('Top Layer', 'Bottom Layer') and (p['layer'] == L or p['layer'] == 'Multi-Layer'):
        q = rd.pad_poly(p, L, grow=p['mask'] if p['ref'] is None else 0.05)
        if q:
            dr.polygon(P(q), outline=(255, 0, 255) if p['ref'] is None else (255, 255, 255))
img = img.transpose(Image.FLIP_TOP_BOTTOM).resize((R.nx * 2, R.ny * 2), Image.NEAREST)
d2 = ImageDraw.Draw(img)
d2.line([(R.nx - 4, R.ny), (R.nx + 4, R.ny)], fill=(255, 0, 0))
d2.line([(R.nx, R.ny - 4), (R.nx, R.ny + 4)], fill=(255, 0, 0))
img.save(rd.SCR + 'crop_%s.png' % name)
print(rd.SCR + 'crop_%s.png' % name, '%.3f mm per px' % (C / 2))
