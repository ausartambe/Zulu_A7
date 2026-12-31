"""Sheet 3 of 7, zulu_a7_2: user I/O.  Three columns: header X2 and button, Pmod and I2C ports, LEDs and analog inputs."""
from symbols import *

A0, A1, B0, B1, C0, C1 = 35, 475, 530, 970, 1025, 1465           # left and right end of the three columns


def header(s):
    """X2: 40 one-pin gates round one body with a notch on both sides for X1 and X4."""
    P = s.parts
    x0, x1, y0, y1, deep, u0, u1 = 165, 345, 380, 860, 50, 580, 660
    s._add(7, [('LineWidth', 1), ('Color', kit.bgr(INK)), ('AreaColor', kit.bgr(BODY)), ('IsSolid', 'T'), ('LocationCount', 12)] + [
        (c + str(i), v) for i, p in enumerate([
            (x0, y0), (x1, y0), (x1, u0), (x1 - deep, u0), (x1 - deep, u1), (x1, u1), (x1, y1), (x0, y1), (x0, u1),
            (x0 + deep, u1), (x0 + deep, u0), (x0, u0)], 1) for c, v in zip('XY', p)], behind=True)
    row = [850 - 20 * i for i in range(10)] + [570 - 20 * i for i in range(10)]
    for p in [p for p in P.values() if p.ref == 'X2' and p.pins]:
        n = int(next(iter(p.pins)))
        y, left = row[(n - 1) % 20], n < 21
        gate(s, p.name, x0 - 30 if left else x1 + 30, y, W if left else E)
        p.value.place(x0 + 5 if left else x1 - 5, y, 'ml' if left else 'mr', font=PIN, color=INK)
        lab(s, p.pins[str(n)], s.before['X2', str(n)], 80)
    xm = (x0 + x1) / 2
    P['X2AJ'].at(xm, y1).value.place(x0, y1 + 2, 'bl', font=TEXT, color=INK)
    s.text(x0, y1 + 12, 'X2', 'bl', font=(*TEXT, 'b'), color=INK)
    for x, ref, what in ((x0 - 10, 'X1', 'Micro-USB'), (x1 + 10, 'X4', 'Battery')):
        s.rect(x - 50, u0 + 10, x + 50, u1 - 10, color=FRAME, dash=True)
        s.text(x, 620, ref, 'bc', font=(*TEXT, 'b'), color=INK)
        s.text(x, 620, what, 'tc', font=TEXT, color=INK)


def button(s, x, y):
    """BTN round (x, y): pins 1 and 2 are one contact, 3 and 4 the other.  Returns the pins."""
    p, h, k = s.parts['BTN'], 20, 12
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
        if t.name in 'BRG':
            t.place(xm, rows['BRG'.index(t.name)] - 7, 'tc', font=PIN, color=INK)
    title_of(p, x0, high + 2, 'bl')
    return p.pins


def pmod(s, x0, x1, rows):
    """J1 as seen from the top of the board.  Its pins carry a circle at the inner end: drawn as the contacts of the socket."""
    p, deep = s.parts['J1'], 14
    p.at(x0 - 30, rows[0], pin='1')
    p.redraw([('rect', x0, rows[-1] - 15, x1, rows[0] + 20, BODY)],
             {str(i + 1 + 6 * k): (x1 + 30 if k else x0 - 30, y, E if k else W, 30 + deep, False, True) for k in (0, 1) for i, y in enumerate(rows)},
             color=INK)
    p.pin_text(font=PIN, color=INK, number_gap=deep + 8)
    title_of(p, x0, rows[0] + 22, 'bl')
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
    lab(s, res(s, r[0], 1150, p, first='ANALOG-IO' + n).pins['2'], 'ANALOG-IO' + n, 75)
    wire(s, (1180, p), (1280, p))
    name(s, (1225, p), 'NODE_P' + n)
    wire(s, (1220, p), (1220, p - 20))
    res(s, r[1], 1220, p - 20, 'v', first='NODE_P' + n)
    wire(s, (1220, p - 50), (1220, q), (1280, q))
    gnd(s, (1220, q))
    for ref, z, end, net in ((r[2], p, 'P', 'NODE_P' + n), (r[3], q, 'N', 'GND')):
        res(s, ref, 1280, z, first=net, length=40)
        wire(s, (1320, z), (1420, z))
        name(s, (1365, z), 'AIN%s_%s' % (ch, end))
    wire(s, (1360, p), (1360, p - 20))
    cap(s, c, 1360, p - 20, first='AIN%s_P' % ch, length=30)
    wire(s, (1360, p - 50), (1360, q))


