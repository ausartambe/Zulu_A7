"""Fab B Rev 5 (2026-12-15, plan D of docs/stemma_study.md): the STEMMA QT port X5 in the schematic.

    python -B tools/stemma5_sch.py --dir <folder with zulu_a7_0..6.SchDoc> [--dry-run]

--dir has no default on purpose. Altium must not hold the project while this runs. Three sheets change:

zulu_a7_2 (General IO, printed sheet 3): X5 (JST SM04B-SRSS-TB, cloned from the no-PMOD Rev 4 sheet where Altium itself saved it; pins
    1 GND, 2 VCC3V3, 3 I2C-SDA, 4 I2C-SCL, MP1 / MP2 GND), the pull-ups R137 / R138 (R26's symbol, the sheet's own 0201
    resistor, with R7's value and MPN: 4.7K RC0201FR-074K7L) and C169 (clone of C133, 0.1uF GRM033R61A104KE15D), wired
    by net labels like the rest of the sheet, plus a five-line note. Appended in the empty space above J1.
zulu_a7_4 (FT2232HQ): U2-43 DTR# and U2-60 PWREN# are left open. Each 10-unit wire becomes the No-ERC cross the other
    open U2 pins have (same record place), its net label and the pin's HiddenNetName record go. U2's
    ComponentDescription says so. JP3 / JP4: NOTE and ComponentDescription describe their Rev 4 site (the open point in
    docs/rev4_layout.md); the old NOTE also named the wrong FT2232H channel (JTAG is on channel A, ADBUS0-3).
zulu_a7_5 (FPGA): P19 -> I2C-SDA, M19 -> I2C-SCL, M18 -> LED2: net label, the visible GATE text and the block's own
    GateName_<part> (as sheet5_reorganize.py wrote them), and one note line in each of the two pin groups.

Everything is checked before anything is written; a second run is refused. When the folder is the live project folder,
each changed sheet is first copied to backups/<sheet>.pre-stemma5 (an existing backup stops the run).
"""
import argparse
import hashlib
import os
import random
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
from sync_sch_common import (component, designators, duplicate_uids, field, join, load, num, owner, read_stream,  # noqa: E402
                             set_field, subtree, write_stream)

REV = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(REV))
LIVE = os.path.join(REV, 'Imported zulu_a7.PrjPcb')
SISTER = os.path.join(REPO, 'Zulu_A7_no_pmod', 'Rev_4', 'Imported zulu_a7.PrjPcb', 'zulu_a7_2.SchDoc')
X5_MD5 = 'f0551c94'           # content of the sister's X5 records (see content_md5); a changed template is refused
BACKUP_EXT = '.pre-stemma5'
NEW_REFS = ('X5', 'R137', 'R138', 'C169')
NEW_NETS = ('I2C-SDA', 'I2C-SCL')
FP = 'JST-SM04B-SRSS-TB'
GREY = 8421504

X5_NOTE = (
    'STEMMA QT / Qwiic I2C port, Top side, south-east corner, plug from the east. SDA (pin 3) is net I2C-SDA on FPGA '
    'ball P19, SCL (pin 4) is net I2C-SCL on ball M19 (bank 14, 3.3 V; up to Rev 4 these balls were FT-PWREN# and LED2). '
    'The pull-ups are fitted: R137 (SDA) and R138 (SCL), 4.7K to VCC3V3. 3.3 V ONLY: V+ is VCC3V3 without a fuse, and '
    'the FPGA pins are not 5 V tolerant, so no module may pull SDA or SCL up to 5 V. On USB power alone allow about '
    '100 mA in total for X5, J1 and X2 pin 18 with a light FPGA design (estimate, not measured). The fixing tabs MP1 and '
    'MP2 are on GND. Added in Rev 5 (2026-12-15).')
R137_NOTE = ('I2C pull-up of the STEMMA QT port X5: VCC3V3 (pin 1) to I2C-SDA (pin 2). A module may add its own pull-ups in '
             'parallel. Rev 5 (2026-12-15).')
R138_NOTE = ('I2C pull-up of the STEMMA QT port X5: I2C-SCL (pin 1) to VCC3V3 (pin 2). A module may add its own pull-ups in '
             'parallel. Rev 5 (2026-12-15).')
