"""Fab B Rev 2 (2026-11-28): correct the date in LD1/LD2's NOTE (zulu_a7_2.SchDoc). tools/led_port_sch.py copied the
Asar Feather's text "Green since 2026-11-27 (user choice, as Zulu A7 no-PMOD Rev 4; red before)"; Fab B changed on
2026-11-28 and no-PMOD on 2026-11-26 (review wf_5fa73c0d-d63). Text-matched, in place, both NOTE records; close the
sheet in Altium first; backup backups/zulu_a7_2.SchDoc.before_ld12_date.

    python tools/ld12_note_date_sch.py
"""
import os
import shutil
import sys

sys.path.insert(0, 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Asar_feather/Rev_1/tools')
from schdoc import field, join, owner, read_stream, set_field, split, write_stream  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHEET = os.path.join(ROOT, 'Imported zulu_a7.PrjPcb', 'zulu_a7_2.SchDoc')
BACKUP = os.path.join(ROOT, 'backups', 'zulu_a7_2.SchDoc.before_ld12_date')
OLD = 'Green since 2026-11-27 (user choice, as Zulu A7 no-PMOD Rev 4; red before).'
NEW = 'Green since 2026-11-28 (user choice, as on Zulu A7 no-PMOD Rev 4 since 2026-11-26; red before).'


def main():
    if os.path.exists(BACKUP):
        sys.exit('Refusing: %s exists (already run).' % BACKUP)
    recs = split(read_stream(SHEET))
    refs = {owner(b): field(b, 'Text') for _, b in recs if field(b, 'RECORD') == '34'}
    n = 0
    for i, (h, b) in enumerate(recs):
        if field(b, 'RECORD') == '41' and refs.get(owner(b)) in ('LD1', 'LD2') and field(b, 'Name') == 'NOTE':
            t = field(b, 'Text')
            if t.count(OLD) != 1:
                sys.exit('Refusing: %s NOTE lacks the old sentence' % refs[owner(b)])
            recs[i][1] = set_field(b, 'Text', t.replace(OLD, NEW))
            n += 1
    if n != 2:
        sys.exit('Refusing: changed %d NOTE records, expected 2' % n)
    shutil.copy2(SHEET, BACKUP)
    write_stream(SHEET, join(recs))
    assert len(split(read_stream(SHEET))) == len(recs)
    print('LD1/LD2 NOTE date corrected (2 records); backup %s' % BACKUP)


if __name__ == '__main__':
    main()
