"""Zulu A7 Fab B Rev 2 (2026-11-28): correct R4's SPEC and NOTE on sheet 4 (zulu_a7_4.SchDoc).
Copy of Zulu_A7_no_pmod/Rev_4/tools/r4_note_fix_sch.py (same text, same R4 wiring); then run r4_note_fix2_sch.py.

R4 (CTS 742C163101JP, 8 x 100 ohm) was described as "six elements used, two spare ... Leave the spare pads
unconnected", but its G and H gates have always been placed: in series they are the FPGA DONE pull-up,
VCC3V3 - pad 8 - H - pad 9 (DONE-PU) - pad 10 - G - pad 7 - FPGA-DONE, and the DONE LED LD5 now lights through
that path. A later clean-up that obeyed the old note would remove the pull-up (found on the Asar port,
review wf_994061f6-e94).

Text-matched, in place, on every R4 part-record copy (8 on this sheet). Close the SchDoc in Altium first.
Refuses unless every copy carries exactly the old text; backup backups/zulu_a7_4.SchDoc.before_r4_note.

    python tools/r4_note_fix_sch.py
"""
import os
import shutil
import sys

sys.path.insert(0, 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Asar_feather/Rev_1/tools')
from schdoc import field, join, read_stream, set_field, split, write_stream  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHEET = os.path.join(ROOT, 'Imported zulu_a7.PrjPcb', 'zulu_a7_4.SchDoc')
BACKUP = os.path.join(ROOT, 'backups', 'zulu_a7_4.SchDoc.before_r4_note')

OLD_SPEC = ('8 x 100 ohm +-5% isolated array, 2506 concave 6.40 x 1.60 mm, 0.80 mm pitch, 63 mW per element; '
            'six elements used, two spare')
NEW_SPEC = ('8 x 100 ohm +-5% isolated array, 2506 concave 6.40 x 1.60 mm, 0.80 mm pitch, 63 mW per element; '
            'all eight elements used')

NOTE_EDITS = [
    ('The six 100 ohm series resistors between the FT2232H and the FPGA in one package: A PROG#, B DONE, C TDI, '
     'D TDO, E TMS, F TCK, in the order they are drawn down the sheet.',
     'All eight 100 ohm elements are used. A-F are the six series resistors between the FT2232H and the FPGA: '
     'A PROG#, B DONE, C TDI, D TDO, E TMS, F TCK, in the order they are drawn down the sheet.'),
    ('TWO ELEMENTS ARE SPARE (pads 7-10); they sit at the far end of the body, so the six used run contiguously '
     'from pad 1. Leave the spare pads unconnected.',
     'G AND H (pads 7-10) ARE NOT SPARE: in series they are the 200 ohm FPGA DONE pull-up, VCC3V3 - pad 8 - H - '
     'pad 9 (DONE-PU) - pad 10 - G - pad 7 - FPGA-DONE (U1 U12). DONE is open-drain and needs it, and the DONE '
     'LED LD5 (R135) lights through it and element B, so never remove G or H or leave pads 7-10 unconnected. '
     'The six series elements run contiguously from pad 1.'),
    ('keep TCK, element F on pads 6/11, at the end of the body: its only live neighbour is TMS.',
     'keep TCK, element F on pads 6/11, next to G: its only switching neighbour is TMS (G, the DONE pull-up, is '
     'static once the FPGA is configured).'),
    ('AND ONE LAYOUT POINT: the two spare elements are unplaced, so pads 7-10 carry no net. If the layout wants '
     'them as grounded metal beside TCK, that has to come back here as two more placed gates with both ends on '
     'GND; it cannot be done in the PCB alone.',
     'AND ONE LAYOUT POINT: G and H are placed gates, so pads 7-10 carry nets: pad 7 FPGA-DONE, pad 8 VCC3V3, '
     'pads 9 and 10 DONE-PU.'),
]


def main():
    if os.path.exists(BACKUP):
        sys.exit('Refusing: %s exists (already run).' % BACKUP)
    blob = read_stream(SHEET)
    recs = split(blob)
    r4 = set()
    for i, (_, b) in enumerate(recs):
        if field(b, 'RECORD') == '34' and field(b, 'Text') == 'R4':
            r4.add(int(field(b, 'OwnerIndex')))
    if len(r4) != 8:
        sys.exit('Refusing: expected 8 R4 part records, found %d.' % len(r4))
    nspec = nnote = 0
    out = []
    for i, (h, b) in enumerate(recs):
        if field(b, 'RECORD') == '41' and field(b, 'OwnerIndex') and int(field(b, 'OwnerIndex')) in r4:
            name, text = field(b, 'Name'), field(b, 'Text')
            if name == 'SPEC':
                if text != OLD_SPEC:
                    sys.exit('Refusing: R4 SPEC record %d is not the expected old text.' % i)
                b = set_field(b, 'Text', NEW_SPEC)
                nspec += 1
            elif name == 'NOTE':
                for old, new in NOTE_EDITS:
                    if text.count(old) != 1:
                        sys.exit('Refusing: R4 NOTE record %d lacks: %s' % (i, old[:60]))
                    text = text.replace(old, new)
                if '|' in text:
                    sys.exit('Refusing: a | in the new NOTE.')
                b = set_field(b, 'Text', text)
                nnote += 1
        out.append((h, b))
    if (nspec, nnote) != (8, 8):
        sys.exit('Refusing: changed %d SPEC / %d NOTE records, expected 8 / 8.' % (nspec, nnote))
    shutil.copy2(SHEET, BACKUP)
    write_stream(SHEET, join(out))
    check = split(read_stream(SHEET))
    assert len(check) == len(recs)
    print('R4 SPEC x%d and NOTE x%d rewritten; %d records; backup %s' % (nspec, nnote, len(check), BACKUP))


if __name__ == '__main__':
    main()
