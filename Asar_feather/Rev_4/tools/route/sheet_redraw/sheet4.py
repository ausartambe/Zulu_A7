"""Sheet 5 of 7, asar_a7_4: USB bridge, JTAG and clock.  U2 in the middle, its supplies on top, what feeds it at the left,
the JTAG chain, the UART and the status lines to the FPGA at the right.  Started from Fab B Rev 7 sheet4.py; Asar differs in
U2 pins 43 (UART_FT_DTR#) and 60 (FT-PWREN#), which go to the FPGA, and in JP3/JP4, which are bottom-side SMD pads."""
from symbols import *

LEFT, NAMES = 35, 370                                     # left edge of the headings; net names at the left of U2


def in_line(s, name, x, y):
    """Element of an array in a row of signals, 70 long: reference and value on one line above it, pin numbers beside them."""
    p = res(s, name, x, y, first=min(s.parts[name].pins, key=int), length=70, numbers=True)
    p.pin_text(number_gap=14)
    p.designator.place(x + 34, y + 5, 'br')
    p.value.place(x + 37, y + 5, 'bl')
    return p


def pads(s, name, x, y, side):
    """Column of three round SMD test pads, drawn as seen from the top of the board: pin 3 at the top, pin 1 at the bottom.
    (x, y) = hot spot of pin 1; side 'l' = pins and net names at the left, 'r' = at the right.  Returns the part."""
    p = s.parts[name]
    if side == 'l':
        x0 = x + 30
        marks = [('circle', x0 + 15, y + 20 * i, 5, PAPER) for i in range(3)]
        ic(s, name, x0, y - 10, x0 + 30, y + 50, left={i + 1: y + 20 * i for i in range(3)}, names=False, extra=marks)
    else:
        x0 = x - 60
        marks = [('circle', x0 + 15, y + 20 * i, 5, PAPER) for i in range(3)]
        ic(s, name, x0, y - 10, x0 + 30, y + 50, right={i + 1: y + 20 * i for i in range(3)}, names=False, extra=marks)
    return p


