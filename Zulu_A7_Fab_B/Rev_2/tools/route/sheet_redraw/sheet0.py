"""Sheet 1 of 7, zulu_a7_0: block diagram, index of the sheets, legend.

Graphics only: rectangles, lines, filled arrow heads and text.  No wire, net label, power symbol or No-ERC mark, also not in
the legend, so this sheet adds nothing to the netlist and nothing to the ERC report."""
from kit import bgr
from symbols import *

BIG = ('Arial', 14, 'b')                                  # names of the three large blocks
A, B, C, D = (35, 215), (365, 565), (785, 985), (1235, 1465)      # left and right edges of the four columns


def shape(s, *pts, color):
    """Filled polygon."""
    s._add(7, [('LineWidth', 1), ('Color', bgr(color)), ('AreaColor', bgr(color)), ('IsSolid', 'T'), ('LocationCount', len(pts))] +
           [(c + str(i), v) for i, p in enumerate(pts, 1) for c, v in zip('XY', p)])


def arrow(s, *pts, both=False, color=WIRE, name=None):
    """Line through the points with a head at its end (both: also at its start); the name stands on the line at its left end."""
    q = [tuple(map(float, p)) for p in pts]
    for i, j in ((-1, -2),) + (((0, 1),) if both else ()):
        (x, y), (u, v) = q[i], q[j]
        n = abs(x - u) + abs(y - v)
        ux, uy = (x - u) / n, (y - v) / n
        q[i] = x - 9 * ux, y - 9 * uy
        shape(s, (x, y), (q[i][0] - 3 * uy, q[i][1] + 3 * ux), (q[i][0] + 3 * uy, q[i][1] - 3 * ux), color=color)
    s.line(*q, color=color)
    if name:
        s.text(min(pts[0][0], pts[-1][0]) + 14, pts[0][1] + 2, name, 'bl', font=TEXT, color=color)


def dot(s, x, y, color=WIRE):
    """Small filled octagon: a branch of a line."""
    shape(s, *[(x + a, y + b) for a, b in ((2, 1), (1, 2), (-1, 2), (-2, 1), (-2, -1), (-1, -2), (1, -2), (2, -1))], color=color)


def box(s, x, y0, y1, name, *lines, font=HEAD):
    """Function block: bold name with the reference, then type and sheet, centred."""
    s.rect(x[0], y0, x[1], y1, color=INK, fill=BODY)
    xm, y = sum(x) / 2, (y0 + y1) / 2 + (font[1] + 2 + 12 * len(lines)) / 2
    s.text(xm, y, name, 'tc', font=font, color=INK)
    for i, t in enumerate(lines):
        s.text(xm, y - font[1] - 3 - 12 * i, t, 'tc', font=TEXT, color=INK)


def power(s):
    box(s, A, 812, 868, 'Battery connector X4', 'JST PH, 1-cell LiPo, sheet 2')
    box(s, B, 700, 880, 'Power supply U8', 'LTC3556, sheet 2', 'USB PowerPath and charger,', '1.8 V buck, 3.3 V buck-boost', font=BIG)
    box(s, C, 780, 820, 'Core supply U7', 'SC189A, sheet 2')
    arrow(s, (A[1], 840), (B[0], 840), both=True, color=POWER, name='VBATT')
    arrow(s, (A[1], 720), (B[0], 720), color=POWER, name='USB5V0')
    x0, x1 = 1070, 1190                                   # the rails and what they feed
    s.rect(x0, 700, D[1], 880, color=FRAME)
    s.text(x0 + 6, 870, 'Supply', 'ml', font=(*TEXT, 'b'), color=INK)
    s.text(x1 + 6, 870, 'Feeds', 'ml', font=(*TEXT, 'b'), color=INK)
    for y, net, start, rating, users in (
            (840, 'VU', B[1], 'system rail', ('U7, converters of U8, LD4, X2 pin 22',)),
            (800, 'VCC1V0', C[1], '1.0 V, 1.5 A', ('U1 core and block RAM, X2 pin 20',)),
            (760, 'VCC1V8', B[1], '1.8 V, 0.4 A', ('U1 auxiliary and XADC supply, X2 pin 19',)),
            (720, 'VCC3V3', B[1], '3.3 V, 1 A', ('U1 I/O banks, U2, U3, U4, U10, Q1, X3, X5, J1,', 'JP4, LD0, LD3, LD5, LD6, BTN, X2 pin 18'))):
        s.line((x0, y + 20), (D[1], y + 20), color=FRAME)
        arrow(s, (start, y), (x0, y), color=POWER)
        s.text(C[1] + 14, y + 2, net, 'bl', font=TEXT, color=POWER)
        s.text(x0 + 6, y, rating, 'ml', font=TEXT, color=INK)
        for i, t in enumerate(users):
            s.text(x1 + 6, y + 6 * (len(users) - 1) - 12 * i, t, 'ml', font=TEXT, color=INK)
    dot(s, 675, 840, color=POWER)
    arrow(s, (675, 840), (675, 800), (C[0], 800), color=POWER)


