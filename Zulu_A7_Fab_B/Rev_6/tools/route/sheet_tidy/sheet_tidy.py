"""Fab B Rev 6, 2026-12-18: text overlaps on sheets zulu_a7_1 (Power Supplies) and zulu_a7_4 (FT2232HQ, JTAG, CLOCK).

WHY.  Net labels, designators and values were printed over wires, symbols and each other (for example EE-DATA-DO over
R101). Asar Feather Rev 2 had the same sheets and was cleaned up on 2026-12-01; the owner asked for the same here.

WHAT.  Drawing only; no part, pin, value or net changes. The edits are the guarded ops in sheet_tidy_ops.json, each with
its reason: Asar_feather/Rev_2/tools/sheet_overlap_ops.json and the fixes of Asar_feather/Rev_2/tools/sheet_drafting_fixes.py,
matched to this board's records by UniqueID or, for objects drawn anew here, by position. Kinds:
  set       move, turn or re-justify a text, label, port, junction dot or wire vertex (FontID only to switch between the
            horizontal and vertical version of the same font, NotAutoPosition flags so that Altium keeps the place), or
            re-wrap the power note on zulu_a7_1;
  add_wire  a short stub that carries a label;
  delete    a wire overshoot, a redundant FT-VCORE label, a junction dot where nothing branches.
One clean-up is this board's own: U2's right-hand GND port, which stood on its own bus, now hangs below it.

NOT TAKEN FROM ASAR.
  - The junction dots at (260,1072) and (260,1082) on zulu_a7_1 stay: X1's shell pins MS1/MS2 end on them here.
  - The junction dot at (512,552) on zulu_a7_4 stays: U2's exposed pad makes it a real joint on the GND bus.
  - The X1 note is another text here and its last line already clears U7, so it does not move.

GUARDS.  Input MD5s. A set or delete names RECORD, UniqueID and today's value of each field it changes, may touch only
the record types and fields in MAY_SET / MAY_DELETE and a wire's vertices, never a hidden record, may change Text only
in a note (type 4), where the words must stay the same, and FontID only to a font of the same name and size. All other
records stay byte-identical apart from OwnerIndex, which a deletion renumbers. The netlist of the whole project
(sch_netlist.build) is identical before and after; no net label or port loses its wire or pin; no joint of three or more
wires, pins or ports loses its junction dot and no dot is added where fewer meet. All of this is checked on a copy
before the first live sheet is written; if a write fails, the sheets are put back.

Run with the sheets CLOSED in Altium, from Rev_6:
    python -B tools/route/sheet_tidy/sheet_tidy.py            (dry run: checks, writes nothing)
    python -B tools/route/sheet_tidy/sheet_tidy.py --apply    (backups/<sheet>.SchDoc.pre-tidy)
sheet_tidy2.py runs the same checks on the other five sheets.
"""
import glob
import hashlib
import json
import os
import random
import re
import shutil
import string
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
PROJECT = os.path.join(ROOT, 'Imported zulu_a7.PrjPcb')
BACKUPS = os.path.join(ROOT, 'backups')
sys.path.insert(0, os.path.normpath(os.path.join(ROOT, '..', '..', 'Asar_feather', 'Rev_2', 'tools')))   # schdoc, sch_netlist
from schdoc import del_field, delete, field, join, owner, read_stream, set_field, split, write_stream  # noqa: E402
from sch_netlist import build, num, sheet_objects  # noqa: E402

SRC_MD5 = {'zulu_a7_1': '4c79e9fd44d3dff49bf7a93d811e264d',      # 2026-11-28
           'zulu_a7_4': '0c14b405015425b70fc587ce0dbf22b1'}      # 2026-12-18, LD5 blue
OPS = os.path.join(HERE, 'sheet_tidy_ops.json')
SUFFIX = '.pre-tidy'
PLACE = {'Location.X', 'Location.X_Frac', 'Location.Y', 'Location.Y_Frac', 'Orientation'}
TEXT = PLACE | {'Justification', 'FontID'}
MAY_SET = {'4': {'Location.Y', 'Text'}, '17': PLACE, '25': TEXT, '29': {'Location.X', 'Location.Y'},      # note, port, label, dot
           '34': TEXT | {'OverrideNotAutoPosition'}, '41': TEXT | {'NotAutoPosition'}}                     # designator, value
MAY_DELETE = {'25', '27', '29'}                                  # label, wire, dot


def md5(path):
    with open(path, 'rb') as fh:
        return hashlib.md5(fh.read()).hexdigest()


def put(body, key, value):
    """Replace a field in place, delete it (value ''), or append it before the NUL."""
    if value == '':
        return del_field(body, key)
    if re.search(rb'\|(?:%UTF8%)?' + re.escape(key.encode()) + rb'=', body, re.I):
        return set_field(body, key, value)
    assert body.endswith(b'\x00')
    return body[:-1] + b'|' + key.encode('latin-1') + b'=' + value.encode('latin-1') + b'\x00'


