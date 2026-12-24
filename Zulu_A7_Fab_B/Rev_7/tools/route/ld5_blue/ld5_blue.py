"""LD5 (the DONE LED) orange -> blue and R135 1K -> 140R on Fab B Rev 6, 2026-12-18 (docs/ld5_blue.md).

Owner's change, the same as Asar Feather Rev 2's of 2026-12-16 (Asar_feather/Rev_2/docs/ld5_blue.md; this script is a
port of Asar_feather/Rev_2/tools/route/ld5_blue/ld5_blue.py). Fab B carries the identical DONE LED circuit and texts:
VCC3V3 - R4 G+H 200R - FPGA-DONE - R4-B 100R - DONE - R135 - LD5 - GND.
LTST-C191KFKT (orange, VF ~2.0 V) -> LTST-C191TBKT-5A (InGaN blue, VF 2.8 V typ / 3.05 V max at 5 mA; same 1.60 x 0.80 x
0.55 mm body, lands and cathode end). R135 1K -> 140R (RC0201FR-07140RL, same 0201 footprint): ~1.5 mA (0.6-2.3 mA),
DONE >= 2.66 V worst (VIH 2.0 V).

Schematic, zulu_a7_4.SchDoc: LD5 Comment, MANF#, SPEC, NOTE; R135 Comment, MANF#, NOTE; R4 NOTE (all 8 part records); two
caption lines. Text only: the record count, every owner and the netlist stay (asserted).
PcbDoc: its copies of the same parameters (PrimitiveParameters/Data: LD5, R135 and R4, values taken from the edited
schematic) and the two Comment strings (Texts6/Data and WideStrings6/Data). Every other stream stays byte-identical
(asserted), so copper, masks, paste, silkscreen, drills and placement are those of board 838bc35d (2026-12-16).

Run with both documents CLOSED in Altium, from Rev_6:
    python -B tools/route/ld5_blue/ld5_blue.py            (dry run: checks, writes nothing)
    python -B tools/route/ld5_blue/ld5_blue.py --apply    (backups/<file>.pre-ld5-blue)
"""
import hashlib
import os
import shutil
import struct
import sys

import olefile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(os.path.dirname(HERE))
ROOT = os.path.dirname(TOOLS)
PROJECT = os.path.join(ROOT, 'Imported zulu_a7.PrjPcb')
BACKUPS = os.path.join(ROOT, 'backups')
sys.path.insert(0, os.path.normpath(os.path.join(ROOT, '..', '..', 'Asar_feather', 'Rev_2', 'tools')))   # schdoc, sch_netlist
import pythoncom  # noqa: E402
from win32com import storagecon  # noqa: E402
from schdoc import field, join, owner, read_stream, set_field, split, write_stream  # noqa: E402
from sch_netlist import build  # noqa: E402

SHEET = os.path.join(PROJECT, 'zulu_a7_4.SchDoc')
PCB = os.path.join(PROJECT, 'zulu_a7_fab_b.PcbDoc')
SHEET_MD5 = '517789c063c883f635382fc9e50359e2'     # Rev 6 sheet 4, 2026-12-16
PCB_MD5 = '838bc35d77a5d24f177718f391fa8e20'       # Rev 6 board, 2026-12-16 (DRC 0/0)
SUFFIX = '.pre-ld5-blue'

R4_OLD = ('too weak here: the DONE LED LD5 (R135 1K) hangs on DONE through element B and lights from this pull-up, and '
          'with the internal pull-up alone it would hold DONE near 1.9 V, below the 2.0 V VIH, so startup could stall.')
R4_NEW = ('too weak here: the DONE LED LD5 (blue, R135 140R) hangs on DONE through element B and lights from this '
          'pull-up; with the internal pull-up alone (~0.1 mA) it would barely glow and clamp DONE near 2.5 V, only about '
          '0.5 V above the 2.0 V VIH.')
