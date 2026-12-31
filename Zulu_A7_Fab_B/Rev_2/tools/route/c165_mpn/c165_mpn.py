"""C165 (330 pF, buck-boost compensation of U8) MANF# GRM0335C1H331JA01D -> GRM0335C1H331JE01D on Fab B Rev 7.

The old number is not in Murata's catalogue. The 330 pF C0G 50 V 0201 part is GRM0335C1H331JE01D; value, voltage, size and
the SPEC text stay as they are. One letter, so every record keeps its length.

Schematic, zulu_a7_1.SchDoc: the MANF# parameter of C165. PcbDoc: its copy of that parameter (PrimitiveParameters/Data).
Every other record and stream stays byte-identical (asserted), so copper, masks, paste, legend, drills and placement are those of
board 15fb8c95 (2026-12-24).

Run with both documents CLOSED in Altium, from Rev_2:
    python -B tools/route/c165_mpn/c165_mpn.py            (dry run: checks, writes nothing)
    python -B tools/route/c165_mpn/c165_mpn.py --apply    (backups/pre-c165-mpn_2026-12-26/)
"""
import hashlib
import os
import shutil
import sys

import olefile
import pythoncom
from win32com import storagecon

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
PROJECT = os.path.join(ROOT, 'Imported zulu_a7.PrjPcb')
BACKUP = os.path.join(ROOT, 'backups', 'pre-c165-mpn_2026-12-26')
OLD, NEW = b'GRM0335C1H331JA01D', b'GRM0335C1H331JE01D'
# file, its MD5 before the edit, the stream that holds the number
EDITS = [('zulu_a7_1.SchDoc', None, 'FileHeader'),
         ('zulu_a7_fab_b.PcbDoc', '15fb8c95e6c7bf5d7244968d5c76f2e7', 'PrimitiveParameters/Data')]


def md5(path):
    return hashlib.md5(open(path, 'rb').read()).hexdigest()


def streams(path):
    f = olefile.OleFileIO(path)
    try:
        return {'/'.join(p): f.openstream(p).read() for p in f.listdir()}
    finally:
        f.close()


def write_stream(path, name, data):
    mode = storagecon.STGM_READWRITE | storagecon.STGM_SHARE_EXCLUSIVE
    root = pythoncom.StgOpenStorage(path, None, mode, None, 0)
    parts, stg = name.split('/'), root
    if len(parts) == 2:
        stg = root.OpenStorage(parts[0], None, mode, None, 0)
    stm = stg.OpenStream(parts[-1], None, mode, 0)
    stm.Seek(0, 0)
    stm.Write(data)
    stm.Commit(0)
    stm = None
    if stg is not root:
        stg.Commit(0)
    stg = None
    root.Commit(0)


def main():
    plan = []
    for name, want, stream in EDITS:
        path = os.path.join(PROJECT, name)
        if want and md5(path) != want:
            raise SystemExit('refusing: %s is not the file of 2026-12-24 (md5 %s)' % (name, md5(path)))
        S = streams(path)
        hits = {k: v.count(OLD) for k, v in S.items() if OLD in v or OLD.decode().encode('utf-16-le') in v}
        if hits != {stream: 1}:
            raise SystemExit('refusing: %s holds the number at %s, expected once in %s' % (name, hits, stream))
        i = S[stream].index(OLD)
        around = S[stream][max(0, i - 60):i + len(OLD) + 12]       # the sheet names the parameter after its text
        if b'MANF#' not in around:
            raise SystemExit('refusing: %s: the number is not a MANF# value: %r' % (name, around))
        plan.append((path, S, stream, S[stream].replace(OLD, NEW)))
        print('%s %s: %r' % (name, stream, around))
    if '--apply' not in sys.argv:
        print('dry run: nothing written (use --apply)')
        return
    os.makedirs(BACKUP)
    for path, *_ in plan:
        shutil.copy2(path, BACKUP)
    for path, S, stream, data in plan:
        write_stream(path, stream, data)
        now = streams(path)
        if set(now) != set(S) or any(now[k] != (data if k == stream else S[k]) for k in S):
            for p, *_ in plan:
                shutil.copy2(os.path.join(BACKUP, os.path.basename(p)), p)
            raise SystemExit('restored the backups: read-back of %s differs from the plan' % os.path.basename(path))
        print('%s: 1 of %d streams changed, md5 %s' % (os.path.basename(path), len(S), md5(path)))


if __name__ == '__main__':
    main()
