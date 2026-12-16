# -*- coding: utf-8 -*-
"""Schematic-vs-PcbDoc component PARAMETER sync gate. Read only.

Ported 2026-12-16 from Zulu_A7_Fab_B/Rev_5/tools/param_sync_gate.py (there since 2026-12-10, when a release ran clean on
a board that still carried the old MANF#, SPEC and NOTE of two connectors). Changes for Asar: the paths, the SchDoc
reader is tools/schdoc.py, a small reader for Texts6, and the component DESCRIPTION is compared too. Why here: Rev 3
replaces X3 (Hirose DM3D-SF -> Molex 503398-1892), and the board stores its own copy of X3's part number and notes.

    python -B tools/param_sync_gate.py                     this folder's board against its schematics
    python -B tools/param_sync_gate.py --pcb PATH --sch-dir DIR
    import param_sync_gate; param_sync_gate.check(prj_dir, pcb) -> [Diff]; refusal(prj_dir, pcb) -> message or None

Exit 1 and one line per difference, or 'PARAM_SYNC PASS: n designators, m parameters compared' and exit 0. Both release
scripts call refusal() before they write anything.

Schematic side: the SchDocs the .PrjPcb lists. Each RECORD=1 component, its designator (RECORD=34) and its parameters
(RECORD=41: Name, Text; a %UTF8%Text wins). A multi-gate part is one record per gate: every gate that carries a
parameter must give it the same value, else 'gates disagree'.
PcbDoc side (olefile): PrimitiveParameters/Data, groups of 4-byte length-prefixed |KEY=VALUE| records; Component#<k> is
the k-th Components6 record, whose UNIQUEID must equal the group's PRIMITIVEID (checked). Altium stores '=' in a VALUE as
'{}', undone here. The Comment is the component's comment text in Texts6, read in full from WideStrings6.

Compared, per designator: every parameter name on either side, the Comment and the description. A designator on one side
only is reported, except schematic symbols without a footprint. Not compared: footprint-library and Altium system
parameters, sheet-level and title-block parameters. The importer's gate bookkeeping (GATE, GateName_<n>, SymbolName_<n>)
only has to match one of the gates.
"""
import argparse
import glob
import os
import re
import struct
import sys
from collections import defaultdict, namedtuple

import olefile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PRJ = os.path.join(ROOT, 'Asar_feather.PrjPcb')
PCB = os.path.join(PRJ, 'asar_feather.PcbDoc')
sys.path.insert(0, HERE)
from schdoc import field, owner, read_stream, split  # noqa: E402

PER_GATE = re.compile(r'(GATE|GateName_\d+|SymbolName_\d+)$')
COMMENT = 'Comment'
DESCR = '(description)'
WIDE_AT = 115           # Texts6 subrecord 1: int32 WideStrings6 index
Diff = namedtuple('Diff', 'ref name sch pcb why')


def text_records(data):
    """Texts6: one type byte (5), then two length-prefixed subrecords per text."""
    i = 0
    while i < len(data):
        if data[i] != 5:
            raise SystemExit('PARAM_SYNC: Texts6 record type %d at byte %d' % (data[i], i))
        i, subs = i + 1, []
        for _ in range(2):
            n = struct.unpack('<I', data[i:i + 4])[0]
            subs.append(data[i + 4:i + 4 + n])
            i += 4 + n
        yield subs


def natkey(ref):
    m = re.match(r'(\D*)(\d*)(.*)', ref)
    return m.group(1), int(m.group(2) or 0), m.group(3)


def sheets(sch_dir):
    prj = glob.glob(os.path.join(sch_dir, '*.PrjPcb'))
    if len(prj) == 1:
        lines = open(prj[0], encoding='latin-1').read().splitlines()
        docs = [ln.split('=', 1)[1].strip() for ln in lines if ln.startswith('DocumentPath=')]
        out = [os.path.join(sch_dir, d) for d in docs if d.lower().endswith('.schdoc')]
    else:
        out = sorted(glob.glob(os.path.join(sch_dir, '*.SchDoc')))
    missing = [p for p in out if not os.path.isfile(p)]
    if not out or missing:
        raise SystemExit('PARAM_SYNC: no schematic sheets in %s%s'
                         % (sch_dir, ' (missing %s)' % missing if missing else ''))
    return out


def _text(body):
    m = re.search(rb'\|%UTF8%Text=([^|\x00]*)', body)
    return m.group(1).decode('utf-8') if m else (field(body, 'Text') or '')


def _descr(body):
    m = re.search(rb'\|%UTF8%ComponentDescription=([^|\x00]*)', body)
    return m.group(1).decode('utf-8') if m else (field(body, 'ComponentDescription') or '')


