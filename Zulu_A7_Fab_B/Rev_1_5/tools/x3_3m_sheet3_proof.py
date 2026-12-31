"""Proof for tools/x3_3m_sheet3.py (2026-12-03, X3 Hirose DM3D-SF -> 3M 2908-05WB-MG on zulu_a7_3.SchDoc).

    python tools/x3_3m_sheet3_proof.py        exit code 0 = every check passed

BEFORE = backups/zulu_a7_3.SchDoc.pre-x3 with the project's other six sheets, AFTER = the project sheets,
SOURCE = Zulu_A7_no_pmod/Rev_4 (read only).  Netlists come from Asar_feather/Rev_1/tools/sch_netlist.py (flat
project; Altium's wire / pin / junction rules).
 1. BEFORE -> AFTER netlist: exactly the single-pin nets N$X3-A and N$X3-B disappear; every other net keeps its name
    and its pins.
 2. X3's pin -> net map equals no-PMOD Rev 4's (12 pins, same nets).
 3. Record diff BEFORE -> AFTER (alignment on bodies without OwnerIndex, owners checked): exactly 12 records changed
    with exactly the expected fields, 5 deleted, 0 inserted; Weight = record count, NULs, owners before children, no
    new duplicate UniqueIDs; the file's other OLE streams are byte-identical.
 4. X3's subtree against no-PMOD Rev 4's (tools/sch_recdiff.py, --norm): only the PinUniqueId children of G3/G4,
    which this sheet never had, differ; the note lines match but for line 1's date.
 5. No text on sheets 0-6 still describes the Hirose part / its card-detect switch, and none states which way the
    card opens.
2026-12-03 review: tools/x3_review_sheet3_text.py then reworded note line 4 (CMD8/ACMD41), the microSD text frame
(record 43: SD balls, pull-up wording, R9 on its own line) and the MASTER SPI BOOT frame (record 42: SD pins, SDRAM A4
on R3); checks 3 and 4 expect those edits, and
 6. sheet 3 equals backups/zulu_a7_3.SchDoc.pre-x3-review with that script's EDITS applied, record for record, and no
    sheet text still carries the retired SD ball plan (R2/T1/T2, byte group T0, R9 damping, A4 on D17).
"""
import difflib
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
SHEET = os.path.join(PRJ, 'zulu_a7_3.SchDoc')
BACKUP = os.path.join(REV, 'backups', 'zulu_a7_3.SchDoc.pre-x3')
REPO = os.environ.get('ZULU_REPO') or os.path.dirname(os.path.dirname(REV))
SRC_PRJ = os.path.join(REPO, 'Zulu_A7_no_pmod', 'Rev_4', 'Imported zulu_a7.PrjPcb')
MD5_BEFORE = '324869524f2e0ab87feaa1f1797fa2d0'

sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, 'Asar_feather', 'Rev_1', 'tools'))
import sch_netlist  # noqa: E402
from schdoc import field, owner, read_stream, split  # noqa: E402
import sch_recdiff  # noqa: E402  (TARGET tools; imports sync_sch_common)

FAIL = []
EXPECT_CHANGED = {   # label -> fields that must change (and nothing else)
    'component X3': {'ComponentDescription', 'AllPinCount'},
    'X3 param DeviceName': {'Text'}, 'X3 param MANF': {'Text'}, 'X3 param MANF#': {'Text'},
    'X3 param MOUSER#': {'Text'}, 'X3 param Comment': {'Text'}, 'X3 param SPEC': {'Text'},
    'X3 model': {'ModelName'},
    'note (70,590)': {'Text'}, 'note (70,580)': {'Text'}, 'note (70,570)': {'Text'}, 'note (70,560)': {'Text'},
    'R28 #42': {'Text'},     # 2026-12-03 fix check: MASTER SPI BOOT frame (SD pins, SDRAM A4 ball)
    'R28 #43': {'Text'},     # 2026-12-03 review: tools/x3_review_sheet3_text.py (SD balls, pull-up wording)
}
from x3_review_sheet3_text import BACKUP as REVIEW_BACKUP, EDITS as REVIEW_EDITS, apply_edits  # noqa: E402
RETIRED = re.compile(r'R2/T1/T2|byte group T0|R9 damping|on D17, still bank 14|R2 T1 T2 U1 V2 W2')
EXPECT_DELETED = ['X3 pin A', 'X3 pin B', 'X3 param HRS#', 'NoERC (345,787)', 'NoERC (355,787)']
STALE = re.compile(r'DM3|Hirose|\bHRS\b|609-0025|card.detect switch A|switch A/B|SW_A|SW_B|push-pull|no eject', re.I)
SD_TEXT = re.compile(r'microSD|micro-SD|\bX3\b|SD card|card socket|\bcard\b', re.I)
DIRECTION = re.compile(r'\b(west|east|north|south|edge|mouth|faces|facing|opening|opens)\b', re.I)
TEXT_KEYS = ('Text', 'ComponentDescription', 'Description')


