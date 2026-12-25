"""Asar Feather Rev 3, schematic side of the X3 swap: Hirose DM3D-SF -> Molex 503398-1892 push-push microSD socket.

    python -B x3_sch_molex.py             dry run: edits a copy in out/, runs the proof and the negative controls
    python -B x3_sch_molex.py --apply     the same, then backs up the project sheet and installs the proven copy
    python -B x3_sch_molex.py --verify    proof only: backup against the project sheet (after --apply, before Altium
                                          saves the sheet)

Only asar_a7_3.SchDoc changes. Close the project in Altium before --apply: an open sheet saved later writes the old
X3 back. The symbol stays, with all 14 pin designators (1-8, G1-G4, A, B), which are the pad names of the new footprint.

* X3 component: ComponentDescription; parameters DeviceName, MANF, MANF#, MOUSER#, Comment, SPEC; footprint model
  DM3D-SF -> MOLEX-503398-1892 (ModelName and ModelDatafileEntity0). LibReference / DesignItemId keep the name of the
  symbol in the library (MICROSD_CONDM3D-SF), as on Fab B Rev 2.
* SPEC: everything after ' -- ' is cut by the BOM generator (buyer_spec), so the second source and the drawing number
  stay in the schematic and PCBWay is not offered a substitution by accident.
* Parameter HRS# (Hirose order code) is deleted. tools/generate_pcbway_assembly.py reads MANF, MANF#, Comment, SPEC
  and DNS only and takes alternates from its own tables, so a renamed parameter would be text nobody reads.
* Pin names SW_A -> DET_SW, SW_B -> DET_LEVER. A (detect switch contact) keeps its No-ERC and no net. B (detect lever)
  loses its No-ERC (355,787) and gets a 10-unit wire down to a GND port at (355,777) pointing right: copies of the wire
  and port of the shell ground at (375,927)-(375,937).
* The 4-line note at (70,590..560) is rewritten and dated 2026-12-16.

Every object is found by content, and the script refuses unless all seven sheets have the pinned MD5s and no backup
exists. Extra text corrections (the caption and the frame that say where C3 and C12 sit) only need a row in TEXTS: the
edit and the proof both read it.

The proof works on the two files, not on the edit's own bookkeeping: records are paired by UniqueID, or by owner and
position for the few that have none. See prove().
"""
import hashlib
import os
import random
import re
import shutil
import string
import sys

import olefile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
ROOT = os.path.dirname(TOOLS)
PROJECT = os.path.join(ROOT, 'Asar_feather.PrjPcb')
OUT = os.path.join(HERE, 'out')
sys.path.insert(0, TOOLS)
sys.path.insert(0, HERE)
import sch_netlist  # noqa: E402
import sheet_geom  # noqa: E402
from schdoc import delete, field, join, owner, read_stream, set_field, split, write_stream  # noqa: E402

NAME = 'asar_a7_3.SchDoc'
SHEET = os.path.join(PROJECT, NAME)
BACKUP = os.path.join(ROOT, 'backups', NAME + '.pre-x3-molex')
MD5S = {'asar_a7_0.SchDoc': '8751cc10b498e14e3a233b50a259fbb5', 'asar_a7_1.SchDoc': 'a289ec28280826552ba79972b3e09098',
        'asar_a7_2.SchDoc': '39a76248a6657799c55d3d01fa522994', 'asar_a7_3.SchDoc': 'd6ee532477b3472479f1f8c513dff52b',
        'asar_a7_4.SchDoc': 'ce892a8ebcfabf9d4a2e2c3a01128ec6', 'asar_a7_5.SchDoc': '6ba41efc69ec5f4b94c4ea99069ee8d6',
        'asar_a7_6.SchDoc': 'de2702442dcaaafb742f894072081dd8'}
PDF = os.path.join(PROJECT, 'asar_feather_schematic.pdf')        # Altium's picture of the old sheet (until re-exported)
PDF_MD5 = '1d625077b6bc01ab730c669182f70096'

