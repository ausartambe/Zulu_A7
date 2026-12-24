"""Zulu A7 Fab B Rev 2, 2026-11-28 (user: "For fab b Rev_2 as well, make the changes we made on zulu no pmod: done
led, uart traffic led, swapping LEDs color..."). Port of the Asar Feather's tools/led_port_sch.py, itself the
combined FINAL state of Zulu_A7_no_pmod/Rev_4 tools/done_led_sch.py, rxtx_led_sch.py and led_colour_swap_sch.py
(R135 1K on the FT side of R4-B from the start).

Sheet 4 (zulu_a7_4.SchDoc) is record-for-record no-PMOD's sheet 4 before its LED changes (sch_recdiff: only the
JP3/JP4/U10 note texts differ): U2-54/55 hot spots at (607,682)/(607,672), windows x 680..900 / y 585..745 empty
(checked below). Like no-PMOD (rxtx_led_sch.py), the two No-ERC crosses on U2-54/55 are deleted first.

1. DONE LED. VCC3V3 - R4 G+H 200R - FPGA-DONE - R4-B 100R - DONE (U2-22) - R135 1K - LD5 orange - GND.
2. UART activity LED. VCC3V3 - R136 1K - LD6 yellow (A -> K) - FT-RXTX-LED = U2-54 (BCBUS3 RXLED#) + U2-55
   (BCBUS4 TXLED#), tied directly as on the Cmod A7.
3. Colour swap. LD1/LD2 (zulu_a7_2) red -> green; LD3/LD4 (zulu_a7_1) green -> red. Parameters only.

Sheet 4: 2 records deleted (OwnerIndex renumbered), the rest append-only, header Weight rewritten; parameter edits in
place on sheets 1/2. Refuses to run twice; backups in backups/*.before_led_port; every write read back.

    python tools/led_port_sch.py      (close the three sheets in Altium first; reopen, then ECO)
"""
import os
import random
import re
import shutil
import string
import sys