def guard(R, sheet, n, op):
    i, exp, b = op['rec'], op['expect'], R[op['rec']][1]
    bad = ['%s is %r, expected %r' % (k, field(b, k), v) for k, v in exp.items() if field(b, k) != v]
    kind = field(b, 'RECORD')
    if bad or not exp.get('UniqueID') or 'RECORD' not in exp or field(b, 'IsHidden') == 'T':
        sys.exit('%s op %d record %d: %s -- nothing written' % (sheet, n, i, '; '.join(bad) or 'hidden or not identified'))
    if op['op'] == 'set':
        for k, v in op['set'].items():
            allowed = k in MAY_SET.get(kind, ()) or (kind == '27' and re.fullmatch(r'LocationCount|[XY]\d+', k))
            if not allowed or k not in exp or '|' in v or '\x00' in v:
                sys.exit('%s op %d: field %s of a type %s record is not for this script -- nothing written' % (sheet, n, k, kind))
            if k == 'FontID' and (not field(R[1][1], 'Size' + v) or any(
                    field(R[1][1], f + v) != field(R[1][1], f + exp[k]) for f in ('Size', 'FontName'))):
                sys.exit('%s op %d: FontID %s is another font than %s -- nothing written' % (sheet, n, v, exp[k]))
    elif op['op'] != 'delete' or kind not in MAY_DELETE or any(owner(c) == i for h, c in R[1:]):
        sys.exit('%s op %d: record %d (type %s) may not be deleted -- nothing written' % (sheet, n, i, kind))


def apply(R, ops, sheet):
    for n, op in enumerate(ops):
        if op['op'] == 'add_wire':
            p = op['points']
            assert len(p) >= 2 and all(isinstance(v, int) for xy in p for v in xy)
            assert all(a[0] == b[0] or a[1] == b[1] for a, b in zip(p, p[1:]))
        else:
            guard(R, sheet, n, op)
    notes = [op for op in ops if 'Text' in op.get('set', {})]    # in reading order
    if ' '.join(o['expect']['Text'] for o in notes).split() != ' '.join(o['set']['Text'] for o in notes).split():
        sys.exit('%s: a note lost or gained words -- nothing written' % sheet)
    R = [[h, b] for h, b in R]
    for op in ops:
        if op['op'] == 'set':
            for k, v in op['set'].items():
                R[op['rec']][1] = put(R[op['rec']][1], k, v)
    rng, used = random.Random('tidy' + sheet), {field(b, 'UniqueID') for h, b in R}
    proto = next((h for h, b in R if field(b, 'RECORD') == '27'), None)
    for op in ops:
        if op['op'] == 'add_wire':
            uid = next(u for u in iter(lambda: ''.join(rng.choice(string.ascii_uppercase) for _ in range(8)), None)
                       if u not in used)
            used.add(uid)
            body = '|RECORD=27|OwnerPartId=-1|LineWidth=1|Color=32768|UniqueID=%s|LocationCount=%d' % (uid, len(op['points']))
            body += ''.join('|X%d=%d|Y%d=%d' % (j, x, j, y) for j, (x, y) in enumerate(op['points'], 1))
            R.append([proto, body.encode('latin-1') + b'\x00'])
    drops = [op['rec'] for op in ops if op['op'] == 'delete']
    if drops:
        R = delete(R, drops)
    R[0][1] = set_field(R[0][1], 'Weight', str(len(R) - 1))
    return R


def on_segment(p, a, b):
    return min(a[0], b[0]) <= p[0] <= max(a[0], b[0]) and min(a[1], b[1]) <= p[1] <= max(a[1], b[1]) and \
        abs((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])) < 1e-3


def floating(path):
    """UniqueIDs of net labels and ports whose hot spot is on no wire and no pin end."""
    pins, wires, dots, labels = sheet_objects(path)
    segs, ends = [(a, b) for w in wires for a, b in zip(w, w[1:])], {p for _, _, p in pins}
    return {field(b, 'UniqueID') for h, b in split(read_stream(path)) if field(b, 'RECORD') in ('17', '25')
            for p in [(num(b, 'Location.X'), num(b, 'Location.Y'))] if p not in ends and not any(on_segment(p, *s) for s in segs)}