LIBREF = 'MICROSD_CONDM3D-SF'
MPN, FP_OLD, FP = '503398-1892', 'DM3D-SF', 'MOLEX-503398-1892'
DESCRIPTION = ('microSD socket, push-pull, Hirose DM3D-SF', 'microSD socket, push-push, Molex 503398-1892')
PARAMS = {
    'DeviceName': ('DM3D-SF', MPN),
    'MANF': ('Hirose', 'Molex'),
    'MANF#': ('DM3D-SF', MPN),
    'MOUSER#': ('MOUSER#', '538-503398-1892'),
    'Comment': ('DM3D-SF', MPN),
    'SPEC': ('microSD push-pull (no eject), top mount, 0.5 A; 8 contacts + 4 shell pads G1-G4 + card-detect switch A/B '
             '(open without card); DM3 catalog p9',
             'microSD push-push, 1.28 mm high, 0.5 A, 10,000 cycles; shell G1-G4 + detect lever B on GND; detect switch '
             'A open (not used) -- GCT MEM2080-00-128-00-A fits the same pads (5,000 cycles; not approved yet); drawing '
             'SD-503398-003'),
}
DROP_PARAM = ('HRS#', '609-0025-8')
PIN_NAMES = {'A': ('SW_A', 'DET_SW', ('345', '807')), 'B': ('SW_B', 'DET_LEVER', ('355', '807'))}
PINS = ['1', '2', '3', '4', '5', '6', '7', '8', 'A', 'B', 'G1', 'G2', 'G3', 'G4']
NOERC_A, NOERC_B = ('345', '787'), ('355', '787')
WIRE, PORT = ((355, 777), (355, 787)), (355, 777)
TEXTS = [   # (RECORD, Location.X, Location.Y, old, new); '~1' is the line break of a text frame (RECORD 28)
    ('4', '70', '590', '2026-09-06: X3 is now the Hirose DM3D-SF push-pull socket',
     '2026-12-16: X3 is now the Molex 503398-1892 push-push socket (was Hirose DM3D-SF;'),
    ('4', '70', '580', '(HRS 609-0025-8), DM3 catalog p9. Same 8-contact pinout;',
     'drawing SD-503398-003; GCT MEM2080-00-128-00-A fits the same pads, not approved yet).'),
    ('4', '70', '570', 'shell pads G1-G4 to GND; card-detect switch A/B (closed with',
     'Same 8-contact pinout. Shell pads G1-G4 and detect lever B to GND (Molex note);'),
    ('4', '70', '560', 'card) left open. PCB footprint DM3D-SF.',
     'detect switch A left open, not used. PCB footprint MOLEX-503398-1892.'),
    ('28', '546', '372', "U3 DECOUPLING -- U3 is the 54-ball FBGA. Each supply ball has a ground of its own ~1domain at the mirror position in its row: VDD A9/E7/J9 to VSS A1/E3/J1, ~1VDDQ A7/B3/C7/D3 to VSSQ A3/B7/C3/D7. Alliance isolates VDDQ from VDD for DQ noise ~1immunity; on this board both are VCC3V3 and both grounds are GND. C3-C9 and C12 ~1(0.1 uF) and C13 (10 uF bulk) are on the bottom side under U3; C11 (U4's bypass) is on ~1the top beside U4 pin 8. Do NOT split the ground plane.",
     "U3 DECOUPLING -- U3 is the 54-ball FBGA. Each supply ball has a ground of its own ~1domain at the mirror position in its row: VDD A9/E7/J9 to VSS A1/E3/J1, ~1VDDQ A7/B3/C7/D3 to VSSQ A3/B7/C3/D7. Alliance isolates VDDQ from VDD for DQ noise ~1immunity; on this board both are VCC3V3 and both grounds are GND. C3-C9 and C12 ~1(0.1 uF) and C13 (10 uF bulk) are on the bottom side under or beside U3; C11 (U4's bypass) is on ~1the top beside U4 pin 8. Do NOT split the ground plane."),
    ('4', '555', '530', 'they sit under U3, see U3 DECOUPLING). Each ground ball is drawn under',
     'under or beside U3, see U3 DECOUPLING). Each ground ball is drawn under'),
]