def read_sch(sch_dir):
    """{designator: {parameter: [(sheet, part id, value), ...]}} for every designator placed on a board."""
    params, has_fp = defaultdict(lambda: defaultdict(list)), defaultdict(bool)
    for path in sheets(sch_dir):
        recs = split(read_stream(path))
        comps = {i for i, (h, b) in enumerate(recs) if field(b, 'RECORD') == '1'}
        des = {owner(b): field(b, 'Text') for h, b in recs if field(b, 'RECORD') == '34' and owner(b) in comps}
        impl = {i: owner(b) for i, (h, b) in enumerate(recs) if field(b, 'RECORD') == '44' and owner(b) in comps}
        sheet = os.path.basename(path)
        for i, (h, b) in enumerate(recs):
            o = owner(b)
            if field(b, 'RECORD') == '45' and field(b, 'ModelType') == 'PCBLIB' and field(b, 'ModelName') \
                    and o in impl and des.get(impl[o]) and field(recs[impl[o]][1], 'ComponentKind') != '2':
                has_fp[des[impl[o]]] = True
            elif field(b, 'RECORD') == '1' and des.get(i):
                params[des[i]][DESCR].append((sheet, field(b, 'CurrentPartId') or '1', _descr(b)))
            elif field(b, 'RECORD') == '41' and o in comps and des.get(o):
                part = field(recs[o][1], 'CurrentPartId') or '1'
                params[des[o]][field(b, 'Name')].append((sheet, part, _text(b)))
    return {ref: dict(p) for ref, p in params.items() if has_fp[ref]}


def _length_records(data):
    out, i = [], 0
    while i + 4 <= len(data):
        n = struct.unpack('<I', data[i:i + 4])[0]
        out.append(data[i + 4:i + 4 + n].decode('latin-1').rstrip('\x00'))
        i += 4 + n
    if i != len(data):
        raise SystemExit('PARAM_SYNC: stream framing broken at byte %d of %d' % (i, len(data)))
    return out


def _kv(rec):
    kv = {}
    for item in rec.strip('|').split('|'):
        if '=' in item:
            k, v = item.split('=', 1)
            if k.startswith('%UTF8%'):    # the record is decoded latin-1; the %UTF8% copy holds UTF-8 bytes
                k, v = k[6:], v.encode('latin-1').decode('utf-8', 'replace')
            kv[k] = v
    return kv


def read_pcb(pcb):
    """({designator: {parameter: [value, ...]}}, {designator: comment}, [problems]) of the PcbDoc."""
    f = olefile.OleFileIO(pcb)
    try:
        comps = [_kv(r) for r in _length_records(f.openstream('Components6/Data').read())]
        recs = _length_records(f.openstream('PrimitiveParameters/Data').read())
        texts = f.openstream('Texts6/Data').read()
        wide = f.openstream('WideStrings6/Data').read() if f.exists('WideStrings6/Data') else b''
    finally:
        f.close()
    refs = [c.get('SOURCEDESIGNATOR') or '(Components6 #%d, no designator)' % i for i, c in enumerate(comps)]
    problems = ['PcbDoc designator %s appears %d times' % (r, refs.count(r)) for r in sorted(set(refs), key=natkey)
                if refs.count(r) > 1]
    params = {r: defaultdict(list) for r in refs}
    for r, c in zip(refs, comps):
        params[r][DESCR].append(c.get('SOURCEDESCRIPTION', ''))
    k = 0
    while k < len(recs):
        h = _kv(recs[k])
        m = re.fullmatch(r'Component#(\d+)', h.get('ID', ''))
        if not m or 'COUNT' not in h:
            raise SystemExit('PARAM_SYNC: unexpected PrimitiveParameters header %r' % recs[k][:120])
        ci, cnt = int(m.group(1)), int(h['COUNT'])
        if ci >= len(comps) or comps[ci].get('UNIQUEID') != h.get('PRIMITIVEID'):
            raise SystemExit('PARAM_SYNC: %s does not map to Components6 record %d (UNIQUEID %s)'
                             % (recs[k][:80], ci, comps[ci].get('UNIQUEID') if ci < len(comps) else None))
        if not h.get('APPURTENANCE'):          # Footprint / System groups: not from the schematic
            for rec in recs[k + 1:k + 1 + cnt]:
                p = _kv(rec)
                params[refs[ci]][p['NAME']].append(p.get('VALUE', '').replace('{}', '='))
        k += 1 + cnt
    ws, i = {}, 0
    while i + 8 <= len(wide):
        idx, n = struct.unpack('<ii', wide[i:i + 8])
        ws[idx] = wide[i + 8:i + 8 + n].decode('utf-16-le').rstrip('\x00')
        i += 8 + n
    comment = {}
    for b, s in text_records(texts):
        if b[40] != 1:
            continue
        ci = struct.unpack('<H', b[7:9])[0]
        pascal = s[1:1 + s[0]].decode('latin-1') if s else ''
        full = ws.get(struct.unpack('<i', b[WIDE_AT:WIDE_AT + 4])[0]) if len(b) >= WIDE_AT + 4 else None
        if full is None or (len(pascal) < 255 and full != pascal):
            raise SystemExit('PARAM_SYNC: comment text of Components6 record %d: WideStrings6 %r, Texts6 %r'
                             % (ci, full, pascal))
        if ci < len(refs):
            if refs[ci] in comment:
                problems.append('PcbDoc %s has two comment texts' % refs[ci])
            comment[refs[ci]] = full
    return {r: dict(p) for r, p in params.items()}, comment, problems


