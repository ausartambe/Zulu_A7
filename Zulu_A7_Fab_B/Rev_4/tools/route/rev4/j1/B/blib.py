"""planner B (re-pack) shared helpers: paths, the rip-up set, plan building.  Read-only on the project."""
import json
import math
import os
import sys

sys.dont_write_bytecode = True
ROOT = 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_4'
TOOLS = ROOT + '/tools'
J1DIR = TOOLS + '/route/rev4/j1'
BDIR = J1DIR + '/B'
CURRENT = TOOLS + '/route/rev4/jtag/final/gates/final3/result_model.json'
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
TOP, L3, L4, BOT = 'Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer'
PMOD = ['PMOD-%d' % k for k in (1, 2, 3, 4, 7, 8, 9, 10)]
TOL = 2e-3


def span(v):
    return v.get('span') or STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def same(a, b, tol=TOL):
    return abs(a[0] - b[0]) < tol and abs(a[1] - b[1]) < tol


def tmatch(t, net, layer, a, b):
    if t['net'] != net or t['layer'] != layer:
        return False
    p, q = (t['x1'], t['y1']), (t['x2'], t['y2'])
    return (same(p, a) and same(q, b)) or (same(p, b) and same(q, a))


# explicit rips (net, layer, a, b) / (net, x, y) -- every one must match exactly one base object
RIP_T = [
    # JA1 tail (L4 hop + through via to the old R26 site)
    ('JA1', L4, (59.1, 7.9), (59.5, 7.9)), ('JA1', L4, (59.5, 7.9), (61.35, 6.2)), ('JA1', BOT, (61.35, 6.2), (62.8501, 5.65)),
    # JA4 tail (Top -> through via at J1-5's -x spoke -> old R29)
    ('JA4', TOP, (61.7, 9.85), (62.45, 9.1)), ('JA4', BOT, (62.45, 9.1), (62.8501, 8.6999)),
    ('JA4', BOT, (62.8501, 8.49), (62.8501, 8.6999)),
    # JA9 tail (Bottom diagonal to old R32)
    ('JA9', BOT, (61.62, 9.5), (63.45, 11.33)),
    # TDI: old R90 loop (two through vias next to J1's inner column)
    ('TDI', BOT, (62.85, 15.35), (62.8501, 14.17)), ('TDI', BOT, (62.8501, 12.8001), (62.8501, 14.17)),
    ('TDI', BOT, (62.75, 12.7), (62.8501, 12.8001)), ('TDI', L3, (60.8, 17.4), (62.85, 15.35)),
    ('TDI', L4, (61.76, 11.71), (62.75, 12.7)),
    # TDO: L3 detour to the old JP4-2 site, through J1-6 on L3
    ('TDO', L3, (55.35, 2.6), (63.18, 2.6)), ('TDO', L3, (63.18, 2.6), (64.3, 3.72)), ('TDO', L3, (61.7, 8.8), (64.3, 3.72)),
    # UART_FT_CTS#: Bottom tail to old R93
    ('UART_FT_CTS#', BOT, (61.1, 17.35), (62.5101, 17.35)), ('UART_FT_CTS#', BOT, (62.5101, 17.35), (62.8501, 17.01)),
    # VCC3V3: old R90-2 / R93-2 straps to their through vias (inside J1's new pads)
    ('VCC3V3', BOT, (63.44, 16.58), (63.45, 17.01)), ('VCC3V3', BOT, (63.44, 13.74), (63.45, 14.17)),
]
RIP_V = [
    ('JA1', 59.1, 7.9), ('JA1', 61.35, 6.2), ('JA4', 62.45, 9.1),
    ('TDI', 62.85, 15.35), ('TDI', 62.75, 12.7),
    ('VCC3V3', 63.44, 16.58), ('VCC3V3', 63.44, 13.74),
]


def rip_set(M, extra_t=(), extra_v=(), skip_t=(), skip_v=()):
    """(tracks, vias) of M to remove: every PMOD-n object + the explicit tails"""
    rt, rv = [], []
    for t in M['tracks']:
        if t['net'] in PMOD and not any(tmatch(t, s[0], s[1], s[2], s[3]) for s in skip_t):
            rt.append(t)
    for v in M['vias']:
        if v['net'] in PMOD and not any(v['net'] == s[0] and same((v['x'], v['y']), (s[1], s[2])) for s in skip_v):
            rv.append(v)
    for net, layer, a, b in list(RIP_T) + list(extra_t):
        if (net, layer, a, b) in skip_t:
            continue
        hit = [t for t in M['tracks'] if tmatch(t, net, layer, a, b)]
        assert len(hit) == 1, ('rip track', net, layer, a, b, len(hit))
        if hit[0] not in rt:
            rt.append(hit[0])
    for net, x, y in list(RIP_V) + list(extra_v):
        if (net, x, y) in skip_v:
            continue
        hit = [v for v in M['vias'] if v['net'] == net and same((v['x'], v['y']), (x, y))]
        assert hit, ('rip via', net, x, y)
        for v in hit:
            if v not in rv:
                rv.append(v)
    return rt, rv


def without(M, rt, rv):
    ids_t = set(id(t) for t in rt)
    ids_v = set(id(v) for v in rv)
    N = dict(M)
    N['tracks'] = [t for t in M['tracks'] if id(t) not in ids_t]
    N['vias'] = [v for v in M['vias'] if id(v) not in ids_v]
    return N


def load(p):
    M = json.load(open(p))
    for v in M['vias']:
        v['span'] = span(v)
    return M


def routed_model(place, cfgp, routesp):
    """base_moved (place) - rip + manual + routes: for plotting / checks"""
    cfg = json.load(open(cfgp))
    M = load(BDIR + '/' + place + '/base_moved.json')
    tup = lambda L: [(a[0], a[1], tuple(a[2]), tuple(a[3])) for a in L]
    rt, rv = rip_set(M, extra_t=tup(cfg.get('extra_rip_t', [])), extra_v=[tuple(v) for v in cfg.get('extra_rip_v', [])],
                     skip_t=tup(cfg.get('skip_rip_t', [])), skip_v=[tuple(v) for v in cfg.get('skip_rip_v', [])])
    return M, rt, rv
