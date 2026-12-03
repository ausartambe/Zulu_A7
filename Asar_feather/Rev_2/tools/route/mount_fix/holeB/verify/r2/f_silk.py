"""Check 4 (silk), own code. Overlay primitives decoded from each PcbDoc; the plan's silk ops applied (free 'X1' text
moved; U10's footprint primitives turned with U10; C168 / C161 footprint overlay moved with them).
  - silk.json 'old' geometry matches the decoded record exactly
  - silk-to-silk >= 0.254 (texts as Altium text BOXES: board_pictures ink box model, stroke included)
  - silk-to-exposed copper (pad copper; Rules6 CLEARANCETOEXPOSEDCOPPER) >= 0.254, and to the mask opening
  - silk on the board (outline incl. the r 2.54 corner)
  - every pre-existing overlay primitive vs the moved pads (no silk under a moved pad's opening)
  - what overlay is left at the old sites (orphans)
"""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
import math
import sys

import pcb
from g import REV, S, dist, jl, rect_pts

HERE = _ASAR + 'Rev_2/tools/route/mount_fix/holeB/verify/r2'
rev = int(sys.argv[1]) if len(sys.argv) > 1 else 2
R = REV[rev]
d = pcb.load(R['pcb'])
C = pcb.comps(d)
N = pcb.nets(d)
parts = jl(R['d'] + '/parts.json')
silk = jl(R['d'] + '/silk.json')
A = jl('%s/placed_rev%d.json' % (HERE, rev))
moved = {p['ref']: p for p in parts}
print('=' * 20, 'Rev', rev)

ADV, INK = {'1': 5 / 6, 'I': 5 / 6}, {'1': 1 / 3, 'I': 1 / 3}


def ink_box(t):
    h, e, x, y = t['h'], t['stroke'] / 2, t['x'], t['y']
    s = t['text']
    w = (sum(ADV.get(c, 1.0) for c in s[:-1]) + INK.get(s[-1], 2 / 3)) * h
    r = round(t['rot']) % 360
    return {0: [x - e, x + w + e, y - e, y + h + e], 90: [x - h - e, x + e, y - e, y + w + e],
            180: [x - w - e, x + e, y - h - e, y + e], 270: [x - e, x + h + e, y - w - e, y + e]}[r]


def xf(ref, x, y):
    """footprint point of a moved part: old -> new frame."""
    p = moved[ref]
    ox, oy = p['origin_from']
    nx, ny = p['origin_to']
    a = math.radians(p['to']['rot'] - p['from']['rot'])
    dx, dy = x - ox, y - oy
    return nx + dx * math.cos(a) - dy * math.sin(a), ny + dx * math.sin(a) + dy * math.cos(a)


objs = []  # (side, shape, desc, owner, after?)
for t in pcb.tracks(d, C, N):
    if t['L'] in (33, 34):
        objs.append(dict(side=t['L'], kind='track', o=t, owner=t['owner'],
                         pts=[(t['x1'], t['y1']), (t['x2'], t['y2'])], r=t['w'] / 2,
                         desc='track %s (%.3f,%.3f)-(%.3f,%.3f) w%.3f' % (t['owner'] or 'free', t['x1'], t['y1'], t['x2'], t['y2'], t['w'])))
for a in pcb.arcs(d, C, N):
    if a['L'] in (33, 34):
        full = abs((a['a1'] - a['a0']) % 360) < 1e-6 or abs(abs(a['a1'] - a['a0']) - 360) < 1e-6
        objs.append(dict(side=a['L'], kind='arc', o=a, owner=a['owner'], pts=[(a['x'], a['y'])], r=a['r'] + a['w'] / 2, full=full,
                         desc='arc %s (%.3f,%.3f) r%.3f w%.3f %s' % (a['owner'] or 'free', a['x'], a['y'], a['r'], a['w'], 'full' if full else '%.0f-%.0f' % (a['a0'], a['a1']))))
for t in pcb.texts(d, C):
    if t['L'] in (33, 34) and t['shown'] and t['text'].strip():
        b = ink_box(t)
        objs.append(dict(side=t['L'], kind='text', o=t, owner=t['owner'], pts=[(b[0], b[2]), (b[1], b[2]), (b[1], b[3]), (b[0], b[3])], r=0.0,
                         desc='text %r %s (%.3f,%.3f) h%.2f rot%.0f' % (t['text'], t['owner'] or 'free', t['x'], t['y'], t['h'], t['rot'])))
