"""Asar Feather Rev 3, 2026-12-19: 32 capacitor texts on asar_a7_1 (Power Supplies) point to a font that is not there.

The sheet's font table has 9 entries, but the designators and values of 16 capacitors (C78 ... C168) say FontID=10. It is
left over from the LTC3556 edit of 2026-11-10: the table lost one entry and these texts kept the old number. Altium then
takes whatever font is in slot 10 of the running session. Until 2026-12-16 that was Courier New 7, upright; in the export
of 2026-12-19 it was about 19 and the texts lay over the wires. Now they name the sheet's own entry 8: Courier New 7, 90
degrees, as in the released PDF. Nothing else changes. The same fault is in Rev_1 and Rev_2 (not touched here).

Run from Rev_3:  python -B tools/sheet_tidy/font_index_fix.py [--apply]     (backups/asar_a7_1.SchDoc.pre-fontfix)
"""
import os
import shutil
import sys

import asar_sheet_tidy  # noqa: F401  (sets the paths)
from sheet_tidy import BACKUPS, PROJECT, field, join, md5, put, read_stream, split, write_stream

SHEET = os.path.join(PROJECT, 'asar_a7_1.SchDoc')
BACKUP = os.path.join(BACKUPS, 'asar_a7_1.SchDoc.pre-fontfix')
OLD, NEW = '10', '8'

if md5(SHEET) != 'a289ec28280826552ba79972b3e09098':
    sys.exit('asar_a7_1: MD5 %s is not the expected input -- nothing written' % md5(SHEET))
R0 = split(read_stream(SHEET))
head = R0[1][1]
assert field(head, 'FontIdCount') == '9' and (field(head, 'Size' + NEW), field(head, 'Rotation' + NEW),
                                              field(head, 'FontName' + NEW)) == ('7', '90', 'Courier New')
hit = [i for i, (h, b) in enumerate(R0) if field(b, 'FontID') == OLD]
assert sorted(field(R0[i][1], 'RECORD') for i in hit) == ['34'] * 16 + ['41'] * 16
assert all(field(R0[i][1], 'Orientation') == '1' for i in hit)
R1 = [[h, put(b, 'FontID', NEW) if i in set(hit) else b] for i, (h, b) in enumerate(R0)]
assert all(a[1] == b[1] or (i in hit and a[1].replace(b'|FontID=10|', b'|FontID=8|') == b[1])
           for i, (a, b) in enumerate(zip(R0, R1)))
count = int(field(head, 'FontIdCount'))
assert not [1 for h, b in R1 if field(b, 'FontID') and not 1 <= int(field(b, 'FontID')) <= count]
print('asar_a7_1: %d texts FontID %s -> %s, %d records' % (len(hit), OLD, NEW, len(R1)))
if '--apply' not in sys.argv:
    sys.exit('dry run, nothing written (--apply writes)')
assert not os.path.exists(BACKUP), BACKUP
shutil.copy2(SHEET, BACKUP)
write_stream(SHEET, join(R1))
assert read_stream(SHEET) == join(R1)
print('written, MD5', md5(SHEET))