# ---- texts the proof looks for on all seven sheets, and the ones that may stay ----
STALE = re.compile(r'DM3|Hirose|\bHRS\b|609-0025|card.detect switch|switch A/B|SW_A|SW_B|push-pull|no eject', re.I)
REVISION = re.compile(r'\bRev(?:ision)?[ _.-]*\d', re.I)        # a board revision, or a datasheet's
DATASHEET = re.compile(r'datasheet|DSE-\d+', re.I)
OTHER_BOARD = re.compile(r'no-PMOD Rev \d')


def why_left(n, b, k, v):
    """The reason a text that meets STALE or REVISION may stay, or None."""
    if STALE.search(v):
        if k in ('LibReference', 'DesignItemId') and v == LIBREF:
            return 'name of the X3 symbol in the library'
        return 'the new note, "was Hirose DM3D-SF"' if n == 3 and v == TEXTS[0][4] else None
    if field(b, 'Name') not in ('NOTE', 'SPEC'):
        return None
    if OTHER_BOARD.search(v) and not REVISION.search(OTHER_BOARD.sub('', v)):
        return 'dated history naming another board'
    return 'datasheet revision' if DATASHEET.search(v) else None


def md5(path):
    with open(path, 'rb') as f:
        return hashlib.md5(f.read()).hexdigest()


def refuse(msg):
    sys.exit('REFUSED: ' + msg)


# ------------------------------------------------------------------ edit --
def new_uid(taken):
    rng = random.Random('asar-rev3-x3-molex-2026-12-16')
    while True:
        u = ''.join(rng.choice(string.ascii_uppercase) for _ in range(8))
        if u not in taken:
            taken.add(u)
            return u


def one(hits, what):
    if len(hits) != 1:
        refuse('%s found %d times, expected once' % (what, len(hits)))
    return hits[0]


def at(b):
    return field(b, 'Location.X'), field(b, 'Location.Y')