for f in pcb.fills(d, C, N):
    if f['L'] in (33, 34):
        objs.append(dict(side=f['L'], kind='fill', o=f, owner=f['owner'], pts=[(f['x1'], f['y1']), (f['x2'], f['y1']), (f['x2'], f['y2']), (f['x1'], f['y2'])], r=0.0,
                         desc='fill %s' % f['owner']))
print('overlay primitives (printing):', len(objs))

# ---- verify silk.json 'old' records and apply
for op in silk:
    if op['op'] == 'move':
        o = op['old']
        hits = [x for x in objs if x['kind'] == 'text' and x['o']['text'] == o['text'] and abs(x['o']['x'] - o['x']) < 1e-3 and abs(x['o']['y'] - o['y']) < 1e-3]
        print('silk op move %r: matches %d record(s); decoded h %.4f stroke %.4f rot %.1f owner %s (silk.json h %s stroke %s)' % (
            o['text'], len(hits), hits[0]['o']['h'], hits[0]['o']['stroke'], hits[0]['o']['rot'], hits[0]['owner'], o['h'], o['stroke']) if hits else 'NO MATCH %s' % o)
        for x in hits:
            t = dict(x['o'])
            t['x'], t['y'] = op['new']['x'], op['new']['y']
            b = ink_box(t)
            x['pts'] = [(b[0], b[2]), (b[1], b[2]), (b[1], b[3]), (b[0], b[3])]
            x['desc'] = 'MOVED ' + x['desc'] + ' -> (%.3f,%.3f) box %s' % (t['x'], t['y'], [round(v, 3) for v in b])
            x['moved'] = True
    elif op['op'] == 'follows_part':
        o = op['old']
        hits = [x for x in objs if x['kind'] == 'track' and x['owner'] == op['owner'] and abs(x['o']['x1'] - o['x1']) + abs(x['o']['y1'] - o['y1']) + abs(x['o']['x2'] - o['x2']) + abs(x['o']['y2'] - o['y2']) < 1e-3]
        print('silk op follows_part %s: matches %d' % (op['owner'], len(hits)))
for x in objs:
    if x['owner'] in moved and not x.get('moved'):
        x['pts'] = [xf(x['owner'], *p) for p in x['pts']]
        x['desc'] = 'MOVED(part) ' + x['desc'] + ' -> ' + str([(round(a, 3), round(b, 3)) for a, b in x['pts']])
        x['moved'] = True
        if x['kind'] == 'text' and (round(moved[x['owner']]['to']['rot'] - moved[x['owner']]['from']['rot']) % 180):
            pass
footprint_owned_moved = [x['desc'] for x in objs if x.get('moved') and x['owner'] in moved]
print('printing overlay owned by moved parts:', footprint_owned_moved)
for x in objs:
    x['shape'] = S(x['pts'], x['r'])

# ---- pads: exposed copper and openings, after
EXP = {'R130': 0.035, 'R133': 0.035, 'C3': 0.02, 'U2': 0.035, 'U1': 0.0, 'X3': 0.04}
padsh = []
for p in A['pads']:
    for side, L in ((33, 'Top Layer'), (34, 'Bottom Layer')):
        if L in (p['layers'] or []) or (p['drill'] and not p['layers']):
            if p['ref'] == 'X2' and not p['pad']:
                continue
            if p['shape'] == 'circle':
                cu = S([(p['x'], p['y'])], p['w'] / 2)
                op = S([(p['x'], p['y'])], p['w'] / 2 + EXP.get(p['ref'], 0.05))
            else:
                cu = S(rect_pts(p['x'], p['y'], p['w'], p['h']), 0)
                op = S(rect_pts(p['x'], p['y'], p['w'], p['h'], EXP.get(p['ref'], 0.05)), 0)
            padsh.append((side, p, cu, op))
# NPTH openings (the hole itself)
for p in A['pads']:
    if p['ref'] == 'X2' and not p['pad']:
        for side in (33, 34):
            padsh.append((side, p, S([(p['x'], p['y'])], p['w'] / 2), S([(p['x'], p['y'])], p['w'] / 2)))


