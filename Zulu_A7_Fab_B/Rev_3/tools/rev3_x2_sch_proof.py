"""Proof for tools/rev3_x2_sch.py (Fab B Rev 3, 2026-12-09: X2 strip / landing text for the 9 + 11 split).

    python -B tools/rev3_x2_sch_proof.py              after the write: BEFORE = backups/zulu_a7_{1,2}.SchDoc.pre-rev3-x2,
                                                      AFTER = the project sheets
    python -B tools/rev3_x2_sch_proof.py --dry-run    nothing written anywhere: BEFORE = the sheets rev3_x2_sch.py plans
                                                      on, AFTER = its edits applied in memory (2026-12-10: plus
                                                      tools/rev3_x2_frame_sch.py's frame fix)
    python -B tools/rev3_x2_sch_proof.py --sheet2 PATH   as the first form, but AFTER sheet 2 is read from PATH (e.g.
                                                      the preview rev3_x2_frame_sch.py --preview writes)

Exit code 0 = every check passed. The other five sheets are the project's in both cases. Netlists come from
Asar_feather/Rev_1/tools/sch_netlist.py (flat project; Altium's wire / pin / junction rules), fed the BEFORE / AFTER
records of sheets 1 and 2 through its sheet_objects(path, recs).
 1. Netlist BEFORE == AFTER, every net name and pin; X2's 40 pins carry the nets the new NOTE and frame name
    (+3.3V / +1.8V / +1.0V = VCC3V3 / VCC1V8 / VCC1V0), X4 1/2 = VBATT / GND.
 2. Record diff: same record count; exactly 124 records change on sheet 2 (41 x MANF# / SPEC / NOTE + the frame
    RQLMHDNL) and 1 on sheet 1 (X4 NOTE PVBJVFNU); in each, only the Text value changes (the body with its Text
    field removed is byte-identical, so field order is kept); AFTER == rev3_x2_sch.apply_edits(BEFORE) record for
    record.
 3. Structure: Weight = record count - 1, every body NUL-terminated, every owner before its child, the OwnerIndex and
    UniqueID sequences unchanged, no new duplicate UniqueID (sheet 1 keeps its one, BWLGLMAY).
 4. After the write: the project file's FileHeader stream == join(AFTER) and every other OLE stream is byte-identical
    to the backup's. (Dry run: AFTER survives join / split unchanged.)
 5. No text (Text, Description, ComponentDescription) on sheets 0-6 still states the Rev 2 strip set or landing
    (PRPC010, 1x10, 10 + 10, pins 10 and 11, pins 30 and 31, 34.29..26.67, four identical, 2.54 mm west, X1 / X4
    centred on x 30.48); BEFORE had them.
 6. The new MANF# equals the string tools/generate_jlcpcb_assembly.py check_loose() builds from LOOSE_PARTS['X2'], and
    its (quantity, MPN) pairs and pin runs equal X2_STRIPS (the SPEC names each run).
 7. The frame keeps its 14 lines and no line is longer than the frame holds (Courier New 8, 4.275 units / char).
 8. (2026-12-10, review of the Rev 3 release) The frame is tall enough for its lines: lines x 8.02 units (the line
    pitch measured on the exported PDF, rev3_x2_frame_sch.PITCH) <= Corner.Y - Location.Y. The 14-line frame in 80
    units failed this (Altium printed lines 1-10 only). tools/rev3_x2_frame_sch.py grows it to 99 units and reflows
    the same text into 12 lines; checks 2 and 7 accept either stage of the frame (rev3_x2_sch.py's 14 lines, or the
    frame script's Location.Y / Corner.Y / Text on top), check 8 decides.
 9. (2026-12-10) The frame keeps 10 units clear of every drawn object on sheet 2 (rev3_x2_frame_sch.room: record
    coordinates, texts sized large). The 80-unit frame sat 5.8 units from X2's 'ZULU-CONN' comment by that measure.
"""
import argparse
import hashlib
import os
import re
import sys

import olefile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rev3_x2_sch as W  # noqa: E402  (puts Asar_feather/Rev_1/tools on sys.path behind HERE)
import rev3_x2_frame_sch as F  # noqa: E402  (2026-12-10: the frame height fix, check 8)
import sch_netlist  # noqa: E402
from schdoc import field, join, owner, read_stream, split  # noqa: E402
import sync_sch_common as C  # noqa: E402

