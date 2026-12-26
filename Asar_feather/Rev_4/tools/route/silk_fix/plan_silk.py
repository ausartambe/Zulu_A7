"""plan_silk.py -- Asar Rev 4 silkscreen fixes of 2026-12-25 (layout review, owner: "Apply silk + docs fixes").
Read-only on the board; writes plan.json beside this file and prints the checks.

  S2   hide U1's designator ("U1" over the header label "A1" read as a ball-A1 mark at the wrong BGA corner)
  S7   Feather digital-pin labels without the "D" (13 12 11 10 9 6 5 on the 12-pin row, 4 on the 16-pin row), each
       ink-centred on its pin; SCL moves SCL_SHIFT mm west so "SCL" and "SDA" no longer read as one word
  S11  LD1 / LD2 cathode dots: radius 0.0625 / width 0.125 -> radius 0.05 / width 0.15 (same 0.25 mm dot, legal stroke)
  S5   delete X5's stray 0.4 mm outline piece at x 45.37 (after "BTN")

Text ink comes from the stroke-font glyphs of tools/route/finish/picture (glyphs.json, sk.adv); the model is first
checked against the released GTO (every affected label's ink box within TOL of the Gerber's).  New ink is then checked
against the GTS openings (pad openings, 0.254 mm rule SilkToSolderMaskClearance) and the other Top silk (0.254 mm,
SilkToSilkClearance), using bounding boxes for the openings (conservative).
    python -B plan_silk.py [PcbDoc] [GTO] [GTS]"""
import json
import math
import os
import re
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
REV4 = os.path.abspath(HERE + '/../../..').replace(chr(92), '/')
sys.path.insert(0, REV4 + '/tools/route/finish/picture')
sys.path.insert(0, REV4 + '/tools/route/neck')
import sk           # noqa: E402
import wet_gerber   # noqa: E402

PCB = REV4 + '/Asar_feather.PrjPcb/asar_feather.PcbDoc'
OUT = REV4 + '/Asar_feather.PrjPcb/Project Outputs for asar_feather/'
RENAME = {'D13': '13', 'D12': '12', 'D11': '11', 'D10': '10', 'D9': '9', 'D6': '6', 'D5': '5', 'D4': '4'}
PIN_X = {'D13': 24.13, 'D12': 26.67, 'D11': 29.21, 'D10': 31.75, 'D9': 34.29, 'D6': 36.83, 'D5': 39.37,
         'SCL': 41.91, 'D4': 44.45}           # X2 pins 20-26 and 27 (12-pin row, y 21.59), pin 16 (16-pin row, y 1.27)
SCL_SHIFT = 0.25
LD_DOTS = {'LD1': (30.55, 3.825), 'LD2': (33.75, 3.825)}
X5_PIECE = (45.37, 7.10, 45.37, 7.50)
TOL = 0.012
GAP_MASK = GAP_SILK = 0.254
G = json.load(open(REV4 + '/tools/route/finish/picture/glyphs.json'))


def strokes(text, x, y, h, w):
    """[(x1, y1, x2, y2, r)] of a rotation-0, unmirrored stroke text with its anchor at x, y"""
    out, o = [], 0.0
    for ch in text:
        for a, b in G.get(ch, []):
            out.append((x + o + a[0] * h, y + a[1] * h, x + o + b[0] * h, y + b[1] * h, w / 2))
        o += sk.adv(ch, h)
    return out


def box(segs):
    return (min(min(s[0], s[2]) - s[4] for s in segs), min(min(s[1], s[3]) - s[4] for s in segs),
            max(max(s[0], s[2]) + s[4] for s in segs), max(max(s[1], s[3]) + s[4] for s in segs))


def seg_seg(a, b):
    """distance between two segments (x1, y1, x2, y2)"""
    def pt_seg(px, py, s):
        x1, y1, x2, y2 = s[:4]; dx, dy = x2 - x1, y2 - y1; L = dx * dx + dy * dy
        t = 0 if L == 0 else max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / L))
        return math.hypot(px - x1 - t * dx, py - y1 - t * dy)
    return min(pt_seg(a[0], a[1], b), pt_seg(a[2], a[3], b), pt_seg(b[0], b[1], a), pt_seg(b[2], b[3], a))


