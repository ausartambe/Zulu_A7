"""Hole C keepout measurement, my own geometry (read-only). Writes nothing; gates.sh tees it into keepout.txt.

    python -B keepout.py [R=2.9]

For each outer side, every copper object of ANY kind (pad, via land, track; plus arcs, fills and regions decoded
straight from the saved PcbDoc, which the plan does not touch) and every component body (body_check's model, nominal
and maximum tolerance, with comps_after.json) within R of the hole C centre (48.26, 2.54), with its distance from the
centre (nearest point of the object). Before (../model_base.json + comps_base.json) and after (model_placed.json +
comps_after.json). Exposure: pads are exposed through their mask opening (pad + Rules6 expansion); vias are tented
(SolderMaskExpansion_Vias), except the part of a land inside a pad's opening; tracks are under mask.
Level 1 target: nothing inside r 2.50 on either side, nominal and maximum body.
"""
import json
import math
import os
import struct
import sys

sys.dont_write_bytecode = True
T = os.path.abspath('../../..')
sys.path.insert(0, T)
import body_check as BC  # noqa: E402

HX, HY = 48.26, 2.54
R = float(sys.argv[1]) if len(sys.argv) > 1 else 2.9
L1 = 2.50
PCB = os.path.abspath('../../../../Asar_feather.PrjPcb/asar_feather.PcbDoc')
EXP = {'X3': 0.04, 'U2': 0.035, 'U1': 0.0, 'C3': 0.02, 'R130': 0.035, 'R133': 0.035}


def ps(px, py, x1, y1, x2, y2):
    vx, vy = x2 - x1, y2 - y1
    L = vx * vx + vy * vy
    t = 0 if L == 0 else max(0, min(1, ((px - x1) * vx + (py - y1) * vy) / L))
    return math.hypot(px - x1 - t * vx, py - y1 - t * vy)


def rp(r, x, y):
    return math.hypot(max(r[0] - x, 0, x - r[2]), max(r[1] - y, 0, y - r[3]))


def prect(p, g=0.0):
    return (p['x'] - p['w'] / 2 - g, p['y'] - p['h'] / 2 - g, p['x'] + p['w'] / 2 + g, p['y'] + p['h'] / 2 + g)


def copper(M, side):
    L = side + ' Layer'
    out = []
    pads = [p for p in M['pads'] if (L in p['layers'] or (not p['layers'] and p['drill'] > 0))]
    for p in pads:
        if p['drill'] > 0 and not p['plated']:
            continue                                  # the NPTH itself (and its unnamed siblings)
        if p['shape'] == 'circle':
            d = math.hypot(p['x'] - HX, p['y'] - HY) - min(p['w'], p['h']) / 2
        else:
            d = rp(prect(p), HX, HY)
        e = EXP.get(p['ref'], 0.05)
        out.append((d, 'pad   %s-%s %s' % (p['ref'], p['pad'], p['net'] or '(no net)'),
                    'exposed (mask opening edge at %.3f)' % max(d - e, 0)))
    for t in M['tracks']:
        if t['layer'] == L:
            d = ps(HX, HY, t['x1'], t['y1'], t['x2'], t['y2']) - t['w'] / 2
            out.append((d, 'track %s (%.3f,%.3f)-(%.3f,%.3f) w%.4f' % (t['net'], t['x1'], t['y1'], t['x2'], t['y2'], t['w']),
                        'under mask'))
    for v in M['vias']:
        if L in (v['span'][0], v['span'][-1]):
            d = math.hypot(v['x'] - HX, v['y'] - HY) - v['size'] / 2
            inpad = [p for p in pads if p['drill'] == 0 and rp(prect(p, EXP.get(p['ref'], 0.05)), v['x'], v['y']) < v['size'] / 2]
            ex = ('land partly/fully in the opening of %s (filled, capped)' % ','.join('%s-%s' % (p['ref'], p['pad']) for p in inpad)
                  if inpad else 'tented')
            out.append((d, 'via   %s (%.3f,%.3f) %.2f/%.2f %s' % (v['net'], v['x'], v['y'], v['size'], v['hole'],
                                                               '>'.join(s[:3] for s in v['span'])), ex))
    return sorted(out)


def bodies(M, comps, side):
    parts = BC.build(M, comps)
    out = []
    for ref, b in parts[side].items():
        for kind, boxes in (('nominal', b['body']), ('maximum', b['bodyt'] or b['body'])):
            for x in boxes:
                out.append((rp(x, HX, HY), 'body  %s (%s) [%.3f,%.3f,%.3f,%.3f]' % (ref, kind, *x), ''))
    return sorted(out)