FAIL = []
SHEETS = ['zulu_a7_%d.SchDoc' % n for n in range(7)]
TEXT_KEYS = ('Text', 'Description', 'ComponentDescription')
RETIRED = re.compile(r'PRPC010|\b1x10\b|10 \+ 10|pins 10 and 11|pins 30 and 31|34\.29\.\.26\.67|four identical|'
                     r'2\.54 mm west|centred on x 30\.48')
# X2 pin -> net the new NOTE / frame state (rows, runs and signal names), with the netlist's supply names
X2_NETS = {1: 'GND', 2: 'CHAN-CLK', 17: 'GND', 18: 'VCC3V3', 19: 'VCC1V8', 20: 'VCC1V0', 21: 'GND', 22: 'VU',
           23: 'RST#', 39: 'ANALOG-IO0', 40: 'ANALOG-IO1'}
X2_NETS.update({p: 'CHAN%d' % (p - 3) for p in range(3, 17)})       # CHAN0..CHAN6 (3-9), CHAN7..CHAN13 (10-16)
X2_NETS.update({p: 'CHAN%d' % (p - 10) for p in range(24, 39)})     # CHAN14..CHAN19 (24-29), CHAN20..CHAN28 (30-38)
X4_NETS = {'1': 'VBATT', '2': 'GND'}
EXPECT_CHANGED = {W.S1: 1, W.S2: 3 * W.X2_GATES + 1}


def check(ok, msg):
    print(('PASS  ' if ok else 'FAIL  ') + msg)
    if not ok:
        FAIL.append(msg)


def md5(path):
    with open(path, 'rb') as f:
        return hashlib.md5(f.read()).hexdigest()


def netlist(over):
    orig = sch_netlist.sheet_objects

    def so(path, recs=None):
        return orig(path, over.get(os.path.basename(path), recs))
    sch_netlist.sheet_objects = so
    try:
        return sch_netlist.build(W.PRJ)
    finally:
        sch_netlist.sheet_objects = orig


def texts(recs):
    for i, (h, b) in enumerate(recs):
        for k in TEXT_KEYS:
            t = field(b, k)
            if t:
                yield i, k, t


