"""Proof of tools/x3_molex_sch.py (Fab B Rev 6, X3 = Molex 503398-1892): compare the project's sheets before and after.

    python -B tools/x3_molex_sch_proof.py --before DIR --after DIR [--picture PREFIX] [--controls]

Both folders hold zulu_a7_0..6.SchDoc. In --before a sheet may also be zulu_a7_<n>.SchDoc.pre-x3-molex (that one wins), and a
sheet that is missing there counts as unchanged, so after the live run it is enough to say
    --before backups --after "Imported zulu_a7.PrjPcb"          (before Altium saves the sheets again)
Reads only (--picture writes PREFIX_x3.png and PREFIX_note.png). Exit code 0 = every check passed. --controls also runs the
checks on fifteen broken versions, each of which must fail by the check meant to catch it.

The checks work on the two sets of files, not on the edit's own bookkeeping: records are paired by UniqueID, or by owner,
type and running number for the few that have none. Netlist: Asar_feather/Rev_1/tools/sch_netlist.py (the copy
tools/stemma5_pins_check.py uses). Drawing model: Asar_feather/Rev_3/tools/route/x3_molex/sch/sheet_geom.py; its text positions
are compared with Altium's own PDF of the same old sheet (Rev_4, page 4) when that file is there.
"""
import argparse
import hashlib
import os
import re
import sys

import olefile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import x3_molex_sch as E  # noqa: E402  (the intended texts and places)
from sync_sch_common import field, load, owner, set_field, split, read_stream  # noqa: E402
sys.path.insert(0, os.path.join(REPO, 'Asar_feather', 'Rev_3', 'tools', 'route', 'x3_molex', 'sch'))
sys.path.insert(0, os.path.join(REPO, 'Asar_feather', 'Rev_1', 'tools'))
import sch_netlist  # noqa: E402
import sheet_geom  # noqa: E402

PDF = os.path.join(REPO, 'Zulu_A7_Fab_B', 'Rev_1_3', 'Imported zulu_a7.PrjPcb', 'zulu_a7_fab_b_schematic.pdf')
PDF_MD5 = '4c17ddfff84d779d204eabd434b6c87e'
ASAR3 = os.path.join(REPO, 'Asar_feather', 'Rev_3', 'Asar_feather.PrjPcb', 'asar_a7_3.SchDoc')
PINS = ['1', '2', '3', '4', '5', '6', '7', '8', 'A', 'B', 'G1', 'G2', 'G3', 'G4']
NET = {'1': 'SD-DAT2', '2': 'SD-DAT3', '3': 'SD-CMD', '4': 'VCC3V3', '5': 'SD-CLK', '6': 'GND', '7': 'SD-DAT0',
       '8': 'SD-DAT1', 'A': 'N$X3-A', 'B': 'GND', 'G1': 'GND', 'G2': 'GND', 'G3': 'GND', 'G4': 'GND'}
# a text that still describes the 3M (or the Hirose before it), its shell, its lock pins or the missing detect switch
STALE = re.compile(r"\b3M\b|2908|TS-2197|DM3|Hirose|\bHRS\b|lock.?pin|1\.85 mm|shell tab|no card-detect|sit on X3|X3's shell"
                   r"|SW_A|SW_B|push-pull", re.I)
PORT_TAG = 'port GND (%d,%d)' % E.PORT


class Report:
    def __init__(self, quiet=False):
        self.fails, self.quiet, self.n = [], quiet, 0

    def __call__(self, ok, msg):
        self.n += 1
        if not ok:
            self.fails.append(msg)
        if not self.quiet:
            print(('PASS  ' if ok else 'FAIL  ') + msg)

    def note(self, msg):
        if not self.quiet:
            print('      ' + msg)


def md5(path):
    with open(path, 'rb') as f:
        return hashlib.md5(f.read()).hexdigest()


def sheets(before, after):
    """{n: (path before, path after)}"""
    out = {}
    for n in range(7):
        name = 'zulu_a7_%d.SchDoc' % n
        a = os.path.join(after, name)
        if not os.path.isfile(a):
            sys.exit('%s not found' % a)
        b = next((p for p in (os.path.join(before, name + E.BACKUP_EXT), os.path.join(before, name)) if os.path.isfile(p)), a)
        out[n] = (b, a)
    return out


