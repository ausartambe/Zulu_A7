"""Put back the seeded (taken-out) collateral copper that still fits: every seed track / via that keeps the router
rules (route_check geometry, --clear 0.077, SDRAM 0.10 on L3/L4) against all other-net copper of the current model,
and whose via holes keep 0.24 to every via sharing a layer, is restored.  The rest stays out for the router.

    python restore.py <model_in> <seed.json> <model_out> <restored_plan.json>
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', '..', '..')))
import route_conn as C  # noqa: E402
import router as R  # noqa: E402

R.CLEAR = 0.077
STACK = R.STACK


def span(v):
    return v.get('span') or STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def clr(a, b, L):
    return max(R.clearance(a, L), R.clearance(b or '', L))


def ok_track(M, t):
    s = (t['x1'], t['y1'], t['x2'], t['y2'])
    r = t['w'] / 2
    for p in M['pads']:
        ls = p['layers'] or (STACK if p['drill'] > 0 else [])
        if t['layer'] in ls and p['net'] != t['net'] and C.pad_seg(p, s) - r < clr(t['net'], p['net'], t['layer']) - 1e-4:
            return False
    for o in M['tracks']:
        if o['layer'] == t['layer'] and o['net'] != t['net']:
            if C.seg_seg(s, (o['x1'], o['y1'], o['x2'], o['y2'])) - r - o['w'] / 2 < clr(t['net'], o['net'], t['layer']) - 1e-4:
                return False
    for v in M['vias']:
        if t['layer'] in v['span'] and v['net'] != t['net']:
            if C.seg_dist(*s, v['x'], v['y']) - r - v['size'] / 2 < clr(t['net'], v['net'], t['layer']) - 1e-4:
                return False
    return True


def ok_via(M, v):
    sp = span(v)
    for L in sp:
        for p in M['pads']:
            ls = p['layers'] or (STACK if p['drill'] > 0 else [])
            if L in ls and p['net'] != v['net'] and C.pad_point(p, v['x'], v['y']) - v['size'] / 2 < clr(v['net'], p['net'], L) - 1e-4:
                return False
        for o in M['tracks']:
            if o['layer'] == L and o['net'] != v['net']:
                if C.seg_dist(o['x1'], o['y1'], o['x2'], o['y2'], v['x'], v['y']) - v['size'] / 2 - o['w'] / 2 < clr(v['net'], o['net'], L) - 1e-4:
                    return False
        for o in M['vias']:
            if L in o['span']:
                d = math.hypot(o['x'] - v['x'], o['y'] - v['y'])
                if o['net'] != v['net'] and d - v['size'] / 2 - o['size'] / 2 < clr(v['net'], o['net'], L) - 1e-4:
                    return False
                if d > 1e-6 and d - v['hole'] / 2 - o['hole'] / 2 < 0.24 - 1e-4:
                    return False
    return True


def main():
    M = json.load(open(sys.argv[1]))
    S = json.load(open(sys.argv[2]))
    back_t, back_v = [], []
    for v in S['vias']:
        if ok_via(M, v):
            back_v.append(v)
    for v in back_v:
        M['vias'].append({'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole'], 'span': span(v)})
    for t in S['tracks']:
        if ok_track(M, t):
            back_t.append(t)
            M['tracks'].append(t)
    json.dump(M, open(sys.argv[3], 'w'))
    json.dump({'tracks': back_t, 'vias': back_v}, open(sys.argv[4], 'w'), indent=0)
    print('restored %d of %d tracks, %d of %d vias' % (len(back_t), len(S['tracks']), len(back_v), len(S['vias'])))


if __name__ == '__main__':
    main()
