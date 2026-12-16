"""Copper gaps of the two poured planes, measured on their Gerbers (G1 = L2-GND, G4 = L5-VCC3V3).

Altium plots a pour as one dark outline, then its clearance holes as clear contours, then the lands and tracks again in
dark. Two figures follow from the clear contours alone, for Q6 and Q7 of the fabrication notes (added 2026-12-16 after the
release review: Q7 gave the L5 tracks' gap to pads, vias and tracks only and left out the pour they run through):
  strips(path)            [(width, x, y)] the narrow copper strips of the pour, narrowest first
  track_to_pour(path, t)  {track index: gap} from a track's edge to the pour around it
Only straight contour segments are handled (Altium writes these pours without arcs); anything else is refused."""
import math


def _contours(path):
    from package_fabrication_release import gerber_image
    with open(path, "rb") as handle:
        prims = gerber_image(handle.read())
    dark, clear = [], []
    for key in prims:
        if key[0] != "R":
            continue
        if any(s[0] != "G01" for s in key[3]):
            raise ValueError("%s: an arc in a pour contour; plane_gaps handles straight segments only" % path)
        segs = [(s[1], s[2], s[3], s[4]) for s in key[3] if (s[1], s[2]) != (s[3], s[4])]
        xs = [v for s in segs for v in (s[0], s[2])]
        ys = [v for s in segs for v in (s[1], s[3])]
        (dark if key[2] == "D" else clear).append((segs, (min(xs), min(ys), max(xs), max(ys))))
    if not dark or not clear:
        raise ValueError("%s is not a pour plotted as dark outline and clear holes" % path)
    return dark, clear


def _point_seg(px, py, s):
    x1, y1, x2, y2 = s
    dx, dy = x2 - x1, y2 - y1
    q = dx * dx + dy * dy
    t = 0.0 if q == 0 else max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / q))
    cx, cy = x1 + t * dx, y1 + t * dy
    return math.hypot(px - cx, py - cy), cx, cy


def _cross(a, b):
    def side(x1, y1, x2, y2, x, y):
        return (x2 - x1) * (y - y1) - (y2 - y1) * (x - x1)
    return (side(*a, b[0], b[1]) * side(*a, b[2], b[3]) < 0) and (side(*b, a[0], a[1]) * side(*b, a[2], a[3]) < 0)


def _seg_seg(a, b):
    """(distance, x, y of the middle of the gap) of two segments."""
    if _cross(a, b):
        return 0.0, a[0], a[1]
    best = (9.0, 0.0, 0.0)
    for (p, s) in ((a[:2], b), (a[2:], b), (b[:2], a), (b[2:], a)):
        d, cx, cy = _point_seg(p[0], p[1], s)
        if d < best[0]:
            best = (d, (p[0] + cx) / 2, (p[1] + cy) / 2)
    return best


def _inside(x, y, contour):
    segs, (x0, y0, x1, y1) = contour
    if not (x0 <= x <= x1 and y0 <= y <= y1):
        return False
    odd = False
    for ax, ay, bx, by in segs:
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
            odd = not odd
    return odd


def _apart(a, b):
    return max(a[0] - b[2], b[0] - a[2], a[1] - b[3], b[1] - a[3])


def strips(path, limit=0.127):
    """Copper strips narrower than limit between two clearance holes, between a hole and the pour's outline, and between
    two parts of one contour. A strip is counted where it is narrowest: the gap must not shrink along either side, which
    leaves out the tip of a copper corner (it tapers to a point, or to the 3 mil at which Altium cut it off) and carries
    nothing. The middle of a strip must be copper: inside the outline and in no hole."""
    dark, clear = _contours(path)
    cells = {}
    runs = []
    shapes = [segs for segs, _ in dark + clear]
    for n, (segs, _) in enumerate(dark + clear):
        at, total = [], 0.0
        for s in segs:
            at.append(total)
            total += math.hypot(s[2] - s[0], s[3] - s[1])
        runs.append(total)
        for k, s in enumerate(segs):
            for gx in range(int((min(s[0], s[2]) - limit) / limit), int((max(s[0], s[2]) + limit) / limit) + 1):
                for gy in range(int((min(s[1], s[3]) - limit) / limit), int((max(s[1], s[3]) + limit) / limit) + 1):
                    cells.setdefault((gx, gy), []).append((n, k, at[k], s))
    best = {}
    for items in cells.values():
        for a, (n, k, u, s) in enumerate(items):
            for m, l, v, t in items[a + 1:]:
                if (n, k) == (m, l):
                    continue
                d, x, y = _seg_seg(s, t)
                if not 1e-4 < d < limit:
                    continue
                if n == m:
                    way = abs(u - v)
                    if min(way, runs[n] - way) < 4 * d:
                        continue
                ns, ms = shapes[n], shapes[m]
                if any(_seg_seg(ns[(k + i) % len(ns)], ms[(l + j) % len(ms)])[0] < d - 1e-5
                       for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1))):
                    continue
                if not any(_inside(x, y, c) for c in dark) or any(_inside(x, y, c) for c in clear):
                    continue
                key = (min(n, m), max(n, m)) + ((round(x / 0.3), round(y / 0.3)) if n == m or min(n, m) < len(dark) else ())
                if key not in best or d < best[key][0]:
                    best[key] = (round(d, 4), round(x, 3), round(y, 3))
    return sorted(best.values())


def track_to_pour(path, tracks, step=0.002):
    """The pour's edge is every point of a clear contour that no other clear contour covers."""
    _, clear = _contours(path)
    gaps = {}
    for n, t in enumerate(tracks):
        line = (t["x1"], t["y1"], t["x2"], t["y2"])
        box = (min(line[0], line[2]), min(line[1], line[3]), max(line[0], line[2]), max(line[1], line[3]))
        near = [c for c in clear if _apart(c[1], box) < 1.0]
        best = 9.0
        for c in near:
            for s in c[0]:
                if _seg_seg(s, line)[0] >= best:
                    continue
                k = max(1, int(math.hypot(s[2] - s[0], s[3] - s[1]) / step))
                for i in range(k + 1):
                    x, y = s[0] + (s[2] - s[0]) * i / k, s[1] + (s[3] - s[1]) * i / k
                    d = _point_seg(x, y, line)[0]
                    if d < best and not any(_inside(x, y, o) and min(_point_seg(x, y, q)[0] for q in o[0]) > 1e-3
                                            for o in near if o is not c):
                        best = d
        gaps[n] = round(best - t["width"] / 2, 4)
    return gaps


if __name__ == "__main__":
    import fab_facts
    from package_fabrication_release import OUTPUTS, PCB
    import os
    B = fab_facts.read_board(PCB)
    for ext in ("G1", "G4"):
        path = os.path.join(OUTPUTS, "asar_feather." + ext)
        s = strips(path)
        print(ext, "strips under 0.127 mm:", len(s), "under 0.09:", sum(d < 0.09 for d, _, _ in s), "narrowest", s[:4])
        print(ext, "beside the X2 pins and the edge:", [q for q in s if q[2] < 0.5 or q[2] > 22.3][:2])
        u1 = [q for q in s if 19.65 <= q[1] <= 29.15 and 6.68 <= q[2] <= 16.18]
        print(ext, "in the U1 field:", len(u1), "narrowest", u1[:3])
    free = [t for t in B["tracks"] if t["layer"] == "L5-VCC3V3" and t["poly"] == -1]
    print("L5 tracks to the pour:", [(free[n]["net"], g) for n, g in track_to_pour(path, free).items()])
