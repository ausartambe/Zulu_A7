"""Fab B Rev 3 (2026-12-09): X2 strip and landing text on sheets 2 and 1 for the 9 + 11 split. Text only.

WHY: on Rev 3 X2 pins 10 (CHAN7) and 30 (CHAN20) go back from x 36.83 to 26.67, X1 moves 2.54 mm east (pins 1-5 at
x 34.32..31.72, centred on 33.02; slots X1-MS1/MS2 at 29.5199 / 36.5201) and X4 2.00 mm east (contacts at 32.39 /
34.39, centred on 33.39). Each landing sits between X2 pins 9/10 (top row) and 29/30 (bottom row), so the strips are
Rev 1's 2 x PRPC009SAAN-RC (pins 1-9, 21-29) + 2 x PRPC011SAAN-RC (pins 10-20, 30-40) instead of Rev 2's
4 x PRPC010SAAN-RC. The schematic text still described Rev 2. This script changes, and nothing else:

  sheet 2 (zulu_a7_2.SchDoc), all 41 X2 gates (ZULU-CONN):  the Text of MANF#, SPEC and NOTE  (123 records)
  sheet 2, text frame UniqueID RQLMHDNL (the X2 pin-field note):  7 of its 14 '~1' lines           (1 record)
  sheet 1 (zulu_a7_1.SchDoc), X4's NOTE (UniqueID PVBJVFNU):  'between X2 pins 30 and 31;' -> '29 and 30;'  (1 record)

Pin numbers, nets, graphics and every other field stay as they are (tools/rev3_x2_sch_proof.py proves it: netlist
identical, only Text fields changed, Weight / NUL / owner order intact, other OLE streams identical). MANF stays
'Sullins'. The new MANF# is the string tools/generate_jlcpcb_assembly.py check_loose() requires from its LOOSE_PARTS.

Each old text is matched in FULL (the parameters) or as an exact '~1' line / substring (the frame, the X4 note), from
backups/<sheet>.pre-rev3-x2 once those exist, so the script can be re-run: the sheet may then differ from its backup
only in the target records, and the result is backup + EDITS. Rev 2 note error found on the way (measured): Rev 2's
NOTE said 'X4 centred on x 30.48'; Rev 2's X4 contacts are at 30.39 / 32.39 (centre 31.39). The Rev 3 text gives
X4's own centre.

Board check: the new text states X1 / X4 / X2-10/30 positions, so --write refuses unless the board model (--model,
default tools/route/release_gate/model.json, the release gate's extract) has the Rev 3 geometry. While that model is
still the exact Rev 2 geometry (as on 2026-12-09: Rev 3 is a byte copy of Rev 2's e7c1957d), --before-board lets the
owner write the schematic first; any other geometry refuses.

    python -B tools/rev3_x2_sch.py                       DRY RUN (default): edits in memory, all checks, writes nothing
    python -B tools/rev3_x2_sch.py --write               writes both sheets; backups/*.pre-rev3-x2 first (first run)
    python -B tools/rev3_x2_sch.py --write --before-board   the same while the board model is still Rev 2's
    python -B tools/rev3_x2_sch.py --model PATH          check the text against another board model (model.json form)

--write refuses while X2.EXE (Altium) is running at all, and when a sheet cannot be opened exclusively. Close Altium
first; afterwards run tools/rev3_x2_sch_proof.py, then open the project and Validate (ERC is not scriptable).
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REV = os.path.dirname(HERE)
REPO = os.environ.get('ZULU_REPO') or os.path.dirname(os.path.dirname(REV))
PRJ = os.path.join(REV, 'Imported zulu_a7.PrjPcb')
BAK = os.path.join(REV, 'backups')                      # git-ignored (Rev_3/.gitignore: backups/)
MODEL = os.path.join(HERE, 'route', 'release_gate', 'model.json')
SUFFIX = '.pre-rev3-x2'
S1, S2 = 'zulu_a7_1.SchDoc', 'zulu_a7_2.SchDoc'
# the two sheets as copied from Rev 2 (md5 of the files on 2026-12-09, = Rev_2's at e7c1957d); for the record and the
# proof, not a refusal: the backup / stray check is what guards the write
MD5_BEFORE = {S1: '4c79e9fd44d3dff49bf7a93d811e264d', S2: '4167ceb77f20ad10b2c43e25fad93b12'}

sys.path.insert(0, os.path.join(REPO, 'Asar_feather', 'Rev_1', 'tools'))   # schdoc, sch_netlist
sys.path.insert(0, HERE)        # first: Asar's tools have their own body_check.py
from schdoc import field, join, owner, read_stream, set_field, split, write_stream  # noqa: E402
import sync_sch_common as C  # noqa: E402  (check_sheet, duplicate_uids only)

# ---- sheet 2: the X2 parameters, old text (the full Rev 2 text, all 41 gates) -> new text ----
OLD_PARAM = {
    'MANF#': '4x PRPC010SAAN-RC',
    'SPEC': 'four 0.1 in male breakaway header strips, 0.64 mm square gold-flash pins, 2.54 mm pitch, through-hole, '
            'mounted from the underside, one part number, four per board: PRPC010SAAN-RC 1x10 for pins 1-10, 11-20, '
            '21-30 and 31-40 (Rev 2, 2026-11-11: both landings moved one pin west so each row splits 10 + 10)',
    'NOTE': 'Pin field ZULU-DIP37 (Rev 2, 2026-11-11): 40 pins of 1.016 mm on 2.54 mm pitch, two rows 22.86 mm '
            '(0.900 in) apart, numbered 1-40 straight through and skipping both landings. The rows are mirror images: '
            'top row pins 1-10 (x 59.69..36.83) = GND, CHAN-CLK, CHAN0..CHAN7, FOUR positions for the micro-USB X1 '
            '(34.29..26.67, X1 centred on x 30.48), pins 11-20 (24.13..1.27) = CHAN8..CHAN13, GND, +3.3V, +1.8V, '
            '+1.0V; bottom row pins 21-30 (59.69..36.83) = GND, VU, RST#, CHAN14..CHAN20, FOUR positions for the LiPo '
            'header X4 at the SAME four x values (X4 centred on x 30.48, top side, opposite X1), pins 31-40 '
            '(24.13..1.27) = CHAN21..CHAN28, ANALOG-IO0, ANALOG-IO1. Each landing is 12.70 mm between the neighbouring '
            'pin centres (36.83 and 24.13). Rev 2 change: pins 10 (CHAN7) and 30 (CHAN20) moved from x 26.67 to 36.83 '
            'and X1/X4 moved 2.54 mm west, so the strips are four identical 1x10. Pin numbers and nets are unchanged. '
            'Three grounds (1, 17, 21); 3.3 V for the header is pin 18 alone; pin 22 VU is the LTC3556 PowerPath '
            'output (VOUT). Sullins PRPC strips fit the holes (0.64 mm square pins, Sullins recommends 1.02 mm). '
            'Alternate: any 2.54 mm 1x40 breakaway strip cut to 10 + 10 twice.',
}
NEW_PARAM = {
    'MANF#': '2x PRPC009SAAN-RC + 2x PRPC011SAAN-RC',
    'SPEC': 'four 0.1 in male breakaway header strips, 0.64 mm square gold-flash pins, 2.54 mm pitch, through-hole, '
            'mounted from the underside, two part numbers, two of each per board: PRPC009SAAN-RC 1x9 for pins 1-9 and '
            '21-29, PRPC011SAAN-RC 1x11 for pins 10-20 and 30-40 (Rev 3, 2026-12-09: both landings moved one pin '
            'east, between pins 9/10 and 29/30, so each row splits 9 + 11)',
    'NOTE': 'Pin field ZULU-DIP37 (Rev 3, 2026-12-09): 40 pins of 1.016 mm on 2.54 mm pitch, two rows 22.86 mm '
            '(0.900 in) apart, numbered 1-40 straight through and skipping both landings. The rows are mirror images: '
            'top row pins 1-9 (x 59.69..39.37) = GND, CHAN-CLK, CHAN0..CHAN6, FOUR positions for the micro-USB X1 '
            '(36.83..29.21, X1 centred on x 33.02), pins 10-20 (26.67..1.27) = CHAN7..CHAN13, GND, +3.3V, +1.8V, '
            '+1.0V; bottom row pins 21-29 (59.69..39.37) = GND, VU, RST#, CHAN14..CHAN19, FOUR positions for the LiPo '
            'header X4 at the SAME four x values (X4 contacts centred on x 33.39, top side, opposite X1), pins 30-40 '
            '(26.67..1.27) = CHAN20..CHAN28, ANALOG-IO0, ANALOG-IO1. Each landing is 12.70 mm between the neighbouring '
            'pin centres (39.37 and 26.67). Rev 3 change: pins 10 (CHAN7) and 30 (CHAN20) moved from x 36.83 back to '
            '26.67, X1 moved 2.54 mm and X4 2.00 mm east (X1 and the pin field as on Fab B Rev 1), so each row is a '
            '1x9 and a 1x11 strip. Pin numbers and nets are unchanged. Three grounds (1, 17, 21); 3.3 V for the '
            'header is pin 18 alone; pin 22 VU is the LTC3556 PowerPath output (VOUT). Sullins PRPC strips fit the '
            'holes (0.64 mm square pins, Sullins recommends 1.02 mm). Alternate: any 2.54 mm 1x40 breakaway strip '
            'cut to 9 + 11 twice.',
}
X2_GATES = 41

# ---- sheet 2: the X2 text frame, exact '~1' lines old -> new ----
FRAME_UID = 'RQLMHDNL'
FRAME = [
    ('TOP ROW, x 59.69 down to 1.27: GND (pin 1), CHAN-CLK (2), CHAN0..CHAN7 (3-10), ',
     'TOP ROW, x 59.69 down to 1.27: GND (pin 1), CHAN-CLK (2), CHAN0..CHAN6 (3-9), '),
    ('  then CHAN8..CHAN13 (11-16), GND, +3.3V, +1.8V, +1.0V (17-20). ',
     '  then CHAN7..CHAN13 (10-16), GND, +3.3V, +1.8V, +1.0V (17-20). '),
    ('BOTTOM ROW, x 59.69 down to 1.27: GND, VU, RST# (pins 21-23), CHAN14..CHAN20 (24-30), ',
     'BOTTOM ROW, x 59.69 down to 1.27: GND, VU, RST# (pins 21-23), CHAN14..CHAN19 (24-29), '),
    ('  then CHAN21..CHAN28 (31-38), ANALOG-IO0, ANALOG-IO1 (39, 40). ',
     '  then CHAN20..CHAN28 (30-38), ANALOG-IO0, ANALOG-IO1 (39, 40). '),
    ('FOUR positions in each row -- x 34.29, 31.75, 29.21, 26.67, between pins 10 and 11 above ',
     'FOUR positions in each row -- x 36.83, 34.29, 31.75, 29.21, between pins 9 and 10 above '),
    ('  and between pins 30 and 31 below -- are RESERVED, not spare: the edge-mounted ',
     '  and between pins 29 and 30 below -- are RESERVED, not spare: the edge-mounted '),
    ('  Rev 2: four identical 1x10 strips (pins 1-10, 11-20, 21-30, 31-40).',
     '  Rev 3: a 1x9 and a 1x11 strip per row (pins 1-9, 10-20, 21-29, 30-40), as in Rev 1.'),
]
FRAME_LINES = 14
CHAR_UNITS = 4.275      # Courier New 8 advance in sheet units (tools/x3_review_sheet3_text.py); sheet 2 FontID 4 is
FRAME_FONT = '4'        # Courier New 8 (header FontName4 / Size4)

# ---- sheet 1: X4's NOTE ----
X4_UID = 'PVBJVFNU'
X4_OLD, X4_NEW = 'between X2 pins 30 and 31;', 'between X2 pins 29 and 30;'

# ---- board facts the new text states (model.json form: pads[] with ref / pad / x / y) ----
REV3 = {'runs': [(1, 9), (10, 20), (21, 29), (30, 40)], 'x2_9_29': 39.37, 'x2_10_30': 26.67,
        'x1': 33.02, 'x4': 33.39, 'ms': (29.5199, 36.5201)}
REV2 = {'runs': [(1, 10), (11, 20), (21, 30), (31, 40)], 'x2_9_29': 39.37, 'x2_10_30': 36.83,
        'x1': 30.48, 'x4': 31.39, 'ms': (26.9799, 33.9801)}


def ascii_ok(t):
    return '|' not in t and '~1' not in t and all(0x20 <= ord(c) <= 0x7e for c in t)


def board_state(model):
    """('rev3' | 'rev2' | 'other', measured facts) of X1 / X2 / X4 on a model.json board."""
    import body_check
    pads = [p for p in model['pads'] if p['ref'] in ('X1', 'X2', 'X4')]
    at = {(p['ref'], str(p['pad'])): p['x'] for p in pads}
    got = {
        'runs': [(a, b) for a, b, _ in body_check.x2_runs([p for p in pads if p['ref'] == 'X2'])],
        'x2_9_29': sorted({round(at[('X2', '9')], 4), round(at[('X2', '29')], 4)}),
        'x2_10_30': sorted({round(at[('X2', '10')], 4), round(at[('X2', '30')], 4)}),
        'x1': round(sum(at[('X1', str(i))] for i in range(1, 6)) / 5, 4),
        'x4': round((at[('X4', '1')] + at[('X4', '2')]) / 2, 4),
        'ms': (round(at[('X1', 'MS1')], 4), round(at[('X1', 'MS2')], 4)),
    }

    def match(want):
        return (got['runs'] == want['runs'] and got['x2_9_29'] == [want['x2_9_29']]
                and got['x2_10_30'] == [want['x2_10_30']] and abs(got['x1'] - want['x1']) < 0.005
                and abs(got['x4'] - want['x4']) < 0.005
                and all(abs(a - b) < 0.0005 for a, b in zip(got['ms'], want['ms'])))
    return ('rev3' if match(REV3) else 'rev2' if match(REV2) else 'other'), got


def x2_gates(recs):
    """list indices of sheet 2's X2 gates (RECORD=1 ZULU-CONN whose designator child says X2)"""
    zulu = {i for i, (h, b) in enumerate(recs) if field(b, 'RECORD') == '1' and field(b, 'LibReference') == 'ZULU-CONN'}
    return sorted(owner(b) for h, b in recs
                  if field(b, 'RECORD') == '34' and owner(b) in zulu and field(b, 'Text') == 'X2')


