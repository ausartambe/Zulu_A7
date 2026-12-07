"""Semantic diff of two Altium CAM sets (2026-12-07 J1 dot): Gerber operations keyed by the aperture's SHAPE (not its
D-code number, which Altium renumbers between exports) and coordinates; Excellon hits keyed by tool diameter and XY
(not by Altium's optimised route order). Comments, dates and GUIDs are ignored.

    python cam_semantic_diff.py <old dir> <new dir>

tools/fab_notes.py imports it (kind / ops) to list the exports whose DATA changed since the superseded package: a text
compare reports layers whose only change is Altium's D-code renumbering (2026-12-07: GBO, GTP, GBP).
Gerber coordinates are in mm (rounded to 1e-5 mm).
"""
import collections
import os
import re
import sys


def gerber_ops(path):
    return gerber_ops_text(open(path, encoding='latin-1').read())


def gerber_ops_text(txt):
    toks = [t.strip() for t in re.findall(r'%[^%]*%|[^%*]*\*', txt, re.S) if t.strip()]
    ap, am, fs = {}, {}, 4
    ops = collections.Counter()
    x = y = 0
    cur, pol, interp, region, contour = None, 'D', 'G01', False, []
    for t in toks:
        if t.startswith('%'):
            body = t.strip('%')
            if body.startswith('AM'):
                name = body[2:].split('*')[0]
                am[name] = tuple(p.strip() for p in body.split('*')[1:] if p.strip())
                continue
            for part in [p for p in body.split('*') if p]:
                m = re.match(r'FSLAX(\d)(\d)', part)
                if m:
                    fs = int(m.group(2))
                m = re.match(r'ADD(\d+)([A-Za-z0-9_.$]+),?(.*)', part)
                if m:
                    shape = m.group(2)
                    # a macro's name embeds its D-code (OCTAGOND84): key it by its body
                    ap[int(m.group(1))] = ('AM', am[shape], m.group(3)) if shape in am else (shape, m.group(3), None)
                if part.startswith('LP'):
                    pol = part[2]
            continue
        c = t.rstrip('*')
        if not c or c.startswith('G04') or c in ('M02',):
            continue
        if c == 'G36':
            region, contour = True, []
            continue
        if c == 'G37':
            if contour:
                ops[('region', pol, tuple(contour))] += 1
            region, contour = False, []
            continue
        if c in ('G01', 'G1', 'G02', 'G2', 'G03', 'G3', 'G75', 'G74'):
            if c.startswith('G0') or c in ('G1', 'G2', 'G3'):
                interp = 'G0' + c[-1]
            continue
        m = re.match(r'^(G0?[123])?(?:X(-?\d+))?(?:Y(-?\d+))?(?:I(-?\d+))?(?:J(-?\d+))?(D0?\d+)?$', c)
        if m and any(m.group(k) for k in (2, 3, 6)):
            if m.group(1):
                interp = 'G0' + m.group(1)[-1]
            sc = lambda v: round(int(v) / 10 ** fs, 5)  # noqa: E731
            nx = sc(m.group(2)) if m.group(2) else x
            ny = sc(m.group(3)) if m.group(3) else y
            i, j = sc(m.group(4) or 0), sc(m.group(5) or 0)
            d = int((m.group(6) or 'D01')[1:])
            if d >= 10:
                cur = d
                continue
            if region:
                if d == 2:
                    if contour:
                        ops[('region', pol, tuple(contour))] += 1
                    contour = [(nx, ny)]
                elif d == 1:
                    if not contour:
                        contour = [(x, y)]
                    contour.append((nx, ny, interp, i, j) if interp != 'G01' else (nx, ny))
            elif d == 1:
                seg = ((x, y), (nx, ny))
                if interp == 'G01':
                    seg = tuple(sorted(seg))
                ops[('draw', pol, ap[cur], interp, seg, (i, j) if interp != 'G01' else None)] += 1
            elif d == 3:
                ops[('flash', pol, ap[cur], nx, ny)] += 1
            x, y = nx, ny
            continue
        m = re.match(r'^D(\d+)$', c)
        if m:
            cur = int(m.group(1))
    return ops


def drill_hits(path):
    return drill_hits_text(open(path, encoding='latin-1').read())


def drill_hits_text(txt):
    tools, hits, cur, x, y = {}, collections.Counter(), None, None, None
    for ln in txt.splitlines():
        ln = ln.strip()
        m = re.match(r'^T(\d+)(?:F\d+)?(?:S\d+)?C([\d.]+)', ln)
        if m:
            tools[int(m.group(1))] = m.group(2)
            continue
        m = re.match(r'^T(\d+)$', ln)
        if m:
            cur = int(m.group(1))
            continue
        m = re.match(r'^(?:X(-?\d+))?(?:Y(-?\d+))?(G85.*)?$', ln)
        if cur and m and (m.group(1) or m.group(2)):
            x = (m.group(1) or '').ljust(9, '0') if m.group(1) else x   # METRIC,LZ 4:4: trailing zeros dropped
            y = (m.group(2) or '').ljust(9, '0') if m.group(2) else y
            hits[(tools[cur], x, y, m.group(3))] += 1
    return hits


DRILL_EXT = ('TXT', 'TX3', 'TX6', 'TX7', 'TX9', 'TX10')
GERBER_EXT = ('GTL', 'GBL', 'G1', 'G2', 'G3', 'G4', 'GTO', 'GBO', 'GTS', 'GBS', 'GTP', 'GBP', 'GM')


def kind(name):
    """'drill', 'gerber' or None (compare as text) for an export file name."""
    ext = name.rsplit('.', 1)[-1].upper()
    return 'drill' if ext in DRILL_EXT else 'gerber' if ext in GERBER_EXT else None


def ops(name, raw):
    """The data of one export (bytes) as a Counter, by kind(name)."""
    txt = raw.decode('latin-1')
    return drill_hits_text(txt) if kind(name) == 'drill' else gerber_ops_text(txt)


def main():
    old, new = sys.argv[1:3]
    names = sorted(set(os.listdir(old)) & set(os.listdir(new)))
    changed = []
    for n in names:
        if kind(n) is None:
            continue
        a, b = (ops(n, open(os.path.join(d, n), 'rb').read()) for d in (old, new))
        if a == b:
            print('%-30s same (%d items)' % (n, sum(a.values())))
        else:
            changed.append(n)
            print('%-30s CHANGED: -%d +%d' % (n, sum((a - b).values()), sum((b - a).values())))
            for k in list((a - b))[:4]:
                print('    -', str(k)[:200])
            for k in list((b - a))[:4]:
                print('    +', str(k)[:200])
    print('CHANGED:', changed)


if __name__ == '__main__':
    main()