def fields_of(b):
    out = {}
    for part in b.rstrip(b'\0').split(b'|'):
        if b'=' in part:
            k, v = part.split(b'=', 1)
            out[k.decode('latin-1')] = v.decode('latin-1')
    return out


def at(b):
    return field(b, 'Location.X'), field(b, 'Location.Y')


def keys(recs):
    """One stable name per record: its UniqueID, else (its owner's name, RECORD, running number under that owner)."""
    out, count = [], {}
    for i, (h, b) in enumerate(recs):
        u, o = field(b, 'UniqueID'), owner(b)
        if i and u:
            out.append(u)
            continue
        k = (out[o] if o is not None and 0 < o < i else None, field(b, 'RECORD') or 'header')
        count[k] = count.get(k, 0) + 1
        out.append(k + (count[k],))
    return out


def label(recs, i, refs):
    b = recs[i][1]
    r = field(b, 'RECORD')
    if i == 0:
        return 'header'
    if r == '1':
        return 'component %s' % refs.get(i)
    o = owner(b)
    while o and field(recs[o][1], 'RECORD') != '1':
        o = owner(recs[o][1])
    what = {'2': 'pin %s' % field(b, 'Designator'), '41': 'param %s' % field(b, 'Name'), '45': 'model',
            '4': 'note (%s,%s)' % at(b), '28': 'frame (%s,%s)' % at(b), '22': 'No-ERC (%s,%s)' % at(b),
            '27': 'wire (%s,%s)-(%s,%s)' % tuple(field(b, k) for k in ('X1', 'Y1', 'X2', 'Y2')),
            '17': 'port %s (%s,%s)' % ((field(b, 'Text'),) + at(b))}.get(r, 'record %s' % r)
    return '%s %s' % (refs.get(o), what) if o else what


def refs_of(recs):
    return {owner(b): field(b, 'Text') for h, b in recs if field(b, 'RECORD') == '34'}


def expected3(na, nb):
    ch = {'header': {'Weight': (str(na - 1), str(nb - 1))},
          'component X3': {'ComponentDescription': E.DESCRIPTION, 'AllPinCount': ('12', '14')},
          'X3 model': {'ModelName': (E.FP_OLD, E.FP)}}
    ch.update({'X3 param %s' % k: {'Text': v} for k, v in E.PARAMS.items()})
    ch.update({'note (%d,%d)' % t[:2]: {'Text': t[2:]} for t in E.NOTE})
    if na == nb:
        del ch['header']
    return ch, sorted(['X3 pin A', 'X3 pin B', 'No-ERC (345,787)', 'wire (355,777)-(355,787)', 'port GND (355,777)'])


def expected4(A):
    refs, ch = refs_of(A), {}
    for i, (h, b) in enumerate(A):
        o = owner(b)
        for jp in ('JP3', 'JP4'):
            if field(b, 'RECORD') == '1' and refs.get(i) == jp:
                t = field(b, 'ComponentDescription')
                ch['component ' + jp] = {'ComponentDescription': (t, t.replace(*E.JP_DESC))}
            elif field(b, 'RECORD') == '41' and field(b, 'Name') == 'NOTE' and refs.get(o) == jp:
                t = field(b, 'Text')
                ch[jp + ' param NOTE'] = {'Text': (t, t.replace(*E.JP_NOTE))}
    return ch, []


