"""ck_newvia_nbr.py -- what sits next to the copper the pass added on the inner layers: edge gap from every new via land (L2-L5) and
from the widened L4 VCC1V0 jumper to other-net tracks / vias on the same layer, nets named (SDRAM / clock / USB neighbours matter for
coupling, supplies do not).  Saved model against the board before the pass.

    python -B ck_newvia_nbr.py
"""
import math
import sys

sys.dont_write_bytecode = True
import ck_common as K  # noqa: E402

b, s = K.load_model(K.BEFORE_MODEL), K.load_model(K.SAVED_MODEL)
r3 = lambda v: round(v, 3)
vk = lambda v: (v['net'], r3(v['x']), r3(v['y']), v['layers'][0], v['layers'][-1])
old = set(map(vk, b['vias']))
new = [v for v in s['vias'] if vk(v) not in old]


def seg_pt(t, x, y):
    dx, dy = t['x2'] - t['x1'], t['y2'] - t['y1']
    L2 = dx * dx + dy * dy
    u = 0 if L2 == 0 else max(0, min(1, ((x - t['x1']) * dx + (y - t['y1']) * dy) / L2))
    return math.hypot(t['x1'] + u * dx - x, t['y1'] + u * dy - y)


def seg_seg(a, c):
    return min(seg_pt(c, a['x1'], a['y1']), seg_pt(c, a['x2'], a['y2']), seg_pt(a, c['x1'], c['y1']), seg_pt(a, c['x2'], c['y2']))


INNER = ('L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3')
worst = []
for v in new:
    for L in v['layers']:
        if L not in INNER:
            continue
        for t in s['tracks']:
            if t['layer'] == L and t['net'] != v['net']:
                g = seg_pt(t, v['x'], v['y']) - t['w'] / 2 - v['size'] / 2
                if g < 0.25:
                    worst.append((round(g, 3), L, '%s via (%.3f,%.3f)' % (v['net'], v['x'], v['y']), t['net']))
        for w in s['vias']:
            if L in w['layers'] and w['net'] != v['net']:
                g = math.hypot(w['x'] - v['x'], w['y'] - v['y']) - w['size'] / 2 - v['size'] / 2
                if g < 0.25:
                    worst.append((round(g, 3), L, '%s via (%.3f,%.3f)' % (v['net'], v['x'], v['y']), w['net'] + ' via'))
jt = [t for t in s['tracks'] if t['net'] == 'VCC1V0' and t['layer'] == 'L4-SIG' and abs(t['w'] - 0.6) < 1e-6]
for j in jt:
    for t in s['tracks']:
        if t['layer'] == 'L4-SIG' and t['net'] != 'VCC1V0':
            g = seg_seg(j, t) - j['w'] / 2 - t['w'] / 2
            if g < 0.25:
                worst.append((round(g, 3), 'L4-SIG', 'VCC1V0 jumper 0.60 (%.3f,%.3f)-(%.3f,%.3f)' % (j['x1'], j['y1'], j['x2'], j['y2']), t['net']))
print('new vias: %d; inner-layer neighbours closer than 0.25 mm edge to edge:' % len(new))
for w in sorted(set(worst)):
    print('  %.3f mm  %-10s %-44s %s' % w)