def targets(recs1, recs2):
    """{sheet: {UniqueID: what}} of the records this script may change, found on the given (pre-edit) records"""
    gates = set(x2_gates(recs2))
    t2 = {field(b, 'UniqueID'): 'X2 %s' % field(b, 'Name') for h, b in recs2
          if field(b, 'RECORD') == '41' and owner(b) in gates and field(b, 'Name') in NEW_PARAM}
    t2[FRAME_UID] = 'X2 frame'
    return {S1: {X4_UID: 'X4 NOTE'}, S2: t2}


def _text(b):
    if re.search(rb'\|%UTF8%Text=', b, re.I):
        raise SystemExit('Refusing: a %UTF8%Text field (record %r); this script edits plain Text only' % b[:60])
    return field(b, 'Text') or ''


def apply_edits(recs1, recs2):
    """(sheet 1 records, sheet 2 records) BEFORE -> (records AFTER, counts). Refuses unless every old text is found
    exactly as expected. Used by tools/rev3_x2_sch_proof.py too."""
    out1, out2 = [list(r) for r in recs1], [list(r) for r in recs2]
    n = {'MANF#': 0, 'SPEC': 0, 'NOTE': 0, 'frame lines': 0, 'X4 NOTE': 0}
    gates = x2_gates(recs2)
    if len(gates) != X2_GATES:
        raise SystemExit('Refusing: %d X2 gates on sheet 2, expected %d' % (len(gates), X2_GATES))
    gset = set(gates)
    per_gate = {g: [] for g in gates}
    for i, (h, b) in enumerate(recs2):
        if field(b, 'RECORD') == '41' and owner(b) in gset and field(b, 'Name') in NEW_PARAM:
            name, text = field(b, 'Name'), _text(b)
            per_gate[owner(b)].append(name)
            if text != OLD_PARAM[name]:
                raise SystemExit('Refusing: X2 %s on record %d is not the Rev 2 text:\n  %s' % (name, i, text))
            out2[i][1] = set_field(b, 'Text', NEW_PARAM[name])
            n[name] += 1
        elif field(b, 'RECORD') == '41' and owner(b) in gset and field(b, 'Name') == 'MANF' and _text(b) != 'Sullins':
            raise SystemExit('Refusing: X2 MANF on record %d is %r, not Sullins' % (i, _text(b)))
        elif field(b, 'RECORD') == '28' and field(b, 'UniqueID') == FRAME_UID:
            segs = _text(b).split('~1')
            if len(segs) != FRAME_LINES or field(b, 'FontID') != FRAME_FONT:
                raise SystemExit('Refusing: frame %s has %d lines / FontID %s' % (FRAME_UID, len(segs), field(b, 'FontID')))
            for old, new in FRAME:
                if segs.count(old) != 1:
                    raise SystemExit('Refusing: frame line not found exactly once: %r' % old)
                segs[segs.index(old)] = new
                n['frame lines'] += 1
            cap = (int(field(b, 'Corner.X')) + int(field(b, 'Corner.X_Frac') or 0) / 1e5
                   - int(field(b, 'Location.X'))) / CHAR_UNITS
            longest = max(len(s.rstrip()) for s in segs)
            if longest > cap:
                raise SystemExit('Refusing: a frame line of %d characters would wrap (capacity %.0f)' % (longest, cap))
            out2[i][1] = set_field(b, 'Text', '~1'.join(segs))
    bad = {g: v for g, v in per_gate.items() if sorted(v) != sorted(NEW_PARAM)}
    if bad:
        raise SystemExit('Refusing: X2 gates without exactly one MANF#/SPEC/NOTE: %s' % sorted(bad.items())[:3])
    for i, (h, b) in enumerate(recs1):
        if field(b, 'UniqueID') == X4_UID:
            if field(b, 'RECORD') != '41' or field(b, 'Name') != 'NOTE':
                raise SystemExit('Refusing: sheet 1 %s is not a NOTE parameter' % X4_UID)
            text = _text(b)
            if text.count(X4_OLD) != 1:
                raise SystemExit('Refusing: X4 NOTE does not contain %r once:\n  %s' % (X4_OLD, text))
            out1[i][1] = set_field(b, 'Text', text.replace(X4_OLD, X4_NEW))
            n['X4 NOTE'] += 1
    want = {'MANF#': X2_GATES, 'SPEC': X2_GATES, 'NOTE': X2_GATES, 'frame lines': len(FRAME), 'X4 NOTE': 1}
    if n != want:
        raise SystemExit('Refusing: edit counts %s, expected %s' % (n, want))
    for new in list(NEW_PARAM.values()) + [w for _, w in FRAME] + [X4_NEW]:
        if not ascii_ok(new):
            raise SystemExit('Refusing: a | , ~1 or non-ASCII character in %r' % new[:60])
    return out1, out2, n


