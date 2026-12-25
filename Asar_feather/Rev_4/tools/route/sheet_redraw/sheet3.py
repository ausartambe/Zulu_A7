"""Sheet 4 of 7, asar_a7_3: memory.  Boot flash and microSD card at the left, SDRAM at the right, notes below.

U3 is the 54-ball FBGA: one gate per ball, the pin number is the ball and the function is the gate text (GATE), so the
SDRAM is laid out by function and the balls are looked up.  U4 and X3 are the same parts as on Fab B.
"""
from symbols import *

BIG = ('Arial', 14)


def draw(src):
    s = open_sheet(src, 3)
    P = s.parts

    # ---- helpers for the parts of this sheet
    def body(ref, x0, y0, x1, y1, tx, ty, just, font=TEXT):
        """U3 and U4 are stored as one gate for the texts and one gate per pin: body, reference and type."""
        s.rect(x0, y0, x1, y1, color=INK, fill=BODY)
        p = P[ref + 'A']
        p.at(x0, y0)
        p.value.place(tx, ty, just, font=font, color=INK)
        next(t for t in p.texts if t.name == 'PART').place(tx, ty + font[1], just, font=(*font, 'b'), color=INK)

    def ball(ref, fn):
        """Pin number of the one-pin gate of ref whose printed gate text is fn."""
        hit = [q for q in P.values() if q.ref == ref and q.pins and q.value is not None and q.value.text == fn]
        if len(hit) != 1:
            raise KitError('%s: %d gates called %s' % (ref, len(hit), fn))
        return next(iter(hit[0].pins))

    def pins(ref, d, x, y, fns, step=0, kind=None):
        """Gates of one pin each, in a row or a column, given by function; the gate text stands inside the body."""
        for i, fn in enumerate(fns):
            n = ball(ref, fn)
            p = next(q for q in P.values() if q.ref == ref and n in q.pins)
            if kind:
                p.pin_type({n: kind})
            a, b = (x, y - i * step) if d in (E, W) else (x + i * step, y)
            gate(s, p.name, a, b, d)
            p.value.place(a - 35 * DIRS[d][0], b - 35 * DIRS[d][1], 'mr' if d in (E, N) else 'ml', d % 2, font=PIN, color=INK)

    def net_of(ref, fn):
        return s.before[ref, ball(ref, fn)]

    def labels(x, y, nets, step=20):
        for i, n in enumerate(nets):
            lab(s, (x, y - i * step), n, 80, W)

    def pull_ups(top, x, parts, end=380):
        """Pull-ups on one rail; each drops to the row of its signal, the one next to the IC to the upper row."""
        for i, (ref, net, y) in enumerate(parts):
            a = x + 50 * i
            array = ref.startswith('R34')
            r = res(s, ref, a, top, 'v', first='VCC3V3', length=40, numbers=array)
            if array:
                r.pin_text(number_gap=2.5)
            wire(s, min(r.pins.values(), key=lambda q: q.xy[1]), (a, y), (end, y))
            name(s, (300, y), net)

    def caps(y, x, step, refs, bus, ground_at=None):
        """Capacitors between a rail and a ground bus; one ground symbol for the bus."""
        for i, ref in enumerate(refs):
            a = x + i * step
            cap(s, ref, a, y, first='VCC3V3', length=y - bus)
        wire(s, (x, bus), (a, bus))
        gnd(s, (x if ground_at is None else ground_at, bus))

    # ---- boot flash
    heading(s, 35, 650, 900, 'SPI FLASH U4', '128 Mbit quad SPI, FPGA bitstream')
    body('U4', 410, 650, 530, 810, 410, 812, 'bl')
    for n, fn in ((1, 'CS#'), (6, 'CLK')):
        assert ball('U4', fn) == str(n)
    pins('U4', W, 380, 790, ['CS#'], kind='in')
    pins('U4', W, 380, 760, ['HOLD#', 'WP#', 'DO', 'DI'], 20, kind='io')     # IO3, IO2, IO1, IO0 in SPI x4 mode
    pins('U4', W, 380, 670, ['CLK'], kind='in')
    pins('U4', N, 510, 840, ['VCC'])
    pins('U4', S, 470, 620, ['GND'])
    pull_ups(850, 160, [('R2', 'FLASH-D02', 740), ('R6', 'FLASH-D03', 760), ('R7', 'FLASH-CS#', 790)])
    labels(380, 720, ['FLASH-D01', 'FLASH-D00'])
    labels(380, 670, ['FPGA-CCLK'])
    rail(s, (160, 850), 'VCC3V3')
    wire(s, (160, 850), (560, 850))
    wire(s, (510, 840), (510, 850))
    cap(s, 'C11', 560, 850, first='VCC3V3', length=40)
    gnd(s, (560, 810))
    gnd(s, (470, 620))

    # ---- microSD card
    heading(s, 35, 650, 530, 'MICROSD SOCKET X3', 'Molex 503398-1892 push-push, 4-bit SD bus')
    P['X3'].pin_type({n: 'passive' for n in P['X3'].pins})
    ground = ['6', 'G1', 'G2', 'G3', 'G4', 'B']
    ic(s, 'X3', 410, 240, 530, 440, left={2: 420, 1: 400, 8: 380, 7: 360, 3: 340, 5: 310, 'A': 280}, top={4: 510},
       bottom={n: 420 + 20 * i for i, n in enumerate(ground)})
    title_of(P['X3'], 410, 442, 'bl')
    X = P['X3'].pins
    pull_ups(480, 60, [('R35', 'SD-CMD', 340), ('R34A', 'SD-DAT0', 360), ('R34B', 'SD-DAT1', 380), ('R34C', 'SD-DAT2', 400),
                       ('R34D', 'SD-DAT3', 420)])
    labels(380, 310, ['SD-CLK'])
    s.noerc(X['A'])
    rail(s, (60, 480), 'VCC3V3')
    wire(s, (60, 480), (510, 480))
    wire(s, X['4'], (510, 480))
    wire(s, X['6'], X['B'])
    gnd(s, X['B'])

    # ---- SDRAM
    heading(s, 690, 1465, 900, 'SDRAM U3', '512 Mbit, 32M x 16, 54-ball FBGA')
    body('U3', 800, 230, 1080, 800, 940, 520, 'bc', BIG)
    s.text(940, 514, '4 banks x 8M x 16', 'tc', font=TEXT, color=INK)
    left = [(770, ['A%d' % i for i in range(13)]), (500, ['BA0', 'BA1']), (450, ['CLK', 'CKE']), (400, ['CS#', 'RAS#', 'CAS#', 'WE#']),
            (310, ['LDQM', 'UDQM'])]
    for y, fns in left:
        pins('U3', W, 770, y, fns, 20, kind='in')
        labels(770, y, [net_of('U3', fn) for fn in fns])
    pins('U3', W, 770, 260, ['NC'], kind='passive')
    s.noerc((770, 260))
    # supply balls in ball order; each ground ball stands under the supply ball it mirrors in its row
    top = ['VDD@3', 'VDDQ@3', 'VDDQ@2', 'VDDQ@1', 'VDDQ@4', 'VDD@2', 'VDD@1']        # A9 A7 B3 C7 D3 E7 J9
    bottom = ['VSS@3', 'VSSQ@3', 'VSSQ@2', 'VSSQ@4', 'VSSQ@1', 'VSS@2', 'VSS@1']     # A1 A3 B7 C3 D7 E3 J1
    pins('U3', N, 850, 830, top, 30)
    pins('U3', S, 850, 200, bottom, 30)
    for i in range(16):
        y = 770 - 30 * i
        pins('U3', E, 1110, y, ['DQ%d' % i])
        net = net_of('U3', 'DQ%d' % i)
        wire(s, (1110, y), (1280, y))
        name(s, (1120, y), net)
        r = res(s, 'R%d' % (119 + i), 1280, y, first=net)
        r.designator.place(1299, y + 5, 'br', font=TEXT, color=INK)
        r.value.place(1303, y + 5, 'bl', font=TEXT, color=INK)
        wire(s, (1310, y), (1420, y))
        name(s, (1330, y), s.before[r.ref, next(q for q in r.pins if s.before[r.ref, q] != net)])
    rail(s, (850, 860), 'VCC3V3')
    wire(s, (850, 860), (1420, 860))
    for x in range(850, 1031, 30):
        wire(s, (x, 830), (x, 860))
    wire(s, (850, 200), (1030, 200))
    gnd(s, (1030, 200))
    caps(860, 1060, 45, ['C%d' % i for i in range(3, 10)] + ['C12', 'C13'], 830, ground_at=1420)
    s.text(1060, 865, 'Decoupling of the supply balls of U3', 'bl', font=TEXT, color=INK)

    # ---- capacitors between the planes
    heading(s, 1110, 1465, 220, 'PLANE STITCHING', 'VCC3V3 plane (L5) to GND plane (L2)')
    rail(s, (1140, 180), 'VCC3V3')
    wire(s, (1140, 180), (1420, 180))
    caps(180, 1140, 70, ['C%d' % i for i in range(155, 160)], 150)

    # ---- notes
    heading(s, 35, 1040, 150, 'NOTES')
    para(s, 35, 25, 525, 145,
         '1. The signals of this sheet go to U1 on sheet 6.\n'
         '2. U4 holds the bitstream: master SPI x4, M[2:0] = 001 (sheet 6), so the FPGA loads itself at power-up without USB. '
         'The XDC sets CONFIG_MODE SPIx4 only: add BITSTREAM.CONFIG.SPI_BUSWIDTH 4 and BITSTREAM.CONFIG.CONFIGRATE 33, '
         'else the bitstream loads x1 at about 3 MHz.\n'
         '3. Master SPI uses the configuration balls CCLK C11, FCS_B K19, D00 D18, D01 D19, D02 G18, D03 F18. After DONE, '
         'FCS_B and D00 to D03 are ordinary user I/O; CCLK is reached only through STARTUPE2 (USRCCLKO).\n'
         '4. R2, R6 and R7 hold WP# (IO2), HOLD# (IO3) and CS# high while nothing drives them: PUDC_B is high (sheet 6), '
         'so the FPGA pull-ups are off during configuration.\n'
         '5. X3 runs the native 4-bit SD bus on bank 14: CLK V17, CMD V16, DAT0 W18, DAT1 H19, DAT2 P17, DAT3 W16. It is kept off '
         'the configuration bus, where a card could answer bitstream traffic. R34 and R35 (4.7 kohm) hold CMD and DAT0 to '
         'DAT3 high.')
    para(s, 550, 35, 1040, 145,
         '6. X3 is push-push: push the card in until it clicks, push again to eject it. Never pull a locked card. The detect '
         'switch (pin A) is not used: firmware finds a card by its reply to CMD8 and ACMD41.\n'
         '7. U3 has 13 row, 10 column and 2 bank address bits: set the controller to 10 column bits. Refresh: 8192 cycles '
         'in 64 ms. 143 MHz at CL3, tRCD = tRP = 21 ns, tRC = 63 ns, -40 to 85 C.\n'
         '8. Each ground ball of U3 is drawn under the supply ball it mirrors in its row. C3 to C9, C12 and C13 sit on the bottom '
         'side under and beside U3, C11 beside U4 pin 8. Do not split the ground plane.\n'
         '9. R119 to R134: 22 ohm in series with each data line, at the U3 end (pin 1 to U3). Their places come from simulation '
         '(docs/sdram_si.md): do not move them.\n'
         '10. C155 to C159 are not decoupling: they carry the return current of the SDRAM bus from one plane to the other. '
         'Do not move them or remove their vias.')
    return s


if __name__ == '__main__':
    run(draw)
