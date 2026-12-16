"""Tape-out fixes 2026-12-11, schematic side (docs/tapeout_fixes_2026-12-11.md).

1. asar_a7_4.SchDoc: U2 (FT2232HQ, QFN-64) gets a 65th pin, designator EP (the footprint's exposed-pad name), on GND.
   FTDI's current datasheet (Datasheet/DS_FT2232H.pdf, 2025-11-21, p57 section 8.1 note 2): "The bottom side central
   solder pad must be connected to the ground of the system." The pin is a copy of pin 51 (GND, power, pointing down,
   30 long) one 15-unit step east at (527, 592), with copies of pin 51's two child records (HiddenNetName GND,
   PinUniqueId). It is inserted right after pin 51's children, so every later OwnerIndex moves up by 3. One new wire
   (527, 562) -> (527, 552) -> (512, 552) joins its hot spot to the existing GND bus, whose vertex (512, 552) it ends
   on (Altium joins a wire end that lies on another wire). U2's SPEC parameter loses "not internally grounded; left
   without a net"; the new text has the same length, so the PcbDoc copy can be patched in place (pcb_params.py).
2. asar_a7_1.SchDoc: C165 MANF# GRM0335C1H331JA01D (no such Murata part) -> GRM0335C1E331JA01D (330 pF C0G 25 V 0201;
   the PWR_VC3_RC / PWR_FB3 node is <= 6 V), and its SPEC "C0G 50V" -> "C0G 25V". Same lengths.

Backups go to Rev_2/backups/<sheet>.pre-tapeout-fix (refuses if one exists). The netlist (tools/sch_netlist.py) is
built before and after: the only allowed change is U2-EP joining GND. Run from Rev_2:

    python -B tools/route/tapeout_fix/sch_fix.py            (dry run: checks, writes nothing)
    python -B tools/route/tapeout_fix/sch_fix.py --apply
"""
import os
import random
import re
import shutil
import string
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(os.path.dirname(HERE))
ROOT = os.path.dirname(TOOLS)
PROJECT = os.path.join(ROOT, 'Asar_feather.PrjPcb')
BACKUPS = os.path.join(ROOT, 'backups')
sys.path.insert(0, TOOLS)
from schdoc import field, join, owner, read_stream, set_field, split, write_stream  # noqa: E402
from sch_netlist import build  # noqa: E402

SHEET4 = os.path.join(PROJECT, 'asar_a7_4.SchDoc')
SHEET1 = os.path.join(PROJECT, 'asar_a7_1.SchDoc')
U2_SPEC_OLD = ('USB 2.0 Hi-Speed dual-channel UART/FIFO/MPSSE bridge, QFN-64 9 x 9 mm, 0.5 mm pitch, 4.35 mm exposed '
               'pad (not internally grounded; left without a net). Same pin numbers as FT2232HL.')
U2_SPEC_NEW = ('USB 2.0 Hi-Speed dual-channel UART/FIFO/MPSSE bridge, QFN-64 9 x 9 mm, 0.5 mm pitch, 4.35 mm exposed '
               'pad = pin EP, on GND (FTDI DS_FT2232H p57 note 2). Same pin numbers as FT2232HL.')
C165 = [('GRM0335C1H331JA01D', 'GRM0335C1E331JA01D'),
        ('C0G 50V +-5% 0201 330pF -- Type III C2', 'C0G 25V +-5% 0201 330pF -- Type III C2')]
assert len(U2_SPEC_OLD) == len(U2_SPEC_NEW)
assert all(len(a) == len(b) for a, b in C165)


def uid(taken):
    rng = random.Random('asar-tapeout-fix-2026-12-11-%d' % len(taken))
    while True:
        u = ''.join(rng.choice(string.ascii_uppercase) for _ in range(8))
        if u not in taken:
            taken.add(u)
            return u


