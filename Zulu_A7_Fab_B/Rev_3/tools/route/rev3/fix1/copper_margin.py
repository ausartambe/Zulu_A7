"""copper_margin.py -- copper clearance of the moved parts' pads to every other-net Top/Bottom object, before/after.
python -B copper_margin.py   (read-only; final/model_saved.json vs model_fix1.json; pads as rectangles / circles)"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, '..', '..', '..')))
import route_conn as C  # noqa: E402

SIDE = {'Top': 'Top Layer', 'Bottom': 'Bottom Layer'}


def pt_rect(px, py, r):
    return math.hypot(max(r[0] - px, 0, px - r[2]), max(r[1] - py, 0, py - r[3]))


def pt_seg(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / L))
    return math.hypot(px - x1 - t * dx, py - y1 - t * dy)


def seg_rect(x1, y1, x2, y2, r):
    if pt_rect(x1, y1, r) == 0 or pt_rect(x2, y2, r) == 0:
        return 0.0
    ed = [(r[0], r[1], r[2], r[1]), (r[2], r[1], r[2], r[3]), (r[2], r[3], r[0], r[3]), (r[0], r[3], r[0], r[1])]
    if any(C.seg_seg((x1, y1, x2, y2), e) == 0 for e in ed):
        return 0.0
    return min([pt_rect(x1, y1, r), pt_rect(x2, y2, r)] + [pt_seg(cx, cy, x1, y1, x2, y2) for cx, cy in
                                                          ((r[0], r[1]), (r[2], r[1]), (r[0], r[3]), (r[2], r[3]))])


def rect(p):
    return (p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2)


def margins(M, refs):
    out = {}
    for p in M['pads']:
        if p['ref'] not in refs:
            continue
        r = rect(p)
        lay = [l for l in p['layers']]
        rows = []
        for t in M['tracks']:
            if t['layer'] in lay and t['net'] != p['net']:
                rows.append((seg_rect(t['x1'], t['y1'], t['x2'], t['y2'], r) - t['w'] / 2, 'track %s %s' % (t['net'], t['layer'])))
        for v in M['vias']:
            if set(v['span']) & set(lay) and v['net'] != p['net']:
                rows.append((pt_rect(v['x'], v['y'], r) - v['size'] / 2, 'via %s (%.3f,%.3f) %.2f' % (v['net'], v['x'], v['y'], v['size'])))
        for q in M['pads']:
            if q is p or q['net'] == p['net'] and p['net'] or not set(q['layers']) & set(lay):
                continue
            if abs(q['x'] - p['x']) > 3 or abs(q['y'] - p['y']) > 3:
                continue
            if C.pad_round(q):
                g = pt_rect(q['x'], q['y'], r) - min(q['w'], q['h']) / 2
            else:
                qr = rect(q)
                g = math.hypot(max(qr[0] - r[2], r[0] - qr[2], 0), max(qr[1] - r[3], r[1] - qr[3], 0))
            rows.append((g, 'pad %s-%s %s' % (q['ref'], q['pad'], q['net'])))
        rows.sort()
        out['%s-%s' % (p['ref'], p['pad'])] = [(round(g, 4), w) for g, w in rows[:3]]
    return out


def main():
    a = json.load(open(os.path.join(HERE, '..', 'final', 'model_saved.json')))
    b = json.load(open(os.path.join(HERE, 'model_fix1.json')))
    ma, mb = margins(a, {'LD6'}), margins(b, {'LD6'})
    for k in ma:
        print(k)
        print('   saved', ma[k])
        print('   fix1 ', mb[k])


if __name__ == '__main__':
    main()