def body_only_text_changed(a, b):
    strip = lambda x: re.sub(rb'\|Text=[^|\x00]*', b'', x, count=1)  # noqa: E731
    return strip(a) == strip(b)


def plan(paths=None):
    """Read both sheets (and their backups), apply the edits; returns a dict the caller writes or prints.
    paths: {S1: path, S2: path} to plan on other files (the proof's in-memory dry run uses the project sheets)."""
    paths = paths or {s: os.path.join(PRJ, s) for s in (S1, S2)}
    cur, base, have_bak = {}, {}, {}
    for s in (S1, S2):
        cur[s] = split(read_stream(paths[s]))
        bak = os.path.join(BAK, s + SUFFIX)
        have_bak[s] = os.path.exists(bak)
        base[s] = split(read_stream(bak)) if have_bak[s] else cur[s]
    tgt = targets(base[S1], base[S2])
    for s in (S1, S2):
        if have_bak[s]:
            stray = [i for i, ((_, a), (_, b)) in enumerate(zip(base[s], cur[s]))
                     if a != b and field(a, 'UniqueID') not in tgt[s]]
            if len(base[s]) != len(cur[s]) or stray:
                raise SystemExit('Refusing: %s differs from its backup outside the target records (%d vs %d records, '
                                 'stray %s)' % (s, len(cur[s]), len(base[s]), stray[:10]))
    out1, out2, n = apply_edits(base[S1], base[S2])
    out = {S1: out1, S2: out2}
    for s in (S1, S2):
        C.check_sheet(out[s], C.duplicate_uids(base[s]))
        changed = [i for i, ((_, a), (_, b)) in enumerate(zip(base[s], out[s])) if a != b]
        if any(field(base[s][i][1], 'UniqueID') not in tgt[s] for i in changed):
            raise SystemExit('Refusing: an edit landed outside the target records on %s' % s)
        if not all(body_only_text_changed(base[s][i][1], out[s][i][1]) for i in changed):
            raise SystemExit('Refusing: a field other than Text would change on %s' % s)
        blob = join(out[s])
        if [b for _, b in split(blob)] != [b for _, b in out[s]]:
            raise SystemExit('Refusing: %s does not survive join/split' % s)
    return {'paths': paths, 'cur': cur, 'base': base, 'out': out, 'have_bak': have_bak, 'counts': n, 'targets': tgt}


