"""Round-2 south, strategy A: D9 (R128) and D10 (R129) added to the round-1 merged south plan.

Geometry (board mm, Top):
  R128 rot 270 (pad1 north) at (33.88, 6.83): pad1 SDRAM-D9 (33.88,7.13), pad2 D9 (33.88,6.53)
  R129 rot 0 (pad1 west) at (34.70, 6.98):   pad1 SDRAM-D10 (34.40,6.98), pad2 D10 (35.00,6.98)
  SDRAM-D9 : ball D2 -> C/D gap east lane x 33.88 -> R128 pad1
  SDRAM-D10: ball D1 -> straight south -> R129 pad1
  D9  (Dn) : R128 pad2 -> x 33.575 -> C/D gap west lane x 33.725 -> old D10 route (renamed D9)
  D10 (Dn) : R129 pad2 -> x 35.00 -> D/E gap west lane x 34.52 -> over D2 at y 9.38 -> old D9 route (renamed D10)
  D8       : D/E gap east lane x 34.68 (was 34.60/34.525)
  U1 end   : the two bundle tracks swap nets; tails re-done (D9 -> K3 under K2, D10 -> K2 from the north)
  LED1 / N$LD1A: R83 moved (see led.py), field route removed.
"""
import copy
from common import *

R128 = dict(ref='R128', bit=9, rot=270, cx=33.88, cy=6.83)
R129 = dict(ref='R129', bit=10, rot=0, cx=34.70, cy=6.98)
NEW = [R128, R129]
BALL = {9: 'D2', 10: 'D1'}


def pads_of(cx, cy, rot):
    d = {0: (-0.3, 0), 180: (0.3, 0), 90: (0, -0.3), 270: (0, 0.3)}[rot]
    return (r3(cx + d[0]), r3(cy + d[1])), (r3(cx - d[0]), r3(cy - d[1]))


def same_seg(t, a, b, net=None):
    s = {(round(t['x1'], 3), round(t['y1'], 3)), (round(t['x2'], 3), round(t['y2'], 3))}
    return s == {(round(a[0], 3), round(a[1], 3)), (round(b[0], 3), round(b[1], 3))} and (net is None or t['net'] == net)


def model_parts(r83=None):
    """merged model_parts + D1/D2 re-netted + R128/R129 pads (+ R83 moved if given)"""
    M = load(os.path.join(SR, 'merged', 'model_parts.json'))
    for p in M['pads']:
        if p['ref'] == 'U3' and p['pad'] in ('D2', 'D1'):
            b = 9 if p['pad'] == 'D2' else 10
            assert p['net'] == 'D%d' % b
            p['net'] = 'SDRAM-D%d' % b
    parts = []
    for q in NEW:
        p1, p2 = pads_of(q['cx'], q['cy'], q['rot'])
        b = q['bit']
        for pad, net, (x, y) in (('1', 'SDRAM-D%d' % b, p1), ('2', 'D%d' % b, p2)):
            M['pads'].append(dict(ref=q['ref'], pad=pad, net=net, x=x, y=y, shape='rect', w=0.3, h=0.3, layers=[T],
                                  drill=0.0, plated=False))
        parts.append(dict(ref=q['ref'], bit=b, rot=q['rot'], cx=q['cx'], cy=q['cy'], pad1=list(p1), pad2=list(p2),
                          net1='SDRAM-D%d' % b, net2='D%d' % b, side='Top', pattern='R0201', value='22R',
                          mpn='RC0201FR-0722RL'))
    if r83 is not None:
        for p in M['pads']:
            if p['ref'] in r83:
                q = r83[p['ref']][p['pad']]
                p['x'], p['y'], p['w'], p['h'] = q
    return M, parts


