"""Sheet 3 text fixes ported from Fab B Rev 2's 2026-12-03 X3 review (Zulu_A7_Fab_B/Rev_2/tools/x3_review_sheet3_text.py,
master 39411a8). Text only: no net, pin, parameter or graphic changes, so the netlist and the board are untouched.

  1. The X3 note's line 4 said card presence is found "(CMD0)". With R34 holding DAT3 high, CMD0 puts the card in
     SD-bus mode, where CMD0 has no response; a card shows itself by its CMD8 (R7) or ACMD41 (R3) reply.
  2. The microSD text frame (record 43) said the six SD signals sit "in bank 34 byte group T0 (R2 T1 T2 U1 V2 W2)".
     On this board those balls are SDRAM A5/A3/A2/... The SD nets are on U8/U7 (bank 34), C15/B15/A16 (bank 16) and L3
     (bank 35), as sheet 0's frame, the board's U1 pads and si/vivado/zulu_a7_no_pmod.xdc say (all checked here).
  3. The same frame called R34/R35 "the 4.7k pull-ups the SD spec requires"; the SD physical layer gives 10-100k for
     the CMD/DAT pull-ups. 4.7k is stiffer (about 0.7 mA when a line is driven low), not a spec value.
  4. The MASTER SPI BOOT frame (record 42) put X3's CLK/CMD/DAT0 on R2/T1/T2 "with R9 damping DAT0", and SDRAM A4 "on
     D17, still bank 14". On this board R2/T1/T2 are SDRAM A5/A3/A2, R9 is gone (no R9 pad on the board), A4 is on R3
     (bank 34) and D17 is CHAN5.
  5. The pull-up sentence and the R9 sentence are separate lines so the frame does not wrap into an orphan line.
The edit table is Fab B's word for word: Rev 4's records 42 / 43 / 17922 hold the same old texts at the same places.

Text-matched, from the pre-review backup, so it can be re-run: when the backup exists, the sheet may differ from it
only in the records these edits target, and the result is backup + EDITS. Close the SchDoc in Altium first (or close
the project without saving afterwards). Usage:

    python tools/x3_review_sheet3_text.py               writes Imported zulu_a7.PrjPcb/zulu_a7_3.SchDoc,
                                                        backup backups/zulu_a7_3.SchDoc.pre-x3-review (first run)
"""
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REV = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(REV))
sys.path.insert(0, os.path.join(REPO, 'Asar_feather', 'Rev_1', 'tools'))
from schdoc import field, join, read_stream, set_field, split, write_stream  # noqa: E402

SHEET = os.path.join(REV, 'Imported zulu_a7.PrjPcb', 'zulu_a7_3.SchDoc')
BACKUP = os.path.join(REV, 'backups', 'zulu_a7_3.SchDoc.pre-x3-review')
MD5_BEFORE = 'f44ba0de38be9c12b9fbed2c2e5c5ee8'     # sheet 3 as committed in 4021b26 (unchanged since)
MODEL = os.path.join(HERE, 'route', 'release_gate', 'model.json')     # the released board's pads (release gate)
XDCS = [os.path.join(REV, 'si', 'vivado', 'zulu_a7_no_pmod.xdc'), os.path.join(REPO, 'vivado', 'zulu_a7_pins.xdc')]

SD_BALLS = {'SD-CLK': 'U8', 'SD-CMD': 'U7', 'SD-DAT0': 'C15', 'SD-DAT1': 'B15', 'SD-DAT2': 'L3', 'SD-DAT3': 'A16'}
BALLS = dict(SD_BALLS, **{'A4': 'R3', 'A5': 'R2', 'A3': 'T1', 'A2': 'T2', 'CHAN5': 'D17'})   # nets the new text names
BANKS = {'U8': '34', 'U7': '34', 'C15': '16', 'B15': '16', 'A16': '16', 'L3': '35', 'R3': '34'}   # banks the text names

# (record type, Location, old text, new text); each old text must occur exactly once in exactly one record
EDITS = [
    ('4', ('70', '560'),
     'pull-up (R34), so card presence is found in firmware (CMD0).',
     'pull-up (R34), so firmware detects a card by its CMD8/ACMD41 reply.'),
    ('28', ('70', '600'),
     'CLK, CMD and DAT0-DAT3 -- six signals, all in ~1bank 34 byte group T0 (R2 T1 T2 U1 V2 W2), so they can be '
     'constrained as one bus.',
     'CLK and CMD are on U8/U7 (bank 34), ~1DAT0/DAT1/DAT3 on C15/B15/A16 (bank 16) and DAT2 on L3 (bank 35), as '
     'on sheet 0.'),
    ('28', ('70', '600'),
     'R34/R35 are the 4.7k pull-ups the SD spec requires on CMD and DAT0-DAT3.  R9 (100R on DAT0 ~1only) was removed',
     'R34/R35 pull CMD and DAT0-DAT3 up with 4.7k (SD spec 10-100k; 4.7k is stiffer, harmless). ~1R9 (100R on DAT0 '
     'only) was removed'),
    ('28', ('60', '1107'),
     '(it is now on D17, still bank 14)',
     '(it is now on R3, bank 34)'),
    ('28', ('60', '1107'),
     'X3 now has its own CLK/CMD/DAT0 on R2/T1/T2, the bank-34 balls the flash just vacated, with R9 damping ~1DAT0 '
     'where the socket stub is.',
     'X3 has its own pins instead: CLK/CMD on U8/U7 (bank 34), DAT0/DAT1/DAT3 on C15/B15/A16 (bank 16) and DAT2 ~1on '
     'L3 (bank 35), as on sheet 0; R9, which damped DAT0 only, was removed.'),
]
TARGETS = sorted({(rtype, loc) for rtype, loc, _, _ in EDITS})
CHAR_UNITS = 4.275      # Courier New 8 (FontID 3) advance in sheet units, measured on the 2026-11-20 schematic PDF


