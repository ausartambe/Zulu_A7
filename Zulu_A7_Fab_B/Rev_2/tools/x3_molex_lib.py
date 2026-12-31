"""Fab B Rev 6 (2026-12-16): footprint MOLEX-503398-1892 with its 3D body for X3 in the project PcbLib.

    python -B tools/x3_molex_lib.py --dir <folder with zulu_a7.PcbLib> [--dry-run]
    python -B tools/x3_molex_lib.py --dir <folder> --check          (after the change: only read and check the library)

Port of tools/stemma5_lib.py. Altium must not hold the library while this runs; --dir has no default on purpose. The source is
the library of Asar Feather Rev 3, which Altium itself saved with this footprint and its extruded 3D body (no model file,
texture or font section is involved: Library/EmbeddedFonts, Models and Textures stay this library's own).

A PcbLib is an OLE file: one storage per footprint, Library/Data (header record, then the footprint name list) and
Library/ComponentParamsTOC/Data (one text line per footprint, copied from the source library here). The storage is copied as
it is. All work happens on a temporary file that replaces the library only after every stream was compared: the streams of
every other footprint and of the library itself stay byte-identical. On the live project folder the old file is first
copied to backups/zulu_a7.PcbLib.pre-x3-molex. A second run is refused.

The footprint is then checked against tools/route/x3_molex/pattern.py (check_footprint): 14 Top pads with the names, places and
sizes of pattern.PADS (local x = 6.83 - px, y = py - 6.525), rectangular, no hole, paste and mask expansion from the board
rules; pin-1 dots, outline layers and the 3D body; only layers that other footprints of this library use already. The 3M
footprint 3M-2908-05WB-MG stays in the library, as DM3D-SF did in the last swap.
"""
import argparse
import hashlib
import os
import shutil
import struct
import sys
import tempfile

import olefile
import pythoncom
from win32com import storagecon as sc

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'route', 'x3_molex'))
sys.dont_write_bytecode = True
import pattern as P  # noqa: E402
from stemma5_lib import LIB, TOC, MODE_R, MODE_RW, join_names, join_toc, split_names, split_toc, streams, write  # noqa: E402

REV = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(REV))
LIVE = os.path.join(REV, 'Imported zulu_a7.PrjPcb')
SRC = os.path.join(REPO, 'Asar_feather', 'Rev_3', 'Asar_feather.PrjPcb', 'asar_feather.PcbLib')
NAME = 'MOLEX-503398-1892'
LIB_MD5 = '2ccd3827f2848bae16a52ff2636071e0'            # this project's library of Rev 5
SRC_DATA_MD5 = 'eec00ac2095eaf6c4b9e6ac3a81318bc'       # md5 of the footprint's Data stream in SRC
BACKUP = os.path.join(REV, 'backups', 'zulu_a7.PcbLib.pre-x3-molex')

U = 2.54e-6                                             # Altium unit in mm
NSUB = {1: 1, 2: 6, 3: 1, 4: 1, 5: 2, 6: 1, 11: 1, 12: 1}     # sub-records per primitive: arc, pad, via, track, text, fill, region, body
TOP, TOP_OVERLAY, MECH3, MECH7, MECH13 = 1, 33, 59, 63, 69
DOT = (7.33, -6.325, 0.10, 0.20)                        # pin-1 dot beside G1: x, y, radius, line width (a filled 0.40 mm dot)
BODY = (-6.55, -7.025, 6.55, 7.025)                     # housing 13.10 x 14.05 in the footprint frame
TOL = 0.002


def stop(msg):
    sys.exit('REFUSED, nothing written: ' + msg)


def md5(path):
    with open(path, 'rb') as f:
        return hashlib.md5(f.read()).hexdigest()


def primitives(data):
    """(footprint name, [(type, [sub-records])]) of a footprint's Data stream"""
    i = 4 + struct.unpack_from('<I', data, 0)[0]
    name, out = data[5:i].decode('latin-1'), []
    while i < len(data) and data[i]:
        t, subs = data[i], []
        i += 1
        for _ in range(NSUB[t]):
            m = struct.unpack_from('<I', data, i)[0]
            subs.append(data[i + 4:i + 4 + m])
            i += 4 + m
        out.append((t, subs))
    return name, out


def layer(t, subs):
    return (subs[4] if t == 2 else subs[0])[0]


def used_layers(lib):
    """layers used by the footprints of a library (streams dict)"""
    out = {}
    for k, v in lib.items():
        fp = k.split('/')[0]
        if k.count('/') == 1 and k.endswith('/Data') and fp not in ('Library', 'FileVersionInfo'):
            for t, subs in primitives(v)[1]:
                out.setdefault(layer(t, subs), set()).add(fp)
    return out


