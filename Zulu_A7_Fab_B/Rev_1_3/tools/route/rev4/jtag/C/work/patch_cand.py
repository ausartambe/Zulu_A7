s = open('cand.py').read()
a = s.index('def seg_rect(t, cx, cy, w, h):')
b = s.index('def pad_gap(')
new_seg = '''def pt_seg(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    s = 0.0 if L == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(px - ax - s * dx, py - ay - s * dy)

def seg_hits_rect(ax, ay, bx, by, x0, y0, x1, y1):
    t0, t1 = 0.0, 1.0
    dx, dy = bx - ax, by - ay
    for p, q in ((-dx, ax - x0), (dx, x1 - ax), (-dy, ay - y0), (dy, y1 - ay)):
        if p == 0:
            if q < 0:
                return False
        else:
            r = q / p
            if p < 0:
                t0 = max(t0, r)
            else:
                t1 = min(t1, r)
            if t0 > t1:
                return False
    return True

def seg_rect(t, cx, cy, w, h):
    x0, y0, x1, y1 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
    if seg_hits_rect(t['x1'], t['y1'], t['x2'], t['y2'], x0, y0, x1, y1):
        return 0.0
    d = min(rect_pt(cx, cy, w, h, t['x1'], t['y1']), rect_pt(cx, cy, w, h, t['x2'], t['y2']))
    for qx, qy in ((x0, y0), (x0, y1), (x1, y0), (x1, y1)):
        d = min(d, pt_seg(qx, qy, t['x1'], t['y1'], t['x2'], t['y2']))
    return d

'''
s = s[:a] + new_seg + s[b:]
s = s.replace("vias = [v for v in M['vias']", '''from collections import defaultdict
TB = defaultdict(list)
for i, t in enumerate(tracks):
    for gx in range(int(min(t['x1'], t['x2'])) - 1, int(max(t['x1'], t['x2'])) + 2):
        for gy in range(int(min(t['y1'], t['y2'])) - 1, int(max(t['y1'], t['y2'])) + 2):
            TB[(gx, gy)].append(i)
vias = [v for v in M['vias']''', 1)
old = '''        for i, t in enumerate(tracks):
            if min(t['x1'], t['x2']) - 2 > px or max(t['x1'], t['x2']) + 2 < px or min(t['y1'], t['y2']) - 2 > py or max(t['y1'], t['y2']) + 2 < py:
                continue'''
assert old in s
s = s.replace(old, '''        for i in TB.get((int(px), int(py)), []):
            t = tracks[i]''')
open('cand.py', 'w', newline='').write(s)