def junction_faults(path):
    """(joints of three or more wires, pins or ports without a dot, dots where fewer meet)"""
    pins, wires, dots, labels = sheet_objects(path)
    arms = {}

    def arm(p, q):
        arms.setdefault(p, set()).add(((q[0] > p[0]) - (q[0] < p[0]), (q[1] > p[1]) - (q[1] < p[1])))
    segs = [(a, b) for w in wires for a, b in zip(w, w[1:])]
    ports = [(num(b, 'Location.X'), num(b, 'Location.Y')) for h, b in split(read_stream(path)) if field(b, 'RECORD') == '17']
    points = {p for s in segs for p in s} | set(dots) | set(ports) | {p for _, _, p in pins}
    for a, b in segs:
        for p in points:
            if on_segment(p, a, b):
                for q in (a, b):
                    if q != p:
                        arm(p, q)
    ends = {p for w in wires for p in (w[0], w[-1])} | {p for _, _, p in pins} | set(ports)
    n = {p: len(arms.get(p, ())) + sum(q == p for _, _, q in pins) + ports.count(p) for p in points}
    return ({p for p in ends if n[p] >= 3 and p not in set(dots)}, {p for p in dots if n[p] < 3})


def main():
    write = '--apply' in sys.argv
    with open(OPS, encoding='utf-8') as fh:
        allops = json.load(fh)
    data = {}
    with tempfile.TemporaryDirectory() as tmp:
        for path in glob.glob(os.path.join(PROJECT, '*.SchDoc')):
            shutil.copy2(path, tmp)
        before = build(tmp)
        for sheet, ops in allops.items():
            path, work = os.path.join(PROJECT, sheet + '.SchDoc'), os.path.join(tmp, sheet + '.SchDoc')
            if md5(path) != SRC_MD5[sheet]:
                sys.exit('%s: MD5 %s is not the expected input %s' % (sheet, md5(path), SRC_MD5[sheet]))
            R0 = split(read_stream(path))
            R1 = apply(R0, ops, sheet)
            faults0, loose0 = junction_faults(work), floating(work)
            touched = {field(R0[o['rec']][1], 'UniqueID') for o in ops if o['op'] != 'add_wire'}

            def rest(R):     # everything the ops do not name, without the two fields that a deletion renumbers
                return sorted(re.sub(rb'\|(?:OwnerIndex|Weight)=\d+', b'', b) for h, b in R if field(b, 'UniqueID') not in touched)
            new = rest(R1)
            old = rest(R0)
            known = set(old)
            added = [b for b in new if b not in known]
            assert len(added) == sum(o['op'] == 'add_wire' for o in ops) and len(new) == len(old) + len(added)

            def parents(R):                          # (child's type and UniqueID, parent's UniqueID), in file order
                ids = [field(b, 'UniqueID') for h, b in R]
                return [(field(b, 'RECORD'), ids[k], ids[owner(b)]) for k, (h, b) in enumerate(R) if k and owner(b) is not None and ids[k]]
            assert parents(R1) == parents(R0)        # each child still hangs on the same parent
            data[sheet] = join(R1)
            write_stream(work, data[sheet])
            assert read_stream(work) == data[sheet]
            miss, stray = junction_faults(work)
            if miss - faults0[0] or stray - faults0[1]:
                sys.exit('%s: new junction faults: missing %s, stray %s' % (sheet, miss - faults0[0], stray - faults0[1]))
            loose = floating(work)
            if loose - loose0:
                sys.exit('%s: labels or ports off their wire: %s' % (sheet, loose - loose0))
            kinds = {k: sum(o['op'] == k for o in ops) for k in ('set', 'add_wire', 'delete')}
            print('%s: %d ops %s; records %d -> %d; joints without a dot %d -> %d, dots without a joint %d -> %d, '
                  'loose labels or ports %d -> %d' % (sheet, len(ops), kinds, len(R0), len(R1), len(faults0[0]), len(miss),
                                                      len(faults0[1]), len(stray), len(loose0), len(loose)))
        after = build(tmp)
    if before != after:
        for k in sorted(set(before) | set(after)):
            if before.get(k) != after.get(k):
                print('  NET DIFF', k, before.get(k), '->', after.get(k))
        sys.exit('netlist changed -- nothing written')
    print('netlist identical: %d nets, %d pins' % (len(after), sum(map(len, after.values()))))
    if not write:
        print('dry run, nothing written (--apply writes)')
        return
    for sheet in data:
        bak = os.path.join(BACKUPS, sheet + '.SchDoc' + SUFFIX)
        if os.path.exists(bak):
            sys.exit('%s exists -- nothing written' % bak)
    files = {s: (os.path.join(PROJECT, s + '.SchDoc'), os.path.join(BACKUPS, s + '.SchDoc' + SUFFIX)) for s in data}
    for path, bak in files.values():
        shutil.copy2(path, bak)
    try:
        for sheet, stream in data.items():
            write_stream(files[sheet][0], stream)
            if read_stream(files[sheet][0]) != stream:
                raise OSError('%s reads back differently' % sheet)
    except BaseException:
        for path, bak in files.values():
            shutil.copy2(bak, path)
        print('write failed, all sheets put back')
        raise
    for sheet, (path, bak) in files.items():
        print('%s written, MD5 %s' % (sheet, md5(path)))


if __name__ == '__main__':
    main()
