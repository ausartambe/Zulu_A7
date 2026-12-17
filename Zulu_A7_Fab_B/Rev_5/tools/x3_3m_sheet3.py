"""Zulu A7 Fab B Rev 2 (2026-12-03): X3 becomes the 3M 2908-05WB-MG push-push microSD socket on zulu_a7_3.SchDoc.

Port of Zulu_A7_no_pmod/Rev_4 tools/x3_3m_sheet3.py + x3_3m_sheet3_notes.py (2026-11-24), folded into one write so
the sheet never holds the first pass's wrong SPEC ("detect via DAT3": R34 pulls DAT3 up, so it reads high with or
without a card and presence is found in firmware).

    python tools/x3_3m_sheet3.py      (the sheet must not be open in Altium; reopen the project afterwards)

What changes (everything is found by content and checked before anything is written):
* X3 (LibReference MICROSD_CONDM3D-SF): ComponentDescription, AllPinCount 14 -> 12, parameters DeviceName / MANF /
  MANF# / MOUSER# / Comment / SPEC, footprint model DM3D-SF -> 3M-2908-05WB-MG.  On this sheet the Implementation
  record carries no ModelDatafileEntity0 / DatafileCount (an Altium re-save dropped them from all 84 models), so only
  ModelName is written -- adding a lone ModelDatafileEntity0 would make X3 the one inconsistent model record.
* Deleted: the Hirose card-detect switch pins A (SW_A) and B (SW_B), unconnected (hot spots (345,787) / (355,787));
  the two No-ERC crosses on those hot spots; the Hirose order code parameter HRS#.  This sheet's pins A/B carry no
  PinUniqueId child (no-PMOD's did), so 5 records go here against 7 on no-PMOD Rev 4.
* The 4-line sheet note at (70, 590..560) rewritten.  Line 4 here read "card) left open. PCB footprint DM3D-SF."
  (no-PMOD: "... Needs its own footprint on the PCB."); line 1 carries this board's date.
The symbol keeps its 8 contacts and G1-G4 (GND).  No text states which way the card opens.

Guards: refuses unless the sheet's md5 is the pre-change 324869524f2e0ab87feaa1f1797fa2d0 (= origin/master ef21493;
so it cannot run twice) and backups/zulu_a7_3.SchDoc.pre-x3 does not exist.  Structure is checked (Weight = record
count, NUL terminators, owners before children, no new duplicate UniqueIDs) before the backup and the write; the
FileHeader stream is read back.  Proof: tools/x3_3m_sheet3_proof.py.
"""
import hashlib
import os
import shutil
import sys

