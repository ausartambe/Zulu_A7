"""Sheet 1 of 7, asar_a7_0: block diagram, index of the sheets, notes, legend.

Graphics only: rectangles, lines, filled arrow heads and text.  No wire, net label, power symbol or No-ERC mark, also not in
the legend, so this sheet adds nothing to the netlist and nothing to the ERC report.  The functions and nets are those of the
Asar sheets 2 to 7 (netlist of git HEAD ab95b3f); every text is measured and must fit its box or its arrow."""
from kit import Font, bgr, layout
from symbols import *

BIG = ('Arial', 14, 'b')                                  # names of the three large blocks
A, B, C, D = (35, 215), (365, 565), (785, 985), (1235, 1465)      # left and right edges of the four columns
MID = 675                                                 # middle of the gap between U2 and U1
LOW = 289                                                 # lower edge of the signal blocks
BOTTOM = 255                                              # rule of the headings of the lowest row


def width(s, text, font):
    return layout(text, Font(*font, *[''] * (3 - len(font))), 0, 0, px=s.px()).width


def fits(s, text, font, room, what):
    if width(s, text, font) > room:
        raise KitError('%s: %r is %.0f units wide, room %.0f' % (what, text, width(s, text, font), room))


def shape(s, *pts, color):
    """Filled polygon."""
    s._add(7, [('LineWidth', 1), ('Color', bgr(color)), ('AreaColor', bgr(color)), ('IsSolid', 'T'), ('LocationCount', len(pts))] +
           [(c + str(i), v) for i, p in enumerate(pts, 1) for c, v in zip('XY', p)])


def arrow(s, *pts, both=False, color=WIRE, name=None, at=None):
    """Line through the points with a head at its end (both: also at its start); the name stands on the first segment,
    14 units from its left end, or from x = at."""
    q = [tuple(map(float, p)) for p in pts]
    for i, j in ((-1, -2),) + (((0, 1),) if both else ()):
        (x, y), (u, v) = q[i], q[j]
        n = abs(x - u) + abs(y - v)
        ux, uy = (x - u) / n, (y - v) / n
        q[i] = x - 9 * ux, y - 9 * uy
        shape(s, (x, y), (q[i][0] - 3 * uy, q[i][1] + 3 * ux), (q[i][0] + 3 * uy, q[i][1] - 3 * ux), color=color)
    s.line(*q, color=color)
    if name:
        (x0, y0), (x1, y1) = pts[0], pts[1]
        if y0 != y1:
            raise KitError('name %r on a vertical segment' % name)
        x = (min(x0, x1) if at is None else at) + 14
        fits(s, name, TEXT, max(x0, x1) - x - 12, 'arrow')
        s.text(x, y0 + 2, name, 'bl', font=TEXT, color=color)


def dot(s, x, y, color=WIRE):
    """Small filled octagon: a branch of a line."""
    shape(s, *[(x + a, y + b) for a, b in ((2, 1), (1, 2), (-1, 2), (-2, 1), (-2, -1), (-1, -2), (1, -2), (2, -1))], color=color)


def box(s, x, y0, y1, name, *lines, font=HEAD):
    """Function block: bold name with the reference, then type and sheet, centred."""
    s.rect(x[0], y0, x[1], y1, color=INK, fill=BODY)
    xm, y = sum(x) / 2, (y0 + y1) / 2 + (font[1] + 2 + 12 * len(lines)) / 2
    if 2 * (y - (y0 + y1) / 2) > y1 - y0 - 6:
        raise KitError('box %r is too low for its text' % name)
    fits(s, name, font, x[1] - x[0] - 10, 'box')
    s.text(xm, y, name, 'tc', font=font, color=INK)
    for i, t in enumerate(lines):
        fits(s, t, TEXT, x[1] - x[0] - 10, 'box')
        s.text(xm, y - font[1] - 3 - 12 * i, t, 'tc', font=TEXT, color=INK)