def records(check, n, A, B, taken):
    ka, kb = keys(A), keys(B)
    ra, rb = refs_of(A), refs_of(B)
    check(len(set(ka)) == len(ka) and len(set(kb)) == len(kb), 'sheet %d: every record has its own name in both files' % n)
    ia, ib = {k: i for i, k in enumerate(ka)}, {k: i for i, k in enumerate(kb)}
    gone, new, same = [k for k in ka if k not in ib], [k for k in kb if k not in ia], [k for k in ka if k in ib]
    check([k for k in kb if k in ia] == same, 'sheet %d: the %d surviving records keep their order' % (n, len(same)))
    bad, types, changed = 0, 0, {}
    for k in same:
        (ha, a), (hb, b) = A[ia[k]], B[ib[k]]
        oa, ob = owner(a), owner(b)
        bad += (None if oa is None else ka[oa]) != (None if ob is None else kb[ob] if ob < len(kb) else '?')
        types += ha[2:] != hb[2:]
        if a != b:
            fa, fb = fields_of(a), fields_of(b)
            d = {f: (fa.get(f), fb.get(f)) for f in set(fa) | set(fb) if fa.get(f) != fb.get(f) and f != 'OwnerIndex'}
            if not d and re.sub(rb'\|OwnerIndex=\d+', b'', a) != re.sub(rb'\|OwnerIndex=\d+', b'', b):
                d = {'raw bytes': (a, b)}
            if d:
                changed[label(A, ia[k], ra)] = d
    check(not bad and not types, 'sheet %d: every surviving record keeps its owner (%d wrong) and its type bytes (%d wrong)'
          % (n, bad, types))
    want, want_new = expected3(len(A), len(B)) if n == 3 else expected4(A)
    check(changed == want, 'sheet %d: %d records changed, exactly the intended fields and values: %s' % (
        n, len(changed), '; '.join('%s [%s]' % (k, ', '.join(sorted(v))) for k, v in sorted(changed.items()))))
    for k in sorted(set(changed) | set(want)):
        if changed.get(k) != want.get(k):
            check.note('%s: got %s, expected %s' % (k, changed.get(k), want.get(k)))
    ln = sorted(label(B, ib[k], rb) for k in new)
    check(not gone, 'sheet %d: no record deleted %s' % (n, sorted(label(A, ia[k], ra) for k in gone)[:5] or ''))
    check(ln == want_new, 'sheet %d: inserted: %s' % (n, ', '.join(ln) or 'nothing'))
    fresh = [field(B[ib[k]][1], 'UniqueID') or '' for k in new]
    check(len(set(fresh)) == len(fresh) and all(re.fullmatch('[A-Z]{8}', u) and u not in taken for u in fresh),
          'sheet %d: new UniqueIDs %s: 8 letters, on none of the seven sheets before' % (n, ', '.join(fresh) or 'none'))
    check(field(B[0][1], 'Weight') == str(len(B) - 1), 'sheet %d: Weight %s, %d records after the header (before: %s and %d)'
          % (n, field(B[0][1], 'Weight'), len(B) - 1, field(A[0][1], 'Weight'), len(A) - 1))
    check(all(b.endswith(b'\0') for h, b in B), 'sheet %d: every record ends in NUL' % n)
    check(all(owner(b) is None or owner(b) < i for i, (h, b) in enumerate(B)), 'sheet %d: every owner comes before its children' % n)
    la, lb = ([(field(R[owner(b)][1], 'UniqueID'), (field(b, 'Text') or '').strip()) for h, b in R
               if field(b, 'Name') == 'PinUniqueId'] for R in (A, B))
    odd = [v for v in lb if v[0] != v[1]]             # sheet 3: the ten pins of C155-C159, pasted in Altium before Rev 5
    check(la == lb, 'sheet %d: the %d PinUniqueId records sit under the same pins as before (%d name another pin, as before)'
          % (n, len(lb), len(odd)))
    ua, ub = ([field(b, 'UniqueID') for h, b in R if field(b, 'UniqueID')] for R in (A, B))
    check(len(ub) - len(set(ub)) == len(ua) - len(set(ua)), 'sheet %d: %d UniqueIDs, %d duplicate (before: %d)'
          % (n, len(ub), len(ub) - len(set(ub)), len(ua) - len(set(ua))))


def x3_symbol(recs):
    """{designator: (name, hot spot, electrical type, conglomerate)} of X3, plus its part fields"""
    refs = refs_of(recs)
    c = next(i for i, r in refs.items() if r == 'X3')
    pins, par = {}, {}
    for h, b in recs:
        if owner(b) == c and field(b, 'RECORD') == '2':
            pins[field(b, 'Designator')] = tuple(field(b, k) for k in ('Name', 'Location.X', 'Location.Y', 'PinLength',
                                                                       'PinConglomerate', 'Electrical'))
        elif owner(b) == c and field(b, 'RECORD') == '41':
            par[field(b, 'Name')] = field(b, 'Text')
    par['AllPinCount'], par['Description'] = field(recs[c][1], 'AllPinCount'), field(recs[c][1], 'ComponentDescription')
    return pins, par


_cache = {}


