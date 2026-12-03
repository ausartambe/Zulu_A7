# Rev 1 copy of the round-1 verifier script (holeB/verify/v7_silk.py), paths re-pointed to the Rev 1 board / model
# and to holeB/rev1/; logic unchanged. Generated 2026-12-02.
"""Verifier step 4: silk legality of the moved 'X1' legend and U10's pin-1 tick (after the move), against every Top
pad opening / exposed copper (Silk To Solder Mask 0.254), every other printing Top Overlay object (Silk To Silk 0.254,
texts as ink boxes), the board outline and Top bodies; plus what is left at the old sites."""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
from vlib import *
sys.path.insert(0, _ASAR + 'Rev_2/tools')
from board_pictures import ink_width
d = load(PCB); C = comps(d)
cref = {i: c['SOURCEDESIGNATOR'] for i, c in enumerate(C)}
parts = json.load(open(_ASAR + 'Rev_2/tools/route/mount_fix/holeB/rev1/parts.json'))
mv = {P['ref']: P for P in parts}
silk = json.load(open(_ASAR + 'Rev_2/tools/route/mount_fix/holeB/rev1/silk.json'))
# --- overlay primitives on Top (layer 33)
prims = []   # (kind, owner, shape, desc)
for r in records(d, 'Tracks6/Data'):
    s = r[1][0]
    if s[0] != 33: continue
    comp = struct.unpack_from('<H', s, 7)[0]
    x1, y1, x2, y2, w = [v * U for v in struct.unpack_from('<5i', s, 13)]
    own = cref.get(comp)
    if own in mv:
        a, b_ = xform_pt((x1, y1), mv[own]), xform_pt((x2, y2), mv[own])
        x1, y1, x2, y2 = a[0], a[1], b_[0], b_[1]
    prims.append(('track', own, Cap(x1, y1, x2, y2, w / 2), 'silk track %s (%.3f,%.3f)-(%.3f,%.3f) w%.3f' % (own, x1, y1, x2, y2, w)))
for r in records(d, 'Arcs6/Data'):
    s = r[1][0]
    if s[0] != 33: continue
    comp = struct.unpack_from('<H', s, 7)[0]
    x, y, rr = [v * U for v in struct.unpack_from('<3i', s, 13)]
    w = struct.unpack_from('<i', s, 41)[0] * U
    own = cref.get(comp)
    prims.append(('arc', own, Cap(x, y, x, y, rr + w / 2), 'silk arc %s c(%.3f,%.3f) r%.3f w%.3f (as disc)' % (own, x, y, rr, w)))
for r in records(d, 'Texts6/Data'):
    s, t = r[1][0], r[1][1]
    if s[0] != 33: continue
    comp = struct.unpack_from('<H', s, 7)[0]
    txt = t[1:1 + t[0]].decode('latin-1') if t else ''
    if comp != 0xFFFF:
        c = C[comp]
        if c.get('NAMEON' if s[41] == 1 else 'COMMENTON') != 'TRUE': continue
    x, y, h = [v * U for v in struct.unpack_from('<3i', s, 13)]
    rot = round(struct.unpack_from('<d', s, 27)[0]) % 360
    stroke = struct.unpack_from('<i', s, 36)[0] * U
    own = cref.get(comp) if comp != 0xFFFF else None
    if own is None and txt == 'X1':
        new = [o for o in silk if o.get('kind') == 'text' and o.get('op') == 'move' and o['old']['text'] == 'X1'][0]
        assert abs(new['old']['x'] - x) < 1e-3 and abs(new['old']['y'] - y) < 1e-3, (x, y)
        print('X1 legend decoded: (%.4f,%.4f) h%.3f stroke %.4f rot %d; silk.json old (%.3f,%.3f) h%.3f stroke %.3f' % (
            x, y, h, stroke, rot, new['old']['x'], new['old']['y'], new['old']['h'], new['old']['stroke']))
        x, y = new['new']['x'], new['new']['y']
        tag = 'MOVED'
    else:
        tag = ''
    w = ink_width(txt, h); e = stroke / 2
    box = {0: [x - e, x + w + e, y - e, y + h + e], 90: [x - h - e, x + e, y - e, y + w + e],
           180: [x - w - e, x + e, y - h - e, y + e], 270: [x - e, x + h + e, y - w - e, y + e]}[rot]
    poly = Poly([[(box[0], box[2]), (box[1], box[2]), (box[1], box[3]), (box[0], box[3])]])
    prims.append(('text', own, poly, 'text %r %s box (%.3f,%.3f)-(%.3f,%.3f) %s' % (txt, own, box[0], box[2], box[1], box[3], tag)))
