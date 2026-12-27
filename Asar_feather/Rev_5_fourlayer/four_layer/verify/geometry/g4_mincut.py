"""Part 4: physically proper cut capacity near a vertical line: minimum gap-graph path (Leiserson-Maley style).
Nodes = copper obstacles on a layer whose bounding box meets the strip |x - X| <= S; edge weight between two obstacles
= tracks that fit through their edge-to-edge gap d: floor((d - c)/(w + c)); to a wall (board keep-out line or window
end) floor(d/(w + c)). The cheapest south-to-north path is the capacity of the best cut that stays inside the strip.
Usage: python -B g4_mincut.py X y0 y1"""
import sys, os, math, heapq
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from g2_cut import M, GONE, pad_obs, track_obs, via_obs_r4, via_obs_a4, BH, WD  # noqa

def bbox(o):
    if o['k'] == 'circle': return (o['x'] - o['r'], o['y'] - o['r'], o['x'] + o['r'], o['y'] + o['r'])
    if o['k'] == 'rect': return (o['x'] - o['hw'], o['y'] - o['hh'], o['x'] + o['hw'], o['y'] + o['hh'])
    return (min(o['x1'], o['x2']) - o['r'], min(o['y1'], o['y2']) - o['r'], max(o['x1'], o['x2']) + o['r'], max(o['y1'], o['y2']) + o['r'])

def pts(o):
    """sample points with radius for distance calcs"""
    if o['k'] == 'circle': return [(o['x'], o['y'], o['r'])]
    if o['k'] == 'seg':
        L = math.hypot(o['x2'] - o['x1'], o['y2'] - o['y1']); n = max(1, int(L / 0.02))
        return [(o['x1'] + (o['x2'] - o['x1']) * i / n, o['y1'] + (o['y2'] - o['y1']) * i / n, o['r']) for i in range(n + 1)]
    return None

def d_pt_rect(x, y, o):
    dx = max(abs(x - o['x']) - o['hw'], 0); dy = max(abs(y - o['y']) - o['hh'], 0); return math.hypot(dx, dy)

def dist(a, b):
    if a['k'] == 'rect' and b['k'] == 'rect':
        dx = max(abs(a['x'] - b['x']) - a['hw'] - b['hw'], 0); dy = max(abs(a['y'] - b['y']) - a['hh'] - b['hh'], 0)
        return math.hypot(dx, dy)
    if a['k'] == 'rect': a, b = b, a
    pa = pts(a)
    if b['k'] == 'rect':
        return max(0.0, min(d_pt_rect(x, y, b) - r for x, y, r in pa))
    pb = pts(b)
    return max(0.0, min(math.hypot(x - u, y - v) - r - s for x, y, r in pa for u, v, s in pb))

def mincut(obs, X, S, clr, y0, y1):
    sel = []
    for o in obs:
        bx0, by0, bx1, by1 = bbox(o)
        if bx1 >= X - S and bx0 <= X + S and by1 >= y0 and by0 <= y1: sel.append((o, (bx0, by0, bx1, by1)))
    n = len(sel); p = WD + clr
    tr = lambda d: max(0, int(math.floor((d - clr) / p + 1e-9)))
    trw = lambda d: max(0, int(math.floor(d / p + 1e-9)))
    INF = 10 ** 9
    dist_s = [trw(max(0.0, b[1] - y0)) for o, b in sel]
    dist_n = [trw(max(0.0, y1 - b[3])) for o, b in sel]
    best = dist_s[:]; done = [False] * n
    pq = [(best[i], i) for i in range(n)]; heapq.heapify(pq)
    ans = trw(y1 - y0)
    cache = {}
    while pq:
        d, i = heapq.heappop(pq)
        if done[i] or d > best[i]: continue
        done[i] = True
        ans = min(ans, d + dist_n[i])
        if d >= ans: break
        bi = sel[i][1]
        for j in range(n):
            if done[j]: continue
            bj = sel[j][1]
            gx = max(bj[0] - bi[2], bi[0] - bj[2], 0); gy = max(bj[1] - bi[3], bi[1] - bj[3], 0)
            if d + tr(math.hypot(gx, gy)) >= best[j]: continue   # bbox gap is a lower bound on the real gap
            nd = d + tr(dist(sel[i][0], sel[j][0]))
            if nd < best[j]: best[j] = nd; heapq.heappush(pq, (nd, j))
    return ans

if __name__ == '__main__':
    X = float(sys.argv[1]); y0 = float(sys.argv[2]); y1 = float(sys.argv[3])
    full = y0 <= 0.31 and y1 >= BH - 0.31
    if full: y0, y1 = 0.30, BH - 0.30
    kept = lambda n: n not in GONE
    for clr in (0.09, 0.0762):
        for S in (0.25, 0.5, 1.0):
            a0 = {l: mincut(pad_obs(l) + track_obs(l, kept), X, S, clr, y0, y1) for l in ('Top Layer', 'Bottom Layer')}
            a2 = {l: mincut(pad_obs(l) + track_obs(l, kept) + via_obs_a4(l), X, S, clr, y0, y1) for l in ('Top Layer', 'Bottom Layer')}
            r4 = {l: mincut(pad_obs(l) + via_obs_r4(l), X, S, clr, y0, y1) for l in ('Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer')}
            print('x=%.1f y %.2f-%.2f clr %.4f strip +-%.2f: A4 V0 %s=%d  A4 V2-like %s=%d  Rev4 own %s=%d' % (
                X, y0, y1, clr, S, list(a0.values()), sum(a0.values()), list(a2.values()), sum(a2.values()),
                list(r4.values()), sum(r4.values())), flush=True)