def signals(s):
    box(s, A, 590, 750, 'Micro-USB port X1', 'Molex 105017-0001, sheet 2')
    box(s, A, 414, 466, 'EEPROM U10', '93LC46B, sheet 5')
    box(s, A, 238, 290, '12 MHz oscillator Q1', 'ECS-3225SMV, sheet 5')
    box(s, B, 264, 662, 'USB bridge U2', 'FT2232HQ, sheet 5', 'channel A: JTAG, PROG#, DONE', 'channel B: UART', font=BIG)
    box(s, C, 238, 662, 'FPGA U1', 'XC7A35T-2CPG236I', 'sheets 6 and 7', font=BIG)
    a, b, c, d = A[1], B[0], B[1], C[0]
    arrow(s, (a, 620), (b, 620), both=True, name='USB_D_P, USB_D_N')
    arrow(s, (b, 451), (a, 451), name='EE-CS, EE-CLK')
    arrow(s, (a, 429), (b, 429), both=True, name='EE-DATA')
    arrow(s, (a, 277), (b, 277), name='CLK-12M-FT')
    arrow(s, (a, 251), (d, 251))
    s.text(c + 14, 253, 'CLK-12M-FPGA', 'bl', font=TEXT, color=WIRE)

    # ---- U2 and U1; the test holes lie on the side of U2
    for y, out, name in ((620, True, 'TCK, TMS, TDI'), (545, False, 'TDO'), (462, True, 'PROG#'), (440, False, 'DONE'),
                         (357, True, 'UART_FT_TXD, UART_FT_RTS#'), (335, False, 'UART_FT_RXD, UART_FT_CTS#')):
        arrow(s, *((c, y), (d, y))[::1 if out else -1], name=name)
    box(s, (595, 755), 564, 601, 'JTAG test holes JP3, JP4', 'no header fitted, sheet 5')
    s.line((675, 601), (675, 620), color=WIRE)
    dot(s, 675, 620)
    arrow(s, (675, 545), (675, 564))
    dot(s, 675, 545)

    # ---- right column: name, type and sheet, lines as (direction seen from U1, nets)
    y = 662
    for name, kind, lines in (
            ('40-pin header X2', 'four 1 x 10 strips, 2.54 mm pitch, sheet 3', (('<>', 'CHAN0 to CHAN28, CHAN-CLK'), ('<', 'RST#, ANALOG-IO0, ANALOG-IO1'))),
            ('Pmod port J1', 'port JA, 2 x 6, sheet 3', (('<>', 'JA1 to JA4, JA7 to JA10'),)),
            ('I2C port X5', 'STEMMA QT / Qwiic, sheet 3', (('<>', 'I2C-SDA, I2C-SCL'),)),
            ('LEDs LD0 to LD2, button BTN', '1 RGB and 2 green LEDs, sheet 3', (('>', 'LED0_R, LED0_G, LED0_B, LED1, LED2'), ('<', 'BTN'))),
            ('SPI flash U4', 'W25Q128JV, 16 MB, sheet 4', (('>', 'FPGA-CCLK, FLASH-CS#'), ('<>', 'FLASH-D00 to FLASH-D03'))),
            ('microSD socket X3', 'Molex 503398-1892, sheet 4', (('>', 'SD-CLK'), ('<>', 'SD-CMD, SD-DAT0 to SD-DAT3'))),
            ('SDRAM U3', 'AS4C32M16SB, 64 MB, sheet 4', (('>', 'SDRAM-CLK, CKE, SDRAM-CS#, RAS#, CAS#, WE#'),
                                                         ('>', 'A0 to A12, BS0, BS1, LDQM, UDQM'), ('<>', 'D0 to D15')))):
        n = len(lines)
        h = 4 + 22 * n if n > 1 else 36
        box(s, D, y - h, y, name, kind)
        for i, (way, nets) in enumerate(lines):
            z = y - h / 2 + 11 * (n - 1) - 22 * i
            arrow(s, *((C[1], z), (D[0], z))[::-1 if way == '<' else 1], both=way == '<>', name=nets)
        y -= h + 15


