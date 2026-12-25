"""Asar Feather Rev 2, 2026-12-01: draw R119-R134 inline on U3's DQ pins (sheet asar_a7_3), as on Fab B / no-PMOD.

WHY.  tools/dq_series_r_sch.py (2026-11-28) drew the 16 SDRAM DQ series resistors as a separate grid at x 990..1330,
joined to U3 only by SDRAM-Dn net labels -- and outside the sheet's frame (x 1020) and the sheet itself (x 1063), so
the 2026-12-01 Smart PDF printed them off the sheet. Owner, 2026-12-01: "connect the resistors to U3, like you did on
fab b and no pmod" (Zulu_A7_no_pmod/Rev_2/tools/sheet3_u3_layout.py, whose U3 box this sheet already shares).

WHAT (drawing only; verify() proves the sheet's nets are identical before and after).
- Right edge of U3 (pin hot ends at x 895): each DQ pin is WIRED to pin 1 of its resistor, centred at x R_CX 975
  (pin 1 at 965, pin 2 at 985); the SDRAM-Dn label rides that wire at x 901; pin 2 carries a 10-unit stub and the Dn
  label (U1 side, XDC name) at x 995. LDQM / UDQM are wired out to their labels at x 995 so the column lines up.
- The resistors are translated only (no rotation); each one's "22" comment is hidden (at 20-unit pitch it ran into
  the next row) and its designator moves 4 units left, clear of the Dn label -- both as on no-PMOD. A 3-line caption
  under the C3-C9 note gives the value, the MPN, the pin-1 rule and the SI pointer.
- Deleted: the old 10-unit DQ / LDQM / UDQM stubs and their labels, the grid's 32 wires and 32 labels, and the grid's
  2-line caption. Nothing else on the sheet moves; the frame and sheet size are unchanged (rightmost ink x ~1013).

Input: the sheet as dq_series_r_sch.py left it (MD5 8434dd87, kept as backups/asar_a7_3.SchDoc.pre-inline-r).

    python tools/dq_series_r_inline.py                 (reads the backup, writes Asar_feather.PrjPcb/asar_a7_3.SchDoc)
"""
import hashlib
import math
import os
import random
import shutil
import string
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from schdoc import delete, field, join, owner, read_stream, set_field, split, write_stream  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHEET = os.path.join(ROOT, 'Asar_feather.PrjPcb', 'asar_a7_3.SchDoc')
SRC = os.path.join(ROOT, 'backups', 'asar_a7_3.SchDoc.pre-inline-r')
SRC_MD5 = '8434dd87359be4439ab19c48c2ac6a52'
XR, PIN_L = 875, 20                         # U3 box right edge; pin hot ends at XR + PIN_L = 895
R_CX = XR + PIN_L + 80                      # resistor centre 975: pin 1 at 965, pin 2 at 985
LABEL_X = R_CX + 20                         # Dn / LDQM / UDQM labels
DQ_Y = {0: 990, 1: 970, 2: 950, 3: 930, 4: 910, 5: 890, 6: 870, 7: 850,
        8: 790, 9: 770, 10: 750, 11: 730, 12: 710, 13: 690, 14: 670, 15: 650}
OTHER_Y = {'LDQM': 830, 'UDQM': 630}
OLD_CAPTION = ('U3 DQ SERIES R R119-R134', 'Dn = U1 side (pin 2')
CAPTION = [(555, 505, 'R119-R134: 22 ohm 0201 (RC0201FR-0722RL) DQ series resistors,'),
           (555, 495, 'pin 1 on U3 (SDRAM-Dn), pin 2 to U1 (Dn). Placement is SI-critical:'),
           (555, 485, 'see NOTE, docs/sdram_si.md and docs/dq_series_resistors.md.')]
FRAME = (40, 1020, 92, 1302)
WIRE = 'LineWidth=1|Color=32768'


# ---- record helpers (as Zulu_A7_no_pmod/Rev_2/tools/sheet3_u3_layout.py) -------------------------------------------
def num(b, k):
    v = field(b, k)
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def fval(b, k):
    v = num(b, k)
    return None if v is None else v + (num(b, k + '_Frac') or 0) / 100000.0


