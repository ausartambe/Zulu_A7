"""Read-only: Altium ComponentClearance on the 3D bodies (ShapeBasedComponentBodies6, Mechanical 13) of the saved
board, BASE vs PLACED (X3's body turned with the pad-target map, R80's 0.10 mm south). Plan-view rectangle gaps
between bodies of different parts on the same side, against the board's ComponentClearance rules read from Rules6
(general 10 mil; InComponent pair rules and the X2 rule as scoped). PASS = no pair with X3 or R80 below its rule.
    python -B work/body3d_clear.py"""
import json
import math
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
XR = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(XR, '..', 'mount_fix', 'holeB', 'verify', 'r2'))
import pcb                                                     # noqa: E402

BOARD = os.path.normpath(os.path.join(XR, '..', '..', '..', 'Asar_feather.PrjPcb', 'asar_feather.PcbDoc'))
d = pcb.load(BOARD)
C = pcb.comps(d)
side = {c['SOURCEDESIGNATOR']: c['LAYER'] for c in C}
parts = {p['ref']: p for p in json.load(open(os.path.join(XR, 'parts.json')))}
p1o, p1n = parts['X3']['from']['pads']['1'], parts['X3']['to']['pads']['1']
SX, SY = p1o[0] + p1n[0], p1o[1] + p1n[1]


def mil(v):
    return float(v.replace('mil', '')) * 0.0254


# ComponentClearance rules: (priority, scope1 refs or None=All, scope2 refs or None=All, gap)
rules = []
for r in d['Rules6/Data'].decode('latin1').split(chr(0)):
    if 'RULEKIND=ComponentClearance' not in r:
        continue
    kv = dict(x.split('=', 1) for x in r.strip('|').split('|') if '=' in x)
    if kv.get('ENABLED') != 'TRUE':
        continue
    s1 = re.findall(r"InComponent\('([^']+)'\)", kv['SCOPE1EXPRESSION'])
    s2 = re.findall(r"InComponent\('([^']+)'\)", kv['SCOPE2EXPRESSION'])
    rules.append((int(kv['PRIORITY']), set(s1) or None, set(s2) or None, mil(kv['GAP'])))
rules.sort(key=lambda r: r[0])


def need(a, b):
    for _, s1, s2, g in rules:
        if (s1 is None or a in s1) and (s2 is None or b in s2) or (s1 is None or b in s1) and (s2 is None or a in s2):
            return g
    return 0.254


boxes = {}
for _, (r,) in pcb.split_bin(d['ShapeBasedComponentBodies6/Data'], 1):
    comp = struct.unpack_from('<H', r, 7)[0]
    i = 18
    n = struct.unpack_from('<I', r, i)[0]
    i += 4 + n
    nv = struct.unpack_from('<I', r, i)[0]
    i += 4
    pts = []
    for _ in range(nv + 1):
        x, y = struct.unpack_from('<2i', r, i + 1)
        i += 37
        pts.append((x * pcb.U, y * pcb.U))
    ref = pcb.owner(C, comp)
    if ref is None:
        continue
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    boxes.setdefault(ref, []).append([min(xs), min(ys), max(xs), max(ys)])


def moved(ref, b):
    if ref == 'X3':
        return [SX - b[2], SY - b[3], SX - b[0], SY - b[1]]
    if ref == 'R80':
        return [b[0], b[1] - 0.10, b[2], b[3] - 0.10]
    return b


def gap(a, b):
    dx = max(a[0] - b[2], b[0] - a[2], 0)
    dy = max(a[1] - b[3], b[1] - a[3], 0)
    if dx == 0 and dy == 0:
        return -min(a[2] - b[0], b[2] - a[0], a[3] - b[1], b[3] - a[1])
    return math.hypot(dx, dy)


bad = 0
for tag, mv in (('BASE', False), ('PLACED', True)):
    rows = []
    for a in ('X3', 'R80'):
        for ba in boxes.get(a, []):
            A = moved(a, ba) if mv else ba
            for b, bl in boxes.items():
                if b == a or side.get(b) != side.get(a):
                    continue
                for bb in bl:
                    B = moved(b, bb) if mv else bb
                    g = gap(A, B)
                    if g < 1.0:
                        rows.append((round(g, 4), a, b, round(need(a, b), 4)))
    rows = sorted(set(rows))
    under = [r for r in rows if r[0] < r[3]]
    print('%-6s X3/R80 3D-body gaps < 1.0 mm (same side): %s' % (tag, rows[:10]))
    print('%-6s under the ComponentClearance rule: %d %s' % (tag, len(under), under))
    if mv:
        bad = len(under)
print('rules: %s' % [(p, sorted(s1) if s1 else 'All', sorted(s2) if s2 else 'All', round(g, 4)) for p, s1, s2, g in rules])
print('BODY3D CLEAR: %s' % ('PASS' if not bad else 'FAIL'))
sys.exit(1 if bad else 0)