C169_NOTE = 'Bypass of the STEMMA QT port X5, beside its pin 2 (VCC3V3). Rev 5 (2026-12-15).'
SHEET2_NOTE = ['2026-12-15 (Rev 5): STEMMA QT / Qwiic I2C port X5, south-east corner,',
               'plug from the east. SDA = FPGA ball P19, SCL = ball M19. R137 / R138',
               'are the 4.7K pull-ups, C169 bypasses pin 2. 3.3 V ONLY: the FPGA pins',
               'are not 5 V tolerant. V+ is VCC3V3 without a fuse: about 100 mA in',
               'total for X5, J1 and X2-18 on USB power alone.']
SHEET5_NOTES = [(45, 625, 'Since Rev 5 M18 drives LED2 and P19 is I2C-SDA of X5 (were DTR#, PWREN#)'),
                (45, 533, 'Since Rev 5 M19 is I2C-SCL of X5 (was LED2, now on ball M18 above)')]

DESC_OLD = (' and a strip could be soldered in for bring-up, but nothing is populated: a 1x3 body clears the Pmod shroud '
            'beside it by 0.09 mm, inside anyone\'s assembly tolerance.')
DESC_NEW = (', but nothing is populated and a strip does not fit: JP4 (west) and JP3 form one row above the microSD socket X3, '
            'and a 1x3 body would sit on X3\'s shell. They are for pogo pins or flying leads.')
NOTE_OLD = ('Bare plated holes -- NO HEADER FITTED, nothing to order. Three of the six JTAG holes; %s carries the other '
            'three, 17.96 mm away on the far side of the Pmod. Each row has 3.05 mm of board to the Pmod but only 0.09 mm '
            'to a 1x3 strip\'s body, so these are for flying leads or a pogo jig. The FT2232 does JTAG over USB on channel '
            'B; this is the fallback.')
NOTE_NEW = ('Bare plated holes -- NO HEADER FITTED, nothing to order. Three of the six JTAG holes (%s; the square land is '
            'pin 1); %s carries the other three, 7.62 mm to the %s, centre to centre, in the same row above the microSD '
            'socket X3 (moved there in Rev 4). Flying leads or a pogo jig only: a 2.54 mm strip does not fit, its body '
            'would sit on X3\'s shell. The Bottom land is 1.30 mm on the board only, not in the PcbLib footprint: do not run '
            'Update From PCB Libraries on this part. The FT2232 does JTAG over USB on channel A; this is the fallback.')
JP = {'JP3': ('JP4', ('TCK, TMS, GND', 'JP4', 'west')), 'JP4': ('JP3', ('TDI, TDO, 3V3', 'JP3', 'east'))}
U2_OLD = 'Channel B = UART (BDBUS0-4 = TXD/RXD/RTS#/CTS#/DTR#).'
U2_NEW = 'Channel B = UART (BDBUS0-3 = TXD/RXD/RTS#/CTS#; DTR# and PWREN# are left open since Rev 5).'

BALLS = [   # ball, U1 part, pin row y, old label, new label, old GATE, new GATE
    ('P19', '122', 639, 'FT-PWREN#', 'I2C-SDA', 'FT_PWREN_N', 'I2C_SDA'),
    ('M19', '121', 547, 'LED2', 'I2C-SCL', 'LED2', 'I2C_SCL'),
    ('M18', '138', 659, 'UART_FT_DTR#', 'LED2', 'UART_FT_DTR_N', 'LED2')]
OPEN_PINS = [('43', 762, 'UART_FT_DTR#'), ('60', 622, 'FT-PWREN#')]

COORD = re.compile(rb'\|(Location\.X|Location\.Y|X\d+|Y\d+|Corner\.X|Corner\.Y)=(-?\d+)')
rng = random.Random(20261215)


def stop(msg):
    sys.exit('REFUSED, nothing written: ' + msg)


def need(ok, msg):
    if not ok:
        stop(msg)


def shift(b, dx, dy):
    def rep(m):
        k, v = m.group(1), int(m.group(2))
        v += dx if (k in (b'Location.X', b'Corner.X') or k.startswith(b'X')) else dy
        return b'|' + k + b'=' + str(v).encode()
    return COORD.sub(rep, b)


def content_md5(recs, tree):
    """Hash of a template's records without the header bytes Altium rewrites."""
    return hashlib.md5(b'\n'.join(recs[i][1] for i in tree)).hexdigest()[:8]


class Uids:
    def __init__(self, sheets):
        self.taken = set()
        for recs in sheets:
            for h, b in recs:
                self.taken.add(field(b, 'UniqueID'))
                if field(b, 'Name') == 'PinUniqueId':
                    self.taken.add((field(b, 'Text') or '')[:8])

    def __call__(self):
        while True:
            u = ''.join(rng.choice('ABCDEFGHIJKLMNOPQRSTUVWXYZ') for _ in range(8))
            if u not in self.taken:
                self.taken.add(u)
                return u