def edit(recs, taken):
    """New record list for sheet 3. taken: the UniqueIDs of all seven sheets."""
    R = [[h, b] for h, b in recs]
    idx = range(len(R))

    def rec(i):
        return field(R[i][1], 'RECORD')
    ci = one([i for i in idx if rec(i) == '1' and field(R[i][1], 'LibReference') == LIBREF], 'X3')
    kids = [i for i in idx if owner(R[i][1]) == ci]
    if [field(R[i][1], 'Text') for i in kids if rec(i) == '34'] != ['X3']:
        refuse('the designator of record %d is not X3' % ci)
    if field(R[ci][1], 'ComponentDescription') != DESCRIPTION[0]:
        refuse('X3 ComponentDescription is %r' % field(R[ci][1], 'ComponentDescription'))
    R[ci][1] = set_field(R[ci][1], 'ComponentDescription', DESCRIPTION[1])
    # pins
    pins = {field(R[i][1], 'Designator'): i for i in kids if rec(i) == '2'}
    if sorted(pins) != PINS or field(R[ci][1], 'AllPinCount') != '14':
        refuse('X3 pins are %s' % sorted(pins))
    for d, (old, new, loc) in PIN_NAMES.items():
        b = R[pins[d]][1]
        if (field(b, 'Name'), at(b), field(b, 'PinLength'), int(field(b, 'PinConglomerate')) & 3) != (old, loc, '20', 3):
            refuse('pin %s is not %s at %s, 20 long, pointing down' % (d, old, loc))
        R[pins[d]][1] = set_field(b, 'Name', new)
    # parameters
    for name, (old, new) in PARAMS.items():
        i = one([i for i in kids if rec(i) == '41' and field(R[i][1], 'Name') == name], 'X3 ' + name)
        if field(R[i][1], 'Text') != old:
            refuse('X3 %s is %r' % (name, field(R[i][1], 'Text')))
        R[i][1] = set_field(R[i][1], 'Text', new)
    hrs = one([i for i in kids if rec(i) == '41' and field(R[i][1], 'Name') == DROP_PARAM[0]], 'HRS#')
    if field(R[hrs][1], 'Text') != DROP_PARAM[1]:
        refuse('HRS# is %r' % field(R[hrs][1], 'Text'))
    # footprint model
    m = one([i for i in idx if rec(i) == '45' and field(R[i][1], 'ModelName') == FP_OLD], 'model ' + FP_OLD)
    if owner(R[owner(R[m][1])][1]) != ci or field(R[m][1], 'ModelDatafileEntity0') != FP_OLD:
        refuse('the %s model does not belong to X3, or its data file entry differs' % FP_OLD)
    R[m][1] = set_field(set_field(R[m][1], 'ModelName', FP), 'ModelDatafileEntity0', FP)
    # notes
    for r, x, y, old, new in TEXTS:
        i = one([i for i in idx if rec(i) == r and at(R[i][1]) == (x, y) and field(R[i][1], 'Text') == old],
                'the old text at (%s,%s)' % (x, y))
        R[i][1] = set_field(R[i][1], 'Text', new)
    # B to GND: the shell ground's wire and port, copied
    sheet = [i for i in idx if owner(R[i][1]) in (None, 0)]
    one([i for i in sheet if rec(i) == '22' and at(R[i][1]) == NOERC_A], 'No-ERC of pin A')
    cross = one([i for i in sheet if rec(i) == '22' and at(R[i][1]) == NOERC_B], 'No-ERC of pin B')
    wire = one([i for i in sheet if rec(i) == '27' and field(R[i][1], 'LocationCount') == '2' and
                [field(R[i][1], k) for k in ('X1', 'Y1', 'X2', 'Y2')] == ['375', '927', '375', '937']], 'shell GND wire')
    port = one([i for i in sheet if rec(i) == '17' and field(R[i][1], 'Text') == 'GND' and
                at(R[i][1]) == ('375', '937')], 'shell GND port')
    z = max(int(field(R[i][1], 'IndexInSheet') or -1) for i in sheet)
    w = R[wire][1]
    for k, v in zip(('X1', 'Y1', 'X2', 'Y2'), WIRE[0] + WIRE[1]):
        w = set_field(w, k, str(v))
    w = set_field(set_field(w, 'IndexInSheet', str(z + 1)), 'UniqueID', new_uid(taken))
    p = set_field(set_field(R[port][1], 'Location.X', str(PORT[0])), 'Location.Y', str(PORT[1]))
    p = set_field(set_field(p, 'IndexInSheet', str(z + 2)), 'UniqueID', new_uid(taken))
    R += [[b'\0\0\0\0', w], [b'\0\0\0\0', p]]          # at the end and without an owner: no OwnerIndex moves
    return delete(R, [hrs, cross])                     # renumbers the owners and sets Weight


# ----------------------------------------------------------------- proof --
class Report:
    def __init__(self, quiet=False):
        self.fails, self.quiet = [], quiet

    def __call__(self, ok, msg):
        if not ok:
            self.fails.append(msg)
        if not self.quiet:
            print(('PASS  ' if ok else 'FAIL  ') + msg)


def fields_of(b):
    out = {}
    for part in b.rstrip(b'\0').split(b'|'):
        if b'=' in part:
            k, v = part.split(b'=', 1)
            out[k.decode('latin-1')] = v.decode('latin-1')
    return out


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


def label(recs, i):
    b = recs[i][1]
    r = field(b, 'RECORD')

    def ref(c):
        return next((field(q, 'Text') for h, q in recs if field(q, 'RECORD') == '34' and owner(q) == c), '?')
    if i == 0:
        return 'header'
    if r == '1':
        return 'component %s' % ref(i)
    o = owner(b)
    while o and field(recs[o][1], 'RECORD') != '1':
        o = owner(recs[o][1])
    what = {'2': 'pin %s' % field(b, 'Designator'), '41': 'param %s' % field(b, 'Name'), '45': 'model',
            '4': 'note (%s,%s)' % at(b), '28': 'frame (%s,%s)' % at(b), '22': 'No-ERC (%s,%s)' % at(b),
            '27': 'wire (%s,%s)-(%s,%s)' % tuple(field(b, k) for k in ('X1', 'Y1', 'X2', 'Y2')),
            '17': 'port %s (%s,%s)' % ((field(b, 'Text'),) + at(b))}.get(r, 'record %s' % r)
    return '%s %s' % (ref(o), what) if o else what