def compare(sch, pcb):
    """(differences, designators compared, parameters compared) of read_sch() against read_pcb()."""
    pparams, pcomment, problems = pcb
    diffs = [Diff('-', '-', '', '', p) for p in problems]
    for ref in sorted(set(sch) ^ set(pparams), key=natkey):
        diffs.append(Diff(ref, '-', '', '', 'schematic only' if ref in sch else 'PcbDoc only'))
    both = sorted(set(sch) & set(pparams), key=natkey)
    n = 0
    for ref in both:
        sp, pp = sch[ref], dict(pparams[ref])
        if ref in pcomment:
            pp[COMMENT] = [pcomment[ref]]
        for name in sorted(set(sp) | set(pp), key=lambda s: (s != COMMENT, s.lower(), s)):
            svals = sorted({v for _, _, v in sp.get(name, [])})
            pvals = sorted(set(pp.get(name, [])))
            if not svals or not pvals:
                diffs.append(Diff(ref, name, svals[0] if svals else '', pvals[0] if pvals else '',
                                  'schematic only' if svals else 'PcbDoc only'))
                continue
            n += 1
            if len(pvals) > 1:
                diffs.append(Diff(ref, name, svals[0], ' / '.join(pvals), 'PcbDoc has it twice'))
            elif PER_GATE.match(name):
                if pvals[0] not in svals:
                    diffs.append(Diff(ref, name, ' / '.join(svals), pvals[0], 'not any gate\'s value'))
            elif len(svals) > 1:
                gates = defaultdict(list)
                for sheet, part, v in sp[name]:
                    gates[v].append('%s part %s' % (sheet, part))
                diffs.append(Diff(ref, name, ' / '.join('%r on %d gate(s) (%s)' % (short(v, 40), len(g), g[0])
                                                        for v, g in gates.items()), pvals[0], 'gates disagree'))
            elif svals[0] != pvals[0]:
                diffs.append(Diff(ref, name, svals[0], pvals[0], 'differs'))
    return diffs, len(both), n


def check(prj_dir, pcb):
    """Every difference between the schematics in prj_dir and the PcbDoc pcb (empty list = in sync)."""
    return compare(read_sch(prj_dir), read_pcb(pcb))[0]


def short(text, width=70):
    return text if len(text) <= width else text[:width - 3] + '...'


def fmt(d, width=70):
    """One line per difference; long values are cut around their first differing character."""
    if d.why in ('schematic only', 'PcbDoc only') and d.name == '-' or d.ref == '-':
        return '%s: %s' % (d.ref, d.why)
    if d.why != 'differs' or (len(d.sch) <= width and len(d.pcb) <= width):
        sw = 6 * width if d.why == 'gates disagree' else 2 * width     # keep the odd gate's sheet and part id
        return '%s %s (%s): schematic %r | PcbDoc %r' % (d.ref, d.name, d.why, short(d.sch, sw),
                                                         short(d.pcb, 2 * width))
    at = next((i for i, (a, b) in enumerate(zip(d.sch, d.pcb)) if a != b), min(len(d.sch), len(d.pcb)))
    lo = max(0, at - 20)
    cut = lambda s: ('...' if lo else '') + s[lo:lo + width] + ('...' if len(s) > lo + width else '')  # noqa: E731
    return '%s %s (differs at character %d of %d / %d): schematic %r | PcbDoc %r' % (
        d.ref, d.name, at + 1, len(d.sch), len(d.pcb), cut(d.sch), cut(d.pcb))


def refusal(prj_dir, pcb, limit=20):
    """None when the PcbDoc carries the schematic's parameters, else the refusal message for the release scripts."""
    diffs = check(prj_dir, pcb)
    if not diffs:
        return None
    lines = ['Refusing, nothing written: the PcbDoc %s does not carry the schematic\'s component parameters '
             '(tools/param_sync_gate.py, %d difference(s)):' % (os.path.basename(pcb), len(diffs))]
    lines += ['  ' + fmt(d) for d in diffs[:limit]]
    if len(diffs) > limit:
        lines.append('  ... %d more: python -B tools/param_sync_gate.py' % (len(diffs) - limit))
    lines.append('Run Design > Update PCB Document in Altium for the PARAMETERS ONLY (keep the parameter / comment '
                 'rows of the designators above, untick every other row), Execute Changes, save the PcbDoc, then '
                 're-measure (tools/fab_facts.py) and rebuild the release.')
    return '\n'.join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--pcb', default=PCB, help='PcbDoc (default: this revision\'s board)')
    ap.add_argument('--sch-dir', default=PRJ, help='folder of the SchDocs (default: this revision\'s project folder)')
    args = ap.parse_args()
    diffs, n_ref, n_par = compare(read_sch(args.sch_dir), read_pcb(args.pcb))
    for d in diffs:
        print(fmt(d))
    if diffs:
        print('PARAM_SYNC FAIL: %d difference(s) (%d designators, %d parameters compared)' % (len(diffs), n_ref, n_par))
        return 1
    print('PARAM_SYNC PASS: %d designators, %d parameters compared' % (n_ref, n_par))
    return 0


if __name__ == '__main__':
    sys.exit(main())