def index(s):
    heading(s, 35, 640, 190, 'SHEETS')
    table(s, 35, 178, (50, 190, 365), [('Sheet', 'Title', 'Contents')] + [(str(i), t, c) for i, (t, c) in enumerate(zip(SHEETS, (
        'functions, supplies and signals',
        'X1 USB port, X4 battery, U8 and U7 supplies, status LEDs LD3 and LD4',
        'X2 header, J1 Pmod, X5 STEMMA QT, LD0 to LD2, button BTN, analog inputs',
        'U4 flash, X3 microSD, U3 SDRAM',
        'U2 USB bridge, U10 EEPROM, JP3 and JP4 test holes, Q1 clock, LD5, LD6',
        'signal balls of U1 by function, configuration resistors, XADC supply',
        'supply and ground balls of U1, decoupling')), 1)], pitch=16)


def legend(s):
    heading(s, 700, 1465, 190, 'LEGEND')
    x, t = 725, 765
    s.line((x, 160), (x, 170), color=POWER)
    s.line((x - 5, 170), (x + 5, 170), color=POWER)
    s.text(x, 171, 'VCC3V3', 'bc', font=TEXT, color=POWER)
    s.text(t, 170, 'supply rail', 'ml', font=TEXT, color=INK)
    for y, net, text in ((144, 'GND', ('ground',)),
                         (102, 'GNDADC', ('analog ground of the XADC, joined to GND', 'through ferrite bead L6 (sheet 6)'))):
        s.line((x, y), (x, y - 10), color=POWER)
        for i in range(4):
            s.line((x - 10 + 3 * i, y - 10 - 3 * i), (x + 10 - 3 * i, y - 10 - 3 * i), color=POWER)
        s.text(x, y - 20, net, 'tc', font=TEXT, color=POWER)
        for i, q in enumerate(text):
            s.text(t, y - 15 + 6 * (len(text) - 1) - 12 * i, q, 'ml', font=TEXT, color=INK)
    x, t = 1060, 1115
    arrow(s, (x, 172), (x + 40, 172), color=POWER)
    s.text(t, 172, 'supply, in the direction of the power', 'ml', font=TEXT, color=INK)
    arrow(s, (x, 155), (x + 40, 155), both=True)
    s.text(t, 155, 'signals, in the direction of the data; two heads: both ways', 'ml', font=TEXT, color=INK)
    for q in (4, -4):
        s.line((x + 16, 138 - q), (x + 24, 138 + q), color='#FF0000', width=0)
    s.text(t, 138, 'pin left open on purpose', 'ml', font=TEXT, color=INK)
    s.text(x + 20, 121, 'NAME#', 'mc', font=TEXT, color=NET)
    s.text(t, 121, 'signal is active low', 'ml', font=TEXT, color=INK)
    s.text(700, 48, 'Nets with the same name are connected, also between sheets.', 'bl', font=TEXT, color=INK)


def draw(src):
    s = open_sheet(src, 0)
    heading(s, 35, 1465, 900, 'BLOCK DIAGRAM', 'supplies maroon, signals blue')
    power(s)
    signals(s)
    index(s)
    legend(s)
    return s


if __name__ == '__main__':
    run(draw)
