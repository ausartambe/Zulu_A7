"""Shared geometry / board helpers for r2_north_B (read-only on everything outside this directory)."""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SR = os.path.normpath(os.path.join(HERE, '..'))
TOOLS = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, TOOLS)
import route_conn as C  # noqa: E402
import body_check as BC  # noqa: E402

STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
NORTH_BITS = list(range(8))
BALL = {0: 'A8', 1: 'B9', 2: 'B8', 3: 'C9', 4: 'C8', 5: 'D9', 6: 'D8', 7: 'E9'}
SOUTH_BALL = {8: 'E1', 9: 'D2', 10: 'D1', 11: 'C2', 12: 'C1', 13: 'B2', 14: 'B1', 15: 'A2'}
BOX = (0.66, 0.36)
OFF = {0: ((-0.3, 0), (0.3, 0)), 90: ((0, -0.3), (0, 0.3)), 180: ((0.3, 0), (-0.3, 0)), 270: ((0, 0.3), (0, -0.3))}


def load_north_model():
    """model_renet with only the 8 north balls re-netted SDRAM-Dn (south balls back on Dn)"""
    M = json.load(open(os.path.join(SR, 'model_renet.json')))
    south = {b: n for n, b in SOUTH_BALL.items()}
    for p in M['pads']:
        if p['ref'] == 'U3' and p['pad'] in south:
            p['net'] = 'D%d' % south[p['pad']]
    return M


def silk_trimmed():
    """south_A silk.json with U3's north segment deleted (the trim used by this design)"""
    S = json.load(open(os.path.join(SR, 'south_A', 'silk.json')))
    out = []
    for s in S:
        if s['kind'] == 'track':
            x1, y1, x2, y2, w = s['seg']
            if abs(y1 - 15.58) < 0.01 and abs(y2 - 15.58) < 0.01 and min(x1, x2) < 31 and max(x1, x2) > 33.8:
                continue
        out.append(s)
    return out


def part_pads(ref, bit, rot, x, y):
    (a, b), (c, d) = OFF[rot]
    return [dict(ref=ref, pad='1', net='SDRAM-D%d' % bit, x=round(x + a, 4), y=round(y + b, 4), shape='rect',
                 w=0.3, h=0.3, layers=['Top Layer'], drill=0.0, plated=False),
            dict(ref=ref, pad='2', net='D%d' % bit, x=round(x + c, 4), y=round(y + d, 4), shape='rect',
                 w=0.3, h=0.3, layers=['Top Layer'], drill=0.0, plated=False)]


def rgap(a, b):
    return math.hypot(max(a[0] - b[2], b[0] - a[2], 0), max(a[1] - b[3], b[1] - a[3], 0))


def pad_rect(p):
    return (p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2)


def box(rot, x, y):
    L, W = BOX if rot % 180 == 0 else BOX[::-1]
    return (x - L / 2, y - W / 2, x + L / 2, y + W / 2)


def top_bodies(M):
    D = json.load(open(BC.COMPS))
    return BC.build(M, D)['Top']


def seg_of(t):
    return (t['x1'], t['y1'], t['x2'], t['y2'])


def plan_apply(M, P):
    """model + plan (exact key matching like emit_copper), returns new model and unmatched counts"""
    def kt(t):
        return (t['net'], t['layer'], frozenset({(round(t['x1'], 4), round(t['y1'], 4)), (round(t['x2'], 4), round(t['y2'], 4))}))
    rm = {}
    for t in P.get('remove', []):
        rm[kt(t)] = rm.get(kt(t), 0) + 1
    tracks, n = [], 0
    for t in M['tracks']:
        k = kt(t)
        if rm.get(k, 0) > 0:
            rm[k] -= 1
            n += 1
            continue
        tracks.append(t)
    rv = {}
    for v in P.get('remove_vias', []):
        k = (v['net'], round(v['x'], 4), round(v['y'], 4), v.get('from', v.get('span', [None])[0]), v.get('to', (v.get('span') or [None])[-1]))
        rv[k] = rv.get(k, 0) + 1
    vias, nv = [], 0
    for v in M['vias']:
        k = (v['net'], round(v['x'], 4), round(v['y'], 4), v['span'][0], v['span'][-1])
        if rv.get(k, 0) > 0:
            rv[k] -= 1
            nv += 1
            continue
        vias.append(v)
    for t in P.get('tracks', []):
        tracks.append(dict(net=t['net'], layer=t['layer'], w=t['w'], x1=t['x1'], y1=t['y1'], x2=t['x2'], y2=t['y2']))
    for v in P.get('vias', []):
        sp = STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]
        vias.append(dict(net=v['net'], x=v['x'], y=v['y'], size=v['size'], hole=v['hole'], span=sp))
    N = dict(M)
    N['tracks'] = tracks
    N['vias'] = vias
    return N, sum(rm.values()), sum(rv.values())