sys.path.insert(0, 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Asar_feather/Rev_1/tools')
from schdoc import delete, field, join, owner, read_stream, set_field, split, subtree, write_stream  # noqa: E402

REV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(REV, 'Imported zulu_a7.PrjPcb')
S4 = os.path.join(ROOT, 'zulu_a7_4.SchDoc')
S1 = os.path.join(ROOT, 'zulu_a7_1.SchDoc')
S2 = os.path.join(ROOT, 'zulu_a7_2.SchDoc')
WINDOWS = [(680, 900, 600, 745), (845, 900, 585, 680)]
WIRE_STYLE = 'LineWidth=1|Color=32768'
COORD = re.compile(rb'\|(Location\.X|Location\.Y|X\d+|Y\d+|Corner\.X|Corner\.Y)=(-?\d+)')
UIDRE = re.compile(rb'\|UniqueID=[A-Z]{8}')
NET = 'FT-RXTX-LED'

CAPTION = [(690, 744, 'DONE LED LD5 (orange): on once FPGA configured'),
           (690, 732, '(DONE released; R4 G+H 200R pull-up; tapped'),
           (690, 720, 'on FT side via R4-B 100R) R135 1K ~1.2 mA')]
R135_NOTE = ('DONE LED series resistor: DONE (FT2232H side of R4-B, pin 1) to LD5 anode (pin 2). Path: VCC3V3 - R4 G+H '
             '200R - FPGA-DONE - R4-B 100R - DONE - R135 1K - LD5: ~1.2 mA; FPGA-DONE ~3.07 V, DONE ~2.95 V (worst '
             '2.95/2.82 V, VIH 2.0 V). As Zulu A7 no-PMOD Rev 4 (2026-11-25).')
LD5_NOTE = ('DONE LED (orange): lights when the FPGA releases DONE (U1 ball U12) after configuration; fed from net DONE '
            'through R135 1K, cathode to GND. Off while unconfigured or while PROG_B holds the FPGA in reset. Program '
            'with openFPGALoader -c ft2232 (its digilent cable profile drives ADBUS5 = DONE high).')
R136_NOTE = ('UART activity LED series resistor: VCC3V3 (pin 1) to LD6 anode (pin 2); ~1.3 mA while RXLED#/TXLED# '
             'pulse low.')
LD6_NOTE = ('UART activity LED (yellow): cathode on U2 pins 54 BCBUS3 RXLED# and 55 BCBUS4 TXLED#, tied together as on '
            'the Cmod A7 (FTDI single-LED arrangement; the CBUS LED outputs only ever pull low). Channel B must stay in '
            'UART mode in the EEPROM for these pin functions.')
USER_NOTE = ('User status LED, driven straight off an FPGA pin through {r} at 330R: (3.3 - Vf)/330 is 3.9 mA green, '
             '4.2 red, 3.6 yellow, and 1.2 mA blue or white. Any of the first three is comfortable and well inside an '
             'LVCMOS33 pin\'s 12 mA. Green since 2026-11-27 (user choice, as Zulu A7 no-PMOD Rev 4; red before). The '
             'colour is a preference, not a constraint. LD3 (power good) and LD4 (charging) are red, so the user LEDs '
             'and the status LEDs read differently at a glance. Same LTST-C191 family and 0603 land as LD3-LD6.')
SWAP = {
    S2: {'LD1': {'Comment': ('red', 'green'), 'MANF#': ('LTST-C191KRKT', 'LTST-C191KGKT'),
                 'SPEC': ('red indicator, 0603, Vf 2.1V max at 4mA', 'green 571 nm indicator, 0603, Vf ~2.0V at 4mA'),
                 'NOTE': (None, USER_NOTE.format(r='R83'))},
         'LD2': {'Comment': ('red', 'green'), 'MANF#': ('LTST-C191KRKT', 'LTST-C191KGKT'),
                 'SPEC': ('red indicator, 0603, Vf 2.1V max at 4mA', 'green 571 nm indicator, 0603, Vf ~2.0V at 4mA'),
                 'NOTE': (None, USER_NOTE.format(r='R84'))}},
    S1: {'LD3': {'Comment': ('green', 'red'), 'MANF#': ('LTST-C191KGKT', 'LTST-C191KRKT'),
                 'SPEC': ('green -- LTC3556 PGOODALL: all three rails good (lights 230 ms after VCC3V3 is up)',
                          'red -- LTC3556 PGOODALL: all three rails good (lights 230 ms after VCC3V3 is up)')},
         'LD4': {'Comment': ('green', 'red'), 'MANF#': ('LTST-C191KGKT', 'LTST-C191KRKT'),
                 'SPEC': ('green -- LTC3556 CHRG: on = charging, off = done / no USB, fast blink = bad battery',
                          'red -- LTC3556 CHRG: on = charging, off = done / no USB, fast blink = bad battery')}},
}

rng = random.Random(1128)


def uid():
    return ''.join(rng.choice(string.ascii_uppercase) for _ in range(8))


def shift(b, dx, dy):
    def rep(m):
        k, v = m.group(1), int(m.group(2))
        v += dx if (k in (b'Location.X', b'Corner.X') or k.startswith(b'X')) else dy
        return b'|' + k + b'=' + str(v).encode()
    return COORD.sub(rep, b)


def num(b, k):
    v = field(b, k)
    return int(v) if v not in (None, '') else None


def fonts(R):
    return [b for h, b in R if field(b, 'RECORD') == '31'][0]


def font_key(fb, k):
    return tuple(field(fb, '%s%d' % (p, k)) for p in ('Size', 'FontName', 'Rotation', 'Bold', 'Italic'))


def swap_params():
    for path, parts in SWAP.items():
        raw = read_stream(path)
        recs = split(raw)
        assert join(recs) == raw
        refs = {owner(b): field(b, 'Text') for h, b in recs if field(b, 'RECORD') == '34'}
        done = set()
        for i, (h, b) in enumerate(recs):
            if field(b, 'RECORD') != '41':
                continue
            ref, name = refs.get(owner(b)), field(b, 'Name')
            if ref in parts and name in parts[ref]:
                old, new = parts[ref][name]
                if old is not None and field(b, 'Text') != old:
                    raise SystemExit('%s %s %s is %r, expected %r' % (os.path.basename(path), ref, name, field(b, 'Text'), old))
                recs[i][1] = set_field(b, 'Text', new)
                done.add((ref, name))
        want = {(r, n) for r, ps in parts.items() for n in ps}
        assert done == want, (path, sorted(want - done))
        yield path, join(recs), len(done)


def main():
    for s in os.listdir(ROOT):
        if s.endswith('.SchDoc'):
            t = {field(b, 'Text') for h, b in split(read_stream(os.path.join(ROOT, s))) if field(b, 'RECORD') in ('34', '25')}
            if {'R135', 'R136', 'LD5', 'LD6', NET} & t:
                raise SystemExit('already applied or designator clash on %s' % s)
    raw = read_stream(S4)
    recs = split(raw)
    N = len(recs)
    assert join(recs) == raw
    assert int(field(recs[0][1], 'Weight')) == N - 1, 'header Weight is already wrong'
    noerc = [i for i, (h, b) in enumerate(recs) if field(b, 'RECORD') == '22' and num(b, 'Location.X') == 607
             and num(b, 'Location.Y') in (682, 672)]
    assert len(noerc) == 2, noerc
    recs = delete(recs, noerc)
    N0, N = N, len(recs)
    for x0, x1, y0, y1 in WINDOWS:
        for i, (h, b) in enumerate(recs):
            for kx, ky in (('Location.X', 'Location.Y'), ('X1', 'Y1'), ('X2', 'Y2')):
                x, y = num(b, kx), num(b, ky)
                if x is not None and y is not None and x0 <= x <= x1 and y0 <= y <= y1 and not field(b, 'IsHidden'):
                    raise SystemExit('window not clear: record %d (%s) at (%d, %d)' % (i, field(b, 'RECORD'), x, y))
    refs4 = {owner(b): field(b, 'Text') for h, b in recs if field(b, 'RECORD') == '34'}
    pins = {field(b, 'Designator'): (num(b, 'Location.X') + num(b, 'PinLength'), num(b, 'Location.Y'))
            for h, b in recs if field(b, 'RECORD') == '2' and refs4.get(owner(b)) == 'U2'}
    assert pins['54'] == (607, 682) and pins['55'] == (607, 672), (pins['54'], pins['55'])
    for h, b in recs:   # nothing may already sit on the two hot spots
        if field(b, 'RECORD') in ('22', '25', '27') and (num(b, 'Location.X'), num(b, 'Location.Y')) in ((607, 682), (607, 672)):
            raise SystemExit('U2-54/55 hot spot already used')
    out = [[h, b] for h, b in recs]
    f4 = fonts(recs)
    idx = 1 + max(num(b, 'IndexInSheet') or 0 for h, b in recs if field(b, 'RECORD') == '1')

    def add(body):
        out.append([bytes(4), (body if isinstance(body, bytes) else body.encode('latin-1')) + b'\x00'])
        return len(out) - 1

    def clone(src, ref, new_ref, cx, cy, params, expect_pins, note, idx_in_sheet):
        root = [owner(b) for h, b in src if field(b, 'RECORD') == '34' and field(b, 'Text') == ref]
        assert len(root) == 1, (ref, root)
        tree = sorted(subtree(src, root))
        # fonts: identical definition -> same id; else map to the sheet-4 font with the same size/name ignoring
        # rotation is NOT done silently -- only a Courier rot-90 designator font of size <= 8 (LD3's; the record
        # carries Orientation=1 itself) is remapped to sheet 4 #3 (Courier 8), as no-PMOD and Asar did.
        fs = fonts(src)
        fmap = {}
        for k in sorted({int(v) for i in tree for v in re.findall(rb'\|FontID=(\d+)', src[i][1])}):
            if font_key(fs, k) == font_key(f4, k):
                continue
            same = [j for j in range(1, 40) if font_key(f4, j) == font_key(fs, k) and field(f4, 'FontName%d' % j)]
            if same:
                fmap[k] = same[0]
            elif font_key(fs, k)[1:3] == ('Courier New', '90') and int(font_key(fs, k)[0]) <= 8:
                fmap[k] = 3
            else:
                raise SystemExit('%s font %d %s has no match on sheet 4' % (ref, k, font_key(fs, k)))
        base = src[tree[0]][1]
        bx, by = num(base, 'Location.X'), num(base, 'Location.Y')
        got = {field(src[i][1], 'Designator'): (num(src[i][1], 'Location.X') - bx, num(src[i][1], 'Location.Y') - by)
               for i in tree if field(src[i][1], 'RECORD') == '2'}
        assert got == expect_pins, (ref, got)
        dx, dy = cx - bx, cy - by
        pos, pin_uid, seen = {}, {}, set()
        for i in tree:
            b = src[i][1]
            if field(b, 'RECORD') == '41' and field(b, 'Name') in ('HiddenNetName', 'NOTE'):
                continue
            b2 = shift(UIDRE.sub(lambda m: b'|UniqueID=' + uid().encode(), b[:-1] if b.endswith(b'\x00') else b), dx, dy)
            b2 = re.sub(rb'\|FontID=(\d+)', lambda m: b'|FontID=%d' % fmap.get(int(m.group(1)), int(m.group(1))), b2)
            o = owner(b)
            if o is not None:
                b2 = set_field(b2, 'OwnerIndex', str(pos[o] - 1))
            rec = field(b2, 'RECORD')
            if rec == '1':
                b2 = set_field(b2, 'IndexInSheet', str(idx_in_sheet))
            if rec == '2':
                pin_uid[i] = field(b2, 'UniqueID')
            if rec == '34':
                b2 = set_field(b2, 'Text', new_ref)
            if rec == '41':
                nm = field(b2, 'Name')
                if nm in params:
                    b2 = set_field(b2, 'Text', params[nm])
                    seen.add(nm)
                elif nm == 'PinUniqueId':
                    b2 = set_field(b2, 'Text', pin_uid[o])
            pos[i] = add(b2)
        assert seen == set(params), (ref, sorted(set(params) - seen))
        add('|RECORD=41|OwnerIndex=%d|IndexInSheet=-1|OwnerPartId=1|Color=8421504|FontID=1|IsHidden=T|Text=%s|'
            'Name=NOTE|UniqueID=%s' % (pos[tree[0]] - 1, note, uid()))
        return fmap

    s1 = split(read_stream(S1))
    clone(recs, 'R24', 'R135', 760, 690, {'Comment': '1K', 'MANF#': 'RC0201FR-071KL'},
          {'1': (-10, 0), '2': (10, 0)}, R135_NOTE, idx)
    fm = clone(s1, 'LD3', 'LD5', 820, 670, {'SPEC': 'orange 605 nm AlInGaP, VF ~2.0 V -- FPGA configured (DONE high)',
                                           'MANF#': 'LTST-C191KFKT', 'Comment': 'orange'},
               {'A': (0, 20), 'K': (0, -20)}, LD5_NOTE, idx + 1)
    print('LD5 font map', fm)
    for xa, ya, xb, yb in ((730, 690, 750, 690), (770, 690, 820, 690), (820, 650, 820, 630)):
        add('|RECORD=27|OwnerPartId=-1|%s|UniqueID=%s|LocationCount=2|X1=%d|Y1=%d|X2=%d|Y2=%d'
            % (WIRE_STYLE, uid(), xa, ya, xb, yb))
    add('|RECORD=25|OwnerPartId=-1|Location.X=730|Location.Y=690|Justification=2|Color=128|FontID=3|Text=DONE|'
        'UniqueID=%s' % uid())
    add('|RECORD=25|OwnerPartId=-1|Location.X=820|Location.Y=630|Color=128|FontID=3|Text=GND|UniqueID=%s' % uid())
    for x, y, t in CAPTION:
        add('|RECORD=4|OwnerPartId=-1|Location.X=%d|Location.Y=%d|Color=8421504|FontID=3|Text=%s|UniqueID=%s'
            % (x, y, t, uid()))
    cur = [(h, b) for h, b in out]
    clone(cur, 'R135', 'R136', 865, 665, {'Comment': '1K', 'MANF#': 'RC0201FR-071KL'},
          {'1': (-10, 0), '2': (10, 0)}, R136_NOTE, idx + 2)
    cur = [(h, b) for h, b in out]
    clone(cur, 'LD5', 'LD6', 875, 625, {'Comment': 'yellow', 'MANF#': 'LTST-C191KSKT',
                                         'SPEC': 'yellow 591 nm AlInGaP, VF ~2.0 V -- UART RX/TX activity (FT2232H RXLED#/TXLED#)'},
          {'A': (0, 20), 'K': (0, -20)}, LD6_NOTE, idx + 3)
    for xa, ya, xb, yb in ((607, 682, 617, 682), (607, 672, 617, 672), (617, 682, 617, 672),
                           (855, 665, 855, 675), (875, 665, 875, 645), (875, 605, 875, 595)):
        add('|RECORD=27|OwnerPartId=-1|%s|UniqueID=%s|LocationCount=2|X1=%d|Y1=%d|X2=%d|Y2=%d'
            % (WIRE_STYLE, uid(), xa, ya, xb, yb))
    add('|RECORD=25|OwnerPartId=-1|Location.X=617|Location.Y=677|Color=128|FontID=3|Text=%s|UniqueID=%s' % (NET, uid()))
    add('|RECORD=25|OwnerPartId=-1|Location.X=875|Location.Y=595|Justification=2|Color=128|FontID=3|Text=%s|UniqueID=%s'
        % (NET, uid()))
    add('|RECORD=25|OwnerPartId=-1|Location.X=855|Location.Y=675|Color=128|FontID=3|Text=VCC3V3|UniqueID=%s' % uid())
    out[0][1] = set_field(out[0][1], 'Weight', str(len(out) - 1))
    writes = [(S4, join(out), 'sheet 4: %d -> %d records (-2 No-ERC)' % (N0, len(out)))]
    writes += [(p, blob, '%d parameters' % n) for p, blob, n in swap_params()]
    bk = os.path.join(REV, 'backups')
    os.makedirs(bk, exist_ok=True)
    for p, blob, msg in writes:
        dst = os.path.join(bk, os.path.basename(p) + '.before_led_port')
        if not os.path.exists(dst):
            shutil.copy2(p, dst)
    for p, blob, msg in writes:
        write_stream(p, blob)
        assert read_stream(p) == blob
        print(os.path.basename(p), msg)


if __name__ == '__main__':
    main()
