"""Teardrops of the finishing pass that reach into an SMD pad's solder-mask opening (Top/Bottom).

Rasterises at 5 um: for every new teardrop region on an outer layer near an SMD pad of its own net, the area of
teardrop copper that lies inside the pad's mask opening but outside the pad copper AND outside every track of the
board (the track is already exposed there), i.e. the solderable copper the teardrop adds next to the pad.
Read only; uses stream_diff.py's decoders.  python -B teardrop_openings.py
"""
import math, sys, collections, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import olefile
import stream_diff as sd

STEP = 0.005


def seg_d(p, a, b):
    return sd.seg(p, a, b)


def main():
    SA = sd.streams(olefile.OleFileIO(sd.SAVED)); SB = sd.streams(olefile.OleFileIO(sd.BEFORE))
    PA = sd.pads(SA); RA = sd.regs(SA); RB = sd.regs(SB); TA = sd.tracks(SA)
    kb = collections.Counter(r['raw'] for r in RB if r['stream'] == 'ShapeBasedRegions6')
    tds = [r for r in RA if r['stream'] == 'ShapeBasedRegions6' and not r['poly'] and not r['ref'] and r['kind'] == '0' and r['net']
           and r['layer'] in ('Top Layer', 'Bottom Layer') and not kb[r['raw']]]
    smd = [z for z in PA if z['layer'] in ('Top Layer', 'Bottom Layer')]
    rows = []
    for r in tds:
        L = r['layer']; rings = [r['pts']] + r['holes']
        xs = [x for x, y in r['pts']]; ys = [y for x, y in r['pts']]
        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        cand = [z for z in smd if z['layer'] == L and abs(z['x'] - cx) < 1.5 and abs(z['y'] - cy) < 1.5]
        tr = [t for t in TA if t['layer'] == L and min(t['x1'], t['x2']) - 1 < max(xs) and max(t['x1'], t['x2']) + 1 > min(xs)
              and min(t['y1'], t['y2']) - 1 < max(ys) and max(t['y1'], t['y2']) + 1 > min(ys)]
        for z in cand:
            add = 0; inpad = 0
            x = min(xs)
            while x <= max(xs):
                y = min(ys)
                while y <= max(ys):
                    p = (x, y)
                    if sd.poly_dist(p, rings) == 0.0:
                        d = sd.pad_dist(z, L, p)
                        if d == 0:
                            inpad += 1
                        elif d <= z['mask'] and not any(seg_d(p, (t['x1'], t['y1']), (t['x2'], t['y2'])) <= t['w'] / 2 for t in tr):
                            add += 1
                    y += STEP
                x += STEP
            if add or inpad:
                pa = z['sx'] * z['sy']
                rows.append((add * STEP * STEP, inpad * STEP * STEP, pa, '%s-%s' % (z['ref'], z['name']), z['net'], r['net'], L, round(cx, 3), round(cy, 3)))
    rows.sort(reverse=True)
    print('%-10s %-6s %-14s %-14s %12s %12s %10s %8s' % ('pad', 'layer', 'pad net', 'teardrop net', 'added mm2', 'in pad mm2', 'pad mm2', 'added %'))
    for a, ip, pa, nm, pn, tn, L, cx, cy in rows:
        print('%-10s %-6s %-14s %-14s %12.4f %12.4f %10.4f %7.1f%%' % (nm, L[:3], pn, tn, a, ip, pa, 100 * a / pa))
    other = [r for r in rows if r[4] != r[5] and (r[0] > 0 or r[1] > 0)]
    print('teardrop/pad pairs: %d; teardrop of another net touching an SMD pad or its opening: %d %s' % (len(rows), len(other), other[:5]))
    print('largest added exposed copper beside a pad: %.4f mm2 (%s)' % (rows[0][0], rows[0][3]) if rows else 'none')
    return 1 if other else 0


if __name__ == '__main__':
    sys.exit(main())