def nets(path, recs):
    """{net: pins} over the seven sheets: path {n: file}, recs {n: records that replace the file}"""
    real = sch_netlist.sheet_objects

    def sheet_objects(p, _=None):
        n = int(p[-1])
        if n in recs:
            return real(None, recs[n])
        if path[n] not in _cache:
            _cache[path[n]] = real(path[n])
        return _cache[path[n]]
    old_glob, sch_netlist.sheet_objects = sch_netlist.glob.glob, sheet_objects
    sch_netlist.glob.glob = lambda _: ['s%d' % n for n in range(7)]
    try:
        return sch_netlist.build('')
    finally:
        sch_netlist.sheet_objects, sch_netlist.glob.glob = real, old_glob


def netlist(check, na, nb):
    pa = {p: n for n, v in na.items() for p in v}
    pb = {p: n for n, v in nb.items() for p in v}
    diff = {p: (pa.get(p), pb.get(p)) for p in set(pa) | set(pb) if pa.get(p) != pb.get(p)}
    check(diff == {('X3', 'A'): (None, 'N$X3-A'), ('X3', 'B'): (None, 'GND')},
          'netlist of the 7 sheets, %d -> %d nets, %d -> %d pins; new or changed pins: %s' % (
              len(na), len(nb), len(pa), len(pb), ', '.join('%s-%s %s -> %s' % (p + v) for p, v in sorted(diff.items())[:6])))
    check(set(nb) - set(na) == {'N$X3-A'} and not set(na) - set(nb) and nb.get('N$X3-A') == [('X3', 'A')]
          and not any('+' in k for k in nb), 'netlist: one new net, the single pin X3-A; none gone, no two named nets joined')
    check(set(nb.get('GND', [])) - set(na['GND']) == {('X3', 'B')} and not set(na['GND']) - set(nb.get('GND', [])),
          'netlist: GND has %d pins, before %d, the only new one is X3-B' % (len(nb.get('GND', [])), len(na['GND'])))
    x3 = {p[1]: n for p, n in pb.items() if p[0] == 'X3'}
    check(x3 == NET, 'netlist, X3: %s' % ' '.join('%s:%s' % (k, x3.get(k)) for k in PINS))


def texts(check, paths, recs):
    stale, left = [], []
    for n in range(7):
        R = recs.get(n)
        if R is None:
            if ('texts', paths[n]) not in _cache:
                _cache['texts', paths[n]] = load(paths[n])
            R = _cache['texts', paths[n]]
        refs = None
        for i, (h, b) in enumerate(R):
            if field(b, 'Name') == 'PinUniqueId' or not STALE.search(b.decode('latin-1')):
                continue
            for k, v in fields_of(b).items():
                if k in ('UniqueID', 'OwnerIndex', 'FileVersionInfo') or not STALE.search(v):
                    continue
                refs = refs or refs_of(R)
                what = 'sheet %d %s %s' % (n, label(R, i, refs), k)
                if k in ('LibReference', 'DesignItemId') and v == E.LIBREF:
                    left.append(what + ': name of the X3 symbol in the library')
                elif n == 3 and v == E.NOTE[0][3]:
                    left.append(what + ': the new note, "was 3M 2908-05WB-MG"')
                elif n == 1 and 'cataloge_hp' in v:
                    left.append(what + ': old USB library text with a hirose.co.jp link, not the socket')
                else:
                    stale.append('%s=%r' % (what, v[:80]))
    check(not stale, 'no text on sheets 0-6 still describes the 3M or the Hirose socket%s' % ''.join('; ' + t for t in stale))
    for t in left:
        check.note('left: ' + t)


