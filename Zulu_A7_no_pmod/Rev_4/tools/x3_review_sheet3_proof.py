"""Proof for tools/x3_review_sheet3_text.py on no-PMOD Rev 4 (2026-12-03, port of Fab B Rev 2's review pinning).

    python tools/x3_review_sheet3_proof.py        exit code 0 = every check passed

BEFORE = backups/zulu_a7_3.SchDoc.pre-x3-review (md5 f44ba0de, sheet 3 as committed in 4021b26) with the project's
other six sheets; AFTER = the project sheets. Netlists come from Asar_feather/Rev_1/tools/sch_netlist.py.
 1. Pinning: sheet 3 == BEFORE + the script's EDITS, record for record (each edit applied once); the header is
    unchanged (same record count, so the same Weight); every other OLE stream of the file is byte-identical.
 2. Only records 42, 43 (text frames) and 17922 (note line 4) differ from BEFORE, and only in Text.
 3. BEFORE -> AFTER netlist identical (every net keeps its name and its pins).
 4. No sheet text (0-6) still carries the retired SD ball plan (R2/T1/T2, byte group T0, R9 damping, A4 on D17) or
    the CMD0 presence test, and the edited frames do not wrap.
 5. The balls the new text names match the board (U1 pads) and both XDCs (the script's own check_balls()).
"""
import hashlib
import os
import re
import shutil
import sys
import tempfile

import olefile

HERE = os.path.dirname(os.path.abspath(__file__))
REV = os.path.dirname(HERE)
PRJ = os.path.join(REV, 'Imported zulu_a7.PrjPcb')
REPO = os.path.dirname(os.path.dirname(REV))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, 'Asar_feather', 'Rev_1', 'tools'))
import sch_netlist  # noqa: E402
from schdoc import field, read_stream, split  # noqa: E402
import x3_review_sheet3_text as X  # noqa: E402

FAIL = []
RETIRED = re.compile(r'R2/T1/T2|byte group T0|R9 damping|on D17, still bank 14|R2 T1 T2 U1 V2 W2|in firmware \(CMD0\)')
EXPECT = {42: {'Text'}, 43: {'Text'}, 17922: {'Text'}}


def check(ok, msg):
    print(('PASS  ' if ok else 'FAIL  ') + msg)
    if not ok:
        FAIL.append(msg)


def md5(path):
    with open(path, 'rb') as f:
        return hashlib.md5(f.read()).hexdigest()


def fields_of(b):
    out = {}
    for part in b.rstrip(b'\x00').split(b'|'):
        if b'=' in part:
            k, v = part.split(b'=', 1)
            out[k.decode('latin-1')] = v.decode('latin-1')
    return out


def main():
    check(md5(X.BACKUP) == X.MD5_BEFORE, 'backup md5 %s == the committed pre-review sheet %s' % (md5(X.BACKUP), X.MD5_BEFORE))
    print('      sheet 3 md5 now %s' % md5(X.SHEET))
    base = split(read_stream(X.BACKUP))
    cur = split(read_stream(X.SHEET))
    out, done = X.apply_edits(base)
    check(done == [1] * len(X.EDITS) and [b for _, b in out] == [b for _, b in cur],
          'sheet 3 == backup + the %d EDITS (each applied once), every record body identical' % len(X.EDITS))
    changed = {}
    for i, ((_, a), (_, b)) in enumerate(zip(base, cur)):
        if a != b:
            fa, fb = fields_of(a), fields_of(b)
            changed[i] = {k for k in set(fa) | set(fb) if fa.get(k) != fb.get(k)}
    check(len(base) == len(cur) and changed == EXPECT, 'records %d -> %d; changed %s (expected %s)'
          % (len(base), len(cur), {k: sorted(v) for k, v in changed.items()}, {k: sorted(v) for k, v in EXPECT.items()}))
    check(int(field(cur[0][1], 'Weight')) == len(cur) - 1, 'header Weight %s = %d records - 1'
          % (field(cur[0][1], 'Weight'), len(cur)))
    for i in sorted(changed):
        print('      #%d %s' % (i, field(cur[i][1], 'Text')[:160].replace('~1', ' / ')))
    oa, ob = olefile.OleFileIO(X.BACKUP), olefile.OleFileIO(X.SHEET)
    try:
        sa, sb = sorted('/'.join(e) for e in oa.listdir()), sorted('/'.join(e) for e in ob.listdir())
        others = [s for s in sa if s != 'FileHeader']
        same = sa == sb and all(oa.openstream(s).read() == ob.openstream(s).read() for s in others)
    finally:
        oa.close()
        ob.close()
    check(same, 'other OLE streams byte-identical (%s)' % ', '.join(others))
    # netlist
    with tempfile.TemporaryDirectory() as tmp:
        for n in range(7):
            src = X.BACKUP if n == 3 else os.path.join(PRJ, 'zulu_a7_%d.SchDoc' % n)
            shutil.copy2(src, os.path.join(tmp, 'zulu_a7_%d.SchDoc' % n))
        before = sch_netlist.build(tmp)
    after = sch_netlist.build(PRJ)
    norm = {k: sorted(v) for k, v in before.items()}
    check(norm == {k: sorted(v) for k, v in after.items()}, 'netlist BEFORE == AFTER (%d nets, %d pins)'
          % (len(after), sum(len(v) for v in after.values())))
    # retired text, frame wrap
    retired = []
    for n in range(7):
        for i, (h, b) in enumerate(split(read_stream(os.path.join(PRJ, 'zulu_a7_%d.SchDoc' % n)))):
            t = field(b, 'Text')
            if t and RETIRED.search(t):
                retired.append((n, i, RETIRED.search(t).group(0)))
    check(not retired, 'no sheet text carries the retired SD ball plan or the CMD0 presence test %s' % (retired or ''))
    wraps = []
    for i in changed:
        b = cur[i][1]
        if field(b, 'RECORD') == '28':
            cap, segs = X.frame_lines(b)
            nb = len(X.frame_lines(base[i][1])[1])
            if len(segs) != nb or max(len(s.rstrip()) for s in segs) > cap:
                wraps.append((i, cap, [len(s.rstrip()) for s in segs]))
    check(not wraps, 'edited frames keep their line count and every line fits the frame %s' % (wraps or ''))
    try:
        X.check_balls()
        check(True, 'balls named by the text == board U1 pads == si/vivado/zulu_a7_no_pmod.xdc == vivado/zulu_a7_pins.xdc; '
                    'no R9 on the board')
    except SystemExit as e:
        check(False, 'check_balls: %s' % e)
    print('ALL CHECKS PASSED' if not FAIL else '%d CHECK(S) FAILED' % len(FAIL))
    return 1 if FAIL else 0


if __name__ == '__main__':
    sys.exit(main())