def font_table(recs):
    f = next(b for h, b in recs if field(b, 'RECORD') == '31')
    return {k: tuple(field(f, '%s%d' % (p, k)) for p in ('Size', 'FontName', 'Rotation', 'Bold', 'Italic'))
            for k in range(1, int(field(f, 'FontIdCount')) + 1)}


def child(recs, root, name):
    hits = [i for i, (h, b) in enumerate(recs) if field(b, 'RECORD') == '41' and owner(b) == root
            and field(b, 'Name') == name]
    need(len(hits) == 1, 'parameter %s found %d times' % (name, len(hits)))
    return hits[0]


def delete(recs, drop):
    """Remove records, renumber every OwnerIndex and the Weight; a surviving child of a dropped record is an error."""
    drop, new, k = set(drop), {}, 0
    for i in range(len(recs)):
        if i not in drop:
            new[i] = k
            k += 1
    out = []
    for i, (h, b) in enumerate(recs):
        if i in drop:
            continue
        o = owner(b)
        if o is not None and o > 0:
            need(o not in drop, 'record %d would lose its owner %d' % (i, o))
            b = set_field(b, 'OwnerIndex', str(new[o] - 1))
        out.append([h, b])
    return out


def finish(recs):
    recs[0][1] = set_field(recs[0][1], 'Weight', str(len(recs) - 1))
    for i, (h, b) in enumerate(recs):
        o = owner(b)
        need(b.endswith(b'\x00'), 'record %d has no NUL' % i)
        need(len(b) < 65536, 'record %d is too long' % i)
        need(o is None or o < i, 'record %d comes before its owner' % i)
    return recs


class Adder:
    """Appends records to one sheet with running IndexInSheet and fresh UniqueIDs."""

    def __init__(self, recs, uid):
        self.r, self.uid = recs, uid
        self.top = max(num(b, 'IndexInSheet') or 0 for h, b in recs)
        self.new = []

    def put(self, body):
        body = body if isinstance(body, bytes) else body.encode('latin-1')
        self.r.append([bytes(4), body.rstrip(b'\x00') + b'\x00'])
        self.new.append(len(self.r) - 1)
        return len(self.r) - 1

    def next(self):
        self.top += 1
        return self.top

    def wire(self, *pts):
        xy = ''.join('|X%d=%d|Y%d=%d' % (k, x, k, y) for k, (x, y) in enumerate(pts, 1))
        self.put('|RECORD=27|IndexInSheet=%d|OwnerPartId=-1|LineWidth=1|Color=32768|UniqueID=%s|LocationCount=%d%s'
                 % (self.next(), self.uid(), len(pts), xy))

    def label(self, x, y, text, right=False, font=4):
        self.put('|RECORD=25|%sIndexInSheet=%d|OwnerPartId=-1|Location.X=%d|Location.Y=%d|Color=128|FontID=%d|Text=%s|UniqueID=%s'
                 % ('Justification=2|' if right else '', self.next(), x, y, font, text, self.uid()))

    def text(self, x, y, text, font):
        self.put('|RECORD=4|IndexInSheet=%d|OwnerPartId=-1|Location.X=%d|Location.Y=%d|Color=%d|FontID=%d|Text=%s|UniqueID=%s'
                 % (self.next(), x, y, GREY, font, text, self.uid()))

    def clone(self, src, ref, new_ref, at, params, pins, note, sfonts, dfonts, head=None):
        """Copy part `ref` of sheet `src` to `at` with fresh ids. pins: {designator: offset of the pin record}."""
        root = component(src, ref)
        tree = subtree(src, root)
        fmap = {}
        for k in sorted({int(v) for i in tree for v in re.findall(rb'FontID=(\d+)', src[i][1])}):
            same = [j for j, v in dfonts.items() if v == sfonts[k]]
            need(same, '%s font %d %s has no equal on the target sheet' % (ref, k, sfonts[k]))
            fmap[k] = k if k in same else same[0]
        bx, by = num(src[root][1], 'Location.X'), num(src[root][1], 'Location.Y')
        got = {field(src[i][1], 'Designator'): (num(src[i][1], 'Location.X') - bx, num(src[i][1], 'Location.Y') - by)
               for i in tree if field(src[i][1], 'RECORD') == '2'}
        need(got == pins, '%s pins are %s' % (ref, got))
        pos, pin_uid, seen = {}, {}, set()
        for i in tree:
            b = src[i][1]
            rec, name = field(b, 'RECORD'), field(b, 'Name')
            if rec == '41' and (name == 'HiddenNetName' or (name == 'NOTE' and 'NOTE' not in params)):
                continue
            b = shift(b, at[0] - bx, at[1] - by)
            b = re.sub(rb'FontID=(\d+)', lambda m: b'FontID=%d' % fmap[int(m.group(1))], b)
            if field(b, 'UniqueID'):
                b = set_field(b, 'UniqueID', self.uid())
            if owner(b) is not None and i != root:
                b = set_field(b, 'OwnerIndex', str(pos[owner(b)] - 1))
            if rec == '1':
                b = set_field(b, 'IndexInSheet', str(self.next()))
                for k, v in (head or {}).items():
                    b = set_field(b, k, v)
            elif rec == '2':
                pin_uid[i] = field(b, 'UniqueID')
            elif rec == '34':
                b = set_field(b, 'Text', new_ref)
            elif rec == '41' and name == 'PinUniqueId':
                b = set_field(b, 'Text', pin_uid[owner(src[i][1])])
            elif rec == '41' and name in params:
                b = set_field(b, 'Text', params[name])
                seen.add(name)
            pos[i] = self.put(b)
        need(seen == set(params), '%s lacks the parameters %s' % (ref, sorted(set(params) - seen)))
        if 'NOTE' not in params:
            self.put('|RECORD=41|OwnerIndex=%d|IndexInSheet=-1|OwnerPartId=1|Color=%d|FontID=1|IsHidden=T|Text=%s|Name=NOTE|UniqueID=%s'
                     % (pos[root] - 1, GREY, note, self.uid()))


