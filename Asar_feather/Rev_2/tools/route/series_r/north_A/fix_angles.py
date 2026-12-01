"""Replace every added off-0/45/90 track that gloss_new.py could not rebuild with an octilinear dogleg (two or three
segments, ends kept exactly), checked with restore.py's exact router-rule geometry against all other-net copper.

    python fix_angles.py <variant dir>     reads <dir>/model_parts.json + model_placed.json (this directory),
                                           rewrites model_placed.json and plan.json here
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import finalize as Fz  # noqa: E402
import restore as Rs  # noqa: E402
import assemble as A  # noqa: E402


def off45(t):
    L = math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1'])
    if L < 1e-9:
        return False
    a = math.degrees(math.atan2(t['y2'] - t['y1'], t['x2'] - t['x1'])) % 45
    return min(a, 45 - a) > 0.05


def candidates(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = min(abs(dx), abs(dy))
    sx, sy = math.copysign(1, dx), math.copysign(1, dy)
    out = [[a, (a[0] + sx * d, a[1] + sy * d), b], [a, (b[0] - sx * d, b[1] - sy * d), b]]
    # axis / diagonal / axis with the diagonal at several places
    for f in (0.25, 0.5, 0.75):
        if abs(dx) > abs(dy):
            m1 = (a[0] + (abs(dx) - d) * f * sx, a[1])
            m2 = (m1[0] + sx * d, b[1])
        else:
            m1 = (a[0], a[1] + (abs(dy) - d) * f * sy)
            m2 = (b[0], m1[1] + sy * d)
        out.append([a, m1, m2, b])
    return out


def main():
    D = os.path.abspath(sys.argv[1])
    S = json.load(open(os.path.join(D, 'model_parts.json')))
    M = json.load(open(os.path.join(HERE, 'model_placed.json')))
    st = {A.tkey(t) for t in S['tracks']}
    fixed = 0
    for t in [t for t in M['tracks'] if A.tkey(t) not in st and off45(t)]:
        rest = [u for u in M['tracks'] if u is not t]
        M2 = dict(M, tracks=rest)
        done = False
        for poly in candidates((t['x1'], t['y1']), (t['x2'], t['y2'])):
            segs = [dict(t, x1=round(p[0], 4), y1=round(p[1], 4), x2=round(q[0], 4), y2=round(q[1], 4))
                    for p, q in zip(poly, poly[1:]) if math.hypot(q[0] - p[0], q[1] - p[1]) > 1e-6]
            if all(Rs.ok_track(M2, s) for s in segs) and not any(off45(s) for s in segs):
                M['tracks'] = rest + segs
                print('fixed %s %s (%.4f,%.4f)-(%.4f,%.4f) -> %d segments' % (t['net'], t['layer'], t['x1'], t['y1'],
                                                                          t['x2'], t['y2'], len(segs)))
                fixed += 1
                done = True
                break
        if not done:
            print('NOT fixed %s %s (%.4f,%.4f)-(%.4f,%.4f)' % (t['net'], t['layer'], t['x1'], t['y1'], t['x2'], t['y2']))
    M = Fz.dedupe(M)
    json.dump(M, open(os.path.join(HERE, 'model_placed.json'), 'w'))
    json.dump(Fz.diff(S, M), open(os.path.join(HERE, 'plan.json'), 'w'), indent=0)
    print('fixed %d' % fixed)


if __name__ == '__main__':
    main()
