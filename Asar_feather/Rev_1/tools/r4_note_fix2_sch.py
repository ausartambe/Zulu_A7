"""Second pass on R4's NOTE (2026-11-27), after review wf_9127feb0-c1f of tools/r4_note_fix_sch.py.

The first pass made G+H the DONE pull-up but left three sentences that only held while G/H were spare:
  - "DONE is open-drain and needs it" gave the wrong reason: UG470 calls an external DONE pull-up optional (the pin
    has a ~10k internal one). Here it IS required because LD5 + R135 load DONE through element B: with the internal
    pull-up alone DONE sits near 1.9 V, below the 2.0 V VIH.
  - "63 mW per element is twenty times the worst case" is false for G/H: 16.5 mA through 200 ohm, ~27 mW each, while
    DONE is held low (continuously on an unconfigured board) -- 2.3x margin.
  - the 6-element substitute argument and "the six discretes it replaces" no longer fit eight used elements.
Text-matched, in place, on all 8 R4 NOTE copies. Close the SchDoc in Altium first. Used for both projects:

    python tools/r4_note_fix2_sch.py <sheet 4 SchDoc> <backup path>
"""
import os
import shutil
import sys

sys.path.insert(0, 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Asar_feather/Rev_1/tools')
from schdoc import field, join, read_stream, set_field, split, write_stream  # noqa: E402

EDITS = [
    ('DONE is open-drain and needs it, and the DONE LED LD5 (R135) lights through it and element B, so never remove '
     'G or H or leave pads 7-10 unconnected.',
     'DONE is open-drain with only a weak internal pull-up (about 10k, UG470), too weak here: the DONE LED LD5 '
     '(R135 1K) hangs on DONE through element B and lights from this pull-up, and with the internal pull-up alone it '
     'would hold DONE near 1.9 V, below the 2.0 V VIH, so startup could stall. Never remove G or H or leave pads 7-10 '
     'unconnected.'),
    ('There is no purchasable 6-element part:',
     'There is no purchasable 6-element part (moot now: with G+H the DONE pull-up, a substitute must have 8 elements '
     'or the board needs a separate 200-330 ohm DONE pull-up):'),
    ('and 63 mW per element is twenty times the worst case.',
     "and 63 mW per element is twenty times the series elements' worst case. G and H dissipate about 27 mW each "
     '(16.5 mA) whenever DONE is held low, continuously on an unconfigured board: 2.3x margin, inside the rating.'),
    ('where the six discretes it replaces had many interchangeable vendors',
     'where the eight discretes it replaces had many interchangeable vendors'),
]


def main():
    sheet, backup = sys.argv[1:3]
    if os.path.exists(backup):
        sys.exit('Refusing: %s exists (already run).' % backup)
    recs = split(read_stream(sheet))
    r4 = {int(field(b, 'OwnerIndex')) for _, b in recs if field(b, 'RECORD') == '34' and field(b, 'Text') == 'R4'}
    if len(r4) != 8:
        sys.exit('Refusing: expected 8 R4 part records, found %d.' % len(r4))
    n = 0
    out = []
    for i, (h, b) in enumerate(recs):
        if (field(b, 'RECORD') == '41' and field(b, 'OwnerIndex') and int(field(b, 'OwnerIndex')) in r4
                and field(b, 'Name') == 'NOTE'):
            text = field(b, 'Text')
            if 'G AND H (pads 7-10) ARE NOT SPARE' not in text:
                sys.exit('Refusing: NOTE record %d lacks the first-pass text; run r4_note_fix_sch.py first.' % i)
            for old, new in EDITS:
                if text.count(old) != 1:
                    sys.exit('Refusing: NOTE record %d lacks: %s' % (i, old[:60]))
                text = text.replace(old, new)
            if '|' in text or any(ord(c) > 0x7e for c in text):
                sys.exit('Refusing: a | or non-ASCII character in the new NOTE.')
            b = set_field(b, 'Text', text)
            n += 1
        out.append((h, b))
    if n != 8:
        sys.exit('Refusing: changed %d NOTE records, expected 8.' % n)
    shutil.copy2(sheet, backup)
    write_stream(sheet, join(out))
    assert len(split(read_stream(sheet))) == len(recs)
    print('R4 NOTE x%d revised (pass 2); %d records; backup %s' % (n, len(recs), backup))


if __name__ == '__main__':
    main()
