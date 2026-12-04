"""Copy the 3M 2908-05WB-MG microSD footprint '3M-2908-05WB-MG' VERBATIM from the no-PMOD Rev 4 project library into
the Fab B Rev 2 project library zulu_a7.PcbLib (2026-12-03, X3 swap). CLOSE zulu_a7.PcbLib in Altium first.

    python tools/route/x3_3m/lib_add_x3_3m.py                 (real run: TARGET library, backup first)
    python tools/route/x3_3m/lib_add_x3_3m.py --dst COPY.PcbLib   (dry run on a copy)

Same method as Zulu_A7_no_pmod/Rev_4/tools/lib_add_x5.py (used on no-PMOD Rev 3 for X5, whose ECO then placed it):
an Altium PcbLib is an OLE compound file with one storage per footprint plus Library/Data, whose first record is the
library header and whose tail is the footprint name list (uint32 count, then per name: uint32 length, byte length,
name). The footprint storage is copied with IStorage.MoveElementTo(STGMOVE_COPY), the name appended to the list, the
count raised, and the whole file compacted with CopyTo into a new docfile. Nothing else in the library changes.

SOURCE is never opened in place: it is first copied to a temporary file (the copy's MD5 must equal REV4_LIB_MD5,
the Rev 4 library that holds the footprint the Rev 4 board was built from) and the storage is read from that copy.
Refuses if the footprint is already in the destination, if the destination cannot be opened exclusively (Altium has
it open), or if the copied storage does not compare byte-for-byte equal to Rev 4's afterwards.

The footprint (drawn on Rev 4 by tools/NoPmodX3_3M.pas, TS-2197-02 sheet 3): 12 Top pads -- contacts 1-8 0.80 x 1.50
at 1.10 pitch (#2 0.40 to the rear, #4/#6 0.20 to the mouth), G1/G2 lock pins 1.40 x 1.90, G3/G4 shell tabs
1.80 x 1.40 --, a 14.00 x 14.20 Mechanical 3 outline and a 0.12 mm Top Overlay outline broken around the pads,
height 1.85 mm. It carries NO 3D body (PcbLib scripts cannot add one; tools/FabB_X3Body.pas adds the board bodies)
and NO keepout (the copper-prohibition strip is a board-level keepout: tools/FabB_X3Keepout.pas).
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
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))          # .../Zulu_A7_Fab_B/Rev_2
DST = os.path.join(ROOT, 'Imported zulu_a7.PrjPcb', 'zulu_a7.PcbLib')
REV4_LIB = 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_no_pmod/Rev_4/Imported zulu_a7.PrjPcb/zulu_a7.PcbLib'
REV4_LIB_MD5 = '9cf6d3d53cbf9a997331aba2357d283a'
NAME = '3M-2908-05WB-MG'
MODE_R = sc.STGM_READ | sc.STGM_SHARE_EXCLUSIVE
MODE_RW = sc.STGM_READWRITE | sc.STGM_SHARE_EXCLUSIVE


def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


def names(data):
    first = struct.unpack('<I', data[:4])[0]
    tail = data[4 + first:]
    n = struct.unpack('<I', tail[:4])[0]
    i, out = 4, []
    for _ in range(n):
        ln = struct.unpack('<I', tail[i:i + 4])[0]
        out.append(tail[i + 5:i + 4 + ln].decode('latin-1'))
        i += 4 + ln
    assert i == len(tail), 'name list does not end the stream'
    return first, out


def streams(path, top):
    """{relative stream path: bytes} of one top-level storage"""
    f = olefile.OleFileIO(path)
    out = {'/'.join(e[1:]): f.openstream(e).read() for e in f.listdir() if e[0] == top}
    f.close()
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dst', default=DST)
    ap.add_argument('--src', default=REV4_LIB)
    ap.add_argument('--no-backup', action='store_true')
    a = ap.parse_args()
    tmpd = tempfile.mkdtemp(prefix='x3lib_')
    src = os.path.join(tmpd, 'rev4_zulu_a7.PcbLib')
    shutil.copy2(a.src, src)
    if md5(src) != REV4_LIB_MD5:
        sys.exit('REFUSED: the Rev 4 library copy is md5 %s, expected %s' % (md5(src), REV4_LIB_MD5))
    f = olefile.OleFileIO(a.dst)
    if [NAME] in [e[:1] for e in f.listdir()]:
        sys.exit('REFUSED: %s already in %s' % (NAME, a.dst))
    data = f.openstream(['Library', 'Data']).read()
    tops_before = sorted({e[0] for e in f.listdir()})
    before = {'/'.join(e): f.openstream(e).read() for e in f.listdir()}
    f.close()
    first, lst = names(data)
    assert NAME not in lst
    if a.dst == DST and not a.no_backup:
        bak = os.path.join(ROOT, 'backups', 'zulu_a7.PcbLib.pre-x3-3m')
        if not os.path.exists(bak):
            shutil.copy2(a.dst, bak)
            print('backup', bak, md5(bak))
    tmp = a.dst + '.tmp'
    try:
        s = pythoncom.StgOpenStorage(src, None, MODE_R, None, 0)
        d = pythoncom.StgOpenStorage(a.dst, None, MODE_RW, None, 0)
    except pythoncom.com_error as e:
        sys.exit('REFUSED: cannot open the libraries exclusively (close zulu_a7.PcbLib in Altium): %s' % (e,))
    s.MoveElementTo(NAME, d, NAME, sc.STGMOVE_COPY)
    lib = d.OpenStorage('Library', None, MODE_RW, None, 0)
    lst.append(NAME)
    tail = struct.pack('<I', len(lst)) + b''.join(
        struct.pack('<I', len(n) + 1) + bytes([len(n)]) + n.encode('latin-1') for n in lst)
    new = data[:4 + first] + tail
    st = lib.OpenStream('Data', None, MODE_RW, 0)
    st.SetSize(len(new))
    st.Write(new)
    st.Commit(0)
    del st, lib
    d.Commit(0)
    out = pythoncom.StgCreateDocfile(tmp, sc.STGM_CREATE | sc.STGM_READWRITE | sc.STGM_SHARE_EXCLUSIVE, 0)
    d.CopyTo(None, None, out)
    out.Commit(0)
    del out, d, s
    os.replace(tmp, a.dst)
    # verify: the name list, the storage byte-for-byte, every other storage untouched
    f = olefile.OleFileIO(a.dst)
    _, chk = names(f.openstream(['Library', 'Data']).read())
    tops_after = sorted({e[0] for e in f.listdir()})
    after = {'/'.join(e): f.openstream(e).read() for e in f.listdir()}
    f.close()
    same = streams(a.dst, NAME) == streams(src, NAME)
    rest = {k: v for k, v in after.items() if not k.startswith(NAME + '/') and k != 'Library/Data'}
    others = rest == {k: v for k, v in before.items() if k != 'Library/Data'} and tops_after == sorted(tops_before + [NAME])
    hdr = after['Library/Data'][:4 + first] == before['Library/Data'][:4 + first]
    ok = NAME in chk and same and others and hdr
    print('%d footprints, %s listed: %s, storage identical to Rev 4 (%d streams): %s, every other stream unchanged '
          '(%d): %s, library header unchanged: %s' % (len(chk), NAME, NAME in chk, len(streams(src, NAME)), same,
                                                     len(rest), others, hdr))
    print('destination', a.dst, md5(a.dst))
    shutil.rmtree(tmpd, ignore_errors=True)
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