def x2exe_running():
    try:
        o = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq X2.EXE', '/NH', '/FO', 'CSV'],
                           capture_output=True, text=True, timeout=60).stdout
    except (OSError, subprocess.SubprocessError) as e:
        raise SystemExit('Refusing: cannot list processes (%s), so cannot tell whether Altium is running' % e)
    return [ln for ln in o.splitlines() if ln.upper().startswith('"X2.EXE"')]


def exclusive_ok(path):
    import pythoncom
    from win32com import storagecon
    try:
        stg = pythoncom.StgOpenStorage(path, None, storagecon.STGM_READWRITE | storagecon.STGM_SHARE_EXCLUSIVE, None, 0)
        stg = None  # noqa: F841
        return True
    except pythoncom.com_error:
        return False


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--write', action='store_true', help='write the sheets (default: dry run)')
    ap.add_argument('--model', default=MODEL, help='board model.json for the position check')
    ap.add_argument('--before-board', action='store_true', help='allow --write while the model is Rev 2 geometry')
    ap.add_argument('--altium-not-on-rev3', action='store_true',
                    help='allow --write while X2.EXE runs, when it is known to hold no Rev_3 document (exclusive open still required)')
    args = ap.parse_args()

    state, got = board_state(json.load(open(args.model)))
    print('board model %s: %s geometry %s' % (os.path.relpath(args.model, REV), state, got))
    P = plan()
    for s in (S1, S2):
        changed = [i for i, ((_, a), (_, b)) in enumerate(zip(P['base'][s], P['out'][s])) if a != b]
        print('%s: %d records, Weight %s, %d to change %s; backup %s' % (
            s, len(P['out'][s]), field(P['out'][s][0][1], 'Weight'), len(changed),
            changed if len(changed) < 4 else '%s..%s' % (changed[:3], changed[-1]),
            'exists' if P['have_bak'][s] else 'not yet'))
    print('edits:', P['counts'])
    todo = [s for s in (S1, S2) if [b for _, b in P['out'][s]] != [b for _, b in P['cur'][s]]]
    if not args.write:
        print('DRY RUN: nothing written (%s would be written). --write to apply.' % (todo or 'no sheet'))
        return
    if state == 'other' or (state == 'rev2' and not args.before_board):
        raise SystemExit('Refusing: the board model is %s geometry; the new text states Rev 3 positions (%s).%s'
                         % (state, REV3, ' Pass --before-board to write the text before the board moves.'
                            if state == 'rev2' else ''))
    running = x2exe_running()
    if running and args.altium_not_on_rev3:
        print('X2.EXE is running (%s); --altium-not-on-rev3 given, relying on the exclusive-open check' % running)
    elif running:
        raise SystemExit('Refusing: X2.EXE (Altium) is running (%s). Close it first; nothing written.' % running)
    if not todo:
        print('both sheets already = backup + EDITS; nothing written')
        return
    for s in todo:
        if not exclusive_ok(P['paths'][s]):
            raise SystemExit('Refusing: %s is open elsewhere (no exclusive access); nothing written.' % s)
    os.makedirs(BAK, exist_ok=True)
    for s in (S1, S2):
        bak = os.path.join(BAK, s + SUFFIX)
        if not os.path.exists(bak):
            shutil.copy2(P['paths'][s], bak)
            if [b for _, b in split(read_stream(bak))] != [b for _, b in P['base'][s]]:
                raise SystemExit('Refusing: backup %s does not match what was planned on' % bak)
    for s in todo:
        blob = join(P['out'][s])
        write_stream(P['paths'][s], blob)
        if read_stream(P['paths'][s]) != blob:
            raise SystemExit('read-back mismatch on %s (restore it from %s)' % (s, s + SUFFIX))
        print('wrote %s; backup backups/%s%s' % (s, s, SUFFIX))
    print('now: python -B tools/rev3_x2_sch_proof.py, then open the project in Altium and Validate')


if __name__ == '__main__':
    main()
