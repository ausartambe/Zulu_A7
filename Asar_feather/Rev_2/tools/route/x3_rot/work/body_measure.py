"""Read-only: the Mechanical-13 3D bodies (ShapeBasedComponentBodies6) that X3 and R80 own on the saved board,
their plan-view boxes, and where the x3_rot move puts them (the same pad-target map as build.py: X3 turned 180 deg
about pad 1 -> target, R80 0.10 mm south). The X3 result must equal parts.json body_box (the AsarX3Place_R3 check).
    python -B work/body_measure.py        (exit 0 = PASS)"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
XR = os.path.dirname(HERE)                                     # tools/route/x3_rot
sys.path.insert(0, os.path.join(XR, '..', 'mount_fix', 'holeB', 'verify', 'r2'))
import pcb                                                     # noqa: E402  (own olefile decoder, read-only)

BOARD = os.path.normpath(os.path.join(XR, '..', '..', '..', 'Asar_feather.PrjPcb', 'asar_feather.PcbDoc'))
d = pcb.load(BOARD)
C = pcb.comps(d)
parts = {p['ref']: p for p in json.load(open(os.path.join(XR, 'parts.json')))}
out = {}
for _, (r,) in pcb.split_bin(d['ShapeBasedComponentBodies6/Data'], 1):
    comp = struct.unpack_from('<H', r, 7)[0]
    i = 18
    n = struct.unpack_from('<I', r, i)[0]
    i += 4
    props = pcb.kv(r[i:i + n])
    i += n
    nv = struct.unpack_from('<I', r, i)[0]
    i += 4
    pts = []
    for _ in range(nv + 1):
        x, y = struct.unpack_from('<2i', r, i + 1)
        i += 37
        pts.append((x * pcb.U, y * pcb.U))
    ref = pcb.owner(C, comp)
    if ref in parts:
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        out.setdefault(ref, []).append(dict(layer=props.get('V7_LAYER'), proj=props.get('BODYPROJECTION'),
                                            box=[min(xs), min(ys), max(xs), max(ys)]))
bad = 0
x3 = parts['X3']
p1o, p1n = x3['from']['pads']['1'], x3['to']['pads']['1']
sx, sy = p1o[0] + p1n[0], p1o[1] + p1n[1]
for ref in ('X3', 'R80'):
    bl = out.get(ref, [])
    print('%s owns %d body/bodies' % (ref, len(bl)))
    if len(bl) != 1:
        bad += 1
        continue
    b = bl[0]
    x0, y0, x1, y1 = b['box']
    if ref == 'X3':
        nb = [sx - x1, sy - y1, sx - x0, sy - y0]
    else:
        nb = [x0, y0 - 0.10, x1, y1 - 0.10]
    print('  %s layer %s projection %s: saved box %.4f %.4f %.4f %.4f -> after the move %.4f %.4f %.4f %.4f' % (
        ref, b['layer'], b['proj'], x0, y0, x1, y1, *nb))
    if b['layer'] != 'MECHANICAL13':
        bad += 1
        print('  FAIL %s body is not on Mechanical 13' % ref)
    if ref == 'X3':
        want = x3['body_box']
        e = max(abs(a - w) for a, w in zip(nb, want))
        print('  X3 moved body vs parts.json body_box %s: max diff %.4f mm (<= 0.005 wanted)' % (want, e))
        if e > 0.005:
            bad += 1
    out[ref][0]['after'] = [round(v, 4) for v in nb]
json.dump(out, open(os.path.join(HERE, 'bodies_measured.json'), 'w'), indent=1)
print('BODY MEASURE: %s' % ('PASS' if not bad else 'FAIL (%d)' % bad))
sys.exit(1 if bad else 0)