def structure(name, before, after):
    ok = int(field(after[0][1], 'Weight')) == len(after) - 1 and all(b.endswith(b'\x00') for _, b in after)
    ok &= all(owner(b) is None or owner(b) <= 0 or owner(b) < i for i, (_, b) in enumerate(after))
    seq = lambda R, k: [field(b, k) for _, b in R]  # noqa: E731
    same_owner = seq(before, 'OwnerIndex') == seq(after, 'OwnerIndex')
    same_uid = seq(before, 'UniqueID') == seq(after, 'UniqueID')
    dup_b, dup_a = C.duplicate_uids(before), C.duplicate_uids(after)
    check(ok and same_owner and same_uid and dup_a <= dup_b,
          '%s structure: %d records, Weight %s, NULs, owners before children, OwnerIndex / UniqueID sequences '
          'unchanged %s/%s, duplicate UniqueIDs %s (before %s)'
          % (name, len(after), field(after[0][1], 'Weight'), same_owner, same_uid, sorted(dup_a), sorted(dup_b)))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--dry-run', action='store_true', help='prove the planned edit in memory; reads only')
    ap.add_argument('--sheet2', metavar='PATH', help='read AFTER sheet 2 from PATH instead of the project sheet')
    args = ap.parse_args()
    if args.dry_run and args.sheet2:
        ap.error('--sheet2 is for the after-the-write form (BEFORE = the backups), not --dry-run')
    after_path = {W.S1: os.path.join(W.PRJ, W.S1), W.S2: os.path.abspath(args.sheet2 or os.path.join(W.PRJ, W.S2))}

    if args.dry_run:
        P = W.plan()
        before, after = P['base'], dict(P['out'])
        after[W.S2] = F.apply_fix(after[W.S2])         # 2026-12-10: the frame script runs after rev3_x2_sch.py
        src = {s: ('backups/%s%s' % (s, W.SUFFIX) if P['have_bak'][s] else 'project') for s in (W.S1, W.S2)}
        print('DRY RUN: BEFORE = %s, AFTER = rev3_x2_sch edits + rev3_x2_frame_sch fix in memory; nothing is written'
              % src)
    else:
        before, after = {}, {}
        for s in (W.S1, W.S2):
            bak = os.path.join(W.BAK, s + W.SUFFIX)
            if not os.path.exists(bak):
                raise SystemExit('no %s: run tools/rev3_x2_sch.py --write first, or use --dry-run' % bak)
            before[s] = split(read_stream(bak))
            after[s] = split(read_stream(after_path[s]))
        print('BEFORE = backups/*%s, AFTER = %s' % (W.SUFFIX, 'the project sheets' if not args.sheet2 else
                                                    'the project sheet 1 + sheet 2 from %s' % after_path[W.S2]))
        if args.sheet2:
            print('INFO  AFTER %s md5 %s (%s)' % (W.S2, md5(after_path[W.S2]), after_path[W.S2]))
    for s in (W.S1, W.S2):
        path = os.path.join(W.BAK, s + W.SUFFIX) if not args.dry_run else os.path.join(W.PRJ, s)
        print('INFO  %s md5 %s (%s; Rev 2 copy %s)' % (s, md5(path), 'backup' if not args.dry_run else 'project',
                                                     W.MD5_BEFORE[s]))

    # 1. netlist
    nb, na = netlist(before), netlist(after)
    check(nb == na, 'netlist BEFORE == AFTER: %d nets, %d pins, every name and pin identical'
          % (len(na), sum(len(v) for v in na.values())))
    x2 = {int(p): n for n, pins in na.items() for (r, p) in pins if r == 'X2'}
    x4 = {p: n for n, pins in na.items() for (r, p) in pins if r == 'X4'}
    check(x2 == X2_NETS, 'X2 pins 1-40 carry the nets the new text names (%s)'
          % ({k: (x2.get(k), v) for k, v in X2_NETS.items() if x2.get(k) != v} or 'all 40'))
    check(x4 == X4_NETS, 'X4 pin 1 / 2 = %s / %s' % (x4.get('1'), x4.get('2')))

    # 2. record diff, 3. structure, 7. frame
    want1, want2, _ = W.apply_edits(before[W.S1], before[W.S2])
    # 2026-12-10: the frame is in one of two stages -- as rev3_x2_sch.py wrote it, or grown and reflowed by
    # rev3_x2_frame_sch.py on top; checks 2 and 7 accept either, check 8 (height) tells them apart
    fi = F.frame_index(want2)
    want2f = F.apply_fix(want2)
    fixed = after[W.S2][fi][1] == want2f[fi][1]
    print('INFO  frame %s: %s' % (W.FRAME_UID, 'grown and reflowed by rev3_x2_frame_sch.py' if fixed else
                                  'as rev3_x2_sch.py wrote it (or other): no frame fix'))
    want = {W.S1: want1, W.S2: want2f if fixed else want2}
    tgt = W.targets(before[W.S1], before[W.S2])
    for s in (W.S1, W.S2):
        B, A = before[s], after[s]
        check(len(B) == len(A), '%s: record count %d -> %d' % (s, len(B), len(A)))
        changed = [i for i, ((_, a), (_, b)) in enumerate(zip(B, A)) if a != b]
        uids = {field(B[i][1], 'UniqueID') for i in changed}
        check(len(changed) == EXPECT_CHANGED[s] and uids == set(tgt[s]),
              '%s: %d records changed (expected %d), all and only the targets %s'
              % (s, len(changed), EXPECT_CHANGED[s], sorted({v for v in tgt[s].values()})))
        check(all(W.body_only_text_changed(B[i][1], A[i][1]) or (s == W.S2 and i == fi and fixed and
                                                                F.only_frame_fields_changed(B[i][1], A[i][1]))
                  for i in changed),
              '%s: only the Text value changed in each changed record (rest of the body byte-identical)%s'
              % (s, '; the frame also Location.Y / Corner.Y' if s == W.S2 and fixed else ''))
        check([b for _, b in A] == [b for _, b in want[s]], '%s: AFTER == %s record for record'
              % (s, 'rev3_x2_frame_sch.apply_fix(apply_edits(BEFORE))' if s == W.S2 and fixed else 'apply_edits(BEFORE)'))
        structure(s, B, A)
    for i, (h, b) in enumerate(after[W.S2]):
        if field(b, 'UniqueID') == W.FRAME_UID:
            segs = field(b, 'Text').split('~1')
            cap = (int(field(b, 'Corner.X')) + int(field(b, 'Corner.X_Frac') or 0) / 1e5
                   - int(field(b, 'Location.X'))) / W.CHAR_UNITS
            longest = max(len(x.rstrip()) for x in segs)
            n_lines = len(F.NEW_LINES) if fixed else W.FRAME_LINES
            check(len(segs) == n_lines and longest <= cap,
                  'frame %s: %d lines (expected %d), longest %d characters, holds %.0f'
                  % (W.FRAME_UID, len(segs), n_lines, longest, cap))
            print('      ' + '\n      '.join(segs))
            # 8. height: Altium prints only the lines that fit whole (ClipToRect=T)
            x0, y0, x1, y1 = F.frame_box(b)
            check(F.need(segs) <= y1 - y0,
                  'frame %s height: %d lines x %.2f units (measured pitch, Courier New 8) need %.1f, the frame is %.1f '
                  '(Location.Y %.0f .. Corner.Y %.0f)' % (W.FRAME_UID, len(segs), F.PITCH, F.need(segs), y1 - y0, y0, y1))
            # 9. room: nothing drawn within F.CLEAR of the frame
            hit, _, _ = F.room(after[W.S2], (x0, y0, x1, y1))
            check(not hit, 'frame %s: no drawn object on sheet 2 within %.0f units %s'
                  % (W.FRAME_UID, F.CLEAR, ['#%d R%s %s %.1f' % (o[0], o[1], o[3], d) for d, o in hit[:5]] or ''))

    # 4. OLE streams
    if args.dry_run:
        check(all([b for _, b in split(join(after[s]))] == [b for _, b in after[s]] for s in (W.S1, W.S2)),
              'AFTER survives join / split unchanged (OLE stream check: after the write)')
    else:
        for s in (W.S1, W.S2):
            fb, fa = olefile.OleFileIO(os.path.join(W.BAK, s + W.SUFFIX)), olefile.OleFileIO(after_path[s])
            lb, la = sorted(fb.listdir()), sorted(fa.listdir())
            same = lb == la and all(fb.openstream(x).read() == fa.openstream(x).read()
                                    for x in lb if x != ['FileHeader'])
            check(same and fa.openstream('FileHeader').read() == join(after[s]),
                  '%s: FileHeader == join(AFTER); other streams %s byte-identical to the backup'
                  % (s, ['/'.join(x) for x in lb if x != ['FileHeader']]))
            fb.close()
            fa.close()

    # 5. retired phrases on all seven sheets
    hits_b, hits_a = [], []
    for s in SHEETS:
        rb = before.get(s) or split(read_stream(os.path.join(W.PRJ, s)))
        ra = after.get(s) or rb
        hits_b += [(s, i, k, sorted(set(RETIRED.findall(t)))) for i, k, t in texts(rb) if RETIRED.search(t)]
        hits_a += [(s, i, k, sorted(set(RETIRED.findall(t)))) for i, k, t in texts(ra) if RETIRED.search(t)]
    n_tgt = sum(EXPECT_CHANGED.values())
    check(len(hits_b) == n_tgt and {(s, i) for s, i, _, _ in hits_b} == {(s, i) for s in (W.S1, W.S2) for i, (
          (_, a), (_, b)) in enumerate(zip(before[s], after[s])) if a != b},
          'BEFORE: %d texts state the Rev 2 strips / landing, exactly the %d edited records (41 x MANF# / SPEC / NOTE, '
          'frame, X4 NOTE)' % (len(hits_b), n_tgt))
    check(not hits_a, 'AFTER: no text on sheets 0-6 states the Rev 2 strips / landing %s' % (hits_a[:5] or ''))

    # 6. the assembly generator's tables
    import generate_jlcpcb_assembly as GA
    manf = {field(b, 'Text') for h, b in after[W.S2] if field(b, 'UniqueID') in tgt[W.S2]
            and tgt[W.S2][field(b, 'UniqueID')] == 'X2 MANF#'}
    spec = {field(b, 'Text') for h, b in after[W.S2] if field(b, 'UniqueID') in tgt[W.S2]
            and tgt[W.S2][field(b, 'UniqueID')] == 'X2 SPEC'}
    loose = ' + '.join('%dx %s' % (q, m) for m, _, q in GA.LOOSE_PARTS['X2'])
    pairs = sorted((len(runs), mpn) for mpn, _, _, _, runs in GA.X2_STRIPS)
    parsed = sorted((int(q), m) for q, m in re.findall(r'(\d+)x (\S+)', next(iter(manf))))
    named = all(('%s 1x%d for pins %s' % (mpn, n, ' and '.join('%d-%d' % r for r in runs))) in next(iter(spec))
                for mpn, n, _, _, runs in GA.X2_STRIPS)
    check(manf == {loose} and parsed == pairs and len(spec) == 1 and named,
          'MANF# %s == generate_jlcpcb_assembly LOOSE_PARTS %r; (qty, MPN) %s == X2_STRIPS; SPEC names each run'
          % (sorted(manf), loose, parsed))

    print('\n%s: %d failed check(s)' % ('FAIL' if FAIL else 'ALL PASS', len(FAIL)))
    sys.exit(1 if FAIL else 0)


if __name__ == '__main__':
    main()
