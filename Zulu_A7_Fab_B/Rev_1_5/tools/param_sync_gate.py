# -*- coding: utf-8 -*-
"""Schematic-vs-PcbDoc component PARAMETER sync gate (Fab B Rev 3, 2026-12-10). Read only.

WHY: tools/rev3_x2_sch.py (2026-12-09) wrote the Rev 3 X2 text straight into the SchDocs and no ECO (Design > Update
PCB Document) carried it to the board, so the Rev 3 PcbDoc (md5 491e5e8d) kept Rev 2's X2 MANF# ('4x PRPC010SAAN-RC'),
SPEC and NOTE and X4's NOTE. The release scripts read the BOM from the schematic and never compared the board's own
parameters, so the Rev 3 release ran clean on it; an independent review found it on 2026-12-10. tools/fab_notes.py
and tools/generate_jlcpcb_assembly.py now refuse (nothing written) while this gate reports any difference.

Fab B Rev 4 (2026-12-11): copied from Rev_3/tools (code byte for byte; this docstring updated) and wired into tools/fab_notes.py,
tools/package_fabrication_release.py and tools/generate_jlcpcb_assembly.py; on the Rev 4 board (md5 4ab7ce28) against
the Rev 4 schematics (unchanged from Rev 2) it reports PASS, 207 designators, 2454 parameters. The default board and
schematics are this folder's.

    python -B tools/param_sync_gate.py                     this folder's board against its schematics
    python -B tools/param_sync_gate.py --pcb PATH --sch-dir DIR
    import param_sync_gate; param_sync_gate.check(prj_dir, pcb) -> [Diff]; refusal(prj_dir, pcb) -> message or None

Exit 1 and one line per difference, or 'PARAM_SYNC PASS: n designators, m parameters compared' and exit 0.

Schematic side: the SchDocs the folder's .PrjPcb lists (zulu_a7_0..6; every *.SchDoc when the folder has no .PrjPcb).
Each RECORD=1 component, its designator (the RECORD=34 it owns) and its parameters (the RECORD=41 it owns: Name, Text;
a %UTF8%Text wins). A multi-gate part is one record per gate (X2: 41 gates on sheet 2; U1: 142 on sheets 5 and 6; U3,
U4, R1, R4, R34): every gate that carries a parameter must give it the same value, else 'gates disagree' is reported
(which gate's value an ECO would push is then undefined).
PcbDoc side (olefile, read only): PrimitiveParameters/Data, 4-byte length-prefixed |KEY=VALUE| records in groups: a
header (PRIMITIVEID, ID=Component#<k>, APPURTENANCE, VARIANTGUID, COUNT=n) and n |NAME=|VALUE=| records. Component#<k>
is the k-th Components6 record, whose UNIQUEID must equal the group's PRIMITIVEID (checked). Altium stores '=' in a
VALUE as '{}' (MANF# DFE252012F-2R2M=P2 is stored DFE252012F-2R2M{}P2), undone here. The Comment is the component's
comment text in Texts6 (comment flag), read in full from WideStrings6 (its index is the int32 at byte 115 of the text
record, as KiCad's altium_parser_pcb.cpp; the record's own Pascal string stops at 255 bytes) and checked against it.

Compared, per designator on both sides: every parameter name on either side (a name on one side only is reported: the
ECO would add or remove it) and the Comment (schematic parameter 'Comment' against the board's comment text). A
designator on one side only is reported too, except schematic symbols Altium never places on a board: graphical
components (ComponentKind=2) and symbols without a named PCBLIB model (the FRAMEn title blocks are both). Not compared:
  * the PcbDoc groups with APPURTENANCE=Footprint / System: footprint-library and Altium system parameters, which do
    not come from the schematic (COUNT=0 on all 207 components of Rev 2 and Rev 3, 2026-12-10);
  * schematic parameters no component owns (the hidden sheet-level VERSION#) and the title-block frames' parameters
    (LAST_DATE_TIME, SHEET, AUTHOR, ...): nothing on the board carries them.
PER_GATE, the EAGLE importer's gate bookkeeping (GATE, GateName_<n>, SymbolName_<n>), is compared with a looser rule:
each gate has its own GATE (its pin name: X2 CHAN0, U3 DQ0, ...) and tools/sheet5_reorganize.py renamed only the
owning gate's GateName_<part id> on U1 (72 entries differ between that gate and the other 141), so the gates may
disagree there and the PcbDoc value only has to be one of the gates' values (Altium copies one gate's set). Every
other user parameter (MANF, MANF#, SPEC, NOTE, DNS, MOUSER#, DIGIKEY#, PartName, DeviceName, ...) must match exactly.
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
PRJ = os.path.join(ROOT, 'Imported zulu_a7.PrjPcb')
PCB = os.path.join(PRJ, 'zulu_a7_fab_b.PcbDoc')
sys.path.insert(0, HERE)
from sync_sch_common import field, owner, read_stream, split  # noqa: E402
import sync_altium_read as R  # noqa: E402  (records(): the Texts6 framing)

PER_GATE = re.compile(r'(GATE|GateName_\d+|SymbolName_\d+)$')
COMMENT = 'Comment'
WIDE_AT = 115           # Texts6 subrecord 1: int32 WideStrings6 index
Diff = namedtuple('Diff', 'ref name sch pcb why')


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
    for t, subs in R.records(texts):
        b, s = subs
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
