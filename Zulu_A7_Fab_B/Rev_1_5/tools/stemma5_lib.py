"""Fab B Rev 5 (2026-12-15, plan D of docs/stemma_study.md): footprint JST-SM04B-SRSS-TB for X5 in the project PcbLib.

    python -B tools/stemma5_lib.py --dir <folder with zulu_a7.PcbLib> [--dry-run]

Port of Zulu_A7_no_pmod/Rev_3/tools/lib_add_x5.py. Altium must not hold the library while this runs; --dir has no default on
purpose. The source is the no-PMOD Rev 4 library, which Altium itself saved with this footprint in it (pads, silk,
pin-1 dot, extruded 3D body; no model, texture or font section is involved).

A PcbLib is an OLE file: one storage per footprint, Library/Data (header record, then the footprint name list) and
Library/ComponentParamsTOC/Data (one text line per footprint, copied from the source library here). The storage is copied as
it is. All work happens on a temporary file that replaces the library only after every stream was compared; on the live
project folder the old file is first copied to backups/zulu_a7.PcbLib.pre-stemma5. A second run is refused.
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

REV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(os.path.dirname(REV))
LIVE = os.path.join(REV, 'Imported zulu_a7.PrjPcb')
SRC = os.path.join(REPO, 'Zulu_A7_no_pmod', 'Rev_4', 'Imported zulu_a7.PrjPcb', 'zulu_a7.PcbLib')
NAME = 'JST-SM04B-SRSS-TB'
SRC_DATA_MD5 = '2f51de44a6517cb25429c2e00d3ba048'       # md5 of the footprint's Data stream in SRC
LIB, TOC = 'Library/Data', 'Library/ComponentParamsTOC/Data'
MODE_R = sc.STGM_READ | sc.STGM_SHARE_DENY_WRITE
MODE_RW = sc.STGM_READWRITE | sc.STGM_SHARE_EXCLUSIVE


def stop(msg):
    sys.exit('REFUSED, nothing written: ' + msg)


def streams(path):
    with olefile.OleFileIO(path) as f:
        return {'/'.join(e): f.openstream(e).read() for e in f.listdir()}


def split_names(data):
    """(header record with its length word, [footprint names])"""
    first = 4 + struct.unpack('<I', data[:4])[0]
    n, i, out = struct.unpack('<I', data[first:first + 4])[0], first + 4, []
    for _ in range(n):
        ln = struct.unpack('<I', data[i:i + 4])[0]
        out.append(data[i + 5:i + 4 + ln].decode('latin-1'))
        i += 4 + ln
    if i != len(data):
        stop('the footprint name list does not end Library/Data')
    return data[:first], out


def join_names(head, names):
    return head + struct.pack('<I', len(names)) + b''.join(
        struct.pack('<I', len(n) + 1) + bytes([len(n)]) + n.encode('latin-1') for n in names)


def split_toc(data):
    if struct.unpack('<I', data[:4])[0] != len(data) - 4 or not data.endswith(b'\r\n\x00'):
        stop('ComponentParamsTOC has an unknown layout')
    return data[4:-1].split(b'\r\n')[:-1]


def join_toc(lines):
    body = b''.join(x + b'\r\n' for x in lines) + b'\x00'
    return struct.pack('<I', len(body)) + body


def write(root, path, data):
    *dirs, leaf = path.split('/')
    chain = [root]                  # a storage dies with its parent: keep every level open
    for d in dirs:
        chain.append(chain[-1].OpenStorage(d, None, MODE_RW, None, 0))
    st = chain[-1].OpenStream(leaf, None, MODE_RW, 0)
    st.SetSize(len(data))
    st.Write(data)
    st.Commit(0)
    del st
    while len(chain) > 1:
        chain.pop().Commit(0)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--dir', help='project folder holding zulu_a7.PcbLib (required)')
    ap.add_argument('--dry-run', action='store_true', help='build and compare the new library, do not install it')
    a = ap.parse_args()
    if not a.dir:
        stop('give the project folder with --dir')
    dst = os.path.join(a.dir, 'zulu_a7.PcbLib')
    for p in (dst, SRC):
        if not os.path.isfile(p):
            stop('%s not found' % p)
    old, src = streams(dst), streams(SRC)
    head, names = split_names(old[LIB])
    if NAME in names or any(k.split('/')[0] == NAME for k in old):
        stop('%s is already in the library (already applied?)' % NAME)
    if hashlib.md5(src.get(NAME + '/Data', b'')).hexdigest() != SRC_DATA_MD5:
        stop('the source footprint is not the reviewed one')
    if any(k.startswith('SectionKeys') for k in list(old) + list(src)):
        stop('a SectionKeys stream exists: long names need a mapping this script does not write')
    line = [x for x in split_toc(src[TOC]) if x.startswith(b'Name=%s|' % NAME.encode())]
    if len(line) != 1:
        stop('the source library has %d description lines for the footprint' % len(line))
    want = dict(old)
    want.update({k: v for k, v in src.items() if k.split('/')[0] == NAME})
    want[LIB] = join_names(head, names + [NAME])
    want[TOC] = join_toc(split_toc(old[TOC]) + line)

    work = tempfile.mkdtemp(prefix='stemma5_lib_')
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
        if a.dry_run:
            print('dry run OK: the new library compares equal to the expected one, nothing installed')
            return
        if os.path.samefile(a.dir, LIVE):
            bak = os.path.join(REV, 'backups', 'zulu_a7.PcbLib.pre-stemma5')
            if os.path.exists(bak):
                stop('%s already exists' % bak)
            os.makedirs(os.path.dirname(bak), exist_ok=True)
            shutil.copy2(dst, bak)
        shutil.copyfile(new, dst)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    if streams(dst) != want:
        sys.exit('FAILED: read-back differs, restore the backup')
    with open(dst, 'rb') as f:
        print('%d footprints (was %d), %s added, every other footprint unchanged, md5 %s'
              % (len(names) + 1, len(names), NAME, hashlib.md5(f.read()).hexdigest()))


if __name__ == '__main__':
    main()