def check(ok, msg):
    print(('PASS  ' if ok else 'FAIL  ') + msg)
    if not ok:
        FAIL.append(msg)


def md5(path):
    with open(path, 'rb') as f:
        return hashlib.md5(f.read()).hexdigest()


def canon(nets):
    return {('N$' + ','.join(sorted('%s-%s' % p for p in v)) if k.startswith('N$') else k): frozenset(v)
            for k, v in nets.items()}


def label(R, i):
    b = R[i][1]
    r = field(b, 'RECORD')
    o = owner(b)
    comp = None
    while o is not None and o > 0:
        if field(R[o][1], 'RECORD') == '1':
            comp = o
            break
        o = owner(R[o][1])
    if r == '1' and field(b, 'LibReference') == 'MICROSD_CONDM3D-SF':
        return 'component X3'
    if comp is not None and field(R[comp][1], 'LibReference') == 'MICROSD_CONDM3D-SF':
        if r == '2':
            return 'X3 pin %s' % field(b, 'Designator')
        if r == '41':
            return 'X3 param %s' % field(b, 'Name')
        if r == '45':
            return 'X3 model'
        return 'X3 record %s' % r
    if r == '4':
        return 'note (%s,%s)' % (field(b, 'Location.X'), field(b, 'Location.Y'))
    if r == '22':
        return 'NoERC (%s,%s)' % (field(b, 'Location.X'), field(b, 'Location.Y'))
    return 'R%s #%d' % (r, i)


def fields_of(b):
    out = {}
    for part in b.rstrip(b'\x00').split(b'|'):
        if b'=' in part:
            k, v = part.split(b'=', 1)
            out[k.decode('latin-1')] = v.decode('latin-1')
    return out


def norm(b):
    return re.sub(rb'\|OwnerIndex=-?\d+', b'', b)


def structure(R, allowed):
    ok = int(field(R[0][1], 'Weight')) == len(R) - 1
    seen, dup = set(), set()
    for i, (h, b) in enumerate(R):
        ok &= b.endswith(b'\x00')
        o = owner(b)
        if o is not None and o > 0:
            ok &= o < i
        u = field(b, 'UniqueID')
        if u:
            (dup if u in seen else seen).add(u)
    return ok and not (dup - allowed), dup


def netlists():
    with tempfile.TemporaryDirectory() as tmp:
        for n in range(7):
            src = BACKUP if n == 3 else os.path.join(PRJ, 'zulu_a7_%d.SchDoc' % n)
            shutil.copy2(src, os.path.join(tmp, 'zulu_a7_%d.SchDoc' % n))
        before = sch_netlist.build(tmp)
    after = sch_netlist.build(PRJ)
    source = sch_netlist.build(SRC_PRJ)
    print('nets: before %d, after %d' % (len(before), len(after)))
    check(before.get('N$X3-A') == [('X3', 'A')] and before.get('N$X3-B') == [('X3', 'B')],
          'BEFORE: X3-A and X3-B are unconnected single-pin nets')
    exp = {k: v for k, v in before.items() if k not in ('N$X3-A', 'N$X3-B')}
    same = canon(exp) == canon(after)
    check(same, 'BEFORE -> AFTER: only N$X3-A / N$X3-B removed; all %d other nets keep name and pins' % len(exp))
    if not same:
        a, b = canon(exp), canon(after)
        for k in sorted(set(a) | set(b)):
            if a.get(k) != b.get(k):
                print('    %s: expected %s | after %s' % (k, sorted(a.get(k, ()))[:6], sorted(b.get(k, ()))[:6]))
    pins_after = sorted(p for v in after.values() for p in v)
    pins_before = sorted(p for v in before.values() for p in v)
    check(sorted(set(pins_before) - set(pins_after)) == [('X3', 'A'), ('X3', 'B')] and set(pins_after) <= set(pins_before),
          'pins removed: X3-A, X3-B; none added (%d -> %d pins)' % (len(pins_before), len(pins_after)))

    def x3map(nets):
        return {p[1]: k for k, v in nets.items() for p in v if p[0] == 'X3'}
    ma, ms = x3map(after), x3map(source)
    check(ma == ms and len(ma) == 12, 'X3 pin -> net after == no-PMOD Rev 4: %s'
          % ' '.join('%s:%s' % (k, ma[k]) for k in sorted(ma, key=lambda s: (len(s), s))))
    if ma != ms:
        print('    no-PMOD Rev 4: %s' % ms)