def geometry(check, A, B, picture):
    if 'drawn' not in _cache:
        _cache['drawn'] = sheet_geom.objects(A)
    oa, ob = _cache['drawn'], sheet_geom.objects(B)
    if os.path.isfile(PDF) and md5(PDF) == PDF_MD5:
        if 'cal' not in _cache:
            _cache['cal'] = sheet_geom.calibrate(oa, PDF)
        n, miss, dx, dy = _cache['cal']
        check(n > 90 and set(miss) <= {'R34 Designator'} and max(dx, dy) < 2.5,
              'drawing model against Altium\'s PDF of the old sheet: %d texts, largest difference %.1f / %.1f units (not '
              'modelled: the gate letters of R34)' % (n, dx, dy))
    else:
        check.note('SKIP: drawing model not compared, the Rev_4 PDF of the old sheet is not there')

    def same(p, q):
        return p['tag'] == q['tag'] and p.get('s') == q.get('s') and p.get('box') == q.get('box') and \
            (p.get('a'), p.get('b')) == (q.get('a'), q.get('b'))
    new = [q for q in ob if not any(same(p, q) for p in oa)]
    rest = [q for q in ob if any(same(p, q) for p in oa)]
    hits, near = set(), {}
    wire = {q['tag'] for q in new if q['tag'].startswith('wire ')}
    joints = [wire | {'pin X3-B', PORT_TAG}, {PORT_TAG, PORT_TAG + ' text'}, {'pin X3-A', 'No-ERC (345,787)'},
              {'pin X3-A', 'symbol X3'}, {'pin X3-B', 'symbol X3'}]              # things that are meant to touch
    for q in new:
        for p in rest + [p for p in new if p['tag'] != q['tag']]:
            if any({q['tag'], p['tag']} <= j for j in joints):
                continue
            d = sheet_geom.dist(q, p)
            if d <= 0.05:
                hits.add((q['tag'], p['tag']))
            if d < near.get(q['tag'], (1e9,))[0]:
                near[q['tag']] = (d, p['tag'])
    check(len(new) >= 18 and not hits, '%d new or changed drawn objects, none overlaps another text, wire, pin or symbol line %s'
          % (len(new), sorted(hits) or ''))
    for t, (d, p) in sorted(near.items(), key=lambda kv: kv[1]):
        check.note('%-30s nearest %5.1f units: %s' % (t, d, p))
    if picture:
        sheet_geom.picture(ob, picture + '_x3.png', (205, 740, 430, 945), 5)
        sheet_geom.picture(ob, picture + '_note.png', (60, 548, 520, 765), 3)


def prove(paths, B3=None, B4=None, picture=None, quiet=False):
    """Every check; returns the failed ones. B3 / B4 replace the records of the after sheets (controls)."""
    check = Report(quiet)
    for n in (3, 4):
        if n not in _cache:
            _cache[n] = load(paths[n][0])
        if ('a', n) not in _cache:
            _cache['a', n] = split(read_stream(paths[n][1]))
    if not quiet:
        others = [n for n in range(7) if n not in (3, 4) and md5(paths[n][0]) != md5(paths[n][1])]
        check(not others, 'sheets 0, 1, 2, 5, 6 are the same files before and after %s' % (others or ''))
        check({n: md5(paths[n][0]) for n in (3, 4)} == E.MD5S, 'the old sheets 3 and 4 are the Rev 5 sheets (MD5)')
        for n in (3, 4):
            with olefile.OleFileIO(paths[n][0]) as fa, olefile.OleFileIO(paths[n][1]) as fb:
                sa, sb = sorted(map('/'.join, fa.listdir())), sorted(map('/'.join, fb.listdir()))
                check(sa == sb and all(fa.openstream(s).read() == fb.openstream(s).read() for s in sa if s != 'FileHeader'),
                      'sheet %d: the other OLE streams are identical (%s)' % (n, ', '.join(s for s in sa if s != 'FileHeader')))
    B = {3: B3 or _cache['a', 3], 4: B4 or _cache['a', 4]}
    if 'uids' not in _cache:
        _cache['uids'] = {field(b, 'UniqueID') for n in range(7) for h, b in load(paths[n][0])}
        _cache['nets'] = nets({n: p[0] for n, p in paths.items()}, {3: _cache[3], 4: _cache[4]})
    for n in (3, 4):
        records(check, n, _cache[n], B[n], _cache['uids'])
    netlist(check, _cache['nets'], nets({n: p[1] for n, p in paths.items()}, B))
    pins, par = x3_symbol(B[3])
    apins, apar = x3_symbol(load(ASAR3)) if os.path.isfile(ASAR3) else ({}, {})
    check(sorted(pins) == PINS == sorted(apins) and pins == apins, 'X3 symbol: 14 pins, names, places and types as on Asar Rev 3')
    same = [k for k in ('DeviceName', 'MANF', 'MANF#', 'MOUSER#', 'Comment', 'AllPinCount', 'Description') if par.get(k) == apar.get(k)]
    check(len(same) == 7 and (par.get('SPEC') or '').split(' -- ')[0] == (apar.get('SPEC') or '!').split(' -- ')[0],
          'X3 part fields as on Asar Rev 3: %s; SPEC up to " -- "' % ', '.join(same))
    texts(check, {n: p[1] for n, p in paths.items()}, B)
    geometry(check, _cache[3], B[3], picture)
    return check