def params_of(recs, ref):
    root = component(recs, ref)
    out = {field(b, 'Name'): field(b, 'Text') for h, b in recs if field(b, 'RECORD') == '41' and owner(b) == root}
    out['_fp'] = [field(recs[i][1], 'ModelName') for i in subtree(recs, root) if field(recs[i][1], 'RECORD') == '45']
    return out


def sheet2(R, sister, s3, s4, uid):
    for i, (h, b) in enumerate(R):      # the area the new circuit uses: x 90..690, y 600..870
        pts = [(num(b, 'Location.X'), num(b, 'Location.Y'))] + [(num(b, 'X%d' % k), num(b, 'Y%d' % k)) for k in (1, 2, 3)]
        for x, y in pts:
            if x is not None and y is not None and 90 <= x <= 690 and 600 <= y <= 870 and field(b, 'IsHidden') != 'T':
                stop('sheet 2 record %d (type %s) already sits at (%d, %d)' % (i, field(b, 'RECORD'), x, y))
    tree = subtree(sister, component(sister, 'X5'))
    need(content_md5(sister, tree) == X5_MD5, 'the sister board\'s X5 changed (%s)' % content_md5(sister, tree))
    r7, r26, c133 = params_of(s3, 'R7'), params_of(R, 'R26'), params_of(s4, 'C133')
    need((r7['Comment'], r7['MANF#'], r7['_fp']) == ('4.7K', 'RC0201FR-074K7L', ['R0201']), 'R7 is %s' % r7)
    need(all(r26[k] == r7[k] for k in ('MANF', 'SPEC', 'DeviceName', 'LibraryName', '_fp')), 'R26 and R7 differ: %s' % r26)
    need((c133['Comment'], c133['MANF#'], c133['_fp']) == ('0.1uF', 'GRM033R61A104KE15D', ['C0201']), 'C133 is %s' % c133)
    d, f2 = Adder(R, uid), font_table(R)
    need(f2[4] == ('8', 'Courier New', None, None, None) and f2[3] == ('7', 'Courier New', None, None, None),
         'sheet 2 fonts 3 / 4 are %s %s' % (f2[3], f2[4]))
    # X5: body x 330..380, y 640..780, pins west, hot ends at x 300
    off = {p: (0, y) for p, y in (('1', 120), ('2', 100), ('3', 80), ('4', 60), ('MP1', 40), ('MP2', 20))}
    d.clone(sister, 'X5', 'X5', (330, 640), {'NOTE': X5_NOTE}, off, None, font_table(sister), f2)
    for (p, (ox, oy)), net in zip(off.items(), ('GND', 'VCC3V3', 'I2C-SDA', 'I2C-SCL', 'GND', 'GND')):
        d.wire((300, 640 + oy), (280, 640 + oy))
        d.label(280, 640 + oy, net, right=True)
    # one row: I2C-SCL - R138 - VCC3V3 - R137 - I2C-SDA
    row = {'Comment': r7['Comment'], 'MANF#': r7['MANF#']}
    src = [list(r) for r in R]
    d.clone(src, 'R26', 'R138', (170, 830), row, {'1': (-10, 0), '2': (10, 0)}, R138_NOTE, f2, f2)
    d.clone(src, 'R26', 'R137', (240, 830), row, {'1': (-10, 0), '2': (10, 0)}, R137_NOTE, f2, f2)
    d.wire((140, 830), (160, 830))
    d.label(140, 830, 'I2C-SCL', right=True)
    d.wire((180, 830), (230, 830))
    d.label(191, 830, 'VCC3V3')
    d.wire((250, 830), (270, 830))
    d.label(270, 830, 'I2C-SDA')
    # C169 upright, pin 2 (VCC3V3) up, as C133
    d.clone(s4, 'C133', 'C169', (160, 720), {'NOTE': C169_NOTE}, {'1': (0, 0), '2': (0, 0)}, None, font_table(s4), f2)
    d.wire((160, 730), (160, 750))
    d.label(160, 750, 'VCC3V3')
    d.wire((160, 710), (160, 690))
    d.label(160, 690, 'GND')
    for k, t in enumerate(SHEET2_NOTE):
        d.text(410, 760 - 10 * k, t, 3)
    return finish(R), d.new


