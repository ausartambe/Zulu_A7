"""Sheet 3 of 7, asar_a7_2: Feather header and user I/O.

Three columns: the Feather header X2 (top view, to scale) with its notes; the STEMMA QT port X5 and the two buttons,
each with its own note; the LEDs and the two analog inputs.  The licence runs along the foot of the first two columns.
Drawing only: every part, pin, net and value stays as it is (check.py proves the netlist).
"""
from symbols import *

A0, A1, B0, B1, C0, C1 = 35, 475, 530, 970, 1025, 1465           # left and right end of the three columns

# X2 pin -> gate, from the part list: pins 1-16 are the 1 x 16 strip, 17-28 the 1 x 12 strip
PITCH = 20                                                        # 0.1 in = 20 units: the outline is drawn to scale


def pin_on(s, part, net):
    """The pin of a part that was on this net before the redraw."""
    p = s.parts[part]
    hit = [q for n, q in p.pins.items() if s.before[p.ref, n] == net]
    if len(hit) != 1:
        raise KitError('%s has %d pins on %s' % (part, len(hit), net))
    return hit[0]


def header(s, x0, y1):
    """X2 as seen from the top of the board, USB end up: the board outline to scale (0.900 x 2.000 in), the 1 x 16
    strip down the left edge, the 1 x 12 strip down the right edge, X1, X4 and X5 where they sit on the board."""
    P = s.parts
    x1, y0 = x0 + 9 * PITCH, y1 - 20 * PITCH                      # 0.900 in wide, 2.000 in long
    s.rect(x0, y0, x1, y1, color=INK, fill=BODY)
    gates = {}
    for p in P.values():
        if p.ref == 'X2' and p.pins:
            gates[int(next(iter(p.pins)))] = p
    if sorted(gates) != list(range(1, 29)):
        raise KitError('X2 gates on this sheet: %s' % sorted(gates))
    for n, p in sorted(gates.items()):
        left = n <= 16
        # pin 1 sits 0.250 in below the USB end; the 1 x 12 strip starts 0.650 in below it (pin 17 opposite pin 5)
        y = y1 - (50 + PITCH * (n - 1) if left else 130 + PITCH * (n - 17))
        gate(s, p.name, x0 - 30 if left else x1 + 30, y, W if left else E)
        p.value.place(x0 + 5 if left else x1 - 5, y, 'ml' if left else 'mr', font=PIN, color=INK)
        lab(s, p.pins[str(n)], s.before['X2', str(n)], 80)
    t = P['X2AJ'].at(x0, y1)
    t.value.place(x0, y1 + 2, 'bl', font=TEXT, color=INK)
    # the reference: PART belongs to gate 1 and does not print on this title gate, so it is written as sheet text;
    # PART itself is put on the same spot, so that it would print the same if Altium ever showed it
    up = y1 + 2 + TEXT[1]
    s.text(x0, up, 'X2', 'bl', font=(*TEXT, 'b'), color=INK)
    next(q for q in t.texts if q.name == 'PART').place(x0, up, 'bl', font=(*TEXT, 'b'), color=INK)
    for hx in (x0 + PITCH, x1 - PITCH):                          # the four 2.5 mm corner holes, 0.100 in in from both edges
        for hy in (y0 + PITCH, y1 - PITCH):
            s._add(8, [('Location.X', hx), ('Location.Y', hy), ('Radius', 10), ('SecondaryRadius', 10), ('LineWidth', 1),
                       ('Color', kit.bgr(FRAME))])
    xm = (x0 + x1) / 2
    for bx0, by0, bx1, by1, ref, what in ((xm - 40, y1 - 45, xm + 40, y1 - 5, 'X1', 'Micro-USB'),
                                          (x1 - 75, y1 - 115, x1 - 5, y1 - 55, 'X4', 'Battery'),
                                          (xm - 45, y0 + 5, xm + 45, y0 + 45, 'X5', 'STEMMA QT')):
        s.rect(bx0, by0, bx1, by1, color=FRAME, dash=True)
        cx, cy = (bx0 + bx1) / 2, (by0 + by1) / 2
        s.text(cx, cy, ref, 'bc', font=(*TEXT, 'b'), color=INK)
        s.text(cx, cy, what, 'tc', font=TEXT, color=INK)
    return x1, y0