LD5_NOTE = [('DONE LED (orange): lights', 'DONE LED (blue): lights'), ('through R135 1K, cathode', 'through R135 140R, cathode')]
# (designator, parameter) -> (old text, new text); NOTEs are edited by substring
PARAMS = {
    ('LD5', 'Comment'): ('orange', 'blue'),
    ('LD5', 'MANF#'): ('LTST-C191KFKT', 'LTST-C191TBKT-5A'),
    ('LD5', 'SPEC'): ('orange 605 nm AlInGaP, VF ~2.0 V -- FPGA configured (DONE high)',
                      'blue 470-475 nm InGaN, VF 2.8 V typ / 3.05 V max at 5 mA -- FPGA configured (DONE high)'),
    ('R135', 'Comment'): ('1K', '140'),
    ('R135', 'MANF#'): ('RC0201FR-071KL', 'RC0201FR-07140RL'),
    ('R135', 'NOTE'): (
        'DONE LED series resistor: DONE (FT2232H side of R4-B, pin 1) to LD5 anode (pin 2). Path: VCC3V3 - R4 G+H 200R - '
        'FPGA-DONE - R4-B 100R - DONE - R135 1K - LD5: ~1.2 mA; FPGA-DONE ~3.07 V, DONE ~2.95 V (worst 2.95/2.82 V, VIH '
        '2.0 V). As Zulu A7 no-PMOD Rev 4 (2026-11-25).',
        'DONE LED series resistor: DONE (FT2232H side of R4-B, pin 1) to LD5 anode (pin 2). Path: VCC3V3 - R4 G+H 200R - '
        'FPGA-DONE - R4-B 100R - DONE - R135 140R - LD5: ~1.5 mA; FPGA-DONE ~3.03 V, DONE ~2.88 V (worst 2.86/2.66 V, '
        'VIH 2.0 V). 140R, not the 1K of the orange LED: the blue LED drops about 0.9 V more, so 1K would leave it ~0.5 '
        'mA (0.2 mA worst).'),
}
CAPTIONS = [('DONE LED LD5 (orange): on once FPGA configured', 'DONE LED LD5 (blue): on once FPGA configured'),
            ('on FT side via R4-B 100R) R135 1K ~1.2 mA', 'on FT side via R4-B 100R) R135 140R ~1.5 mA')]


def md5(path):
    return hashlib.md5(open(path, 'rb').read()).hexdigest()


# ---- schematic -------------------------------------------------------------------
def edit_sheet(recs):
    out = [[h, b] for h, b in recs]
    comp = {}
    for h, b in recs:
        if field(b, 'RECORD') == '34' and field(b, 'Text') in ('LD5', 'R135', 'R4'):
            comp.setdefault(field(b, 'Text'), []).append(owner(b))
    assert len(comp['LD5']) == len(comp['R135']) == 1 and len(comp['R4']) == 8, comp
    n = 0
    for (ref, name), (old, new) in PARAMS.items():
        hit = [i for i, (h, b) in enumerate(recs) if field(b, 'RECORD') == '41' and owner(b) == comp[ref][0]
               and field(b, 'Name') == name]
        assert len(hit) == 1 and field(recs[hit[0]][1], 'Text') == old, (ref, name, hit)
        out[hit[0]][1] = set_field(recs[hit[0]][1], 'Text', new)
        n += 1
    for ref, subs in (('LD5', LD5_NOTE), ('R4', [(R4_OLD, R4_NEW)])):
        hit = [i for i, (h, b) in enumerate(recs) if field(b, 'RECORD') == '41' and owner(b) in comp[ref]
               and field(b, 'Name') == 'NOTE']
        assert len(hit) == len(comp[ref]), (ref, hit)
        for i in hit:
            t = field(recs[i][1], 'Text')
            for old, new in subs:
                assert t.count(old) == 1, (ref, i, old)
                t = t.replace(old, new)
            out[i][1] = set_field(recs[i][1], 'Text', t)
            n += 1
    for old, new in CAPTIONS:
        hit = [i for i, (h, b) in enumerate(recs) if field(b, 'RECORD') == '4' and field(b, 'Text') == old]
        assert len(hit) == 1, (old, hit)
        out[hit[0]][1] = set_field(recs[hit[0]][1], 'Text', new)
        n += 1
    diff = [i for i in range(len(recs)) if recs[i][1] != out[i][1]]
    assert len(diff) == n == 17 and all(recs[i][0][2:] == out[i][0][2:] for i in range(len(recs))), (len(diff), n)
    for i in diff:                       # only the Text field moved
        assert set_field(out[i][1], 'Text', field(recs[i][1], 'Text')) == recs[i][1], i
    assert all(len(b) < 65536 for h, b in out)
    return out