def seg_rect(s, r):
    """distance from a segment to an axis-aligned rectangle (0 if they meet), by sampling the segment finely"""
    n = max(2, int(math.hypot(s[2] - s[0], s[3] - s[1]) / 0.002))
    best = 1e9
    for k in range(n + 1):
        px, py = s[0] + (s[2] - s[0]) * k / n, s[1] + (s[3] - s[1]) * k / n
        dx = max(r[0] - px, 0, px - r[2]); dy = max(r[1] - py, 0, py - r[3])
        best = min(best, math.hypot(dx, dy))
    return best


def silk_boxes(path):
    """bounding boxes of every draw / flash of an Altium silkscreen Gerber (mm 4:4, round apertures, G01 lines and
    G02/G03 arcs with I/J; an arc is boxed as its whole circle, which is exact for the pin-1 dots and conservative
    otherwise).  wet_gerber.parse() refuses arcs, so the silkscreen gets this small reader."""
    txt = open(path).read().replace('\r', '').replace('\n', '')
    ap, cur, x, y, mode, out = {}, None, 0.0, 0.0, 'G01', []
    for m in re.finditer(r'%([^%]*)%|([^*%]+)\*', txt):
        if m.group(1) is not None:
            blk = m.group(1)
            a = re.match(r'ADD(\d+)C,([\d.]+)\*?$', blk)
            if a:
                ap[int(a.group(1))] = float(a.group(2))
            elif blk.startswith('ADD') or not re.match(r'(FSLAX44Y44|MOMM)\*?$', blk):
                raise ValueError('silkscreen Gerber block not understood: %r' % blk)
            continue
        w = m.group(2).strip()
        if w.startswith('G04') or w in ('G71', 'G75', 'M02', ''):
            continue
        if w in ('G01', 'G02', 'G03'):
            mode = w; continue
        d = re.fullmatch(r'D(\d+)', w)
        if d and int(d.group(1)) >= 10:
            cur = ap[int(d.group(1))]; continue
        c = re.fullmatch(r'(?:X(-?\d+))?(?:Y(-?\d+))?(?:I(-?\d+))?(?:J(-?\d+))?D0([123])', w)
        if not c:
            raise ValueError('silkscreen Gerber word not understood: %r' % w)
        nx = int(c.group(1)) / 1e4 if c.group(1) else x
        ny = int(c.group(2)) / 1e4 if c.group(2) else y
        r = cur / 2
        if c.group(5) == '1':
            if mode == 'G01':
                out.append((min(x, nx) - r, min(y, ny) - r, max(x, nx) + r, max(y, ny) + r))
            else:
                i = int(c.group(3)) / 1e4 if c.group(3) else 0.0
                j = int(c.group(4)) / 1e4 if c.group(4) else 0.0
                R = math.hypot(i, j)
                out.append((x + i - R - r, y + j - R - r, x + i + R + r, y + j + R + r))
        elif c.group(5) == '3':
            out.append((nx - r, ny - r, nx + r, ny + r))
        x, y = nx, ny
    return out


def gerber_box(prims, b, pad=0.1):
    """union bbox of the silkscreen boxes (silk_boxes) lying wholly inside box b grown by pad"""
    got = [q for q in prims if q[0] >= b[0] - pad and q[1] >= b[1] - pad and q[2] <= b[2] + pad and q[3] <= b[3] + pad]
    if not got:
        return None
    return (min(q[0] for q in got), min(q[1] for q in got), max(q[2] for q in got), max(q[3] for q in got))