def xdc_balls(path):
    """{port: (ball, bank)} from set_property -dict {PACKAGE_PIN X ...} [get_ports {P}]  ;# ... bank N"""
    out = {}
    for line in open(path):
        m = re.search(r'PACKAGE_PIN\s+(\w+).*get_ports\s+\{([^}]+)\}\]\s*;#\s*\S+\s+bank\s+(\d+)', line)
        if m:
            out[m.group(2)] = (m.group(1), m.group(3))
    return out


def check_balls():
    pads = json.load(open(MODEL))['pads']
    got = {p['net']: p['pad'] for p in pads if p['ref'] == 'U1' and p['net'] in BALLS}
    if got != BALLS:
        sys.exit('Refusing: the board puts these nets on %s, the new text says %s.' % (got, BALLS))
    if any(p['ref'] == 'R9' for p in pads):
        sys.exit('Refusing: the board still has an R9; the new text says R9 was removed.')
    for path in XDCS:
        X = xdc_balls(path)
        for net, ball in BALLS.items():
            port = net.replace('-', '_')
            if port not in X or X[port][0] != ball:
                sys.exit('Refusing: %s puts %s on %s, the new text says %s.' % (path, port, X.get(port), ball))
            if ball in BANKS and X[port][1] != BANKS[ball]:
                sys.exit('Refusing: %s gives %s bank %s, the new text says bank %s.' % (path, ball, X[port][1], BANKS[ball]))


def target(b):
    return (field(b, 'RECORD'), (field(b, 'Location.X'), field(b, 'Location.Y'))) in TARGETS


def apply_edits(recs):
    """backup records -> (records with EDITS applied, per-edit counts). Used by tools/x3_review_sheet3_proof.py too."""
    out, done = [], [0] * len(EDITS)
    for h, b in recs:
        for k, (rtype, (x, y), old, new) in enumerate(EDITS):
            if field(b, 'RECORD') != rtype or (field(b, 'Location.X'), field(b, 'Location.Y')) != (x, y):
                continue
            text = field(b, 'Text') or ''
            if text.count(old) == 1:
                text = text.replace(old, new)
                if '|' in text or any(ord(c) > 0x7e for c in text):
                    sys.exit('Refusing: a | or non-ASCII character in the new text.')
                b = set_field(b, 'Text', text)
                done[k] += 1
        out.append((h, b))
    return out, done


def frame_lines(b):
    """(capacity in characters, ~1 segments) of a RECORD=28 text frame"""
    width = int(field(b, 'Corner.X')) - int(field(b, 'Location.X'))
    return width / CHAR_UNITS, (field(b, 'Text') or '').split('~1')


def main():
    import hashlib
    check_balls()
    cur = split(read_stream(SHEET))
    if os.path.exists(BACKUP):
        base = split(read_stream(BACKUP))
        stray = [i for i, ((_, a), (_, b)) in enumerate(zip(base, cur)) if a != b and not target(a)]
        if len(base) != len(cur) or stray:
            sys.exit('Refusing: the sheet differs from %s outside the edited records (%s).' % (BACKUP, stray[:10]))
    else:
        if hashlib.md5(open(SHEET, 'rb').read()).hexdigest() != MD5_BEFORE:
            sys.exit('Refusing: sheet 3 is not the committed pre-review sheet (md5 %s) and no backup exists.' % MD5_BEFORE)
        base = cur
    out, done = apply_edits(base)
    if done != [1] * len(EDITS):
        sys.exit('Refusing: edits applied %s times, expected once each.' % done)
    for (_, a), (_, b) in zip(base, out):
        if field(b, 'RECORD') == '28' and target(b):
            cap, segs = frame_lines(b)
            if len(segs) != len(frame_lines(a)[1]) or max(len(x.rstrip()) for x in segs) > cap:
                sys.exit('Refusing: a frame line would wrap or the line count changed (capacity %.0f): %s'
                         % (cap, [len(x.rstrip()) for x in segs]))
    if not os.path.exists(BACKUP):
        os.makedirs(os.path.dirname(BACKUP), exist_ok=True)
        shutil.copy2(SHEET, BACKUP)
    if [b for _, b in out] == [b for _, b in cur]:
        print('sheet 3 already = backup + EDITS; nothing written')
        return
    write_stream(SHEET, join(out))
    after = split(read_stream(SHEET))
    assert [b for _, b in after] == [b for _, b in out]   # headers carry stale lengths until join()
    changed = [i for i, ((_, a), (_, b)) in enumerate(zip(base, after)) if a != b]
    print('sheet 3: %d records changed vs the backup (%s) of %d; backup %s' % (len(changed), changed, len(base), BACKUP))


if __name__ == '__main__':
    main()