def recdiff():
    A, B = split(read_stream(BACKUP)), split(read_stream(SHEET))
    sm = difflib.SequenceMatcher(None, [norm(b) for h, b in A], [norm(b) for h, b in B], autojunk=False)
    amap, changed, deleted, inserted = {}, [], [], []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == 'equal' or (tag == 'replace' and i2 - i1 == j2 - j1):
            for k in range(i2 - i1):
                amap[i1 + k] = j1 + k
                if tag == 'replace':
                    changed.append((i1 + k, j1 + k))
        else:
            deleted += list(range(i1, i2))
            inserted += list(range(j1, j2))
    # a record edited next to a deletion lands in an unequal 'replace' block: pair it back by UniqueID, or for a
    # parameter by its Name under the same (mapped) owner
    for j in list(inserted):
        bj = B[j][1]
        for i in deleted:
            bi = A[i][1]
            same_uid = field(bi, 'UniqueID') and field(bi, 'UniqueID') == field(bj, 'UniqueID')
            same_par = (field(bi, 'RECORD') == field(bj, 'RECORD') == '41' and field(bi, 'Name') == field(bj, 'Name')
                        and amap.get(owner(bi)) == owner(bj))
            if same_uid or same_par:
                deleted.remove(i)
                inserted.remove(j)
                amap[i] = j
                changed.append((i, j))
                break
    bad = 0
    for i, j in amap.items():
        oa, ob = owner(A[i][1]), owner(B[j][1])
        if (oa is None or oa <= 0) != (ob is None or ob <= 0) or (oa and oa > 0 and amap.get(oa) != ob):
            bad += 1
    got = {}
    for i, j in changed:
        if i == 0:
            fa, fb = fields_of(A[0][1]), fields_of(B[0][1])
            check({k for k in set(fa) | set(fb) if fa.get(k) != fb.get(k)} == {'Weight'}
                  and int(fb['Weight']) == len(B) - 1, 'header: only Weight changed, %s -> %s'
                  % (fa.get('Weight'), fb.get('Weight')))
            continue
        fa, fb = fields_of(A[i][1]), fields_of(B[j][1])
        got[label(A, i)] = {k for k in set(fa) | set(fb) if fa.get(k) != fb.get(k) and k != 'OwnerIndex'}
    ok, dup = structure(B, structure(A, set())[1])
    check(bad == 0 and ok, 'AFTER structure: Weight %s = %d records - 1, NULs, owners before children, owners map '
          'consistently, no new duplicate UniqueIDs' % (field(B[0][1], 'Weight'), len(B)))
    check(got == EXPECT_CHANGED, '%d records changed, exactly the expected fields: %s'
          % (len(got), '; '.join('%s %s' % (k, '/'.join(sorted(v))) for k, v in sorted(got.items()))))
    dl = sorted(label(A, i) for i in deleted)
    check(dl == sorted(EXPECT_DELETED) and not inserted, '%d deleted (%s), %d inserted; records %d -> %d'
          % (len(dl), ', '.join(dl), len(inserted), len(A), len(B)))
    for i, j in sorted(changed):
        if i == 0:
            continue
        fa, fb = fields_of(A[i][1]), fields_of(B[j][1])
        for k in sorted(got.get(label(A, i), ())):
            print('      %-22s %s: %r -> %r' % (label(A, i), k, fa.get(k), fb.get(k)))
    oa, ob = olefile.OleFileIO(BACKUP), olefile.OleFileIO(SHEET)
    try:
        sa, sb = sorted('/'.join(e) for e in oa.listdir()), sorted('/'.join(e) for e in ob.listdir())
        others = [s for s in sa if s != 'FileHeader']
        same = sa == sb and all(oa.openstream(s).read() == ob.openstream(s).read() for s in others)
    finally:
        oa.close()
        ob.close()
    check(same, 'other OLE streams byte-identical (%s)' % ', '.join(others))