def sheet4(R, uid):
    u2 = component(R, 'U2')
    tmpl = next((b for h, b in R if field(b, 'RECORD') == '22' and num(b, 'Location.X') == 607 and num(b, 'Location.Y') == 752),
                None)
    need(tmpl is not None, 'no No-ERC cross on U2-44')
    drop, top = [], max(num(b, 'IndexInSheet') or 0 for h, b in R)
    for pin, y, net in OPEN_PINS:
        p = [i for i, (h, b) in enumerate(R) if field(b, 'RECORD') == '2' and owner(b) == u2 and field(b, 'Designator') == pin]
        need(len(p) == 1 and (num(R[p[0]][1], 'Location.X') + num(R[p[0]][1], 'PinLength'), num(R[p[0]][1], 'Location.Y'))
             == (607, y), 'U2-%s is not at (607, %d)' % (pin, y))
        w = [i for i, (h, b) in enumerate(R) if field(b, 'RECORD') == '27' and (num(b, 'X1'), num(b, 'Y1')) == (607, y)]
        need(len(w) == 1 and field(R[w[0]][1], 'LocationCount') == '2' and (num(R[w[0]][1], 'X2'), num(R[w[0]][1], 'Y2'))
             == (617, y), 'the wire on U2-%s is not (607..617, %d)' % (pin, y))
        lab = [i for i, (h, b) in enumerate(R) if field(b, 'RECORD') == '25' and field(b, 'Text') == net]
        need(len(lab) == 1 and (num(R[lab[0]][1], 'Location.X'), num(R[lab[0]][1], 'Location.Y')) == (617, y),
             'label %s: %s' % (net, lab))
        hid = child(R, p[0], 'HiddenNetName')
        need(field(R[hid][1], 'Text') == net, 'U2-%s HiddenNetName' % pin)
        top += 1
        b = set_field(set_field(tmpl, 'Location.Y', str(y)), 'UniqueID', uid())
        R[w[0]] = [bytes(4), set_field(b, 'IndexInSheet', str(top))]
        drop += [lab[0], hid]

    def desc(i, old, new):
        raw = R[i][1]
        need(raw.count(old.encode()) == 1 and b'%UTF8%ComponentDescription' not in raw,
             'ComponentDescription of record %d is not the expected one' % i)
        R[i] = [R[i][0], raw.replace(old.encode(), new.encode())]
    desc(u2, U2_OLD, U2_NEW)
    for ref, (other, vals) in JP.items():
        c = component(R, ref)
        desc(c, DESC_OLD, DESC_NEW)
        n = child(R, c, 'NOTE')
        need(field(R[n][1], 'Text') == NOTE_OLD % other, '%s NOTE is not the Rev 2 text' % ref)
        R[n] = [R[n][0], set_field(R[n][1], 'Text', NOTE_NEW % vals)]
    return finish(delete(R, drop))