def draw(src):
    s = open_sheet(src, 2)
    P = s.parts

    # ---- X2
    heading(s, A0, A1, 900, '40-PIN HEADER X2', '3.3 V signals')
    header(s)

    # ---- button
    heading(s, A0, A1, 325, 'BUTTON', 'pressed = high')
    q = button(s, 210, 250)
    wire(s, q['2'], q['1'], (150, 270))
    rail(s, (150, 270), 'VCC3V3')
    wire(s, q['3'], (330, 260))
    name(s, (285, 260), 'N$BTN')
    res(s, 'R85', 330, 260, first='N$BTN')
    lab(s, P['R85'].pins['2'], 'BTN', 40)
    wire(s, q['3'], (270, 230))
    res(s, 'R86', 270, 230, 'v', first='N$BTN')
    gnd(s, (270, 200))

    # ---- Pmod
    heading(s, B0, B1, 900, 'PMOD PORT J1', '3.3 V, 200 ohm in series with each signal')
    q = pmod(s, 720, 780, [840, 800, 760, 720, 680, 660])
    for i in range(4):
        y = 840 - 40 * i
        a, b = 'PMOD-%d' % (i + 1), 'PMOD-%d' % (i + 7)
        lab(s, res(s, 'R%d' % (26 + i), 590, y, first='JA%d' % (i + 1)).pins['1'], 'JA%d' % (i + 1), 40)
        wire(s, (620, y), q[str(i + 1)])
        name(s, (635, y), a)
        wire(s, q[str(i + 7)], (880, y))
        name(s, (825, y), b)
        lab(s, res(s, 'R%d' % (30 + i), 880, y, first=b).pins['2'], 'JA%d' % (i + 7), 40)
    wire(s, q['6'], (690, 610), (810, 610), q['12'])
    rail(s, (750, 610), 'VCC3V3')
    wire(s, q['5'], (670, 680), (670, 590), (830, 590), (830, 680), q['11'])
    gnd(s, (750, 590))

    # ---- I2C
    heading(s, B0, B1, 530, 'I2C PORT X5', 'STEMMA QT / Qwiic, 3.3 V only')
    ic(s, 'X5', 890, 295, 950, 495, left={'2': 480, '3': 410, '4': 390, '1': 350, 'MP1': 330, 'MP2': 310})
    title_of(P['X5'], 890, 497, 'bl')
    q = P['X5'].pins
    rail(s, (620, 480), 'VCC3V3')
    wire(s, (620, 480), q['2'])
    for ref, x, n, net in (('R138', 620, '4', 'I2C-SCL'), ('R137', 700, '3', 'I2C-SDA')):
        res(s, ref, x, 480, 'v', first='VCC3V3')
        y = q[n].xy[1]
        wire(s, (x, 450), (x, y), q[n])
        name(s, (800, y), net)
    cap(s, 'C169', 780, 480, first='VCC3V3')
    gnd(s, (780, 450))
    for n in ('1', 'MP1', 'MP2'):
        wire(s, q[n], (840, q[n].xy[1]))
    wire(s, (840, 350), (840, 300))
    gnd(s, (840, 300))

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
    for ref, d, y in (('R83', '1', 700), ('R84', '2', 650)):
        lab(s, res(s, ref, 1150, y, first='LED' + d).pins['1'], 'LED' + d, 40)
        wire(s, (1180, y), (1280, y))
        name(s, (1195, y), 'N$LD%sA' % d)
        led(s, 'LD' + d, 1280, y, length=40)
        wire(s, (1320, y), (1360, y))
    wire(s, (1360, 700), (1360, 640))
    gnd(s, (1360, 640))

    # ---- analog inputs
    heading(s, C0, C1, 530, 'ANALOG INPUTS TO THE XADC', '0 to 3.3 V')
    analog(s, 480, ('R10', 'R11', 'R12', 'R13'), 'C36', '0', '15')
    analog(s, 330, ('R14', 'R15', 'R16', 'R17'), 'C37', '1', '16')
    para(s, C0, 145, C1, 205,
         '1. 0 to 3.3 V at X2 gives 0 to 0.99 V at the XADC, whose full scale is 1 V.\n'
         '2. Each input loads its source with 3.3 kohm. The filter corner is about 95 kHz.\n'
         '3. R13 and R17 match the source resistance of the P side.\n'
         '4. AIN15 is XADC channel VAUX4, AIN16 is VAUX12.')

    # ---- notes
    heading(s, B0, B1, 230, 'NOTES')
    para(s, B0, 130, B1, 225,
         '1. X2 is seen from the top of the board, Pmod end up. Pin 21 is opposite pin 1.\n'
         '2. X2 is four 1 x 10 strips, pitch 0.100 in (2.54 mm). Row to row: 0.900 in (22.86 mm).\n'
         '3. X1 and X4 sit in the gaps of X2: 0.500 in (12.70 mm) from pin 10 to 11 and from pin 30 to 31.\n'
         '4. J1 is seen from the top, board edge at the right. Its bypass capacitor is on the Pmod module.\n'
         '5. The signals of X2, J1 and X5 are 3.3 V and not 5 V tolerant. Their FPGA pins are on sheet 6.\n'
         '6. X2 pins 18, 19, 20, 22 (VU, 2.8 to 4.7 V) are supply outputs. Supply the board only through X1 or X4.\n'
         '7. RST# is the PROGRAM_B input of the FPGA: a low pulse starts the configuration again.\n'
         '8. VCC3V3 at X2, J1, X5: no fuse. USB alone, light FPGA design: about 100 mA in total (estimate).')

    # ---- licence
    heading(s, A0, B1, 100, 'LICENSE')
    logo(s, 'U$5', A0 + 13, 70)
    for i, n in enumerate(('U$2', 'U$3', 'U$4')):
        logo(s, n, B0 + 13 + 40 * i, 70)
    for x, y, t in ((75, 75, '\u00a9 2012 XESS Corp. (XuLA2, original design). Some rights reserved.'),
                    (75, 65, '\u00a9 2026 Christian Tambe (Zulu A7 changes). Some rights reserved.'),
                    (650, 80, 'Licensed under Creative Commons'), (650, 70, 'Attribution-ShareAlike 3.0 Unported.'),
                    (650, 60, 'See creativecommons.org/licenses/by-sa/3.0/')):
        s.text(x, y, t, 'ml', font=TEXT, color=INK)
    return s


if __name__ == '__main__':
    run(draw)
