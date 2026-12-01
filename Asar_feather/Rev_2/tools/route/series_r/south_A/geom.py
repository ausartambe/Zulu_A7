"""Shared geometry for the south_A series-R work (fixed-obstacle rules for a new 0201)."""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, TOOLS)
import body_check  # noqa
import route_conn as C  # noqa

RIPPABLE = {'BTN', 'LED1', 'FPGA-CCLK'} | {'D%d' % i for i in range(8, 16)} | {'SDRAM-D%d' % i for i in range(8, 16)}
PADW = 0.30
SILK = json.load(open(os.path.join(HERE, 'silk.json')))
COMPS = json.load(open(os.path.join(HERE, 'comps.json')))


def rbox(x, y, w, h):
    return (x - w / 2, y - h / 2, x + w / 2, y + h / 2)


def bgap(a, b):
    dx = max(a[0] - b[2], b[0] - a[2]); dy = max(a[1] - b[3], b[1] - a[3])
    if dx < 0 and dy < 0:
        return max(dx, dy)
    return math.hypot(max(dx, 0), max(dy, 0))


def pt_box(x, y, b):
    return math.hypot(max(b[0] - x, x - b[2], 0), max(b[1] - y, y - b[3], 0))


def seg_box(s, b, step=None):
    """exact distance from segment s=(x1,y1,x2,y2) to axis-aligned box b"""
    x1, y1, x2, y2 = s
    if pt_box(x1, y1, b) == 0 or pt_box(x2, y2, b) == 0:
        return 0.0
    edges = [(b[0], b[1], b[2], b[1]), (b[2], b[1], b[2], b[3]), (b[2], b[3], b[0], b[3]), (b[0], b[3], b[0], b[1])]
    return min(C.seg_seg(s, e) for e in edges)


def r_pads(cx, cy, rot):
    """pad1 / pad2 centres of an R0201 at centre cx,cy. rot 0: pad1 west; 180: pad1 east; 90: pad1 south; 270: pad1 north"""
    d = {0: (-0.3, 0), 180: (0.3, 0), 90: (0, -0.3), 270: (0, 0.3)}[rot]
    return (cx + d[0], cy + d[1]), (cx - d[0], cy - d[1])


def r_body(cx, cy, rot, L=0.60, W=0.30):
    return rbox(cx, cy, L, W) if rot in (0, 180) else rbox(cx, cy, W, L)


def silk_gap(b):
    g = 9
    for s in SILK:
        if bgap(s['box'], b) > 1: continue
        if s['kind'] == 'track':
            x1, y1, x2, y2, w = s['seg']
            g = min(g, seg_box((x1, y1, x2, y2), b) - w / 2)
        else:
            g = min(g, bgap(s['box'], b))
    return g
