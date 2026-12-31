"""2026-12-07 J1 pin-1 dot (docs/pmod_order.md): copy ONLY the 2X06 footprint storage from Make PCB Library's output
into the project library, so the library gains the J1 dot and keeps everything else (incl. the unused DM3D-SF footprint
that Make PCB Library drops). Writes a compacted copy; the caller swaps it in after the checks.

    python merge_2x06.py <old zulu_a7.PcbLib> <Make PCB Library output> <out.PcbLib>
"""
import hashlib
import os
import shutil
import sys

import olefile
import pythoncom
from win32com import storagecon as sc

OLD, NEW, OUT = (os.path.abspath(p) for p in sys.argv[1:4])
FP = '2X06'
WORK = OUT + '.work'
if os.path.exists(OUT) or os.path.exists(WORK):
    raise SystemExit('REFUSED: %s or its work file exists' % OUT)
shutil.copy2(OLD, WORK)
mode_rw = sc.STGM_READWRITE | sc.STGM_SHARE_EXCLUSIVE
src = pythoncom.StgOpenStorage(NEW, None, sc.STGM_READ | sc.STGM_SHARE_DENY_WRITE, None, 0)
dst = pythoncom.StgOpenStorage(WORK, None, mode_rw | sc.STGM_TRANSACTED, None, 0)
dst.DestroyElement(FP)
src.MoveElementTo(FP, dst, FP, sc.STGMOVE_COPY)
dst.Commit(0)
out = pythoncom.StgCreateDocfile(OUT, sc.STGM_CREATE | mode_rw, 0)
dst.CopyTo(None, None, out)
out.Commit(0)
del out, dst, src
os.remove(WORK)

def streams(p):
    o = olefile.OleFileIO(p)
    r = {'/'.join(s): o.openstream(s).read() for s in o.listdir()}
    o.close()
    return r
a, b, c = streams(OLD), streams(NEW), streams(OUT)
bad = []
for k in sorted(set(a) | set(c)):
    want = b.get(k) if k.split('/')[0] == FP else a.get(k)
    if c.get(k) != want:
        bad.append(k)
for k in b:
    if k.split('/')[0] == FP and c.get(k) != b[k]:
        bad.append(k)
if bad:
    raise SystemExit('MERGE CHECK FAILED: %s' % bad)
print('merged %s: %d streams, every %s/* stream = Make PCB Library output, every other stream = old library' % (OUT, len(c), FP))
print('md5', hashlib.md5(open(OUT, 'rb').read()).hexdigest())
