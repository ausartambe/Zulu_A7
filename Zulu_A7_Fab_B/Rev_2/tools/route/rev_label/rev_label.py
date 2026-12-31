"""Bottom Overlay label REV 3.0 -> REV 2.0 on Fab B Rev 7 (2026-12-30).

The PcbDoc holds the string twice: Texts6/Data (one byte per letter) and WideStrings6/Data (UTF-16). One digit, so every record keeps
its length. Place, size, stroke, font and mirror are other fields of the record and stay. Every other stream stays byte-identical
(asserted), so copper, masks, paste, Top legend, drills and placement are those of board fee381b0 (2026-12-27).

Run with the PcbDoc CLOSED in Altium, from Rev_2:
    python -B tools/route/rev_label/rev_label.py            (dry run: checks, writes nothing)
    python -B tools/route/rev_label/rev_label.py --apply    (backups/pre-rev20_2026-12-30/)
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
PCB = os.path.join(ROOT, 'Imported zulu_a7.PrjPcb', 'zulu_a7_fab_b.PcbDoc')
BACKUP = os.path.join(ROOT, 'backups', 'pre-rev20_2026-12-30')
BEFORE = 'fee381b0d327c96eb450c58cff0cfc68'
OLD, NEW = 'REV 3.0', 'REV 2.0'
# stream: how it writes the string, with the length in front so that a longer text cannot match
FORMS = {'Texts6/Data': lambda s: bytes([len(s) + 1, 0, 0, 0, len(s)]) + s.encode('latin-1'),
         'WideStrings6/Data': lambda s: (2 * len(s) + 2).to_bytes(4, 'little') + s.encode('utf-16-le') + b'\0\0'}


def md5(path):
    with open(path, 'rb') as f:
        return hashlib.md5(f.read()).hexdigest()


def streams(path):
    f = olefile.OleFileIO(path)
    try:
        return {'/'.join(p): f.openstream(p).read() for p in f.listdir()}
    finally:
        f.close()


def write_streams(path, new):
    mode = storagecon.STGM_READWRITE | storagecon.STGM_SHARE_EXCLUSIVE
    root = pythoncom.StgOpenStorage(path, None, mode, None, 0)
    for name, data in new.items():
        *folder, leaf = name.split('/')
        stg = root.OpenStorage(folder[0], None, mode, None, 0) if folder else root
        stm = stg.OpenStream(leaf, None, mode, 0)
        stm.Seek(0, 0)
        stm.Write(data)
        stm.Commit(0)
        stm = None
        if stg is not root:
            stg.Commit(0)
        stg = None
    root.Commit(0)


def count(S, text):
    return {k: n for k, v in S.items() if (n := v.count(text.encode('latin-1')) + v.count(text.encode('utf-16-le')))}


def main():
    if md5(PCB) != BEFORE:
        raise SystemExit('refusing: the board is not that of 2026-12-27 (md5 %s)' % md5(PCB))
    S = streams(PCB)
    if count(S, OLD) != {k: 1 for k in FORMS} or count(S, NEW):
        raise SystemExit('refusing: %s at %s, %s at %s' % (OLD, count(S, OLD), NEW, count(S, NEW)))
    new = {}
    for name, form in FORMS.items():
        if S[name].count(form(OLD)) != 1:
            raise SystemExit('refusing: %s is not a whole string of %s' % (OLD, name))
        new[name] = S[name].replace(form(OLD), form(NEW))
        at = [i for i, (a, b) in enumerate(zip(S[name], new[name])) if a != b]
        if len(new[name]) != len(S[name]) or len(at) != 1:
            raise SystemExit('refusing: %s would change %d bytes' % (name, len(at)))
        print('%s: byte %d, %r -> %r' % (name, at[0], chr(S[name][at[0]]), chr(new[name][at[0]])))
    if '--apply' not in sys.argv:
        print('dry run: nothing written (use --apply)')
        return
    os.makedirs(BACKUP)
    shutil.copy2(PCB, BACKUP)
    write_streams(PCB, new)
    now = streams(PCB)
    if set(now) != set(S) or any(now[k] != new.get(k, S[k]) for k in S):
        shutil.copy2(os.path.join(BACKUP, os.path.basename(PCB)), PCB)
        raise SystemExit('restored the backup: the read-back differs from the plan')
    print('%d of %d streams changed, 1 byte each, md5 %s' % (len(new), len(S), md5(PCB)))


if __name__ == '__main__':
    main()