def set_f(b, k, v):
    """Write a coordinate with its _Frac (1e-5) part; drops a stale _Frac."""
    whole = math.floor(v + 1e-9)
    frac = int(round((v - whole) * 100000))
    if frac >= 100000:
        whole, frac = whole + 1, 0
    b = set_field(b, k, str(whole))
    if frac:
        b = set_field(b, k + '_Frac', str(frac))
    elif field(b, k + '_Frac') is not None:
        b = b.replace(b'|' + (k + '_Frac=').encode() + field(b, k + '_Frac').encode(), b'')
    return b


def uid():
    return ''.join(random.choice(string.ascii_uppercase) for _ in range(8))


def hot_end(b):
    L = num(b, 'PinLength') or 0
    rot = (num(b, 'PinConglomerate') or 0) & 3
    dx, dy = [(1, 0), (0, 1), (-1, 0), (0, -1)][rot]
    return fval(b, 'Location.X') + dx * L, fval(b, 'Location.Y') + dy * L


def move_part(R, root, kids, f):
    """Apply f((x, y)) -> (x, y) to the part and every child coordinate (Location, Corner, Xn/Yn)."""
    for i in [root] + kids:
        b = R[i][1]
        for kx, ky in (('Location.X', 'Location.Y'), ('Corner.X', 'Corner.Y')):
            if fval(b, kx) is not None and fval(b, ky) is not None:
                x, y = f((fval(b, kx), fval(b, ky)))
                b = set_f(set_f(b, kx, x), ky, y)
        n = num(b, 'LocationCount')
        if n:
            for j in range(1, n + 1):
                x, y = f((fval(b, 'X%d' % j), fval(b, 'Y%d' % j)))
                b = set_f(set_f(b, 'X%d' % j, x), 'Y%d' % j, y)
        R[i][1] = b


def seg_has(p, a, b):
    (x, y), (x1, y1), (x2, y2) = p, a, b
    if abs((x2 - x1) * (y - y1) - (y2 - y1) * (x - x1)) > 1e-6:
        return False
    return min(x1, x2) - 1e-6 <= x <= max(x1, x2) + 1e-6 and min(y1, y2) - 1e-6 <= y <= max(y1, y2) + 1e-6