DEL = [  # (net, a, b) segments of the merged result that go
    ('D9', (33.725, 9.6), (34.15, 9.175)), ('D10', (33.725, 8.8), (34.15, 8.375)),
    ('D10', (28.8, 11.175), (28.7, 11.275)), ('D10', (28.7, 11.275), (28.675, 11.275)), ('D10', (28.675, 11.275), (28.475, 11.375)),
    ('D9', (29.025, 11.675), (28.275, 11.675)), ('D9', (28.275, 11.675), (28.15, 11.55)), ('D9', (28.15, 11.55), (27.975, 11.475)),
    ('D8', (34.525, 8.8), (34.6, 8.725)), ('D8', (34.6, 8.725), (34.6, 7.6)), ('D8', (34.6, 7.6), (35.45, 6.75)),
    ('D8', (35.45, 6.75), (35.45, 6.45)), ('D8', (34.525, 8.8), (34.525, 9.95)),
    ('LED1', (30.975, 6.85), (32.25, 8.125)), ('LED1', (32.25, 8.125), (32.25, 8.35)), ('LED1', (32.25, 8.35), (32.45, 8.55)),
    ('LED1', (32.45, 8.55), (33.55, 8.55)), ('LED1', (33.55, 8.55), (33.85, 8.25)), ('LED1', (33.85, 8.25), (33.85, 7.375)),
    ('LED1', (33.85, 7.375), (34.575, 6.65)),
    ('N$LD1A', (33.15, 5.025), (33.275, 5.95)),
    # off-45 jogs of the two re-netted bundle routes, straightened (they are re-emitted anyway)
    ('D10', (29.775, 10.775), (29.125, 11.075)),
    ('D9', (29.8, 10.95), (32.175, 10.95)), ('D9', (32.175, 10.95), (32.225, 10.925)), ('D9', (32.225, 10.925), (33.0, 10.15)),
    ('D9', (33.0, 10.15), (33.525, 10.15)), ('D9', (33.525, 10.15), (33.55, 10.125)), ('D9', (33.55, 10.125), (33.575, 10.125)),
    ('D9', (33.575, 10.125), (33.7, 10.0)), ('D9', (33.7, 10.0), (33.725, 9.95)), ('D9', (33.725, 9.6), (33.725, 9.95)),
    ('D10', (33.725, 8.8), (33.725, 9.15)), ('D10', (33.725, 9.15), (33.7, 9.2)), ('D10', (33.7, 9.2), (33.575, 9.325)),
    ('D10', (33.575, 9.325), (33.55, 9.325)), ('D10', (33.55, 9.325), (33.525, 9.35)), ('D10', (33.525, 9.35), (33.3, 9.35)),
]

ADD = (path('D9', [(33.725, 8.8), (33.725, 7.9), (33.575, 7.75), (33.575, 6.53), (33.88, 6.53)]) +
       path('SDRAM-D9', [(34.2, 9.03), (33.88, 8.71), (33.88, 7.13)]) +
       path('SDRAM-D10', [(34.2, 8.23), (34.2, 7.18), (34.40, 6.98)]) +
       path('D10', [(35.0, 6.98), (35.0, 7.25), (34.52, 7.73), (34.52, 9.30), (34.44, 9.38),
                    (33.945, 9.38), (33.725, 9.6)]) +
       path('D8', [(34.525, 9.95), (34.525, 9.605), (34.68, 9.45), (34.68, 7.98), (35.45, 7.21), (35.45, 6.45)]) +
       path('D9', [(28.8, 11.175), (28.155, 11.175), (27.9, 11.43)]) +
       path('D10', [(29.025, 11.675), (28.4, 11.675), (28.4, 11.43)]) +
       path('D9', [(29.775, 10.775), (29.425, 10.775), (29.125, 11.075)]) +
       path('D10', [(29.8, 10.95), (32.2, 10.95), (33.0, 10.15), (33.55, 10.15), (33.725, 9.975), (33.725, 9.6)]) +
       path('D9', [(33.725, 8.8), (33.725, 9.175), (33.55, 9.35), (33.3, 9.35)]))


def final(extra_del=(), extra_add=(), extra_vias=(), del_vias=()):
    """merged placed result with this job's edits -> final track/via set (pads from model_parts)"""
    F = apply(load(os.path.join(SR, 'merged', 'model_parts.json')), load(os.path.join(SR, 'merged', 'plan.json')))
    dels = list(DEL) + list(extra_del)
    used = [0] * len(dels)
    keep = []
    for t in F['tracks']:
        hit = False
        for i, (n, a, b) in enumerate(dels):
            if same_seg(t, a, b, n):
                used[i] += 1; hit = True; break
        if not hit:
            keep.append(t)
    miss = [dels[i] for i in range(len(dels)) if used[i] != 1]
    assert not miss, miss
    # net swap of the two bundle routes (old D10 route -> D9, old D9 route -> D10), Top only
    for t in keep:
        if t['net'] in ('D9', 'D10') and t['layer'] == T:
            t['net'] = 'D10' if t['net'] == 'D9' else 'D9'
    F['tracks'] = keep + [dict(t) for t in ADD] + [dict(t) for t in extra_add]
    dv = list(del_vias)
    F['vias'] = [v for v in F['vias'] if not any(v['net'] == n and abs(v['x'] - x) < 1e-3 and abs(v['y'] - y) < 1e-3 for n, x, y in dv)]
    F['vias'] += [dict(v, span=vspan(v)) for v in extra_vias]
    return F


if __name__ == '__main__':
    M, parts = model_parts()
    F = final()
    plan = diff_plan(M, F)
    save(plan, os.path.join(HERE, 'plan_s1.json'), 0)
    save(M, os.path.join(HERE, 'model_parts_s1.json'))
    print('plan s1: %d rm, %d rmv, %d tracks, %d vias' % (len(plan['remove']), len(plan['remove_vias']), len(plan['tracks']), len(plan['vias'])))
