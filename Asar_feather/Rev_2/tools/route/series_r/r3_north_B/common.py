"""Shared helpers for r3_north_B (approach B: command/address first)."""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, TOOLS)
import route_conn as C  # noqa: E402

STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
MERGED = os.path.join(HERE, '..', 'r2_merged', 'model_placed.json')
S1FIX = os.path.join(HERE, '..', 'r2_review', 'fix_cclk_dead_stack.json')
NORTH_BALLS = {'A8': 0, 'B9': 1, 'B8': 2, 'C9': 3, 'C8': 4, 'D9': 5, 'D8': 6, 'E9': 7}
SDRAM = set(['D%d' % i for i in range(16)] + ['SDRAM-D%d' % i for i in range(16)] + ['A%d' % i for i in range(13)] +
            ['BS0', 'BS1', 'CAS#', 'RAS#', 'WE#', 'CKE', 'LDQM', 'UDQM', 'SDRAM-CS#', 'SDRAM-CLK'])
INNER = ('L3-SIG', 'L4-SIG')
CLEAR = 0.077


def span(v):
    if 'span' in v:
        return v['span']
    return STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def width(net, layer):
    if net in SDRAM and (layer in INNER or layer == 'Bottom Layer'):
        return 0.1
    return 0.0762


def clearance(net, layer):
    if layer in INNER and net == 'SDRAM-CLK':
        return 0.20
    if layer in INNER and net in SDRAM:
        return 0.10
    return CLEAR


def clr(a, b, layer):
    return max(clearance(a, layer), clearance(b, layer))


def tkey(t, nd=4):
    a = (round(t['x1'], nd), round(t['y1'], nd))
    b = (round(t['x2'], nd), round(t['y2'], nd))
    return (t['net'], t['layer'], min(a, b), max(a, b))


def vkey(v, nd=4):
    s = span(v)
    return (v['net'], round(v['x'], nd), round(v['y'], nd), s[0], s[-1])


def load(p):
    return json.load(open(p))


def apply_plan(M, P):
    """model + plan -> new model dict (exact multiset remove)"""
    M = dict(M)
    rm = {}
    for t in P.get('remove', []):
        rm[tkey(t)] = rm.get(tkey(t), 0) + 1
    out = []
    for t in M['tracks']:
        k = tkey(t)
        if rm.get(k, 0):
            rm[k] -= 1
            continue
        out.append(t)
    assert not any(rm.values()), [k for k, n in rm.items() if n]
    M['tracks'] = out + [dict(net=t['net'], layer=t['layer'], w=t['w'], x1=t['x1'], y1=t['y1'], x2=t['x2'], y2=t['y2'])
                         for t in P.get('tracks', [])]
    rmv = {}
    for v in P.get('remove_vias', []):
        rmv[vkey(v)] = rmv.get(vkey(v), 0) + 1
    vo = []
    for v in M['vias']:
        k = vkey(v)
        if rmv.get(k, 0):
            rmv[k] -= 1
            continue
        vo.append(v)
    assert not any(rmv.values()), [k for k, n in rmv.items() if n]
    M['vias'] = vo + [dict(net=v['net'], x=v['x'], y=v['y'], size=v['size'], hole=v['hole'], span=span(v))
                      for v in P.get('vias', [])]
    return M


def pv(v):
    s = span(v)
    return {'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole'], 'from': s[0], 'to': s[-1]}


def seglen(t):
    return math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1'])