def expected(n_before, n_after):
    ch = {'header': {'Weight': (str(n_before - 1), str(n_after - 1))}, 'component X3': {'ComponentDescription': DESCRIPTION},
          'X3 model': {'ModelName': (FP_OLD, FP), 'ModelDatafileEntity0': (FP_OLD, FP)}}
    if n_before == n_after:
        del ch['header']
    ch.update({'X3 param %s' % k: {'Text': v} for k, v in PARAMS.items()})
    ch.update({'X3 pin %s' % d: {'Name': v[:2]} for d, v in PIN_NAMES.items()})
    ch.update({'%s (%s,%s)' % ({'4': 'note', '28': 'frame'}[t[0]], t[1], t[2]): {'Text': t[3:]} for t in TEXTS})
    return ch, sorted(['X3 param HRS#', 'No-ERC (355,787)']), sorted(['wire (355,777)-(355,787)', 'port GND (355,777)'])


def records(check, A, B, taken):
    ka, kb = keys(A), keys(B)
    check(len(set(ka)) == len(ka) and len(set(kb)) == len(kb), 'every record has its own name in both files')
    ia, ib = {k: i for i, k in enumerate(ka)}, {k: i for i, k in enumerate(kb)}
    gone, new = [k for k in ka if k not in ib], [k for k in kb if k not in ia]
    same = [k for k in ka if k in ib]
    check([k for k in kb if k in ia] == same, 'the %d surviving records keep their order' % len(same))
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
                changed[label(A, ia[k])] = d
    check(not bad and not types, 'every surviving record keeps its owner (%d wrong) and its type bytes (%d wrong)'
          % (bad, types))
    want, want_gone, want_new = expected(len(A), len(B))
    check(changed == want, '%d records changed, exactly the intended fields and values: %s'
          % (len(changed), '; '.join('%s [%s]' % (k, ', '.join(sorted(v))) for k, v in sorted(changed.items()))))
    for k in sorted(set(changed) | set(want)):
        if changed.get(k) != want.get(k) and not check.quiet:
            print('        %s: got %s, expected %s' % (k, changed.get(k), want.get(k)))
    lg, ln = sorted(label(A, ia[k]) for k in gone), sorted(label(B, ib[k]) for k in new)
    check(lg == want_gone, 'deleted: %s' % ', '.join(lg))
    check(ln == want_new, 'inserted: %s' % ', '.join(ln))
    fresh = [field(B[ib[k]][1], 'UniqueID') or '' for k in new]
    check(len(set(fresh)) == len(fresh) and all(re.fullmatch('[A-Z]{8}', u) and u not in taken for u in fresh),
          'new UniqueIDs %s: 8 letters, on none of the seven sheets before' % ', '.join(fresh))
    check(field(B[0][1], 'Weight') == str(len(B) - 1), 'Weight %s, %d records after the header (before: %s and %d)'
          % (field(B[0][1], 'Weight'), len(B) - 1, field(A[0][1], 'Weight'), len(A) - 1))
    check(all(b.endswith(b'\0') for h, b in B), 'every record ends in NUL')
    check(all(owner(b) is None or owner(b) < i for i, (h, b) in enumerate(B)), 'every owner comes before its children')
    links = [(field(B[owner(b)][1], 'UniqueID'), field(b, 'Text')) for h, b in B if field(b, 'Name') == 'PinUniqueId']
    check(all(u == t for u, t in links), '%d PinUniqueId records name the pin that owns them' % len(links))
    uids = [field(b, 'UniqueID') for h, b in B if field(b, 'UniqueID')]
    check(len(uids) == len(set(uids)), '%d UniqueIDs, no duplicate' % len(uids))


_parsed = {}


def nets(sheet3_recs):
    """{net: pins} over all seven sheets, with these records as sheet 3 (tools/sch_netlist.py)."""
    real = sch_netlist.sheet_objects

    def cached(path, recs=None):
        if os.path.basename(path) == NAME:
            return real(path, sheet3_recs)
        if path not in _parsed:
            _parsed[path] = real(path)
        return _parsed[path]
    sch_netlist.sheet_objects = cached
    try:
        return sch_netlist.build(PROJECT)
    finally:
        sch_netlist.sheet_objects = real


