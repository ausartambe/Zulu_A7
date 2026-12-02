"""Asar Feather Rev 2, 2026-12-01: every remaining text overlap on sheets asar_a7_1 (PDF page 2) and asar_a7_4 (page 5).

WHY.  After tools/sheet_drafting_fixes.py, the Smart PDF still showed older overlaps on these two sheets: texts printed
over other texts, wires or symbols, plus six dangling wire overshoots on asar_a7_4. Owner, 2026-12-01: "Fix them too".

WHAT.  Drawing only. The edits are the guarded ops in tools/sheet_overlap_ops.json (one list per sheet; each op says
why).
- Kinds:
  - set: move or re-justify a text, label, port or wire vertex;
  - add_wire: a short stub that carries a label;
  - delete: a junction dot where nothing branches, a wire overshoot, or a redundant net label (FT-VCORE 1215,
    whose bus segment carries label 1213).
- Not touched: no component, pin or symbol moves.
- What each op does:
  - every label and port stays on its own net;
  - the dangling ends are trimmed to the label they feed;
  - the overshoot is removed.
- asar_a7_1: VBATT and PWR_FB3 get 10-unit jogs under the C78/C147 and C80 ground symbols. Their GND text sat on
  the other net's wire, and the parts have no room to move up (their rotated values would then hit the ground bars
  or the rail above).
- asar_a7_4: the C135-C138 group keeps one pattern, designator left of its own body (C135 at body - 8, like C136-C138)
  and value right; C135's value, which has no free column on its right, sits centred under its body below the bus.
- The ops were designed and adversarially reviewed with a predicted-ink scan of the PDF page. They were then checked
  on the exported PDF, and a second round (C135 texts, five more stray dots, the redundant label) was verified the same
  way (session 2026-12-01).

GUARDS.
- Every op names the record's RECORD type and UniqueID plus each field it changes, with today's value. If any
  value differs, nothing is written.
- Each sheet's nets (dq_series_r_inline.net_map) must be identical before and after, else nothing is written.
- Then run tools/sch_netlist.py on the project; it must match the netlist from before (230 nets).

ORDER.  Record indices are those of the input file. All guards run first; then the sets, then the new wires
(appended), then the deletes, which renumber OwnerIndex.

INPUTS.
- The sheets as tools/sheet_drafting_fixes.py left them (MD5s below), kept as
  backups/<sheet>.SchDoc.pre-overlap; reruns read the backups.
- Running sheet_drafting_fixes.py again would overwrite these sheets: run this script after it.

    python tools/sheet_overlap_fixes.py
"""
import hashlib
import json
import os
import random
import re
import shutil
import string
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from schdoc import del_field, delete, field, join, owner, read_stream, set_field, split, write_stream  # noqa: E402
from dq_series_r_inline import net_map  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRJ = os.path.join(ROOT, 'Asar_feather.PrjPcb')
BAK = os.path.join(ROOT, 'backups')
OPS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sheet_overlap_ops.json')
SRC_MD5 = {'asar_a7_1': '4141bffdcf3dcb4ecb8bb1363ffa7e7f', 'asar_a7_4': 'e0eaf2be0ddee4fc24540d79e3a40851'}


def md5(path):
    return hashlib.md5(open(path, 'rb').read()).hexdigest()


def has_field(body, key):
    return re.search(rb'\|(?:%UTF8%)?' + re.escape(key.encode()) + rb'=', body, re.I) is not None


def put(body, key, value):
    """replace a field in place, delete it (value ''), or append it before the NUL."""
    if value == '':
        return del_field(body, key)
    if has_field(body, key):
        return set_field(body, key, value)
    assert body.endswith(b'\x00')
    return body[:-1] + b'|' + key.encode('latin-1') + b'=' + value.encode('latin-1') + b'\x00'