def fix_sheet4(recs):
    """Return the new record list for asar_a7_4 and a report."""
    taken = {field(b, 'UniqueID') for h, b in recs if field(b, 'UniqueID')}
    des = [i for i, (h, b) in enumerate(recs) if field(b, 'RECORD') == '34' and field(b, 'Text') == 'U2']
    assert len(des) == 1, des
    comp = owner(recs[des[0]][1])
    assert field(recs[comp][1], 'LibReference') == 'FT2232HQ-QFN64', field(recs[comp][1], 'LibReference')
    pins = {field(b, 'Designator'): i for i, (h, b) in enumerate(recs) if field(b, 'RECORD') == '2' and owner(b) == comp}
    assert len(pins) == 64 and 'EP' not in pins, sorted(pins)
    p51 = pins['51']
    pb = recs[p51][1]
    assert (field(pb, 'Name'), field(pb, 'Electrical'), field(pb, 'PinConglomerate'), field(pb, 'Location.X'),
            field(pb, 'Location.Y'), field(pb, 'PinLength')) == ('GND', '7', '59', '512', '592', '30'), pb
    kids = [i for i, (h, b) in enumerate(recs) if owner(b) == p51]
    assert kids == [p51 + 1, p51 + 2], kids
    assert [field(recs[k][1], 'Name') for k in kids] == ['HiddenNetName', 'PinUniqueId'], kids
    # nothing else sits at (527, 592) or on the new wire's path
    for i, (h, b) in enumerate(recs):
        if field(b, 'Location.X') == '527' and field(b, 'Location.Y') in ('592', '562', '552'):
            raise ValueError('record %d already at x 527: %r' % (i, b[:120]))
    pos = p51 + 3                                  # insert after pin 51's children
    pin_uid = uid(taken)
    new_pin = set_field(set_field(set_field(set_field(pb, 'Location.X', '527'), 'Name', 'EP'), 'Designator', 'EP'),
                        'UniqueID', pin_uid)
    hid = set_field(set_field(recs[kids[0]][1], 'OwnerIndex', str(pos - 1)), 'UniqueID', uid(taken))
    puid = recs[kids[1]][1]
    puid = set_field(set_field(set_field(puid, 'OwnerIndex', str(pos - 1)), 'Location.X', '527'), 'Text', pin_uid)
    puid = set_field(puid, 'UniqueID', uid(taken))
    k = 3
    out = []
    for i, (h, b) in enumerate(recs):
        if i == pos:
            out += [[b'\0\0\0\0', new_pin], [b'\0\0\0\0', hid], [b'\0\0\0\0', puid]]
        o = owner(b)
        if o is not None and o >= pos:
            b = set_field(b, 'OwnerIndex', str(o - 1 + k))
        out.append([h, b])
    # U2's SPEC
    spec = [i for i, (h, b) in enumerate(out) if field(b, 'RECORD') == '41' and owner(b) == comp and
            field(b, 'Name') == 'SPEC']
    assert len(spec) == 1 and field(out[spec[0]][1], 'Text') == U2_SPEC_OLD, spec
    out[spec[0]][1] = set_field(out[spec[0]][1], 'Text', U2_SPEC_NEW)
    # the wire, appended (sheet-level, no owner)
    idx = max(int(field(b, 'IndexInSheet') or -1) for h, b in out if field(b, 'RECORD') == '27') + 1
    wire = ('|RECORD=27|IndexInSheet=%d|OwnerPartId=-1|LineWidth=1|Color=32768|UniqueID=%s|LocationCount=3|'
            'X1=527|Y1=562|X2=527|Y2=552|X3=512|Y3=552' % (idx, uid(taken))).encode('latin-1') + b'\0'
    out.append([b'\0\0\0\0', wire])
    out[0][1] = set_field(out[0][1], 'Weight', str(len(out) - 1))
    return out, comp, pos