def draw(src):
    s = open_sheet(src, 4)
    P = s.parts

    # ---- U2, pins ordered by function; the open pins stand in groups of pitch 10
    used = {16: 770, 17: 740, 18: 710, 19: 680, 21: 650, 22: 620,
            38: 440, 39: 420, 40: 400, 41: 380, 43: 360, 60: 340, 54: 240, 55: 230}
    free = {23: 590, 24: 580, 26: 560, 27: 550, 28: 540, 29: 530, 30: 520, 32: 510, 33: 500, 34: 490,
            44: 320, 45: 310, 46: 300, 48: 280, 52: 270, 53: 260, 57: 210, 58: 200, 59: 190, 36: 170}
    ground = {n: 540 + 20 * i for i, n in enumerate((13, 10, 1, 5, 11, 15, 25, 35, 47, 51, 'EP'))}
    right = dict(sorted({**used, **free}.items(), key=lambda q: -q[1]))
    P['U2'].pin_type({3: 'out', 36: 'out', 60: 'out', 62: 'out'})
    ic(s, 'U2', 500, 130, 780, 800,
       left={4: 770, 9: 700, 7: 600, 8: 580, 14: 540, 6: 500, 63: 330, 62: 310, 61: 290, 3: 180, 2: 160}, right=right,
       top={49: 550, 12: 570, 37: 590, 64: 610, 50: 650, 20: 670, 31: 690, 42: 710, 56: 730}, bottom=ground,
       extra=[('text', 640, 464, 'USB 2.0 Hi-Speed bridge', 'tc', 0, TEXT), ('text', 640, 452, 'channel A: JTAG', 'tc', 0, TEXT),
              ('text', 640, 440, 'channel B: UART', 'tc', 0, TEXT)])
    title_of(P['U2'], 640, 470, 'bc', font=('Arial', 14))
    U = P['U2'].pins
    for n in (3, *free):
        s.noerc(U[str(n)])
    wire(s, U['13'], (540, 90), (740, 90), U['EP'])
    for n in list(ground)[1:-1]:
        wire(s, U[str(n)], (ground[n], 90))
    gnd(s, (740, 90))

    # ---- 1.8 V core supply
    heading(s, LEFT, 610, 900, 'CORE SUPPLY 1.8 V', 'regulator inside U2')
    caps = ('C152', 290), ('C153', 340), ('C154', 390), ('C139', 440)
    wire(s, (290, 870), (610, 870))
    for n in ('49', '12', '37', '64'):
        wire(s, U[n], (U[n].xy[0], 870))
    name(s, (480, 870), 'FT-VCORE')
    for ref, x in caps:
        cap(s, ref, x, 870, first='FT-VCORE')
    wire(s, (290, 840), (440, 840))
    gnd(s, (290, 840))

    # ---- 3.3 V input of the core regulator and of the I/O banks
    heading(s, 650, 1060, 900, 'I/O SUPPLY 3.3 V', 'and input of the 1.8 V regulator')
    caps = ('C134', 820), ('C135', 870), ('C136', 920), ('C137', 970), ('C138', 1020)
    wire(s, (650, 870), (1020, 870))
    for n in ('50', '20', '31', '42', '56'):
        wire(s, U[n], (U[n].xy[0], 870))
    rail(s, (650, 870), 'VCC3V3')
    for ref, x in caps:
        cap(s, ref, x, 870, first='VCC3V3')
    wire(s, (820, 840), (1020, 840))
    gnd(s, (820, 840))

    # ---- filters
    heading(s, LEFT, 470, 800, 'PHY AND PLL SUPPLY')
    rail(s, (80, 770), 'VCC3V3')
    wire(s, (80, 770), (80, 700), (140, 700))
    wire(s, (80, 770), (140, 770))
    for bead, c, net, y in (('L4', 'C40', 'FT-VPHY', 770), ('L5', 'C41', 'FT-VPLL', 700)):
        ind(s, bead, 140, y, first='VCC3V3')
        wire(s, (180, y), (470, y))
        name(s, (NAMES, y), net)
        cap(s, c, 270, y, first=net)
        gnd(s, (270, y - 30))

    # ---- USB pair, reset, reference
    heading(s, LEFT, 470, 630, 'USB, RESET AND REFERENCE')
    lab(s, U['7'], 'USB_D_N', 100)
    lab(s, U['8'], 'USB_D_P', 100)
    s.text(360, 590, 'from X1, sheet 2', 'mr', font=TEXT, color=INK)
    rail(s, (200, 540), 'VCC3V3')
    gnd(s, (200, 500))
    for r, n, net, end in (('R19', '14', 'FT-RESETN', 'VCC3V3'), ('R18', '6', 'FT-REF', 'GND')):
        y = U[n].xy[1]
        wire(s, (200, y), (240, y))
        res(s, r, 240, y, first=end)
        wire(s, (270, y), U[n])
        name(s, (NAMES, y), net)

    # ---- EEPROM
    heading(s, LEFT, 470, 445, 'EEPROM U10', 'USB settings of U2')
    P['U10'].pin_type({1: 'in', 2: 'in', 3: 'in', 4: 'out', 6: 'passive', 7: 'passive'})
    ic(s, 'U10', 150, 255, 220, 345, left={8: 330, 7: 310, 6: 290, 5: 270}, right={1: 330, 2: 310, 3: 290, 4: 270})
    title_of(P['U10'], 150, 347, 'bl')
    kind = next(t for t in P['U10'].texts if t.name == '93LC46B')      # the part prints its type twice; this one completes the heading
    kind.place(108, 447, 'bl', font=HEAD, color=INK)
    M = P['U10'].pins
    s.noerc(M['6'])
    s.noerc(M['7'])
    rail(s, (80, 330), 'VCC3V3')
    cap(s, 'C133', 80, 330, first='VCC3V3', side='l')
    wire(s, (80, 330), M['8'])
    wire(s, (80, 300), (80, 270))
    wire(s, (80, 270), M['5'])
    gnd(s, (80, 270))
    for n, u, net in (('1', '63', 'EE-CS'), ('2', '62', 'EE-CLK'), ('3', '61', 'EE-DATA')):
        wire(s, M[n], U[u])
        name(s, (NAMES, M[n].xy[1]), net)
    wire(s, M['4'], (340, 270))
    name(s, (255, 270), 'EE-DATA-DO')
    res(s, 'R101', 340, 270, first='EE-DATA-DO')
    wire(s, (370, 270), (440, 270), (440, 290))
    wire(s, (250, 410), (390, 410))
    rail(s, (250, 410), 'VCC3V3')
    for r, x, net, w in (('R98', 250, 'EE-CS', 50), ('R96', 320, 'EE-CLK', 50), ('R97', 390, 'EE-DATA-DO', 80)):
        res(s, r, x, 410, 'v', first='VCC3V3')
        wire(s, (x, 380), (x, 370), (x + w, 370))
        name(s, (x + 5, 370), net)

    # ---- clock
    heading(s, LEFT, 470, 215, '12 MHz CLOCK', 'for U2 and the FPGA, sheet 6')
    ic(s, 'Q1', 160, 105, 220, 175, left={4: 160, 1: 140, 2: 120}, right={3: 160}, names=False,
       extra=[('text', 163, 160, 'VDD', 'ml', 0, PIN), ('text', 163, 140, 'OE', 'ml', 0, PIN), ('text', 163, 120, 'GND', 'ml', 0, PIN),
              ('text', 217, 160, 'OUT', 'mr', 0, PIN)])
    title_of(P['Q1'], 160, 177, 'bl')
    Q = P['Q1'].pins
    rail(s, (80, 160), 'VCC3V3')
    cap(s, 'C38', 80, 160, first='VCC3V3', side='l')
    wire(s, (80, 160), Q['4'])
    wire(s, Q['1'], (110, 140), (110, 160))
    wire(s, (80, 130), (80, 120))
    wire(s, (80, 120), Q['2'])
    gnd(s, (80, 120))
    wire(s, Q['3'], (360, 160))
    name(s, (255, 160), 'CLK-12M-SHARED')
    wire(s, (350, 160), (350, 120), (360, 120))
    res(s, 'R24', 360, 160, first='CLK-12M-SHARED')
    wire(s, (390, 160), U['2'])
    name(s, (395, 160), 'CLK-12M-FT')
    res(s, 'R25', 360, 120, first='CLK-12M-SHARED')
    wire(s, (390, 120), (470, 120))
    name(s, (395, 120), 'CLK-12M-FPGA')

    # ---- pull-ups on the U2 side of R4, and of FPGA-INIT#
    heading(s, 1100, 1465, 900, 'PULL-UPS')
    pull = ('R99', 'PROG#', 50), ('R90', 'TDI', 50), ('R91', 'TDO', 50), ('R92', 'TMS', 50), ('R1A', 'FPGA-INIT#', 70)
    wire(s, (1110, 870), (1390, 870))
    rail(s, (1110, 870), 'VCC3V3')
    for i, (r, net, w) in enumerate(pull):
        x = 1110 + 70 * i
        res(s, r, x, 870, 'v', first='VCC3V3', length=40, numbers=r == 'R1A').pin_text(number_gap=2.5)
        wire(s, (x, 830), (x, 820), (x + w, 820))
        name(s, (x + 5, 820), net)

    # ---- JTAG and configuration, U2 to FPGA
    heading(s, 840, 1465, 800, 'JTAG AND CONFIGURATION', 'R4: 100 ohm in series between U2 and the FPGA, sheet 6')
    chain = (('R4F', '16', 'TCK', 'FPGA-TCK'), ('R4C', '17', 'TDI', 'FPGA-TDI'), ('R4D', '18', 'TDO', 'FPGA-TDO'), ('R4E', '19', 'TMS', 'FPGA-TMS'),
             ('R4A', '21', 'PROG#', 'RST#'), ('R4B', '22', 'DONE', 'FPGA-DONE'))
    for r, n, near, far in chain:
        y = U[n].xy[1]
        wire(s, U[n], (920, y))
        name(s, (815, y), near)
        in_line(s, r, 920, y)
        wire(s, (990, y), ({'R4F': 1140, 'R4A': 1230, 'R4B': 1340}.get(r, 1090), y))
        name(s, (1005, y), far)
    res(s, 'R5', 1140, 770, 'v', first='FPGA-TCK')
    gnd(s, (1140, 740))
    wire(s, (1230, 650), (1230, 690))
    res(s, 'R1B', 1230, 690, 'V', first='RST#', length=50, numbers=True).pin_text(number_gap=2.5)
    wire(s, (1230, 740), (1340, 740))
    rail(s, (1230, 740), 'VCC3V3')
    res(s, 'R4H', 1340, 740, 'v', first='VCC3V3', length=50, numbers=True).pin_text(number_gap=2.5)
    wire(s, (1340, 690), (1340, 670))
    wire(s, (1340, 680), (1400, 680))
    name(s, (1345, 680), 'DONE-PU')
    res(s, 'R4G', 1340, 670, 'v', first='DONE-PU', length=50, numbers=True).pin_text(number_gap=2.5)
    wire(s, (880, 620), (880, 570), (930, 570))
    res(s, 'R135', 930, 570, first='DONE')
    wire(s, (960, 570), (980, 570))
    led(s, 'LD5', 980, 570)
    wire(s, (1010, 570), (1040, 570))
    gnd(s, (1040, 570))
    s.text(1070, 570, 'LD5 on: the FPGA is configured', 'ml', font=TEXT, color=INK)

    # ---- UART and status
    heading(s, 840, 1150, 490, 'UART AND STATUS', 'to the FPGA, sheet 6')
    for n, net, x in (('38', 'UART_FT_TXD', 910), ('39', 'UART_FT_RXD', 980), ('40', 'UART_FT_RTS#', 910), ('41', 'UART_FT_CTS#', 1060),
                      ('43', 'UART_FT_DTR#', 910), ('60', 'FT-PWREN#', 910)):
        wire(s, U[n], (x, U[n].xy[1]))
        name(s, (815, U[n].xy[1]), net)
    res(s, 'R94', 980, 420, 'V', first='UART_FT_RXD')
    wire(s, (1060, 380), (1060, 420))
    res(s, 'R93', 1060, 420, 'V', first='UART_FT_CTS#')
    wire(s, (980, 450), (1060, 450))
    rail(s, (980, 450), 'VCC3V3')
    y = U['54'].xy[1]
    wire(s, U['54'], (930, y))
    wire(s, U['55'], (900, U['55'].xy[1]), (900, y))
    name(s, (815, y), 'FT-RXTX-LED')
    led(s, 'LD6', 930, y, first='K')
    wire(s, (960, y), (980, y))
    res(s, 'R136', 980, y, first=next(p for p in ('1', '2') if s.before['R136', p] is None))
    wire(s, (1010, y), (1040, y))
    rail(s, (1040, y), 'VCC3V3')
    s.text(1070, y, 'LD6 on: UART traffic', 'ml', font=TEXT, color=INK)

    # ---- test pads, drawn as the block looks from the top of the board
    heading(s, 1180, 1465, 490, 'JTAG TEST PADS', 'no part fitted')
    j3 = pads(s, 'JP3', 1270, 390, 'l')
    j4 = pads(s, 'JP4', 1400, 390, 'r')
    for p in (j3, j4):
        for i in range(3):
            lab(s, p.pins[str(i + 1)], s.before[p.ref, str(i + 1)], 50)
    j3.designator.place(1315, 452, 'bc', font=(*TEXT, 'b'), color=INK)
    j4.designator.place(1355, 452, 'bc', font=(*TEXT, 'b'), color=INK)
    # one value per part, each on its own line and on its own side: JP3's ends under JP3, JP4's starts under JP4
    j3.value.place(1330, 376, 'tr', font=TEXT, color=INK)
    j4.value.place(1340, 363, 'tl', font=TEXT, color=INK)
    para(s, 1180, 270, 1465, 340, 'Six round 1.0 mm pads on the bottom under U2,\n1.27 mm pitch, for pogo pins or flying leads.\n'
         'Drawn as seen from the top, USB end at the left.\nDo not drive the pads while U2 uses JTAG.')

    # ---- notes
    heading(s, 840, 1465, 195, 'NOTES')
    para(s, 840, 110, 1465, 190,
         '1. UART names are seen from U2: TXD, RTS# and DTR# go to the FPGA, RXD and CTS# come from the FPGA.\n'
         '2. FT-PWREN# is low once the USB host has configured U2, and high in USB suspend. The FPGA can read it.\n'
         '3. RST# is PROGRAM_B of the FPGA, also on X2 pin 1 and the RESET button, sheet 3. Low clears the FPGA; released, it loads again from the flash.\n'
         '4. R4G and R4H in series are the 200 ohm pull-up of FPGA-DONE. Through R4B and R135 they feed LD5, about 1.5 mA.\n'
         '5. LD6 works while channel B is a UART. U2 starts that way when the EEPROM U10 is blank.\n'
         '6. With openFPGALoader use the cable type ft2232. The type digilent drives DONE high.')
    return s


if __name__ == '__main__':
    run(draw)