def sheet_params(recs):
    """{(ref, NAME): value} for LD5, R135 and R4 (R4's eight records must agree)."""
    ref_of = {owner(b): field(b, 'Text') for h, b in recs if field(b, 'RECORD') == '34'}
    got = {}
    for h, b in recs:
        if field(b, 'RECORD') == '41' and ref_of.get(owner(b)) in ('LD5', 'R135', 'R4') and \
                field(b, 'Name') in ('Comment', 'MANF', 'MANF#', 'SPEC', 'NOTE'):
            k = (ref_of[owner(b)], field(b, 'Name'))
            assert got.setdefault(k, field(b, 'Text')) == field(b, 'Text'), k
    return got


# ---- PcbDoc ----------------------------------------------------------------------
def comp_index(f):
    rows = [r for r in f.openstream('Components6/Data').read().decode('latin-1').split('\x00') if 'PATTERN=' in r]
    return {dict(x.split('=', 1) for x in r.strip('|').split('|') if '=' in x)['SOURCEDESIGNATOR']: k
            for k, r in enumerate(rows)}


def edit_params(d, comps, was, now):
    """PrimitiveParameters/Data: every value of LD5 / R135 / R4 that differs between was and now."""
    want = {k: (was[k], now[k]) for k in now if k[1] != 'Comment' and was[k] != now[k]}
    name_of = {'Component#%d' % comps[r]: r for r in ('LD5', 'R135', 'R4')}
    out, i, who, left, hits = [], 0, None, 0, []
    while i < len(d):
        n = struct.unpack_from('<I', d, i)[0]
        body = d[i + 4:i + 4 + n]
        i += 4 + n
        if body.startswith(b'|PRIMITIVEID='):
            kv = dict(x.split(b'=', 1) for x in body.strip(b'|\x00').split(b'|') if b'=' in x)
            who, left = name_of.get(kv[b'ID'].decode()), int(kv[b'COUNT'])
        else:
            assert left > 0
            left -= 1
            if who:
                name = body.split(b'|NAME=', 1)[1].split(b'|', 1)[0].decode('latin-1')
                if (who, name) in want:
                    # Altium writes '=' inside a value as '{}' here
                    old, new = (('|VALUE=%s|' % v.replace('=', '{}')).encode('latin-1') for v in want[who, name])
                    assert body.count(old) == 1, (who, name, body[:200])
                    body = body.replace(old, new)
                    hits.append((who, name))
        out.append(struct.pack('<I', len(body)) + body)
    assert i == len(d) and sorted(hits) == sorted(want), (hits, sorted(want))
    return b''.join(out), hits


def edit_comments(texts, wide, comps, was, now):
    """Texts6/Data (length-prefixed string) and WideStrings6/Data (index, byte length, UTF-16) of the two Comments."""
    want = {comps[r]: (r, was[r, 'Comment'], now[r, 'Comment']) for r in ('LD5', 'R135')}
    out, i, ws = [], 0, {}
    while i < len(texts):
        assert texts[i] == 5, i
        n1 = struct.unpack_from('<I', texts, i + 1)[0]
        geo = texts[i + 5:i + 5 + n1]
        j = i + 5 + n1
        n2 = struct.unpack_from('<I', texts, j)[0]
        s = texts[j + 4:j + 4 + n2]
        i = j + 4 + n2
        k = struct.unpack_from('<H', geo, 7)[0]
        if k in want and geo[40] == 1 and geo[41] == 0:         # the part's Comment (byte 40), not its designator (41)
            ref, old, new = want[k]
            assert s == bytes([len(old)]) + old.encode(), (ref, s)
            s = bytes([len(new)]) + new.encode()
            ws[struct.unpack_from('<I', geo, 115)[0]] = (ref, old, new)
        out.append(b'\x05' + struct.pack('<I', n1) + geo + struct.pack('<I', len(s)) + s)
    assert len(ws) == 2, ws
    wout, i, done = [], 0, 0
    while i < len(wide):
        k, n = struct.unpack_from('<II', wide, i)
        s = wide[i + 8:i + 8 + n]
        i += 8 + n
        if k in ws:
            assert s == (ws[k][1] + '\0').encode('utf-16-le'), (k, s)
            s = (ws[k][2] + '\0').encode('utf-16-le')
            done += 1
        wout.append(struct.pack('<II', k, len(s)) + s)
    assert i == len(wide) and done == 2
    return b''.join(out), b''.join(wout)