def guard(R, n, op):
    i, exp = op['rec'], op['expect']
    if not 0 < i < len(R):
        sys.exit('op %d: record %d out of range' % (n, i))
    b = R[i][1]
    if 'RECORD' not in exp or (field(b, 'UniqueID') is not None and 'UniqueID' not in exp):
        sys.exit('op %d: expect must name RECORD and UniqueID' % n)
    bad = ['%s is %r, expected %r' % (k, field(b, k), v) for k, v in exp.items() if field(b, k) != v]
    if bad:
        sys.exit('op %d record %d: %s -- nothing written' % (n, i, '; '.join(bad)))
    if op['op'] == 'set':
        for k, v in op['set'].items():
            if k not in exp:
                sys.exit('op %d: %s changed but not in expect' % (n, k))
            if '|' in v or '\x00' in v:
                sys.exit('op %d: illegal character in %s' % (n, k))
    elif any(owner(c) == i for h, c in R[1:]):
        sys.exit('op %d: record %d owns other records' % (n, i))


def apply(R, ops, sheet):
    for n, op in enumerate(ops):
        if op['op'] in ('set', 'delete'):
            guard(R, n, op)
        elif op['op'] == 'add_wire':
            p = op['points']
            if len(p) < 2 or any(not isinstance(v, int) for xy in p for v in xy) or \
                    any(a[0] != b[0] and a[1] != b[1] for a, b in zip(p, p[1:])):
                sys.exit('op %d: wire points must be 2+ integer, orthogonal' % n)
        else:
            sys.exit('op %d: unknown op %s' % (n, op['op']))
    R = [[h, b] for h, b in R]
    for op in ops:
        if op['op'] == 'set':
            b = R[op['rec']][1]
            for k, v in op['set'].items():
                b = put(b, k, v)
            R[op['rec']][1] = b
    rng = random.Random(sheet)
    used = {field(b, 'UniqueID') for h, b in R}
    proto = next(h for h, b in R if field(b, 'RECORD') == '27')
    for op in ops:
        if op['op'] == 'add_wire':
            uid = next(u for u in iter(lambda: ''.join(rng.choice(string.ascii_uppercase) for _ in range(8)), None)
                       if u not in used)
            used.add(uid)
            body = '|RECORD=27|OwnerPartId=-1|LineWidth=1|Color=32768|UniqueID=%s|LocationCount=%d' % (
                uid, len(op['points']))
            body += ''.join('|X%d=%d|Y%d=%d' % (j, x, j, y) for j, (x, y) in enumerate(op['points'], 1))
            R.append([proto, body.encode('latin-1') + b'\x00'])
    drops = [op['rec'] for op in ops if op['op'] == 'delete']
    if drops:
        R = delete(R, drops)
    R[0][1] = set_field(R[0][1], 'Weight', str(len(R) - 1))
    return R


def main():
    allops = json.load(open(OPS, encoding='utf-8'))
    for sheet in ('asar_a7_1', 'asar_a7_4'):
        path = os.path.join(PRJ, sheet + '.SchDoc')
        bak = os.path.join(BAK, sheet + '.SchDoc.pre-overlap')
        if not os.path.exists(bak):
            if md5(path) != SRC_MD5[sheet]:
                sys.exit('%s: MD5 %s is not the expected input %s' % (sheet, md5(path), SRC_MD5[sheet]))
            shutil.copy2(path, bak)
        if md5(bak) != SRC_MD5[sheet]:
            sys.exit('%s: backup MD5 mismatch' % sheet)
        ops = allops[sheet]
        R0 = split(read_stream(bak))
        R1 = apply(R0, ops, sheet)
        before, after = net_map(R0), net_map(R1)
        if before != after:
            for k in sorted(set(before) | set(after)):
                if before.get(k) != after.get(k):
                    print('  NET DIFF', k, sorted(before.get(k, ())), '->', sorted(after.get(k, ())))
            sys.exit('%s: nets changed -- nothing written' % sheet)
        data = join(R1)
        shutil.copy2(bak, path)
        write_stream(path, data)
        assert read_stream(path) == data
        kinds = {k: sum(o['op'] == k for o in ops) for k in ('set', 'add_wire', 'delete')}
        print('%s: %d ops %s; records %d -> %d; sheet nets identical (%d nets); MD5 %s'
              % (sheet, len(ops), kinds, len(R0), len(R1), len(after), md5(path)))


if __name__ == '__main__':
    main()