def controls(paths):
    """Each broken version must fail, and by the check that is meant to catch it."""
    base, base4 = _cache['a', 3], _cache['a', 4]

    def find(R, test):
        return next(i for i, (h, b) in enumerate(R) if test(b))
    wire = find(base, lambda b: field(b, 'UniqueID') == E.WIRE_UID)
    port = find(base, lambda b: field(b, 'UniqueID') == E.PORT_UID)
    note = find(base, lambda b: field(b, 'Text') == E.NOTE[0][3])
    pin = find(base, lambda b: field(b, 'Name') == 'DET_LEVER')
    child = find(base, lambda b: field(b, 'Name') == 'PinUniqueId')
    value = find(base, lambda b: field(b, 'Name') == 'Comment' and field(b, 'Text') == '10uF')
    cross = find(base, lambda b: field(b, 'RECORD') == '22')
    jp = find(base4, lambda b: field(b, 'Name') == 'NOTE' and E.JP_NOTE[1] in (field(b, 'Text') or ''))

    def put(i, key, val):
        return lambda R: R.__setitem__(i, [R[i][0], set_field(R[i][1], key, val)])
    cases = [
        ('wire ends 5 units short of pin B', 3, put(wire, 'Y2', '782'), 'netlist'),
        ('port text VCC3V3 instead of GND', 3, put(port, 'Text', 'VCC3V3'), 'netlist'),
        ('wire goes to pin A, not B', 3, put(wire, 'X2', '345'), 'netlist'),
        ('pin B with the designator C', 3, put(pin, 'Designator', 'C'), 'X3 symbol'),
        ('Weight one too small', 3, put(0, 'Weight', str(len(base) - 2)), 'Weight'),
        ('a record without its NUL', 3, lambda R: R.__setitem__(note, [R[note][0], R[note][1][:-1]]), 'every record ends'),
        ('a pin child under the wrong owner', 3, put(child, 'OwnerIndex', str(owner(base[child][1]) - 3)), 'keeps its owner'),
        ('the new wire with a used UniqueID', 3, put(wire, 'UniqueID', field(base[value][1], 'UniqueID')), 'duplicate'),
        ('a value changed elsewhere', 3, put(value, 'Text', '22uF'), 'records changed'),
        ('the last record lost', 3, lambda R: R.pop(), 'inserted'),
        ('No-ERC cross on pin B', 3, put(cross, 'Location.X', '355'), 'inserted'),
        ('old text left in the note', 3, put(note, 'Text', E.NOTE[0][2]), 'no text on sheets'),
        ('note line 1 moved onto line 2', 3, put(note, 'Location.Y', '583'), 'drawn objects'),
        ('port pointing down, its text on the SD-bus note', 3, put(port, 'Orientation', '3'), 'drawn objects'),
        ('old JP3 note left', 4, put(jp, 'Text', E.JP_NOTE[0]), 'no text on sheets'),
    ]
    ok = True
    for name, n, mutate, word in cases:
        R = [list(r) for r in (base if n == 3 else base4)]
        mutate(R)
        fails = prove(paths, quiet=True, **{'B%d' % n: R}).fails
        caught = any(word in f for f in fails)
        ok &= caught
        print('%s  negative control: %s -> %d checks fail%s' % ('PASS' if caught else 'FAIL', name, len(fails),
                                                                '' if caught else ', but not "%s"' % word))
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--before', required=True)
    ap.add_argument('--after', required=True)
    ap.add_argument('--picture', help='path prefix of the two pictures')
    ap.add_argument('--controls', action='store_true')
    a = ap.parse_args()
    paths = sheets(a.before, a.after)
    for n in (3, 4):
        print('sheet %d: %s -> %s' % (n, md5(paths[n][0]), md5(paths[n][1])))
    c = prove(paths, picture=a.picture)
    good = controls(paths) if a.controls else True
    print('X3_MOLEX_SCH_PROOF %s: %d of %d checks failed%s' % ('PASS' if not c.fails and good else 'FAIL', len(c.fails), c.n,
                                                               '' if good else ', a control was missed'))
    return 0 if not c.fails and good else 1


if __name__ == '__main__':
    sys.exit(main())