def connectivity(R):
    """Nets on the sheet: (names, pins) groups; wires join at endpoints and at points on segments, as Altium does."""
    des = {owner(b): field(b, 'Text') for h, b in R if field(b, 'RECORD') == '34'}
    cur = {i: num(b, 'CurrentPartId') for i, (h, b) in enumerate(R) if field(b, 'RECORD') == '1'}
    nodes = []
    for h, b in R:
        r = field(b, 'RECORD')
        if r == '2':
            o = owner(b)
            if o in cur and num(b, 'OwnerPartId') == cur[o]:
                nodes.append((hot_end(b), 'pin', (des.get(o), field(b, 'Designator'))))
        elif r in ('25', '17'):
            nodes.append(((fval(b, 'Location.X'), fval(b, 'Location.Y')), 'name', field(b, 'Text')))
    wires = []
    for h, b in R:
        if field(b, 'RECORD') == '27':
            p = [(fval(b, 'X%d' % j), fval(b, 'Y%d' % j)) for j in range(1, num(b, 'LocationCount') + 1)]
            wires.append(list(zip(p, p[1:])))
    parent = list(range(len(nodes) + len(wires)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        parent[find(a)] = find(b)
    W0 = len(nodes)
    ends = [{p for s in w for p in s} for w in wires]
    for k, w in enumerate(wires):
        for n, (p, kind, pay) in enumerate(nodes):
            if any(seg_has(p, a, b) for a, b in w):
                union(n, W0 + k)
        for k2 in range(k + 1, len(wires)):
            if any(any(seg_has(p, a, b) for a, b in w) for p in ends[k2]) or \
               any(any(seg_has(p, a, b) for a, b in wires[k2]) for p in ends[k]):
                union(W0 + k, W0 + k2)
    by = {}
    for n, (p, kind, pay) in enumerate(nodes):
        by.setdefault((round(p[0], 3), round(p[1], 3)), []).append(n)
    for ns in by.values():
        for n in ns[1:]:
            union(ns[0], n)
    groups = {}
    for n, (p, kind, pay) in enumerate(nodes):
        g = groups.setdefault(find(n), [set(), set()])
        (g[0] if kind == 'name' else g[1]).add(pay)
    return sorted((frozenset(a), frozenset(b)) for a, b in groups.values() if b or len(a) > 0)


def net_map(R):
    out = {}
    for names, pins in connectivity(R):
        key = '|'.join(sorted(names)) if names else 'unnamed:' + ','.join(sorted('%s-%s' % p for p in pins))
        if not pins:
            continue
        for nm in (names or [key]):
            out.setdefault(nm, set()).update(pins)
    return {k: frozenset(v) for k, v in out.items()}


# ---- the change ------------------------------------------------------------------------------------------------------
def build(R):
    des = {owner(b): field(b, 'Text') for h, b in R if field(b, 'RECORD') == '34'}
    kids = {}
    for i, (h, b) in enumerate(R):
        o = owner(b)
        if o is not None:
            kids.setdefault(o, []).append(i)
    wires = [(i, [(fval(b, 'X%d' % j), fval(b, 'Y%d' % j)) for j in range(1, num(b, 'LocationCount') + 1)])
             for i, (h, b) in enumerate(R) if field(b, 'RECORD') == '27']
    free = [(i, (fval(b, 'Location.X'), fval(b, 'Location.Y')), field(b, 'RECORD'), field(b, 'Text'))
            for i, (h, b) in enumerate(R) if field(b, 'RECORD') in ('25', '17', '29') and owner(b) is None]

    def network(p0):
        pts, ws, grew = {p0}, set(), True
        while grew:
            grew = False
            for i, w in wires:
                if i not in ws and any(q in pts for q in w):
                    ws.add(i)
                    pts |= set(w)
                    grew = True
        segs = [s for i, w in wires if i in ws for s in zip(w, w[1:])]
        return ws, [(i, kind, t) for i, p, kind, t in free if p in pts or any(seg_has(p, a, b) for a, b in segs)]

    drop = set()
    # U3's right-edge stubs: one 10-unit wire and one label each, the label text as expected
    expect = {y: 'SDRAM-D%d' % bit for bit, y in DQ_Y.items()}
    expect.update({y: name for name, y in OTHER_Y.items()})
    for y, text in expect.items():
        ws, objs = network((XR + PIN_L, y))
        assert len(ws) == 1 and [(k, t) for i, k, t in objs] == [('25', text)], (y, ws, objs)
        drop |= ws | {i for i, k, t in objs}

    # the resistors and the grid's wires / labels on their pins
    res = {}
    for i, (h, b) in enumerate(R):
        ref = des.get(i) or ''
        if field(b, 'RECORD') == '1' and ref.startswith('R') and ref[1:].isdigit() and 119 <= int(ref[1:]) <= 134:
            pins = {field(R[k][1], 'Designator'): hot_end(R[k][1]) for k in kids[i] if field(R[k][1], 'RECORD') == '2'}
            assert pins['1'][0] < pins['2'][0] and pins['1'][1] == pins['2'][1], ref
            bit = int(ref[1:]) - 119
            res[bit] = dict(root=i, pins=pins)
            for pin, want in (('1', 'SDRAM-D%d' % bit), ('2', 'D%d' % bit)):
                ws, objs = network(pins[pin])
                assert len(ws) == 1 and [(k, t) for _, k, t in objs] == [('25', want)], (ref, pin, ws, objs)
                drop |= ws | {i2 for i2, k, t in objs}
    assert sorted(res) == list(range(16))

    cap = [i for i, (h, b) in enumerate(R) if field(b, 'RECORD') == '4' and owner(b) is None
           and (field(b, 'Text') or '').startswith(OLD_CAPTION)]
    assert len(cap) == 2, cap
    drop |= set(cap)

    new = []

    def wire(a, c):
        new.append('|RECORD=27|OwnerPartId=-1|%s|UniqueID=%s|LocationCount=2|X1=%d|Y1=%d|X2=%d|Y2=%d'
                   % (WIRE, uid(), a[0], a[1], c[0], c[1]))

    def netlabel(p, text):
        new.append('|RECORD=25|OwnerPartId=-1|Location.X=%d|Location.Y=%d|Color=128|FontID=3|Text=%s|UniqueID=%s'
                   % (p[0], p[1], text, uid()))

    for bit, y in DQ_Y.items():
        r = res[bit]
        c_old = ((r['pins']['1'][0] + r['pins']['2'][0]) / 2, r['pins']['1'][1])
        dx, dy = R_CX - c_old[0], y - c_old[1]
        move_part(R, r['root'], kids[r['root']], lambda p, dx=dx, dy=dy: (p[0] + dx, p[1] + dy))
        for k in kids[r['root']]:
            if field(R[k][1], 'RECORD') == '41' and field(R[k][1], 'Name') == 'Comment':
                R[k][1] = set_field(R[k][1], 'IsHidden', 'T')
            if field(R[k][1], 'RECORD') == '34':          # designator 4 units left: clear of the Dn label
                R[k][1] = set_f(R[k][1], 'Location.X', fval(R[k][1], 'Location.X') - 4)
        wire((XR + PIN_L, y), (R_CX - 10, y))
        netlabel((XR + PIN_L + 6, y), 'SDRAM-D%d' % bit)
        wire((R_CX + 10, y), (LABEL_X, y))
        netlabel((LABEL_X, y), 'D%d' % bit)
    for name, y in OTHER_Y.items():
        wire((XR + PIN_L, y), (LABEL_X, y))
        netlabel((LABEL_X, y), name)
    for x, y, t in CAPTION:
        new.append('|RECORD=4|OwnerPartId=-1|Location.X=%d|Location.Y=%d|Color=8421504|FontID=3|Text=%s|UniqueID=%s'
                   % (x, y, t, uid()))
    for body in new:
        R.append([bytes(4), body.encode('latin-1') + b'\x00'])
    R = delete(R, drop)
    R[0][1] = set_field(R[0][1], 'Weight', str(len(R) - 1))
    return R, len(drop), len(new)


def inside_frame(R):
    """Every free object and every visible part child lies inside the frame (texts: their anchor)."""
    bad = []
    for i, (h, b) in enumerate(R[1:], 1):
        if field(b, 'IsHidden') == 'T':
            continue
        xs = [fval(b, k) for k in ('Location.X', 'Corner.X')] + [fval(b, 'X%d' % j) for j in range(1, (num(b, 'LocationCount') or 0) + 1)]
        ys = [fval(b, k) for k in ('Location.Y', 'Corner.Y')] + [fval(b, 'Y%d' % j) for j in range(1, (num(b, 'LocationCount') or 0) + 1)]
        xs, ys = [v for v in xs if v is not None], [v for v in ys if v is not None]
        if xs and ys and (min(xs) < FRAME[0] or max(xs) > FRAME[1] or min(ys) < FRAME[2] - 12 or max(ys) > FRAME[3]):
            bad.append((i, field(b, 'RECORD'), field(b, 'Text')))
    return bad


def main():
    if hashlib.md5(open(SRC, 'rb').read()).hexdigest() != SRC_MD5:
        sys.exit('%s is not the expected sheet (md5 %s)' % (SRC, SRC_MD5))
    raw = read_stream(SRC)
    R = split(raw)
    assert join(R) == raw and int(field(R[0][1], 'Weight')) == len(R) - 1
    before = net_map(R)
    R, n_drop, n_new = build(R)
    bad = inside_frame(R)
    assert not bad, ('outside the frame', bad[:10])
    after = net_map(R)
    if before != after:
        for k in sorted(set(before) | set(after)):
            if before.get(k) != after.get(k):
                print('DIFF', k, sorted(before.get(k, ())), '->', sorted(after.get(k, ())))
        sys.exit('connectivity changed; sheet not written')
    blob = join(R)
    shutil.copyfile(SRC, SHEET)
    write_stream(SHEET, blob)
    assert read_stream(SHEET) == blob
    print('asar_a7_3.SchDoc: %d -> %d records (deleted %d, added %d), Weight %s; sheet nets identical (%d nets); md5 %s'
          % (len(split(raw)), len(R), n_drop, n_new, field(R[0][1], 'Weight'), len(after),
             hashlib.md5(open(SHEET, 'rb').read()).hexdigest()))


if __name__ == '__main__':
    main()