def verify_sheet4(before, after, comp, pos):
    """Every pre-existing record keeps its owner (by UniqueID); Weight; distinct UniqueIDs; PinUniqueId invariant."""
    def uid_of(R, i):
        return field(R[i][1], 'UniqueID') if i is not None and i > 0 else None
    shift = {i: (i if i < pos else i + 3) for i in range(len(before))}
    for i, (h, b) in enumerate(before):
        j = shift[i]
        ob = owner(b)
        oa = owner(after[j][1])
        assert (ob is None) == (oa is None), (i, j)
        if ob is not None and ob > 0:
            assert uid_of(before, ob) == uid_of(after, oa), ('owner moved', i, j)
            if uid_of(before, ob) is None:      # owner without a UniqueID (RECORD=44 lists): compare positions
                assert shift[ob] == oa, ('owner index', i, j)
    assert int(field(after[0][1], 'Weight')) == len(after) - 1
    uids = [field(b, 'UniqueID') for h, b in after if field(b, 'UniqueID')]
    assert len(uids) == len(set(uids)), 'duplicate UniqueIDs'
    for i, (h, b) in enumerate(after):
        if field(b, 'Name') == 'PinUniqueId':
            assert field(after[owner(b)][1], 'UniqueID') == field(b, 'Text'), ('PinUniqueId', i)
    assert owner(after[pos][1]) == comp + 0 and field(after[pos][1], 'Designator') == 'EP'


def fix_sheet1(recs):
    hits = 0
    out = []
    for h, b in recs:
        for a, z in C165:
            if b.count(a.encode()) :
                assert field(b, 'Text') == a, b
                b = set_field(b, 'Text', z)
                hits += 1
        out.append([h, b])
    assert hits == 2, hits
    return out


def nets_by_pin():
    m = {}
    for name, pins in build(PROJECT).items():
        for p in pins:
            m[p] = name
    return m


def main():
    apply = '--apply' in sys.argv
    r4 = split(read_stream(SHEET4))
    r1 = split(read_stream(SHEET1))
    n4, comp, pos = fix_sheet4(r4)
    verify_sheet4(r4, n4, comp, pos)
    n1 = fix_sheet1(r1)
    print('asar_a7_4: %d -> %d records, U2 pin EP at record %d, wire appended; asar_a7_1: C165 MANF# and SPEC'
          % (len(r4), len(n4), pos))
    if not apply:
        print('dry run: nothing written (use --apply)')
        return
    before = nets_by_pin()
    assert ('U2', 'EP') not in before and before[('U2', '51')] == 'GND', before.get(('U2', '51'))
    for path in (SHEET4, SHEET1):
        bak = os.path.join(BACKUPS, os.path.basename(path) + '.pre-tapeout-fix')
        if os.path.exists(bak):
            raise SystemExit('refusing: %s exists (already applied?)' % bak)
    for path in (SHEET4, SHEET1):
        shutil.copy2(path, os.path.join(BACKUPS, os.path.basename(path) + '.pre-tapeout-fix'))
    write_stream(SHEET4, join(n4))
    write_stream(SHEET1, join(n1))
    # read back
    rb4 = split(read_stream(SHEET4))
    assert [b for h, b in rb4] == [b for h, b in n4], 'asar_a7_4 read-back differs'
    rb1 = split(read_stream(SHEET1))
    assert [b for h, b in rb1] == [b for h, b in n1], 'asar_a7_1 read-back differs'
    after = nets_by_pin()
    diff = {p: (before.get(p), after.get(p)) for p in set(before) | set(after) if before.get(p) != after.get(p)}
    if diff != {('U2', 'EP'): (None, 'GND')}:
        for path in (SHEET4, SHEET1):
            shutil.copy2(os.path.join(BACKUPS, os.path.basename(path) + '.pre-tapeout-fix'), path)
        raise SystemExit('netlist change is not just U2-EP -> GND (restored the backups): %s' % sorted(diff.items())[:20])
    gnd = sorted(p for p, n in after.items() if n == 'GND' and p[0] == 'U2')
    print('APPLIED. Netlist: only U2-EP joined GND; U2 GND pins now %s' % ', '.join(p[1] for p in gnd))


if __name__ == '__main__':
    main()