def write_sub_streams(path, new):
    mode = storagecon.STGM_READWRITE | storagecon.STGM_SHARE_EXCLUSIVE
    stg = pythoncom.StgOpenStorage(path, None, mode, None, 0)
    for name, data in new.items():
        storage, stream = name.split('/')
        sub = stg.OpenStorage(storage, None, mode, None, 0)
        stm = sub.OpenStream(stream, None, mode, 0)
        stm.SetSize(len(data))
        stm.Seek(0, 0)
        stm.Write(data)
        stm.Commit(0)
        stm = None
        sub.Commit(0)
        sub = None
    stg.Commit(0)


def streams(path):
    f = olefile.OleFileIO(path)
    try:
        return {'/'.join(p): f.openstream(p).read() for p in f.listdir()}
    finally:
        f.close()


def main():
    apply = '--apply' in sys.argv
    if md5(SHEET) != SHEET_MD5 or md5(PCB) != PCB_MD5:
        raise SystemExit('refusing: zulu_a7_4.SchDoc or zulu_a7_fab_b.PcbDoc is not the Rev 6 file of 2026-12-16')
    recs = split(read_stream(SHEET))
    new = edit_sheet(recs)
    was, now = sheet_params(recs), sheet_params(new)
    S = streams(PCB)
    f = olefile.OleFileIO(PCB)
    comps = comp_index(f)
    f.close()
    pp, hits = edit_params(S['PrimitiveParameters/Data'], comps, was, now)
    tx, wd = edit_comments(S['Texts6/Data'], S['WideStrings6/Data'], comps, was, now)
    patch = {'PrimitiveParameters/Data': pp, 'Texts6/Data': tx, 'WideStrings6/Data': wd}
    print('zulu_a7_4: 17 text fields; PcbDoc: parameters %s, Comments LD5 %s -> %s, R135 %s -> %s'
          % (', '.join('%s %s' % h for h in hits), was['LD5', 'Comment'], now['LD5', 'Comment'],
             was['R135', 'Comment'], now['R135', 'Comment']))
    if not apply:
        print('dry run: nothing written (use --apply)')
        return
    for p in (SHEET, PCB):
        if os.path.exists(os.path.join(BACKUPS, os.path.basename(p) + SUFFIX)):
            raise SystemExit('refusing: a %s backup exists (already applied?)' % SUFFIX)
    for p in (SHEET, PCB):
        shutil.copy2(p, os.path.join(BACKUPS, os.path.basename(p) + SUFFIX))
    before = build(PROJECT)
    write_stream(SHEET, join(new))
    write_sub_streams(PCB, patch)
    ok = [b for h, b in split(read_stream(SHEET))] == [b for h, b in new]
    same_net = build(PROJECT) == before
    N = streams(PCB)
    ok_pcb = set(N) == set(S) and all(N[k] == patch.get(k, S[k]) for k in S)
    if not (ok and same_net and ok_pcb):
        for p in (SHEET, PCB):
            shutil.copy2(os.path.join(BACKUPS, os.path.basename(p) + SUFFIX), p)
        raise SystemExit('restored the backups: sheet read-back %s, netlist identical %s, PcbDoc %s' % (ok, same_net, ok_pcb))
    print('APPLIED. Netlist identical; PcbDoc: %d of %d streams changed (%s), the rest byte-identical'
          % (len(patch), len(S), ', '.join(sorted(patch))))
    print('zulu_a7_4.SchDoc MD5 %s; zulu_a7_fab_b.PcbDoc MD5 %s' % (md5(SHEET), md5(PCB)))


if __name__ == '__main__':
    main()