def netlist(check, A, B):
    if 'nets' not in _parsed:
        _parsed['nets'] = nets(A)
    na, nb = _parsed['nets'], nets(B)
    pa = {p: n for n, v in na.items() for p in v}
    pb = {p: n for n, v in nb.items() for p in v}
    diff = {p: (pa.get(p), pb.get(p)) for p in set(pa) | set(pb) if pa.get(p) != pb.get(p)}
    check(diff == {('X3', 'B'): ('N$X3-B', 'GND')}, 'netlist of the 7 sheets, %d -> %d nets, %d -> %d pins; changed pins: %s'
          % (len(na), len(nb), len(pa), len(pb), ', '.join('%s-%s %s -> %s' % (p + v) for p, v in sorted(diff.items())[:6])))
    check(set(na) - set(nb) == {'N$X3-B'} and not set(nb) - set(na) and not any('+' in k for k in nb),
          'netlist: only the single-pin net N$X3-B is gone, no new net, no two named nets joined')
    x3 = {p[1]: n for p, n in pb.items() if p[0] == 'X3'}
    check(sorted(x3) == PINS and x3['A'] == 'N$X3-A' and all(x3[k] == 'GND' for k in ('6', 'B', 'G1', 'G2', 'G3', 'G4')),
          'netlist, X3: %s' % ' '.join('%s:%s' % (k, x3.get(k)) for k in PINS))


def scan(n, recs):
    """(texts that may stay, stale texts) of one sheet"""
    left, stale = {}, []
    for i, (h, b) in enumerate(recs):
        t = b.decode('latin-1')
        if field(b, 'Name') == 'PinUniqueId' or not (STALE.search(t) or REVISION.search(t)):
            continue
        for k, v in fields_of(b).items():
            if k in ('UniqueID', 'FileVersionInfo') or not (STALE.search(v) or REVISION.search(v)):
                continue
            why = why_left(n, b, k, v)
            if why is None:
                stale.append('sheet %d %s %s=%r' % (n, label(recs, i), k, v[:90]))
            elif v not in left.setdefault(why, {}):
                left[why][v] = label(recs, i)
    return left, stale


def texts(check, B):
    found = {3: scan(3, B)}
    for n in (0, 1, 2, 4, 5, 6):
        if ('texts', n) not in _parsed:
            _parsed['texts', n] = scan(n, sheet(n))
        found[n] = _parsed['texts', n]
    stale = [t for n in sorted(found) for t in found[n][1]]
    check(not stale, 'no text on sheets 0-6 still describes the Hirose socket, its switch or push-pull, or names a '
          'revision of this board%s' % ''.join('; ' + t for t in stale))
    if not check.quiet:
        for n in sorted(found):
            for why, v in sorted(found[n][0].items()):
                print('        left on sheet %d, %s: %s' % (n, why, ', '.join(sorted(v.values()))))


def sheet(n):
    if n not in _parsed:
        _parsed[n] = split(read_stream(os.path.join(PROJECT, 'asar_a7_%d.SchDoc' % n)))
    return _parsed[n]