def versus_source():
    sch_recdiff.Sheet.NORM = True
    T = sch_recdiff.Sheet(SHEET)
    S = sch_recdiff.Sheet(os.path.join(SRC_PRJ, 'zulu_a7_3.SchDoc'))
    it, is_ = T.comps[('X3', '1')], S.comps[('X3', '1')]
    comp_diff = sch_recdiff.fdiff(S.sig(S.recs[is_]), T.sig(T.recs[it]))
    ct, cs = T.comp_children(it), S.comp_children(is_)
    only_s = sorted(set(cs) - set(ct), key=str)
    only_t = sorted(set(ct) - set(cs), key=str)
    diff = [(k, sch_recdiff.fdiff(cs[k], ct[k])) for k in sorted(set(cs) & set(ct), key=str)
            if sch_recdiff.fdiff(cs[k], ct[k])]
    pre = [('param', 'Pin:G3', 'PinUniqueId'), ('param', 'Pin:G4', 'PinUniqueId')]
    check(not comp_diff and not diff and not only_t and only_s == pre,
          'X3 subtree vs no-PMOD Rev 4 (%d vs %d records): identical but for no-PMOD\'s G3/G4 PinUniqueId (never on '
          'this sheet)%s' % (len(ct) + 1, len(cs) + 1, '' if not (comp_diff or diff or only_t or only_s != pre)
                             else ' -- %s %s %s %s' % (comp_diff, diff, only_t, only_s)))

    def notes(sh):
        return {r.get('LOCATION.Y'): r.get('TEXT') for r in sh.recs
                if r.get('RECORD') == '4' and r.get('LOCATION.X') == '70' and r.get('LOCATION.Y') in ('590', '580', '570', '560')}
    nt, ns = notes(T), notes(S)
    for rtype, (x, y), old, new in REVIEW_EDITS:     # the review reworded line 4 here; no-PMOD Rev 4 keeps the old one
        if rtype == '4' and x == '70' and y in ns:
            ns[y] = ns[y].replace(old, new)
    ok = all(nt[y] == ns[y] for y in ('580', '570', '560')) and nt['590'][10:] == ns['590'][10:] \
        and (nt['590'][:10], ns['590'][:10]) == ('2026-12-03', '2026-11-24')
    check(ok, 'note lines 2-4 == no-PMOD Rev 4 (line 4 after the review rewording); line 1 differs only in its date '
          '(2026-12-03 here, 2026-11-24 there)')

    def noerc(sh):
        return sorted((r.get('LOCATION.X'), r.get('LOCATION.Y')) for r in sh.recs if r.get('RECORD') == '22'
                      and r.get('LOCATION.Y') == '787' and r.get('LOCATION.X') in ('345', '355'))
    check(noerc(T) == noerc(S) == [], 'no No-ERC left on (345,787) / (355,787), as on no-PMOD Rev 4')


def texts():
    stale, direction = [], []
    for n in range(7):
        R = split(read_stream(os.path.join(PRJ, 'zulu_a7_%d.SchDoc' % n)))
        for i, (h, b) in enumerate(R):
            if field(b, 'RECORD') == '41' and field(b, 'Name') in ('PinUniqueId', 'HiddenNetName'):
                continue
            for k in TEXT_KEYS:
                t = field(b, k)
                if not t:
                    continue
                if STALE.search(t) and not (n == 3 and t.endswith('(was Hirose DM3D-SF)')) \
                        and not (n == 1 and 'MINI USB' in t):
                    stale.append((n, i, t[:100]))
                if SD_TEXT.search(t) and DIRECTION.search(t):
                    direction.append((n, i, t[:100]))
    check(not stale, 'no text on sheets 0-6 still describes the Hirose socket or its switch (allowed: sheet 3 note '
          'line 1 "(was Hirose DM3D-SF)", sheet 1 mini-USB "hirose.co.jp" source link) %s' % (stale or ''))
    check(not direction, 'no X3/microSD text states a card-opening direction %s' % (direction or ''))


def review_pin():
    base = split(read_stream(REVIEW_BACKUP))
    out, done = apply_edits(base)
    cur = split(read_stream(SHEET))
    same = done == [1] * len(REVIEW_EDITS) and [b for _, b in out] == [b for _, b in cur]
    check(same, 'sheet 3 == %s + the review EDITS (%d edits, each once), every record body identical'
          % (os.path.basename(REVIEW_BACKUP), len(REVIEW_EDITS)))
    retired = []
    for n in range(7):
        for i, (h, b) in enumerate(split(read_stream(os.path.join(PRJ, 'zulu_a7_%d.SchDoc' % n)))):
            t = field(b, 'Text')
            if t and RETIRED.search(t):
                retired.append((n, i, RETIRED.search(t).group(0)))
    check(not retired, 'no sheet text carries the retired SD ball plan (R2/T1/T2, byte group T0, R9 damping, A4 on '
          'D17) %s' % (retired or ''))


def main():
    check(md5(BACKUP) == MD5_BEFORE, 'backup md5 %s (pre-change, = origin/master ef21493)' % md5(BACKUP))
    print('      sheet 3 md5 now %s' % md5(SHEET))
    netlists()
    recdiff()
    versus_source()
    texts()
    review_pin()
    print('ALL CHECKS PASSED' if not FAIL else '%d CHECK(S) FAILED' % len(FAIL))
    return 1 if FAIL else 0


if __name__ == '__main__':
    sys.exit(main())