def power(s):
    """X1 and X4 into U8; U8 gives VU, VCC1V8 and VCC3V3, U7 makes VCC1V0 from VU; EN from the Feather header enables both."""
    box(s, A, 812, 868, 'Battery connector X4', 'JST PH, 1-cell LiPo, sheet 2')
    box(s, B, 700, 880, 'Power supply U8', 'LTC3556, sheet 2', 'USB PowerPath and charger,', '1.8 V buck, 3.3 V buck-boost,',
        'LD3 rails good, LD4 charging', font=BIG)
    box(s, C, 700, 740, 'Core supply U7', 'SC189A, sheet 2')
    arrow(s, (A[1], 840), (B[0], 840), both=True, color=POWER, name='VBATT, X2 pin 17')
    arrow(s, (A[1], 720), (B[0], 720), color=POWER, name='USB5V0, X2 pin 19')
    arrow(s, (B[1], 720), (C[0], 720), color=POWER, name='VU')
    x0, x1 = 1070, 1190                                   # the rails and what they feed
    s.rect(x0, 700, D[1], 880, color=FRAME)
    s.text(x0 + 6, 870, 'Supply', 'ml', font=(*TEXT, 'b'), color=INK)
    s.text(x1 + 6, 870, 'Feeds', 'ml', font=(*TEXT, 'b'), color=INK)
    # rows VU, VCC1V8, VCC3V3, VCC1V0 from the top, so that no line crosses (U7 sits lower); each rating gives the start order
    for y, net, start, rating, users in (
            (840, 'VU', B[1], ('system rail',), ('U7, converters of U8, LD4, EN pull-up R26',)),
            (800, 'VCC1V8', B[1], ('1.8 V, 0.4 A', 'starts 2nd'), ('U1 auxiliary, VCCBATT and XADC supply',)),
            (760, 'VCC3V3', B[1], ('3.3 V, 1 A', 'starts 3rd'), ('U1 I/O banks, U2, U3, U4, U10, Q1, X3, X5,', 'JP4, LD0, LD3, LD5, LD6, BTN, X2 pin 2')),
            (720, 'VCC1V0', C[1], ('1.0 V, 1.5 A', 'starts 1st'), ('U1 core and block RAM',))):
        s.line((x0, y + 20), (D[1], y + 20), color=FRAME)
        arrow(s, (start, y), (x0, y), color=POWER, name=net, at=C[1])
        for i, t in enumerate(rating):
            fits(s, t, TEXT, x1 - x0 - 8, 'table')
            s.text(x0 + 6, y + 6 * (len(rating) - 1) - 12 * i, t, 'ml', font=TEXT, color=INK)
        for i, t in enumerate(users):
            fits(s, t, TEXT, D[1] - x1 - 10, 'table')
            s.text(x1 + 6, y + 6 * (len(users) - 1) - 12 * i, t, 'ml', font=TEXT, color=INK)

    # ---- EN: Feather header pin 18 to U8 (ENALL) and U7 (EN), under the supply blocks
    y, xe, xu = 676, 1350, sum(C) / 2
    s.line((xe, 662), (xe, y), (xu, y), color=WIRE)
    arrow(s, (xu, y), (sum(B) / 2, y), (sum(B) / 2, 700), color=WIRE)
    arrow(s, (xu, y), (xu, 700), color=WIRE)
    dot(s, xu, y)
    name = 'EN, X2 pin 18, pulled up to VU by R26 100k'   # right of U7, under the table
    fits(s, name, TEXT, xe - C[1] - 24, 'EN')
    s.text(C[1] + 14, y + 2, name, 'bl', font=TEXT, color=WIRE)