def body3d(b):
    """(text fields, polygon in mm) of an extruded 3D body"""
    i = b.index(b'V7_LAYER=')
    n = struct.unpack_from('<I', b, i - 4)[0]
    t = dict(x.split('=', 1) for x in b[i:i + n].rstrip(b'\0').decode('latin-1').split('|') if '=' in x)
    m = struct.unpack_from('<I', b, i + n)[0]
    return t, [tuple(v * U for v in struct.unpack_from('<2d', b, i + n + 4 + 16 * k)) for k in range(m)]


def check_footprint(lib, say=print):
    """Faults of the footprint NAME in a library (streams dict); empty = it is the pattern of pattern.py."""
    bad = []

    def ok(cond, text):
        say(('ok   ' if cond else 'FAIL ') + text)
        if not cond:
            bad.append(text)
    name, prims = primitives(lib[NAME + '/Data'])
    pads = {s[0][1:].decode('latin-1'): s[4] for t, s in prims if t == 2}
    worst = 0.0
    for n, (px0, py0, px1, py1) in P.PADS.items():
        want = (6.83 - (px0 + px1) / 2, (py0 + py1) / 2 - 6.525, px1 - px0, py1 - py0)
        got = [v * U for v in struct.unpack_from('<4i', pads[n], 13)] if n in pads else [99] * 4
        worst = max([worst] + [abs(u - v) for u, v in zip(got, want)])
    ok(name == NAME and sum(t == 2 for t, s in prims) == 14 and set(pads) == set(P.PADS) and worst <= TOL,
       '14 pads %s; places and sizes equal pattern.PADS within %.5f mm' % (' '.join(sorted(pads)), worst))
    ok(all(g[0] == TOP and g[49:52] == b'\2\2\2' and struct.unpack_from('<i', g, 45)[0] == 0 and
           struct.unpack_from('<d', g, 52)[0] == 0 for g in pads.values()), 'every pad: Top, rectangular, no hole, rotation 0')
    ok(all(struct.unpack_from('<2i', g, 86) == (0, 0) and g[101:103] == b'\1\1' for g in pads.values()),
       'every pad: paste and solder mask expansion from the board rules (board: SolderMaskExpansion_X3 0.04, paste 0.00)')
    arcs = sorted((s[0][0],) + tuple(round(v * U, 4) for v in struct.unpack_from('<3i', s[0], 13) +
                                     struct.unpack_from('<i', s[0], 41)) for t, s in prims if t == 1)
    ok(arcs == [(TOP_OVERLAY,) + DOT, (MECH7,) + DOT], 'pin-1 dot 0.40 mm at (%.2f, %.3f) beside G1 on Top Overlay and Mechanical 7' % DOT[:2])
    tr = [(s[0][0],) + tuple(v * U for v in struct.unpack_from('<5i', s[0], 13)) for t, s in prims if t == 4]
    box = [f(v[k] for v in tr if v[0] == MECH3) for f, k in ((min, 1), (min, 2), (max, 3), (max, 4))]
    ok(sum(v[0] == MECH3 for v in tr) == 4 and all(abs(a - b) <= TOL for a, b in zip(box, BODY)),
       'Mechanical 3 body outline %.2f x %.2f' % (box[2] - box[0], box[3] - box[1]))
    count = {n: sum(v[0] == k for v in tr) for n, k in (('Mechanical 7', MECH7), ('Top Overlay', TOP_OVERLAY))}
    ok(count == {'Mechanical 7': 6, 'Top Overlay': 2}, 'outline lines %s' % count)
    reach = [f(v[k] * 1.0 for v in tr if v[0] == TOP_OVERLAY) for f, k in ((min, 1), (max, 3), (min, 2), (max, 4))]
    say('     Top Overlay lines at x %.3f / %.3f, y %.3f .. %.3f, %.2f wide' % (
        reach[0], reach[1], reach[2], reach[3], next(v[5] for v in tr if v[0] == TOP_OVERLAY)))
    bodies = [body3d(s[0]) for t, s in prims if t == 12]
    if len(bodies) == 1:
        t, q = bodies[0]
        got = (min(x for x, y in q), min(y for x, y in q), max(x for x, y in q), max(y for x, y in q))
        h = float(t['OVERALLHEIGHT'][:-3]) * 0.0254
        ok(t['V7_LAYER'] == 'MECHANICAL13' and all(abs(a - b) <= TOL for a, b in zip(got, BODY)) and abs(h - P.HEIGHT_MAX) < 1e-3
           and t['STANDOFFHEIGHT'] == '0mil' and t['BODYPROJECTION'] == '0',
           '3D body %.2f x %.2f x %.2f, standoff 0, on %s' % (got[2] - got[0], got[3] - got[1], h, t['V7_LAYER']))
        ok(t['MODEL.EMBED'] == 'FALSE' and t['MODEL.MODELTYPE'] == '0' and t['MODEL.NAME'] == '' and t['TEXTURE'] == '',
           'the body is extruded: no embedded model, no texture file')
    else:
        ok(False, '%d 3D bodies, expected 1' % len(bodies))
    kinds = {t for t, s in prims}
    ok(kinds == {1, 2, 4, 12} and struct.unpack('<I', lib[NAME + '/Header'])[0] == len(prims),
       '%d primitives, as the footprint header says: no text (font), fill, via or region' % len(prims))
    others = used_layers({k: v for k, v in lib.items() if k.split('/')[0] != NAME})
    mine = {layer(t, s) for t, s in prims}
    ok(mine <= set(others), 'layers Top, Top Overlay, Mechanical 3, 7, 13 are in use here already (%s other footprints)'
       % ', '.join(str(len(others.get(k, ()))) for k in sorted(mine)))
    return bad


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--dir', help='project folder holding zulu_a7.PcbLib (required)')
    ap.add_argument('--dry-run', action='store_true', help='build and compare the new library, do not install it')
    ap.add_argument('--check', action='store_true', help='only read the library and check the footprint in it')
    a = ap.parse_args()
    if not a.dir:
        stop('give the project folder with --dir')
    dst = os.path.join(a.dir, 'zulu_a7.PcbLib')
    for p in (dst, SRC):
        if not os.path.isfile(p):
            stop('%s not found' % p)
    old, src = streams(dst), streams(SRC)
    if a.check:
        if NAME + '/Data' not in old:
            sys.exit('FAIL: %s is not in the library' % NAME)
        bad = check_footprint(old)
        copied = all(old.get(k) == v for k, v in src.items() if k.split('/')[0] == NAME)
        print(('ok   ' if copied else 'note ') + 'the footprint is %s the one of the Asar library'
              % ('byte for byte' if copied else 'not byte for byte'))
        print('X3_MOLEX_LIB CHECK %s, md5 %s' % ('FAIL' if bad else 'PASS', md5(dst)))
        sys.exit(1 if bad else 0)
    head, names = split_names(old[LIB])
    if NAME in names or any(k.split('/')[0] == NAME for k in old):
        stop('%s is already in the library (already applied?)' % NAME)
    if md5(dst) != LIB_MD5:
        stop('the library is %s, not the Rev 5 one %s' % (md5(dst)[:8], LIB_MD5[:8]))
    if hashlib.md5(src.get(NAME + '/Data', b'')).hexdigest() != SRC_DATA_MD5:
        stop('the source footprint is not the reviewed one')
    if any(k.startswith('SectionKeys') for k in list(old) + list(src)):
        stop('a SectionKeys stream exists: long names need a mapping this script does not write')
    if old['Library/LayerKindMapping/Data'] != src['Library/LayerKindMapping/Data']:
        stop('the two libraries map their mechanical layers differently')
    line = [x for x in split_toc(src[TOC]) if x.startswith(b'Name=%s|' % NAME.encode())]
    if len(line) != 1:
        stop('the source library has %d description lines for the footprint' % len(line))
    want = dict(old)
    want.update({k: v for k, v in src.items() if k.split('/')[0] == NAME})
    want[LIB] = join_names(head, names + [NAME])
    want[TOC] = join_toc(split_toc(old[TOC]) + line)
    if check_footprint(want):
        stop('the footprint does not pass its own check')

    work = tempfile.mkdtemp(prefix='x3_molex_lib_')
    try:
        tmp, new = os.path.join(work, 'work.PcbLib'), os.path.join(work, 'new.PcbLib')
        shutil.copyfile(dst, tmp)
        s = pythoncom.StgOpenStorage(SRC, None, MODE_R, None, 0)
        d = pythoncom.StgOpenStorage(tmp, None, MODE_RW, None, 0)
        s.MoveElementTo(NAME, d, NAME, sc.STGMOVE_COPY)
        write(d, LIB, want[LIB])
        write(d, TOC, want[TOC])
        d.Commit(0)
        out = pythoncom.StgCreateDocfile(new, sc.STGM_CREATE | sc.STGM_READWRITE | sc.STGM_SHARE_EXCLUSIVE, 0)
        d.CopyTo(None, None, out)           # compact copy
        out.Commit(0)
        del out, d, s
        got = streams(new)
        if got != want:
            stop('streams differ: %s' % sorted(k for k in set(got) | set(want) if got.get(k) != want.get(k)))
        touched = sorted(k for k in set(got) | set(old) if got.get(k) != old.get(k))
        print('streams new or changed: %s' % ', '.join(touched))
        if a.dry_run:
            print('dry run OK: the new library compares equal to the expected one, nothing installed')
            return
        if os.path.samefile(a.dir, LIVE):
            if os.path.exists(BACKUP):
                stop('%s already exists' % BACKUP)
            os.makedirs(os.path.dirname(BACKUP), exist_ok=True)
            shutil.copy2(dst, BACKUP)
        shutil.copyfile(new, dst)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    if streams(dst) != want:
        sys.exit('FAILED: read-back differs, restore the backup')
    print('%d footprints (was %d), %s added, every other footprint unchanged, md5 %s'
          % (len(names) + 1, len(names), NAME, md5(dst)))


if __name__ == '__main__':
    main()