def pcbdoc_outer_extras():
    """arcs, fills, regions on Top/Bottom copper within R, straight from the saved PcbDoc (route model omits them)"""
    import olefile
    o = olefile.OleFileIO(PCB)
    U = 2.54e-6
    res = {'Top': [], 'Bottom': []}
    SIDE = {1: 'Top', 32: 'Bottom'}

    def recs(name, nsub):
        s = o.openstream(name).read() if o.exists(name) else b''
        i, out = 0, []
        while i < len(s):
            i += 1
            subs = []
            for _ in range(nsub):
                n = struct.unpack_from('<I', s, i)[0]
                i += 4
                subs.append(s[i:i + n])
                i += n
            out.append(subs)
        return out
    # Board6 origin: the router model is board-relative, Altium records are absolute; use a known pad to align
    n_arcs = n_fills = n_regs = 0
    origin = None
    for subs in recs('Pads6/Data', 6):
        name = subs[0][1:].decode('latin1')
        s = subs[4]
        x, y = [v * U for v in struct.unpack_from('<2i', s, 13)]
        h = struct.unpack_from('<i', s, 13 + 32)[0] * U
        if name == '' and abs(h - 2.5) < 0.01 and s[60] == 0:
            origin = origin or []
            origin.append((x, y))
    # the four NPTH holes are at (2.54|48.26, 2.54|20.32) board-relative: take the lower-left one
    ox, oy = min(origin)[0] - 2.54, min(origin, key=lambda p: (p[0], p[1]))[1] - 2.54
    for subs in recs('Arcs6/Data', 1):
        s = subs[0]
        if s[0] not in SIDE:
            continue
        n_arcs += 1
        cx, cy, rad = [v * U for v in struct.unpack_from('<3i', s, 13)]
        sa, ea = struct.unpack_from('<dd', s, 25)
        w = struct.unpack_from('<i', s, 41)[0] * U
        if ea < sa:
            ea += 360
        pts = [(cx - ox + rad * math.cos(math.radians(sa + (ea - sa) * k / 90)), cy - oy + rad * math.sin(math.radians(sa + (ea - sa) * k / 90))) for k in range(91)]
        d = min(math.hypot(px - HX, py - HY) for px, py in pts) - w / 2
        if d < R:
            res[SIDE[s[0]]].append((d, 'arc   c(%.3f,%.3f) r%.3f' % (cx - ox, cy - oy, rad), ''))
    for subs in recs('Fills6/Data', 1):
        s = subs[0]
        if s[0] not in SIDE:
            continue
        n_fills += 1
        x1, y1, x2, y2 = [v * U for v in struct.unpack_from('<4i', s, 13)]
        r = (min(x1, x2) - ox, min(y1, y2) - oy, max(x1, x2) - ox, max(y1, y2) - oy)
        d = rp(r, HX, HY)
        if d < R + 1:                                 # rotation ignored: bbox centre check with margin
            res[SIDE[s[0]]].append((d, 'fill  (%.3f,%.3f)-(%.3f,%.3f)' % r, 'bbox'))
    for st in ('Regions6/Data', 'ShapeBasedRegions6/Data'):
        for subs in recs(st, 1):
            s = subs[0]
            if s[0] in SIDE:
                n_regs += 1
                res[SIDE[s[0]]].append((-1, 'region on outer copper (%s) -- inspect' % st, ''))
    o.close()
    return res, (n_arcs, n_fills, n_regs, ox, oy)


def report(tag, M, comps):
    extras, (na, nf, nr, ox, oy) = pcbdoc_outer_extras()
    print('#### %s' % tag)
    print('PcbDoc outer-copper arcs %d, fills %d, regions %d on the whole board (origin %.4f, %.4f mm)' % (na, nf, nr, ox, oy))
    verdict = []
    for side in ('Top', 'Bottom'):
        rows = [r for r in copper(M, side) + extras[side] + bodies(M, comps, side) if r[0] < R]
        rows.sort()
        print('== %s, everything within r %.2f of hole C (48.26, 2.54); distance from the centre, mm' % (side, R))
        for d, what, ex in rows:
            flag = 'INSIDE r 2.50' if d < L1 - 1e-4 else ('<2.60' if d < 2.60 else '')
            print('  %6.3f  %-70s %-13s %s' % (d, what, flag, ex))
        cu = [r for r in rows if not r[1].startswith('body')]
        bo = [r for r in rows if r[1].startswith('body')]
        bn = [r for r in bo if '(nominal)' in r[1]]
        bm = [r for r in bo if '(maximum)' in r[1]]
        mc = cu[0][0] if cu else float('inf')
        verdict.append((side, mc, bn[0][0] if bn else float('inf'), bm[0][0] if bm else float('inf')))
        print('  -> %s nearest copper %.3f (%s); nearest body nominal %.3f, maximum %.3f' % (
            side, mc, cu[0][1] if cu else '-', verdict[-1][2], verdict[-1][3]))
    ok = all(v[1] >= L1 - 1e-4 and v[2] >= L1 - 1e-4 and v[3] >= L1 - 1e-4 for v in verdict)
    print('LEVEL 1 (nothing inside r 2.50, both sides): %s' % ('PASS' if ok else 'FAIL'))
    print()
    return ok, verdict


if __name__ == '__main__':
    report('BEFORE: ../model_base.json + comps_base.json', json.load(open('../model_base.json')), json.load(open('comps_base.json')))
    ok, v = report('AFTER: model_placed.json + comps_after.json', json.load(open('model_placed.json')), json.load(open('comps_after.json')))
    sys.exit(0 if ok else 1)