def main():
    pcb = sys.argv[1] if len(sys.argv) > 1 else PCB
    gto = sys.argv[2] if len(sys.argv) > 2 else OUT + 'asar_feather.GTO'
    gts = sys.argv[3] if len(sys.argv) > 3 else OUT + 'asar_feather.GTS'
    T, L = sk.overlay(pcb)
    top_t = [t for t in T if t['shown'] and t['layer'] == 'Top Overlay']
    prims = silk_boxes(gto)
    bad = []
    plan = {'board': os.path.relpath(pcb, REV4).replace(chr(92), '/'), 'texts': [], 'hide': ['U1'], 'dots': [], 'drop_lines': []}
    # --- the text model against the released GTO
    for t in top_t:
        if t['text'] not in RENAME and t['text'] not in ('SCL', 'SDA', 'USB', 'U1'):
            continue
        if t['rot'] != 0 or t['mirror']:
            bad.append('%s is rotated or mirrored' % t['text']); continue
        mb = box(strokes(t['text'], t['x'], t['y'], t['h'], t['w']))
        gb = gerber_box(prims, mb)
        dev = max(abs(a - b) for a, b in zip(mb, gb)) if gb else 9
        print('model %-4s ink %s gerber %s  dev %.4f' % (t['text'], tuple(round(v, 3) for v in mb), gb and tuple(round(v, 3) for v in gb), dev))
        if dev > TOL:
            bad.append('glyph model of %s is %.3f mm off the GTO' % (t['text'], dev))
    # --- new texts
    new_ink = {}
    for t in top_t:
        s = t['text']
        if s not in RENAME and s != 'SCL':
            continue
        if t['ref']:
            bad.append('%s is not a free text' % s); continue
        new = RENAME.get(s, s)
        target = PIN_X[s] - (SCL_SHIFT if s == 'SCL' else 0.0)
        b0 = box(strokes(new, 0.0, t['y'], t['h'], t['w']))
        nx = round(target - (b0[0] + b0[2]) / 2, 4)
        old_c = sum(box(strokes(s, t['x'], t['y'], t['h'], t['w']))[0::2]) / 2
        plan['texts'].append({'old': s, 'new': new, 'x0': round(t['x'], 4), 'y0': round(t['y'], 4), 'x1': nx, 'y1': round(t['y'], 4),
                              'h': round(t['h'], 4), 'w': round(t['w'], 4), 'pin_x': PIN_X[s], 'centre_old': round(old_c, 4), 'centre_new': round(target, 4)})
        new_ink[s] = strokes(new, nx, t['y'], t['h'], t['w'])
    if len(plan['texts']) != len(RENAME) + 1:
        bad.append('found %d of the %d texts' % (len(plan['texts']), len(RENAME) + 1))
    # --- word gaps along both rows after the change
    rows = {}
    for t in top_t:
        if t['ref'] or t['rot'] != 0:
            continue
        sg = new_ink.get(t['text']) or strokes(t['text'], t['x'], t['y'], t['h'], t['w'])
        rows.setdefault(round(t['y'], 2), []).append((box(sg), RENAME.get(t['text'], t['text'])))
    for y in (19.54, 2.52):
        r = sorted(rows.get(y, []))
        gaps = [(a[1], b[1], round(b[0][0] - a[0][2], 3)) for a, b in zip(r, r[1:])]
        print('row y %.2f gaps: %s' % (y, ', '.join('%s|%s %.3f' % g for g in gaps)))
        plan.setdefault('gaps', {})[str(y)] = gaps
    # --- new ink vs GTS openings (bbox, conservative) and vs the other Top silk
    # a round flash is kept as its circle (cx, cy, r); every other opening as its bounding box (conservative)
    # (R and O flashes are axis-aligned in Gerber: their exact w x h box; wet_gerber.bbox() boxes them by their diagonal)
    def opening(p):
        if p[0] == 'flash' and p[2][0] == 'C':
            return ('c', p[3], p[4], p[2][1][0] / 2)
        if p[0] == 'flash' and p[2][0] in ('R', 'O'):
            u, v = p[2][1][0] / 2, p[2][1][1] / 2
            return ('r', p[3] - u, p[4] - v, p[3] + u, p[4] + v)
        return ('r',) + tuple(wet_gerber.bbox(p))
    mask = [opening(p) for p in wet_gerber.parse(gts)]
    others = []
    for t in top_t:
        if t['text'] in new_ink or (t['ref'] == 'U1'):
            continue
        others += [s[:4] + (s[4],) for s in strokes(t['text'], t['x'], t['y'], t['h'], t['w'])] if t['rot'] == 0 and not t['mirror'] else []
    rot_texts = [t for t in top_t if t['rot'] != 0 and t['text'] not in new_ink]
    for q in L:
        if q['layer'] != 'Top Overlay':
            continue
        if q['kind'] == 'line':
            if q['ref'] == 'X5' and abs(q['x1'] - X5_PIECE[0]) < 1e-3:
                continue
            others.append((q['x1'], q['y1'], q['x2'], q['y2'], q['w'] / 2))
        elif q['kind'] == 'dot':
            others.append((q['x'], q['y'], q['x'], q['y'], q['r']))
    worst_m, worst_s = 9, 9
    for s, segs in new_ink.items():
        bx = box(segs)
        for sg in segs:
            for m in mask:
                mb = (m[1] - m[3], m[2] - m[3], m[1] + m[3], m[2] + m[3]) if m[0] == 'c' else m[1:]
                if mb[0] - 1 > bx[2] or mb[2] + 1 < bx[0] or mb[1] - 1 > bx[3] or mb[3] + 1 < bx[1]:
                    continue
                d = (seg_seg(sg, (m[1], m[2], m[1], m[2])) - m[3] if m[0] == 'c' else seg_rect(sg, mb)) - sg[4]
                if d < worst_m:
                    worst_m = d; wm = (s, m)
            for o in others + [x for k, v in new_ink.items() if k != s for x in v]:
                if min(o[0], o[2]) - o[4] - 1 > bx[2] or max(o[0], o[2]) + o[4] + 1 < bx[0] or min(o[1], o[3]) - o[4] - 1 > bx[3] or max(o[1], o[3]) + o[4] + 1 < bx[1]:
                    continue
                d = seg_seg(sg, o) - sg[4] - o[4]
                if d < worst_s:
                    worst_s = d; ws = (s, o)
    print('new label ink: %.3f mm to the nearest mask opening (%s), %.3f mm to other silk (%s)' % (worst_m, wm[0], worst_s, ws[0]))
    for t in rot_texts:
        print('  (rotated text %r not in the silk-to-silk check; it is far from the changed labels: %.2f mm in x)' % (t['text'], min(abs(t['x'] - PIN_X[k]) for k in PIN_X)))
    if worst_m < GAP_MASK:
        bad.append('new ink %.3f mm from a mask opening (%s)' % (worst_m, wm))
    if worst_s < GAP_SILK:
        bad.append('new ink %.3f mm from other silk (%s)' % (worst_s, ws))
    plan['clearance'] = {'mask': round(worst_m, 4), 'silk': round(worst_s, 4)}
    # --- LD dots and the X5 piece
    for ref, (x, y) in LD_DOTS.items():
        hits = [q for q in L if q['layer'] == 'Top Overlay' and q['kind'] == 'dot' and q['ref'] == ref and abs(q['x'] - x) < 1e-3 and abs(q['y'] - y) < 1e-3]
        if len(hits) != 1 or abs(hits[0]['r'] - 0.125) > 1e-3:
            bad.append('%s dot not found as a 0.25 mm dot at (%s, %s)' % (ref, x, y))
        plan['dots'].append({'ref': ref, 'x': x, 'y': y, 'r0': 0.0625, 'w0': 0.125, 'r1': 0.05, 'w1': 0.15})
    hits = [q for q in L if q['layer'] == 'Top Overlay' and q['kind'] == 'line' and q['ref'] == 'X5'
            and max(abs(a - b) for a, b in zip((q['x1'], q['y1'], q['x2'], q['y2']), X5_PIECE)) < 1e-3]
    if len(hits) != 1 or abs(hits[0]['w'] - 0.15) > 1e-3:
        bad.append('X5 piece not found once')
    plan['drop_lines'].append({'ref': 'X5', 'x1': X5_PIECE[0], 'y1': X5_PIECE[1], 'x2': X5_PIECE[2], 'y2': X5_PIECE[3]})
    u1 = [t for t in T if t['ref'] == 'U1' and t['text'] == 'U1' and t['shown']]
    if len(u1) != 1:
        bad.append("U1's designator is not shown once")
    json.dump(plan, open(HERE + '/plan.json', 'w'), indent=1)
    for t in plan['texts']:
        print('  %-4s -> %-3s anchor (%.4f, %.4f) -> (%.4f, %.4f); ink centre %.3f -> %.3f (pin %.2f)' % (
            t['old'], t['new'], t['x0'], t['y0'], t['x1'], t['y1'], t['centre_old'], t['centre_new'], t['pin_x']))
    if bad:
        print('FAIL:\n  ' + '\n  '.join(bad)); sys.exit(1)
    print('PASS: plan.json written')


if __name__ == '__main__':
    main()