def button(s, name, x, y):
    """A PTS810 round (x, y): pins 1 and 2 are one contact (left), 3 and 4 the other (right).  Returns the pins."""
    p, h, k = s.parts[name], 20, 12
    p.at(x - 60, y + 10, pin='1')
    p.redraw([('rect', x - 30, y - h, x + 30, y + h, BODY),
              ('line', (x - 30, y + 10), (x - 20, y + 10), (x - 20, y - 10), (x - 30, y - 10)), ('line', (x - 20, y), (x - k, y)),
              ('line', (x + 30, y + 10), (x + 20, y + 10), (x + 20, y - 10), (x + 30, y - 10)), ('line', (x + 20, y), (x + k, y)),
              ('circle', x - k + 2, y, 2, PAPER), ('circle', x + k - 2, y, 2, PAPER),
              ('line', (x - k, y + 6), (x + k, y + 6)), ('line', (x, y + 6), (x, y + 13)), ('line', (x - 5, y + 13), (x + 5, y + 13))],
             {'1': (x - 60, y + 10, W, 30, False, True), '2': (x - 60, y - 10, W, 30, False, True),
              '3': (x + 60, y + 10, E, 30, False, True), '4': (x + 60, y - 10, E, 30, False, True)}, color=INK)
    p.pin_text(font=PIN, color=INK, number_gap=8)
    title_of(p, x - 30, y + h + 2, 'bl')
    return p.pins


def rgb_led(s, x0, x1, rows):
    """LD0: three diodes in one body, anodes (1, 3, 5) at the left."""
    p, xm, low, high = s.parts['LD0'], (x0 + x1) / 2, rows[-1] - 22, rows[0] + 20
    shapes, pins = [('rect', x0, low, x1, high, BODY)], {}
    p.at(x0 - 30, rows[0], pin='1')
    for i, y in enumerate(rows):
        shapes += [('line', (x0, y), (xm - 5, y)), ('line', (xm + 5, y), (x1, y)), ('line', (xm + 5, y - 5), (xm + 5, y + 5)),
                   ('poly', None, (xm - 5, y - 5), (xm - 5, y + 5), (xm + 5, y))]
        for t in (-2, 4):
            a, b = xm + t - 1, y + 12
            shapes += [('line', (a, y + 7), (a + 5, b)), ('line', (a + 2, b), (a + 5, b), (a + 5, b - 3))]
        pins[str(2 * i + 1)], pins[str(2 * i + 2)] = (x0 - 30, y, W, 30, False, True), (x1 + 30, y, E, 30, False, True)
    p.redraw(shapes, pins, color=INK)
    p.pin_text(font=PIN, color=INK, number_gap=8)
    for t in p.texts:
        if t.name in ('B', 'R', 'G'):
            t.place(xm, rows['BRG'.index(t.name)] - 7, 'tc', font=PIN, color=INK)
    title_of(p, x0, high + 2, 'bl')
    return p.pins


def logo(s, name, x, y, r=13):
    """One of the four marks of the licence, all as rings of radius r."""
    p, shapes = s.parts[name], [('circle', x, y, r)]
    if name == 'U$3':                                             # BY: a person
        shapes += [('circle', x, y + 7.5, 1.8, INK), ('rect', x - 3.2, y - 1.5, x + 3.2, y + 4.8, INK),
                   ('rect', x - 1.5, y - 8.5, x + 1.5, y - 1.5, INK)]
    if name == 'U$4':                                             # SA: a turning arrow
        shapes += [('arc', x, y, 7.5, 221, 188), ('poly', INK, (x - 10, y + 1), (x - 5, y + 1), (x - 7.8, y - 3))]
    p.at(x, y).redraw(shapes, color=INK)
    mark = p.texts[0]                                             # C and CC stand in the ring, BY and SA below it
    if name in ('U$2', 'U$5'):
        mark.place(x, y, 'mc', font=('Arial', 17 if name == 'U$5' else 13, 'b'), color=INK)
    else:
        mark.place(x, y - r - 2, 'tc', font=PIN, color=INK)


def analog(s, y, r, c, n, ch):
    """One channel: divider, series resistor, capacitor across the pair.  r: its four resistors from the input on."""
    p, q = y, y - 70
    io, node = 'ANALOG-IO' + n, 'NODE_P' + n
    res(s, r[0], 1150, p, first=io)
    lab(s, pin_on(s, r[0], io), io, 75)
    wire(s, (1180, p), (1280, p))
    name(s, (1225, p), node)
    wire(s, (1220, p), (1220, p - 20))
    res(s, r[1], 1220, p - 20, 'v', first=node)
    wire(s, (1220, p - 50), (1220, q), (1280, q))
    gnd(s, (1220, q))
    for ref, z, end, net in ((r[2], p, 'P', node), (r[3], q, 'N', 'GND')):
        res(s, ref, 1280, z, first=net, length=40)
        wire(s, (1320, z), (1420, z))
        name(s, (1365, z), 'AIN%s_%s' % (ch, end))
    wire(s, (1360, p), (1360, p - 20))
    cap(s, c, 1360, p - 20, first='AIN%s_P' % ch, length=30)
    wire(s, (1360, p - 50), (1360, q))