def board_in(x, y):
    for hx, hy in ((2.54, 2.54), (2.54, 20.32), (48.26, 2.54), (48.26, 20.32)):
        if (x < 2.54 or x > 48.26) and (y < 2.54 or y > 20.32) and abs(x - hx) < 2.6 and abs(y - hy) < 2.6:
            return 2.54 - math.hypot(x - hx, y - hy)
    return min(x, 50.8 - x, y, 22.86 - y)


print('\n== silk checks for moved / part-moved primitives')
for x in objs:
    if not x.get('moved'):
        continue
    sh = x['shape']
    rows = []
    for y in objs:
        if y is x or y['side'] != x['side']:
            continue
        if y['owner'] and y['owner'] == x['owner']:
            continue
        dd = dist(sh, y['shape'])
        if y['kind'] == 'arc' and not y.get('full'):
            pass
        if dd < 0.6:
            rows.append(('silk', round(dd, 4), y['desc'], 'FAIL' if dd < 0.254 - 1e-6 else ''))
    for side, p, cu, op in padsh:
        if side != x['side']:
            continue
        dc, do = dist(sh, cu), dist(sh, op)
        if dc < 0.6:
            rows.append(('pad', round(dc, 4), 'to opening %.4f' % do, '%s-%s %s' % (p['ref'], p['pad'], p['net']), 'FAIL' if dc < 0.254 - 1e-6 else ''))
    edge = min(board_in(*pt) for pt in x['pts']) - x['r']
    print(' %s\n    board-edge %.4f' % (x['desc'], edge))
    for r in sorted(rows, key=lambda r: r[1]):
        print('    ', r)

print('\n== every existing overlay primitive vs the MOVED pads (exposed copper >= 0.254)')
mv = [(s, p, cu, op) for s, p, cu, op in padsh if p['ref'] in moved]
bad = []
for x in objs:
    for side, p, cu, op in mv:
        if side != x['side'] or x['owner'] == p['ref']:
            continue
        dc = dist(x['shape'], cu)
        if dc < 0.4:
            bad.append((round(dc, 4), round(dist(x['shape'], op), 4), '%s-%s' % (p['ref'], p['pad']), x['desc'], 'FAIL' if dc < 0.254 - 1e-6 else ''))
for b in sorted(bad):
    print('   ', b)

print('\n== overlay left at / near the old sites (U10 old 4.3..6.6 x 16.9..21.0 Top; C168/C161 old 2.5..5.7 x 16.4..19.0 Bottom)')
for x in objs:
    xs = [p[0] for p in x['o'].get('pts', [])] if False else None
    o = x['o']
    if x['kind'] == 'track':
        cx, cy = (o['x1'] + o['x2']) / 2, (o['y1'] + o['y2']) / 2
    elif x['kind'] in ('arc', 'text'):
        cx, cy = o['x'], o['y']
    else:
        cx, cy = (o['x1'] + o['x2']) / 2, (o['y1'] + o['y2']) / 2
    if x['side'] == 33 and 4.0 <= cx <= 6.8 and 16.7 <= cy <= 21.2:
        print('   Top   ', x['desc'])
    if x['side'] == 34 and 2.3 <= cx <= 5.9 and 16.2 <= cy <= 19.2:
        print('   Bottom', x['desc'])
print('\n== all printing overlay within 4 mm of the new U10 / C168 / C161 sites')
for x in objs:
    o = x['o']
    cx, cy = x['shape'].bb[0], x['shape'].bb[1]
    if 0 <= x['shape'].bb[0] <= 8.5 and 12.0 <= x['shape'].bb[1] <= 22.9:
        print('   %s %s' % ('Top' if x['side'] == 33 else 'Bot', x['desc']))
# hidden designator / comment records of the moved parts
for t in pcb.texts(d, C):
    if t['owner'] in moved and t['L'] in (33, 34):
        print('   hidden-check', t['owner'], t['text'], 'shown' if t['shown'] else 'hidden')
for c in C:
    if c['SOURCEDESIGNATOR'] in moved:
        print('   comp', c['SOURCEDESIGNATOR'], 'NAMEON', c.get('NAMEON'), 'COMMENTON', c.get('COMMENTON'))
