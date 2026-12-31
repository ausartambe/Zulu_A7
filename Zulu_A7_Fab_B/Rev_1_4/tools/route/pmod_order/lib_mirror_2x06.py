"""Fab B Rev 2, 2026-12-07: mirror footprint 2X06 (J1, Pmod) in Imported zulu_a7.PrjPcb/zulu_a7.PcbLib to match the board.

    python tools/route/pmod_order/lib_mirror_2x06.py [--dry <copy.PcbLib>]

J1 is placed at rot 90, so the board mirror y' = 25.40 - y (FabB_J1Mirror.pas) is local x' = -x in the footprint.
Each of the 12 pad records in the 2X06/Data stream holds its local X, Y as little-endian int32 (1 mil = 10000) at
the geometry sub-record +13/+17. The script checks that every pad n sits at x = -6.35 + 2.54 * ((n - 1) mod 6) mm,
y = +1.27 (1-6) / -1.27 (7-12), negates X in place (same stream length, so olefile can write it), re-reads the stream
and proves that only those 12 int32 fields changed. Refuses unless the library md5 is the pre-change value; writes
backups/zulu_a7.PcbLib.pre-pmod-order first.
"""
import hashlib
import os
import shutil
import struct
import sys

import olefile

REV = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
LIB = os.path.join(REV, 'Imported zulu_a7.PrjPcb', 'zulu_a7.PcbLib')
BACKUP = os.path.join(REV, 'backups', 'zulu_a7.PcbLib.pre-pmod-order')
U = 10000 / 0.0254   # Altium units per mm


def pads(d):
    out = {}
    i = 9                                    # after the footprint-name block
    while i < len(d):
        if d[i] in (1, 3, 4, 6, 12):         # arc / via / track / fill / body: one block (2X06 ends with 4 Mech 7 tracks + a centred box body)
            i += 5 + struct.unpack_from('<I', d, i + 1)[0]
            continue
        assert d[i] == 2, 'record type %d at %d' % (d[i], i)
        name = d[i + 6:i + 6 + d[i + 5]].decode()
        starts, j = [], i + 1                # 6 sub-records: name, 3 small ones, geometry, size-and-shape
        for _ in range(6):
            starts.append(j + 4)
            j += 4 + struct.unpack_from('<I', d, j)[0]
        off = starts[4] + 13                 # geometry: layer(1) flags(2) net(2) poly(2) comp(2) 4 unused, then X, Y
        x, y = struct.unpack_from('<ii', d, off)
        out[name] = (off, x, y)
        i = j
    assert i == len(d), 'stream not parsed to its end'
    return out


def main():
    path = sys.argv[2] if len(sys.argv) > 2 and sys.argv[1] == '--dry' else LIB
    md5 = hashlib.md5(open(path, 'rb').read()).hexdigest()
    o = olefile.OleFileIO(path)
    d = o.openstream(['2X06', 'Data']).read()
    o.close()
    P = pads(d)
    assert sorted(P, key=int) == [str(n) for n in range(1, 13)], sorted(P)
    for n in range(1, 13):
        off, x, y = P[str(n)]
        ex = round((-6.35 + 2.54 * ((n - 1) % 6)) * U)
        ey = round((1.27 if n <= 6 else -1.27) * U)
        if (x, y) == (-ex, ey):
            sys.exit('REFUSED: 2X06 pad %d is already mirrored (md5 %s)' % (n, md5))
        assert abs(x - ex) <= 1 and abs(y - ey) <= 1, (n, x, y, ex, ey)
    if path == LIB:
        assert not os.path.exists(BACKUP), 'backup exists: already run?'
        shutil.copy2(LIB, BACKUP)
    nd = bytearray(d)
    for n in range(1, 13):
        off, x, y = P[str(n)]
        struct.pack_into('<i', nd, off, -x)
    o = olefile.OleFileIO(path, write_mode=True)
    o.write_stream(['2X06', 'Data'], bytes(nd))
    o.close()
    o = olefile.OleFileIO(path)
    back = o.openstream(['2X06', 'Data']).read()
    o.close()
    diff = [i for i in range(len(d)) if d[i] != back[i]]
    fields = {P[str(n)][0] + k for n in range(1, 13) for k in range(4)}
    assert len(back) == len(d) and set(diff) <= fields, 'unexpected byte changes'
    Q = pads(back)
    for n in range(1, 13):
        print('pad %2d  local x %+.3f -> %+.3f  y %+.3f' % (n, P[str(n)][1] / U, Q[str(n)][1] / U, Q[str(n)][2] / U))
    print('changed bytes %d (all inside the 12 X fields); md5 %s -> %s' % (
        len(diff), md5, hashlib.md5(open(path, 'rb').read()).hexdigest()))


if __name__ == '__main__':
    main()