def draw(src):
    s = open_sheet(src, 2)
    P = s.parts

    # ---- X2, the Feather header
    heading(s, A0, A1, 900, 'FEATHER HEADER X2', 'top view, 3.3 V signals')
    header(s, 165, 860)
    # pin types: a connector pin drives nothing; AREF (open) and EN (an enable input, pulled up by R26) are not supplies
    P['X2P'].pin_type({'3': 'passive'})
    P['X2AO'].pin_type({'18': 'passive'})
    s.noerc(P['X2P'].pins['3'].xy)                                # AREF is open on purpose (No-ERC kept)
    x, y = P['X2P'].pins['3'].xy                                  # the net name AREF must stay; say that it ends here
    s.text(x - 51, y + 2, '(open)', 'bl', font=SMALL, color=INK)

    heading(s, A0, A1, 425, 'NOTES')
    para(s, A0, 130, A1, 420,
         '1. X2 is drawn as seen from the top of the board, USB end up. The outline (0.900 x 2.000 in, four 2.5 mm '
         'holes) and the pin positions along it are to scale: pitch 0.100 in (2.54 mm), rows 0.800 in (20.32 mm) '
         'apart. Pin 17 is opposite pin 5.\n'
         '2. X2 is two Feather headers, 1 x 16 (pins 1-16) and 1 x 12 (pins 17-28). They ship loose with the board: '
         'solder them from the side the use needs.\n'
         '3. The names in the outline are the Feather names; the nets keep the CHANn names inherited from Zulu A7. FPGA balls: '
         'sheet 6, vivado/asar_feather_pins.xdc and the pin table in README.md.\n'
         '4. All signals of X2 and X5 are 3.3 V and not 5 V tolerant. D4 (CHAN-CLK, ball P18) is clock-capable.\n'
         '5. X2-1 RST is RST#, the PROGRAM_B input of the FPGA, shared with the RESET button and with the FT2232H '
         '(through 100 ohm, R4). A low pulse clears the FPGA; it then loads its design again from the SPI flash.\n'
         '6. X2-2 3V3 is VCC3V3, without a fuse. X2-17 VBAT is the battery (X4) and X2-19 VUSB the USB supply (X1), '
         'both wired straight, without fuse or diode.\n'
         '7. X2-18 EN is held high by R26 (100 kohm to VU). Tie it to GND to switch VCC1V0, VCC1V8 and VCC3V3 off '
         '(U7 EN, U8 ENALL).\n'
         '8. X2-3 AREF is not connected: the XADC has its own reference.')

    # ---- STEMMA QT port
    heading(s, B0, B1, 900, 'STEMMA QT PORT X5', 'I2C on the Feather SCL and SDA pins')
    x0, x1 = 710, 770
    ic(s, 'X5', x0, 670, x1, 840, left={'2': 820, '3': 790, '4': 770, '1': 730, 'MP1': 710, 'MP2': 690})
    title_of(P['X5'], x0, 842, 'bl')
    q = P['X5'].pins
    wire(s, q['2'], (x0 - 80, 820))
    rail(s, (x0 - 80, 820), 'VCC3V3')
    lab(s, q['3'], 'CHAN22', 80)
    lab(s, q['4'], 'CHAN21', 80)
    for n in ('1', 'MP1', 'MP2'):                                # one ground symbol for the contact and both tabs
        wire(s, q[n], (x0 - 60, q[n].xy[1]))
    wire(s, (x0 - 60, 730), (x0 - 60, 670))
    gnd(s, (x0 - 60, 670))
    para(s, x1 + 25, 700, B1, 840,
         'X5 (STEMMA QT / Qwiic) shares SDA and SCL with X2-28 and X2-27. V+ is VCC3V3: 3.3 V modules only. The board '
         'has no I2C pull-ups: the modules carry them.')

    # ---- buttons
    heading(s, B0, B1, 610, 'BUTTONS', 'BTN: pressed = high; RESET: pressed = FPGA cleared')
    x, y = 690, 520
    q = button(s, 'BTN', x, y)
    wire(s, q['2'], q['1'], (x - 60, y + 20))
    rail(s, (x - 60, y + 20), 'VCC3V3')
    wire(s, q['3'], (x + 120, y + 10))
    name(s, (x + 75, y + 10), 'N$BTN')
    res(s, 'R85', x + 120, y + 10, first='N$BTN')
    lab(s, pin_on(s, 'R85', 'BTN'), 'BTN', 40)
    wire(s, q['3'], (x + 60, y - 20))
    res(s, 'R86', x + 60, y - 20, 'v', first='N$BTN')
    gnd(s, (x + 60, y - 50))
    y = 360
    q = button(s, 'RESET', x, y)
    wire(s, q['2'], q['1'])
    lab(s, q['1'], 'RST#', 50)
    wire(s, q['3'], q['4'], (x + 60, y - 30))
    gnd(s, (x + 60, y - 30))
    para(s, B0, 150, B1, 260,
         'BTN and RESET are PTS810 switches; pads 1-2 and 3-4 are joined inside. R86 holds BTN low; R85 protects the FPGA '
         'ball if a design drives it as an output. RESET pulls RST# (PROGRAM_B, X2-1) low; R4 (100 ohm, sheet 5) limits the '
         'current if the FT2232H drives RST# high while RESET is held.')

    # ---- LEDs
    heading(s, C0, C1, 900, 'LEDS', 'LD0: low = on. LD1, LD2: high = on')
    rows = 840, 800, 760
    q = rgb_led(s, 1270, 1330, rows)
    rail(s, (1110, rows[0]), 'VCC3V3')
    wire(s, (1110, rows[0]), (1110, rows[2]))
    for i, (ref, c, y) in enumerate(zip(('R80', 'R81', 'R82'), 'BRG', rows)):
        wire(s, (1110, y), (1150, y))
        res(s, ref, 1150, y, first='VCC3V3')
        wire(s, (1180, y), q[str(2 * i + 1)])
        name(s, (1195, y), 'N$LD0' + c)
        lab(s, q[str(2 * i + 2)], 'LED0_' + c, 60)
    for ref, d, y in (('R83', '1', 710), ('R84', '2', 660)):
        res(s, ref, 1150, y, first='LED' + d)
        lab(s, pin_on(s, ref, 'LED' + d), 'LED' + d, 40)
        wire(s, (1180, y), (1280, y))
        name(s, (1195, y), 'N$LD%sA' % d)
        led(s, 'LD' + d, 1280, y, length=40)
        wire(s, (1320, y), (1360, y))
    wire(s, (1360, 710), (1360, 650))
    gnd(s, (1360, 650))
    para(s, C0, 570, C1, 600,
         'User LEDs, driven straight by FPGA pins (sheet 6). R80 to R82 even out the colours of LD0: about 3 to 4 mA '
         'each. LD1 and LD2: about 4 mA.')

    # ---- analog inputs
    heading(s, C0, C1, 530, 'ANALOG INPUTS TO THE XADC', 'A0 and A1, 0 to 3.3 V')
    analog(s, 480, ('R10', 'R11', 'R12', 'R13'), 'C36', '0', '15')
    analog(s, 330, ('R14', 'R15', 'R16', 'R17'), 'C37', '1', '16')
    para(s, C0, 150, C1, 215,
         '0 to 3.3 V at X2 gives 0 to 0.99 V at the XADC, whose full scale is 1 V. Each input is a 3.3 kohm load for its '
         'source; the filter corner is about 95 kHz. R13 and R17 match the source resistance of the P side. A0 (AIN15) is XADC channel '
         'VAUX4, A1 (AIN16) is VAUX12.')

    # ---- licence
    heading(s, A0, B1, 100, 'LICENSE')
    logo(s, 'U$5', A0 + 13, 70)
    for i, n in enumerate(('U$2', 'U$3', 'U$4')):
        logo(s, n, B0 + 13 + 40 * i, 70)
    for x, y, t in ((75, 75, '\u00a9 2012 XESS Corp. (XuLA2, original design). Some rights reserved.'),
                    (75, 65, '\u00a9 2026 Christian Tambe (Asar A7 changes). Some rights reserved.'),
                    (650, 80, 'Licensed under Creative Commons'), (650, 70, 'Attribution-ShareAlike 3.0 Unported.'),
                    (650, 60, 'See creativecommons.org/licenses/by-sa/3.0/')):
        s.text(x, y, t, 'ml', font=TEXT, color=INK)
    return s


if __name__ == '__main__':
    run(draw)