def geometry(check, A, B, picture):
    if 'drawn' not in _parsed:
        _parsed['drawn'] = sheet_geom.objects(A)
    oa, ob = _parsed['drawn'], sheet_geom.objects(B)
    if os.path.isfile(PDF) and md5(PDF) == PDF_MD5:
        n, miss, dx, dy = sheet_geom.calibrate(oa, PDF)
        check(n > 90 and set(miss) <= {'R34 Designator'} and max(dx, dy) < 2.5,
              'drawing model against Altium\'s PDF of the old sheet: %d texts, largest difference %.1f / %.1f units '
              '(not modelled: the gate letters of R34)' % (n, dx, dy))
    elif not check.quiet:
        print('SKIP  drawing model not compared: the PDF is not the one of the old sheet')

    def same(p, q):
        return p['tag'] == q['tag'] and p.get('s') == q.get('s') and p.get('box') == q.get('box') and \
            (p.get('a'), p.get('b')) == (q.get('a'), q.get('b'))
    new = [q for q in ob if not any(same(p, q) for p in oa)]
    rest = [q for q in ob if any(same(p, q) for p in oa)]
    hits, near, port = set(), {}, 'port GND (%d,%d)' % PORT
    joint = {q['tag'] for q in new if q['tag'].startswith('wire ')} | {'pin X3-B', port}     # pin B - new wire - port
    for q in new:
        for p in rest + [p for p in new if p['tag'] != q['tag']]:
            if {q['tag'], p['tag']} <= joint or {q['tag'], p['tag']} == {port, port + ' text'}:
                continue
            d = sheet_geom.dist(q, p)
            if d <= 0.05:
                hits.add((q['tag'], p['tag']))
            if d < near.get(q['tag'], (1e9,))[0]:
                near[q['tag']] = (d, p['tag'])
    check(len(new) >= 13 and not hits, '%d new or changed drawn objects, none overlaps another text, wire, pin or symbol '
          'line %s' % (len(new), sorted(hits) or ''))
    if not check.quiet:
        for t, (d, p) in sorted(near.items(), key=lambda kv: kv[1]):
            print('        %-30s nearest %5.1f units: %s' % (t, d, p))
    if picture:
        sheet_geom.picture(ob, picture + '_x3.png', (205, 740, 430, 945), 5)
        sheet_geom.picture(ob, picture + '_note.png', (60, 548, 480, 606), 4)


def all_uids(A):
    if 'uids' not in _parsed:
        _parsed['uids'] = {field(b, 'UniqueID') for n in range(7) if n != 3 for h, b in sheet(n)}
    return _parsed['uids'] | {field(b, 'UniqueID') for h, b in A}


def prove(before, after, picture=None, B=None, quiet=False):
    """Every check on the sheet pair; returns the failed ones. B replaces the after file's records (controls)."""
    check = Report(quiet)
    A = split(read_stream(before))
    if B is None:
        B = split(read_stream(after))
        with olefile.OleFileIO(before) as fa, olefile.OleFileIO(after) as fb:
            sa, sb = sorted(map('/'.join, fa.listdir())), sorted(map('/'.join, fb.listdir()))
            check(sa == sb and all(fa.openstream(s).read() == fb.openstream(s).read() for s in sa if s != 'FileHeader'),
                  'the other OLE streams are identical (%s)' % ', '.join(s for s in sa if s != 'FileHeader'))
    records(check, A, B, all_uids(A))
    netlist(check, A, B)
    texts(check, B)
    geometry(check, A, B, picture)
    return check.fails


def negative_controls(before, after):
    """Each broken version must fail, and by the check that is meant to catch it."""
    base = split(read_stream(after))

    def find(test):
        return next(i for i, (h, b) in enumerate(base) if test(b))
    wire = find(lambda b: field(b, 'RECORD') == '27' and (field(b, 'X1'), field(b, 'Y1')) == ('355', '777'))
    port = find(lambda b: field(b, 'RECORD') == '17' and at(b) == ('355', '777'))
    note = find(lambda b: field(b, 'Text') == TEXTS[0][4])
    pin = find(lambda b: field(b, 'Name') == 'DET_LEVER')
    child = find(lambda b: field(b, 'Name') == 'PinUniqueId' and field(b, 'Text') == field(base[pin][1], 'UniqueID'))
    value = find(lambda b: field(b, 'Name') == 'Comment' and field(b, 'Text') == '10uF')

    def put(i, key, val):
        return lambda R: R.__setitem__(i, [R[i][0], set_field(R[i][1], key, val)])
    cases = [
        ('the unedited sheet', None, 'netlist'),
        ('wire ends 5 units short of pin B', put(wire, 'Y2', '782'), 'netlist'),
        ('port text VCC3V3 instead of GND', put(port, 'Text', 'VCC3V3'), 'netlist'),
        ('wire goes to pin A, not B', put(wire, 'X2', '345'), 'netlist'),
        ('Weight one too small', put(0, 'Weight', str(len(base) - 2)), 'Weight'),
        ('a record without its NUL', lambda R: R.__setitem__(note, [R[note][0], R[note][1][:-1]]), 'every record ends'),
        ('a pin child under the wrong owner', put(child, 'OwnerIndex', str(pin - 3)), 'keeps its owner'),
        ('the new wire with a used UniqueID', put(wire, 'UniqueID', field(base[value][1], 'UniqueID')), 'no duplicate'),
        ('a value changed elsewhere', put(value, 'Text', '22uF'), 'records changed'),
        ('a record lost', lambda R: R.pop(), 'inserted'),
        ('old text left in the note', put(note, 'Text', TEXTS[0][3]), 'no text on sheets'),
        ('note line 1 moved onto line 2', put(note, 'Location.Y', '583'), 'drawn objects'),
        ('port pointing down, its text on the SD-bus note', put(port, 'Orientation', '3'), 'drawn objects'),
    ]
    ok = True
    for name, mutate, word in cases:
        R = split(read_stream(before)) if mutate is None else [list(r) for r in base]
        if mutate:
            mutate(R)
        fails = prove(before, None, B=R, quiet=True)
        caught = any(word in f for f in fails)
        ok &= caught
        print('%s  negative control: %s -> %d checks fail%s' % ('PASS' if caught else 'FAIL', name, len(fails),
                                                                '' if caught else ', but not "%s"' % word))
    return ok


