"""Tape-out fixes 2026-12-11: the PcbDoc's copies of the parameters sch_fix.py changed (docs/tapeout_fixes_2026-12-11.md).

asar_feather.PcbDoc keeps each component's schematic parameters in PrimitiveParameters/Data: groups of a header
record (|PRIMITIVEID=...|ID=Component#<index into Components6>|...|COUNT=n) followed by n records |NAME=..|VALUE=..|.
Three values change, each to a string of the same length, inside the group of the right component:
  C165 MANF#  GRM0335C1H331JA01D -> GRM0335C1E331JA01D
  C165 SPEC   C0G 50V ... -> C0G 25V ...
  U2   SPEC   "... exposed pad (not internally grounded; left without a net) ..." -> "... = pin EP, on GND ..."
Equal lengths keep every record length and the stream size, so nothing else in the file moves. The stream is rewritten
through the compound-file API (schdoc.write_stream). Run with the PcbDoc CLOSED in Altium, from Rev_2:

    python -B tools/route/tapeout_fix/pcb_params.py            (dry run)
    python -B tools/route/tapeout_fix/pcb_params.py --apply    (backs up to backups/asar_feather.PcbDoc.pre-tapeout-fix)
"""
import hashlib
import os
import shutil
import struct
import sys

import olefile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(os.path.dirname(HERE))
ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
sys.path.insert(0, HERE)
import pythoncom  # noqa: E402
from win32com import storagecon  # noqa: E402
from sch_fix import C165, U2_SPEC_NEW, U2_SPEC_OLD  # noqa: E402

PCB = os.path.join(ROOT, 'Asar_feather.PrjPcb', 'asar_feather.PcbDoc')
BAK = os.path.join(ROOT, 'backups', 'asar_feather.PcbDoc.pre-tapeout-fix')
STREAM = 'PrimitiveParameters/Data'
EXPECTED_MD5 = 'e9c20db0f5a9b5d4a6c516d41db688b7'    # the 2026-12-06 release board
CHANGES = [('C165', 'MANF#', C165[0][0], C165[0][1]),
           ('C165', 'SPEC', C165[1][0], C165[1][1]),
           ('U2', 'SPEC', U2_SPEC_OLD, U2_SPEC_NEW)]


def write_sub_stream(path, data, storage, name):
    """schdoc.write_stream for a stream inside a sub-storage (PrimitiveParameters/Data)."""
    mode = storagecon.STGM_READWRITE | storagecon.STGM_SHARE_EXCLUSIVE
    stg = pythoncom.StgOpenStorage(path, None, mode, None, 0)
    sub = stg.OpenStorage(storage, None, mode, None, 0)
    stm = sub.OpenStream(name, None, mode, 0)
    stm.SetSize(len(data))
    stm.Seek(0, 0)
    stm.Write(data)
    stm.Commit(0)
    stm = None
    sub.Commit(0)
    sub = None
    stg.Commit(0)


def records(d):
    out, i = [], 0
    while i + 4 <= len(d):
        n = struct.unpack('<I', d[i:i + 4])[0]
        out.append((i + 4, d[i + 4:i + 4 + n]))
        i += 4 + n
    assert i == len(d)
    return out


def comp_index(f):
    rows = [r for r in f.openstream('Components6/Data').read().decode('latin-1').split('\x00') if 'PATTERN=' in r]
    return {dict(x.split('=', 1) for x in r.strip('|').split('|') if '=' in x)['SOURCEDESIGNATOR']: k
            for k, r in enumerate(rows)}


def patch(d, comps):
    recs = records(d)
    owner, left = None, 0
    hits = []
    data = bytearray(d)
    for off, body in recs:
        if body.startswith(b'|PRIMITIVEID='):
            kv = dict(x.split(b'=', 1) for x in body.strip(b'|\x00').split(b'|') if b'=' in x)
            owner, left = kv[b'ID'].decode(), int(kv[b'COUNT'])
            continue
        assert left > 0, (off, body[:60])
        left -= 1
        for ref, name, old, new in CHANGES:
            rec = b'|NAME=%s|VALUE=%s|' % (name.encode(), old.encode())
            if body.startswith(rec):
                if owner != 'Component#%d' % comps[ref]:
                    raise ValueError('%s %s found under %s, expected Component#%d' % (ref, name, owner, comps[ref]))
                k = off + len(b'|NAME=%s|VALUE=' % name.encode())
                assert bytes(data[k:k + len(old)]) == old.encode()
                data[k:k + len(new)] = new.encode()
                hits.append((ref, name))
    if sorted(hits) != sorted((r, n) for r, n, _, _ in CHANGES):
        raise ValueError('expected one hit each for %s, got %s' % ([(r, n) for r, n, _, _ in CHANGES], hits))
    return bytes(data)


def main():
    md5 = hashlib.md5(open(PCB, 'rb').read()).hexdigest()
    if md5 != EXPECTED_MD5:
        raise SystemExit('refusing: PcbDoc MD5 %s, expected %s' % (md5, EXPECTED_MD5))
    f = olefile.OleFileIO(PCB)
    d = f.openstream(STREAM).read()
    comps = comp_index(f)
    f.close()
    new = patch(d, comps)
    assert len(new) == len(d)
    print('3 parameter values patched in memory (C165 MANF#, C165 SPEC, U2 SPEC); stream %d bytes unchanged in size'
          % len(d))
    if '--apply' not in sys.argv:
        print('dry run: nothing written (use --apply)')
        return
    if os.path.exists(BAK):
        if hashlib.md5(open(BAK, 'rb').read()).hexdigest() != EXPECTED_MD5:
            raise SystemExit('refusing: %s exists and is not the 2026-12-06 board' % BAK)
    else:
        shutil.copy2(PCB, BAK)
    write_sub_stream(PCB, new, *STREAM.split('/'))
    f = olefile.OleFileIO(PCB)
    back = f.openstream(STREAM).read()
    others_same = all(f.openstream(s).read() == olefile.OleFileIO(BAK).openstream(s).read()
                      for s in ['/'.join(p) for p in f.listdir()] if s != STREAM)
    f.close()
    assert back == new, 'read-back differs'
    assert others_same, 'another stream changed'
    print('APPLIED: backup %s (MD5 %s); new PcbDoc MD5 %s; every other stream byte-identical'
          % (os.path.relpath(BAK, ROOT), md5, hashlib.md5(open(PCB, 'rb').read()).hexdigest()))


if __name__ == '__main__':
    main()