sys.path.insert(0, 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Asar_feather/Rev_1/tools')
from schdoc import delete, field, join, owner, read_stream, set_field, split, subtree, write_stream  # noqa: E402

REV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHEET = os.path.join(REV, 'Imported zulu_a7.PrjPcb', 'zulu_a7_3.SchDoc')
BACKUP = os.path.join(REV, 'backups', 'zulu_a7_3.SchDoc.pre-x3')
MD5_BEFORE = '324869524f2e0ab87feaa1f1797fa2d0'
LIBREF = 'MICROSD_CONDM3D-SF'
FP_OLD, FP = 'DM3D-SF', '3M-2908-05WB-MG'
DESCRIPTION = 'microSD socket, push-push, 3M 2908-05WB-MG'
PARAMS = {
    'DeviceName': ('DM3D-SF', '2908-05WB-MG'),
    'MANF': ('Hirose', '3M'),
    'MANF#': ('DM3D-SF', '2908-05WB-MG'),
    'MOUSER#': ('MOUSER#', '517-2908-05WB-MG'),
    'Comment': ('DM3D-SF', '2908-05WB-MG'),
    'SPEC': ('microSD push-pull (no eject), top mount, 0.5 A; 8 contacts + 4 shell pads G1-G4 + card-detect switch A/B '
             '(open without card); DM3 catalog p9',
             'microSD push-push (spring eject), top mount, 1.85 mm high, 0.5 A; 8 contacts + G1/G2 lock pins and G3/G4 '
             'shell tabs (GND); no card-detect switch (DAT3 is pulled up by R34, so detect in firmware); 3M TS-2197-02'),
}
DROP_PARAM = ('HRS#', '609-0025-8')
PINS = ['1', '2', '3', '4', '5', '6', '7', '8', 'G1', 'G2', 'G3', 'G4', 'A', 'B']
SWITCH = {'A': ('SW_A', '345', '807'), 'B': ('SW_B', '355', '807')}     # pin name, Location.X/Y; length 20 pointing -y
NOERC_Y = '787'
NOTE = [  # (Location.Y, old, new), all at Location.X 70
    ('590', '2026-09-06: X3 is now the Hirose DM3D-SF push-pull socket',
     '2026-12-03: X3 is now the 3M 2908-05WB-MG push-push socket (was Hirose DM3D-SF)'),
    ('580', '(HRS 609-0025-8), DM3 catalog p9. Same 8-contact pinout;',
     '(3M TS-2197-02). Same 8-contact pinout; G1/G2 lock pins and'),
    ('570', 'shell pads G1-G4 to GND; card-detect switch A/B (closed with',
     'G3/G4 shell tabs to GND. No card-detect switch: DAT3 has a 4.7k'),
    ('560', 'card) left open. PCB footprint DM3D-SF.',
     'pull-up (R34), so card presence is found in firmware (CMD0).'),
]


def md5(path):
    with open(path, 'rb') as f:
        return hashlib.md5(f.read()).hexdigest()


def refuse(msg):
    sys.exit('REFUSED: ' + msg)


def check_structure(recs, allowed_dup):
    assert int(field(recs[0][1], 'Weight')) == len(recs) - 1, 'Weight is not the record count'
    seen, dup = set(), set()
    for i, (h, b) in enumerate(recs):
        assert b.endswith(b'\x00'), 'record %d has no NUL terminator' % i
        o = owner(b)
        if o is not None and o > 0:
            assert o < i, 'record %d is owned by a later record %d' % (i, o)
        u = field(b, 'UniqueID')
        if u:
            (dup if u in seen else seen).add(u)
    assert not (dup - allowed_dup), 'new duplicate UniqueIDs %s' % sorted(dup - allowed_dup)


def uid_dups(recs):
    seen, dup = set(), set()
    for h, b in recs:
        u = field(b, 'UniqueID')
        if u:
            (dup if u in seen else seen).add(u)
    return dup


def main():
    if os.path.exists(BACKUP):
        refuse('%s exists (already run).' % BACKUP)
    if md5(SHEET) != MD5_BEFORE:
        refuse('%s md5 %s is not the pre-change %s' % (SHEET, md5(SHEET), MD5_BEFORE))
    R = split(read_stream(SHEET))
    n0 = len(R)
    comp = [i for i, (h, b) in enumerate(R) if field(b, 'RECORD') == '1' and field(b, 'LibReference') == LIBREF]
    if len(comp) != 1:
        refuse('X3 component not found once (%d)' % len(comp))
    ci = comp[0]
    if field(R[ci][1], 'AllPinCount') != '14':
        refuse('X3 AllPinCount is %s, not 14' % field(R[ci][1], 'AllPinCount'))
    kids = [i for i, (h, b) in enumerate(R) if owner(b) == ci]
    if [field(R[i][1], 'Text') for i in kids if field(R[i][1], 'RECORD') == '34'] != ['X3']:
        refuse('designator X3 not owned by record %d' % ci)
    pins = {field(R[i][1], 'Designator'): i for i in kids if field(R[i][1], 'RECORD') == '2'}
    if sorted(pins) != sorted(PINS) or len([i for i in kids if field(R[i][1], 'RECORD') == '2']) != len(PINS):
        refuse('unexpected X3 pins %s' % sorted(pins))
    for d, (name, x, y) in SWITCH.items():
        b = R[pins[d]][1]
        if (field(b, 'Name'), field(b, 'Location.X'), field(b, 'Location.Y'), field(b, 'PinLength')) != (name, x, y, '20') \
                or int(field(b, 'PinConglomerate')) & 3 != 3:
            refuse('pin %s is not %s at (%s,%s) pointing down' % (d, name, x, y))
    noerc = [i for i, (h, b) in enumerate(R) if field(b, 'RECORD') == '22' and field(b, 'OwnerIndex') is None
             and field(b, 'Location.Y') == NOERC_Y and field(b, 'Location.X') in ('345', '355')]
    if sorted(field(R[i][1], 'Location.X') for i in noerc) != ['345', '355']:
        refuse('the two No-ERC marks on pins A/B not found (%d)' % len(noerc))
    note = []
    for y, old, new in NOTE:
        hit = [i for i, (h, b) in enumerate(R) if field(b, 'RECORD') == '4' and field(b, 'Text') == old]
        if len(hit) != 1 or (field(R[hit[0]][1], 'Location.X'), field(R[hit[0]][1], 'Location.Y')) != ('70', y):
            refuse('note line %r not found once at (70,%s)' % (old, y))
        note.append((hit[0], new))
    impl = [i for i, (h, b) in enumerate(R) if field(b, 'RECORD') == '45' and field(b, 'ModelName') == FP_OLD]
    if len(impl) != 1 or owner(R[owner(R[impl[0]][1])][1]) != ci:
        refuse('the %s footprint model is not X3\'s (%d)' % (FP_OLD, len(impl)))
    if any(field(b, 'ModelName') == FP for h, b in R):
        refuse('a %s model already exists on the sheet' % FP)
    dup0 = uid_dups(R)

    # edits in place (indices stay valid), deletions last
    h, b = R[ci]
    b = set_field(b, 'ComponentDescription', DESCRIPTION)
    R[ci] = [h, set_field(b, 'AllPinCount', '12')]
    seen, hrs = set(), []
    for i in kids:
        h, b = R[i]
        if field(b, 'RECORD') != '41':
            continue
        name = field(b, 'Name')
        if name in PARAMS:
            if field(b, 'Text') != PARAMS[name][0] or name in seen:
                refuse('X3 parameter %s is %r, expected %r once' % (name, field(b, 'Text'), PARAMS[name][0]))
            R[i] = [h, set_field(b, 'Text', PARAMS[name][1])]
            seen.add(name)
        elif name == DROP_PARAM[0]:
            if field(b, 'Text') != DROP_PARAM[1]:
                refuse('HRS# is %r' % field(b, 'Text'))
            hrs.append(i)
    if seen != set(PARAMS) or len(hrs) != 1:
        refuse('parameters missing %s / HRS# found %d times' % (sorted(set(PARAMS) - seen), len(hrs)))
    h, b = R[impl[0]]
    b = set_field(b, 'ModelName', FP)
    if field(b, 'ModelDatafileEntity0') is not None:       # keep the record self-consistent if the field is there
        b = set_field(b, 'ModelDatafileEntity0', FP)
    R[impl[0]] = [h, b]
    for i, new in note:
        h, b = R[i]
        R[i] = [h, set_field(b, 'Text', new)]
    drop = subtree(R, [pins['A'], pins['B']]) | set(noerc) | set(hrs)
    R = delete(R, drop)
    check_structure(R, dup0)
    blob = join(R)
    os.makedirs(os.path.dirname(BACKUP), exist_ok=True)
    shutil.copy2(SHEET, BACKUP)
    if md5(BACKUP) != MD5_BEFORE:
        sys.exit('backup md5 mismatch; nothing written')
    write_stream(SHEET, blob)
    if read_stream(SHEET) != blob:
        sys.exit('READ-BACK MISMATCH on %s -- restore %s' % (SHEET, BACKUP))
    print('X3 -> 3M 2908-05WB-MG: %d records deleted (pins A, B, 2 No-ERC, HRS#), %d parameters + description + '
          'AllPinCount 12 + model %s + 4 note lines; records %d -> %d; md5 %s -> %s; backup %s'
          % (len(drop), len(seen), FP, n0, len(R), MD5_BEFORE, md5(SHEET), BACKUP))


if __name__ == '__main__':
    main()