# ------------------------------------------------------------------ main --
def main():
    if len(sys.argv) > 2 or set(sys.argv[1:]) - {'--apply', '--verify'}:
        sys.exit(__doc__)
    now = {n: md5(os.path.join(PROJECT, n)) for n in MD5S}
    if '--verify' in sys.argv:
        if not os.path.isfile(BACKUP) or md5(BACKUP) != MD5S[NAME]:
            refuse('there is no backup of the old sheet: --apply has not been run')
        others = [n for n in MD5S if n != NAME and now[n] != MD5S[n]]
        print('%s is %s%s' % (NAME, now[NAME], '; also changed since: %s' % ', '.join(others) if others else ''))
        fails = prove(BACKUP, SHEET)
        print('VERIFY: %s' % ('every check passed' if not fails else '%d checks failed' % len(fails)))
        return 1 if fails else 0
    if os.path.exists(BACKUP):
        refuse('%s exists: already applied (use --verify)' % os.path.relpath(BACKUP, ROOT))
    for n, m in now.items():
        if m != MD5S[n]:
            refuse('%s is %s, not the pinned %s' % (n, m, MD5S[n]))
    print('PASS  the seven sheets have the pinned MD5s')
    old = split(read_stream(SHEET))
    blob = join(edit(old, all_uids(old)))
    os.makedirs(OUT, exist_ok=True)
    copy = os.path.join(OUT, NAME)
    shutil.copy2(SHEET, copy)
    write_stream(copy, blob)
    if read_stream(copy) != blob:
        sys.exit('read-back of %s differs' % copy)
    fails = prove(SHEET, copy, picture=os.path.join(OUT, 'sheet3'))
    good = negative_controls(SHEET, copy)
    print('edited copy out/%s: md5 %s, FileHeader sha256 %s' % (NAME, md5(copy), hashlib.sha256(blob).hexdigest()[:16]))
    if fails or not good:
        print('PROOF FAILED (%d checks%s): project not touched' % (len(fails), '' if good else ', a control was missed'))
        return 1
    if '--apply' not in sys.argv:
        print('PROOF PASSED. Dry run: project not touched')
        return 0
    if md5(SHEET) != MD5S[NAME]:
        refuse('the project sheet changed during the run')
    os.makedirs(os.path.dirname(BACKUP), exist_ok=True)
    shutil.copy2(SHEET, BACKUP)
    if md5(BACKUP) != MD5S[NAME]:
        sys.exit('the backup differs from the sheet; project not touched')
    shutil.copyfile(copy, SHEET)
    if md5(SHEET) != md5(copy) or prove(BACKUP, SHEET, quiet=True):
        shutil.copy2(BACKUP, SHEET)
        sys.exit('the installed sheet failed the proof: old sheet put back from %s' % os.path.relpath(BACKUP, ROOT))
    print('APPLIED: %s md5 %s; backup %s' % (NAME, md5(SHEET), os.path.relpath(BACKUP, ROOT)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