b = load_after(True)
toppads = [o for o in b['objs'] if o.kind == 'pad' and o.layer == 1]
# mask opening = sharp rect grown by e (all Top pads near here use the 0.05 default; checked in v4)
def grown(o, e):
    if isinstance(o, Cap):
        return Cap(o.a[0], o.a[1], o.b[0], o.b[1], o.r + e)
    xs = [p[0] for p in o.rings[0]]; ys = [p[1] for p in o.rings[0]]
    return Poly([[(min(xs) - e, min(ys) - e), (max(xs) + e, min(ys) - e), (max(xs) + e, max(ys) + e), (min(xs) - e, max(ys) + e)]])
targets = [p for p in prims if ('MOVED' in p[3]) or (p[1] == 'U10')]
print('\nchecked silk:', [t[3] for t in targets])
for kind, own, S, desc in targets:
    print('\n', desc)
    rows = []
    for o in toppads:
        if S.bb[0] > o.bb[2] + 1.5 or S.bb[2] < o.bb[0] - 1.5 or S.bb[1] > o.bb[3] + 1.5 or S.bb[3] < o.bb[1] - 1.5: continue
        rows.append((round(dist(S, o, R=2), 4), round(dist(S, grown(o, 0.05), R=2), 4), o.desc))
    rows.sort()
    for r in rows[:4]: print('   to pad copper %.4f / mask opening %.4f  %s%s' % (r[0], r[1], r[2], '  FAIL' if min(r[0], r[1]) < 0.254 - 1e-4 else ''))
    rows = []
    for k2, own2, S2, desc2 in prims:
        if desc2 == desc: continue
        if own2 == own and own is not None: continue
        dd = dist(S, S2, R=3)
        if dd < 1.5: rows.append((round(dd, 4), desc2))
    for r in sorted(rows)[:4]: print('   to silk %.4f  %s%s' % (r[0], r[1], '  FAIL' if r[0] < 0.254 - 1e-4 else ''))
    xs = [S.bb[0], S.bb[2]]; ys = [S.bb[1], S.bb[3]]
    print('   bbox (%.3f,%.3f)-(%.3f,%.3f): west edge %.3f, top edge %.3f' % (S.bb[0], S.bb[1], S.bb[2], S.bb[3], S.bb[0], 22.86 - S.bb[3]))
    # vias under the silk (fine if tented)
    vv = [o.desc for o in b['objs'] if o.kind == 'via' and o.layer == 1 and dist(S, o, R=1) < 0]
    print('   vias under it:', vv)
# bodies on Top: U10 (after), X1 (body_mech)
U10b = [2.1, 15.7, 5.1, 17.7]; X1b = [-0.7, 7.68, 4.35, 15.18]; X1bt = [-0.7, 7.58, 4.65, 15.28]
for kind, own, S, desc in targets:
    for nm, bx in (('U10 body', U10b), ('X1 body', X1b), ('X1 body max', X1bt)):
        P = Poly([[(bx[0], bx[1]), (bx[2], bx[1]), (bx[2], bx[3]), (bx[0], bx[3])]])
        print('   %s to %s: %.4f' % (desc[:40], nm, dist(S, P, R=3)))
# tick next to pin 1?
tick = [t for t in targets if t[1] == 'U10'][0][2]
for q in b['pads']:
    if q['ref'] == 'U10':
        print('   tick to U10-%s centre %.3f' % (q['pad'], math.hypot((tick.a[0] + tick.b[0]) / 2 - q['x'], (tick.a[1] + tick.b[1]) / 2 - q['y'])))