def sheet5(R, uid):
    edits = []
    for ball, part, y, old, new, g_old, g_new in BALLS:
        c = component(R, 'U1', part)
        pin = [R[i][1] for i in subtree(R, c) if field(R[i][1], 'RECORD') == '2' and field(R[i][1], 'OwnerPartId') == part]
        need(len(pin) == 1 and field(pin[0], 'Designator') == ball and num(pin[0], 'Location.Y') == y,
             'U1 part %s is not ball %s at y %d' % (part, ball, y))
        lab = [i for i, (h, b) in enumerate(R) if field(b, 'RECORD') == '25' and (num(b, 'Location.X'), num(b, 'Location.Y'))
               == (280, y)]
        need(len(lab) == 1 and field(R[lab[0]][1], 'Text') == old, 'label of ball %s' % ball)
        need(sum(field(b, 'RECORD') == '25' and field(b, 'Text') == old for h, b in R) == 1, '%s is used twice' % old)
        gate, gname = child(R, c, 'GATE'), child(R, c, 'GateName_' + part)
        need(field(R[gate][1], 'Text') == g_old and field(R[gname][1], 'Text') == g_old, 'GATE text of ball %s' % ball)
        edits += [(lab[0], new), (gate, g_new), (gname, g_new)]
    for i, t in edits:
        need(b'%UTF8%Text' not in R[i][1], 'record %d has a UTF8 text' % i)
        R[i] = [R[i][0], set_field(R[i][1], 'Text', t)]
    need(font_table(R)[4] == ('8', 'Courier New', None, None, None), 'sheet 5 font 4')
    d = Adder(R, uid)
    for x, y, t in SHEET5_NOTES:
        d.text(x, y, t, 4)
    return finish(R)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--dir', help='project folder holding the SchDocs (required)')
    ap.add_argument('--dry-run', action='store_true', help='run every check, write nothing')
    a = ap.parse_args()
    if not a.dir:
        stop('give the project folder with --dir')
    path = {n: os.path.join(a.dir, 'zulu_a7_%d.SchDoc' % n) for n in range(7)}
    for p in list(path.values()) + [SISTER]:
        need(os.path.isfile(p), '%s not found' % p)
    S = {n: load(p) for n, p in path.items()}
    for n, R in S.items():
        need(join(R) == read_stream(path[n]), 'sheet %d does not re-join' % n)
        need(int(field(R[0][1], 'Weight')) == len(R) - 1, 'sheet %d header Weight is already wrong' % n)
        used = {field(b, 'Text') for h, b in R if field(b, 'RECORD') in ('34', '25', '17')}
        need(not used & set(NEW_REFS + NEW_NETS), 'sheet %d already has %s (already applied?)'
             % (n, sorted(used & set(NEW_REFS + NEW_NETS))))
    dup = {n: duplicate_uids(R) for n, R in S.items()}
    uid = Uids(S.values())
    sister = load(SISTER)
    out = {5: sheet5(S[5], uid)}
    out[2], _ = sheet2(S[2], sister, S[3], S[4], uid)      # reads C133 from sheet 4, so before sheet 4 is cut
    out[4] = sheet4(S[4], uid)
    for n, R in out.items():
        need(duplicate_uids(R) <= dup[n], 'sheet %d: new duplicate UniqueIDs %s' % (n, sorted(duplicate_uids(R) - dup[n])))
    blobs = {n: join(R) for n, R in sorted(out.items())}
    if a.dry_run:
        print('dry run OK: every check passed, nothing written')
        return
    if os.path.samefile(a.dir, LIVE):
        bak = os.path.join(REV, 'backups')
        os.makedirs(bak, exist_ok=True)
        dst = {n: os.path.join(bak, os.path.basename(path[n]) + BACKUP_EXT) for n in blobs}
        need(not any(os.path.exists(p) for p in dst.values()), 'a *%s backup already exists in %s' % (BACKUP_EXT, bak))
        for n, p in dst.items():
            shutil.copy2(path[n], p)
    for n, blob in blobs.items():
        write_stream(path[n], blob)
        if read_stream(path[n]) != blob:
            sys.exit('FAILED: read-back of %s differs, restore the backup' % path[n])
        with open(path[n], 'rb') as f:
            print('zulu_a7_%d.SchDoc written: %d records, md5 %s' % (n, len(out[n]), hashlib.md5(f.read()).hexdigest()))


if __name__ == '__main__':
    main()