def signals(s):
    a, b, c, d = A[1], B[0], B[1], C[0]

    # ---- left column; the micro-USB port also feeds the power supply above
    box(s, A, 590, 750, 'Micro-USB port X1', 'Amphenol 10118193-0001LF,', 'sheet 2')
    q = 52                                                # height of the three small blocks
    gap = (590 - LOW - 3 * q) / 3
    tops = [590 - gap - i * (q + gap) for i in range(3)]
    box(s, A, tops[0] - q, tops[0], 'EEPROM U10', '93LC46B, sheet 5')
    box(s, A, tops[1] - q, tops[1], 'UART LED LD6', 'yellow, RX and TX, sheet 5')
    box(s, A, LOW, LOW + q, '12 MHz oscillator Q1', 'ECS-3225SMV, sheet 5')
    u2 = LOW + 28                                         # lower edge of U2: the FPGA clock passes under it
    box(s, B, u2, 662, 'USB bridge U2', 'FT2232HQ, sheet 5', 'channel A: JTAG, PROG#, DONE', 'channel B: UART, LED LD6', font=BIG)
    box(s, C, LOW, 662, 'FPGA U1', 'XC7A35T-2CPG236I', 'sheets 6 and 7', font=BIG)
    arrow(s, (a, 620), (b, 620), both=True, name='USB_D_P, USB_D_N')
    e = tops[0] - q / 2
    arrow(s, (b, e + 11), (a, e + 11), name='EE-CS, EE-CLK')
    arrow(s, (a, e - 11), (b, e - 11), both=True, name='EE-DATA')
    arrow(s, (b, tops[1] - q / 2), (a, tops[1] - q / 2), name='FT-RXTX-LED')
    arrow(s, (a, LOW + 39), (b, LOW + 39), name='CLK-12M-FT')
    arrow(s, (a, LOW + 13), (d, LOW + 13))
    fits(s, 'CLK-12M-FPGA', TEXT, d - c - 26, 'arrow')
    s.text(c + 14, LOW + 15, 'CLK-12M-FPGA', 'bl', font=TEXT, color=WIRE)

    # ---- U2 and U1; the JTAG test pads and the DONE LED hang on their lines
    rows = ((620, True, 'TCK, TMS, TDI'), (545, False, 'TDO'), (500, True, 'PROG# to RST#'), (478, False, 'DONE'),
            (395, True, 'UART_FT_TXD, UART_FT_RTS#'), (373, True, 'UART_FT_DTR#'), (351, False, 'UART_FT_RXD, UART_FT_CTS#'),
            (329, True, 'FT-PWREN#'))
    for y, out, name in rows:
        arrow(s, *((c, y), (d, y))[::1 if out else -1], name=name)
    box(s, (595, 755), 564, 601, 'JTAG test pads JP3, JP4', 'SMD pads, no header, sheet 5')
    arrow(s, (MID, 620), (MID, 601))                       # the pads see TCK, TMS, TDI from above and TDO from below
    dot(s, MID, 620)
    arrow(s, (MID, 545), (MID, 564))
    dot(s, MID, 545)
    box(s, (595, 755), 420, 457, 'DONE LED LD5', 'blue, sheet 5')
    arrow(s, (MID, 478), (MID, 457))
    dot(s, MID, 478)

    # ---- right column: name, type and sheet, lines as (direction seen from U1, nets)
    y = 662
    for name, kind, lines in (
            ('Feather header X2', '1 x 16 + 1 x 12 pins, 0.1 in, sheet 3',
             (('<>', 'CHAN0 to CHAN8, CHAN14 to CHAN22, CHAN-CLK'), ('<', 'RST#, ANALOG-IO0, ANALOG-IO1 (XADC)'))),
            ('STEMMA QT port X5', 'I2C, Qwiic, sheet 3', (('<>', 'CHAN21 SCL, CHAN22 SDA (X2 pins 27, 28)'),)),
            ('LEDs and buttons', 'LD0 to LD2, BTN, RESET, sheet 3', (('>', 'LED0_R, LED0_G, LED0_B, LED1, LED2'), ('<', 'BTN, RST# (RESET button)'))),
            ('SPI flash U4', 'W25Q128JV, 16 MB, sheet 4', (('>', 'FPGA-CCLK, FLASH-CS#'), ('<>', 'FLASH-D00 to FLASH-D03'))),
            ('microSD socket X3', 'Molex 503398-1892, push-push, sheet 4', (('>', 'SD-CLK'), ('<>', 'SD-CMD, SD-DAT0 to SD-DAT3'))),
            ('SDRAM U3', 'AS4C32M16SB-7BIN, 64 MB, sheet 4', (('>', 'SDRAM-CLK, CKE, SDRAM-CS#, RAS#, CAS#, WE#'),
                                                              ('>', 'A0 to A12, BS0, BS1, LDQM, UDQM'), ('<>', 'D0 to D15, 22 ohm series R119 to R134')))):
        n = len(lines)
        h = 4 + 22 * n if n > 1 else 36
        box(s, D, y - h, y, name, kind)
        for i, (way, nets) in enumerate(lines):
            z = y - h / 2 + 11 * (n - 1) - 22 * i
            arrow(s, *((C[1], z), (D[0], z))[::-1 if way == '<' else 1], both=way == '<>', name=nets)
        y -= h + 15
    if y + 15 != LOW:
        raise KitError('right column ends at %g, not %g' % (y + 15, LOW))


def index(s):
    heading(s, 35, 640, BOTTOM, 'SHEETS')
    rows = [('Sheet', 'Title', 'Contents')] + [(str(i), t, c) for i, (t, c) in enumerate(zip(SHEETS, (
        'functions, supplies and signals',
        'X1 USB port, X4 battery, U8 and U7 supplies, status LEDs LD3 and LD4',
        'X2 Feather header, X5 STEMMA QT, LD0 to LD2, BTN, RESET, analog inputs',
        'U4 flash, X3 microSD, U3 SDRAM with series resistors R119 to R134',
        'U2 USB bridge, U10 EEPROM, JP3 and JP4 test pads, Q1 clock, LD5, LD6',
        'signal balls of U1 by function, configuration resistors, XADC supply',
        'supply and ground balls of U1, decoupling')), 1)]
    widths = (50, 190, 365)
    for row in rows:
        for w, t in zip(widths, row):
            fits(s, t, (*TEXT, 'b') if row is rows[0] else TEXT, w - 8, 'sheets table')
    return table(s, 35, BOTTOM - 12, widths, rows, pitch=15)


def notes(s, top):
    heading(s, 35, 640, top, 'NOTES')
    para(s, 35, 30, 640, top - 6,
         '1. U1 loads its design at power-up from the SPI flash U4 on its master-SPI configuration pins (M2 M1 M0 = 0 0 1): '
         'CCLK C11, FCS_B K19, D00 to D03 on D18, D19, G18, F18.\n'
         '2. The microSD socket X3 runs the native 4-bit SD bus, not SPI, on six balls of bank 14 apart from the configuration '
         'pins: CLK V17, CMD V16, DAT0 to DAT3 on W18, H19, P17, W16.\n'
         '3. Pulling the Feather EN pin (X2 pin 18) low turns off VCC1V0, VCC1V8 and VCC3V3 (U7 and the converters of U8); '
         'VU and the charger stay on.')


def legend(s):
    heading(s, 680, 1465, BOTTOM, 'LEGEND')
    x, t = 705, 745
    y = BOTTOM - 25
    s.line((x, y - 10), (x, y), color=POWER)
    s.line((x - 5, y), (x + 5, y), color=POWER)
    s.text(x, y + 1, 'VCC3V3', 'bc', font=TEXT, color=POWER)
    s.text(t, y - 5, 'supply rail', 'ml', font=TEXT, color=INK)
    for y, net, text in ((BOTTOM - 55, 'GND', ('ground',)),
                         (BOTTOM - 100, 'GNDADC', ('analog ground of the XADC, joined to GND', 'through ferrite bead L6 (sheet 6)'))):
        s.line((x, y), (x, y - 10), color=POWER)
        for i in range(4):
            s.line((x - 10 + 3 * i, y - 10 - 3 * i), (x + 10 - 3 * i, y - 10 - 3 * i), color=POWER)
        s.text(x, y - 20, net, 'tc', font=TEXT, color=POWER)
        for i, q in enumerate(text):
            s.text(t, y - 15 + 6 * (len(text) - 1) - 12 * i, q, 'ml', font=TEXT, color=INK)
    x, t = 1060, 1115
    y = BOTTOM - 22
    arrow(s, (x, y), (x + 40, y), color=POWER)
    s.text(t, y, 'supply, in the direction of the power', 'ml', font=TEXT, color=INK)
    arrow(s, (x, y - 18), (x + 40, y - 18), both=True)
    s.text(t, y - 18, 'signals, in the direction of the data; two heads: both ways', 'ml', font=TEXT, color=INK)
    for q in (4, -4):
        s.line((x + 16, y - 36 - q), (x + 24, y - 36 + q), color='#FF0000', width=0)
    s.text(t, y - 36, 'pin left open on purpose', 'ml', font=TEXT, color=INK)
    s.text(x + 20, y - 54, 'NAME#', 'mc', font=TEXT, color=NET)
    s.text(t, y - 54, 'signal is active low', 'ml', font=TEXT, color=INK)
    s.text(700, 110, 'Nets with the same name are connected, also between sheets.', 'ml', font=TEXT, color=INK)


def draw(src):
    s = open_sheet(src, 0)
    heading(s, 35, 1465, 900, 'BLOCK DIAGRAM', 'supplies maroon, signals blue')
    power(s)
    signals(s)
    low = index(s)
    notes(s, low - 26)
    legend(s)
    return s


if __name__ == '__main__':
    run(draw)
