"""Sheet 4 of 7, zulu_a7_3: memory.  Configuration flash and microSD card at the left, SDRAM at the right."""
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

    def pins(ref, d, x, y, numbers, step=0, kind=None):
        """Gates of one pin each, in a row or a column; the stored name of a gate is its pin name inside the body."""
        for i, n in enumerate(numbers):
            p = next(q for q in P.values() if q.ref == ref and str(n) in q.pins)
            if kind:
                p.pin_type({n: kind})
            a, b = (x, y - i * step) if d in (E, W) else (x + i * step, y)
            gate(s, p.name, a, b, d)
            p.value.place(a - 35 * DIRS[d][0], b - 35 * DIRS[d][1], 'mr' if d in (E, N) else 'ml', d % 2, font=PIN, color=INK)

    def labels(x, y, nets):
        for i, n in enumerate(nets):
            lab(s, (x, y - i * 20), n, 80, W)

    def pull_ups(top, x, parts):
        """Pull-ups on one rail; each drops to the row of its signal, the one next to the IC to the upper row."""
        for i, (ref, net, y) in enumerate(parts):
            a = x + 50 * i
            array = ref.startswith('R34')
            r = res(s, ref, a, top, 'v', first='VCC3V3', length=40, numbers=array)
            if array:
                r.pin_text(number_gap=2.5)
            wire(s, min(r.pins.values(), key=lambda q: q.xy[1]), (a, y), (380, y))
            name(s, (300, y), net)

    def caps(y, x, step, refs, bus):
        """Capacitors between a rail and a ground bus; the ground symbol hangs at the right end."""
        for i, ref in enumerate(refs):
            a = x + i * step
            cap(s, ref, a, y, first='VCC3V3', length=y - bus)
        wire(s, (x, bus), (a, bus))
        gnd(s, (x, bus))

    # ---- configuration flash
    heading(s, 35, 650, 900, 'SPI FLASH U4', '128 Mbit, SPI x4')
    body('U4', 410, 650, 530, 810, 410, 812, 'bl')
    pins('U4', W, 380, 790, [1], kind='in')
    pins('U4', W, 380, 760, [7, 3, 2, 5], 20, kind='io')  # IO3, IO2, IO1, IO0 in SPI x4 mode
    pins('U4', W, 380, 670, [6], kind='in')
    pins('U4', N, 510, 840, [8])
    pins('U4', S, 470, 620, [4])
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
    heading(s, 35, 650, 530, 'MICROSD SOCKET X3', 'Molex push-push, 4-bit SD bus')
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
    wire(s, (60, 480), (610, 480))
    wire(s, X['4'], (510, 480))
    caps(480, 560, 50, ['C13', 'C12'], 440)
    wire(s, X['6'], X['B'])
    gnd(s, X['B'])

    # ---- SDRAM
    heading(s, 690, 1465, 900, 'SDRAM U3', '512 Mbit, 32M x 16')
    body('U3', 800, 210, 1080, 780, 940, 480, 'bc', BIG)
    s.text(940, 474, '4 banks x 8M x 16', 'tc', font=TEXT, color=INK)
    left = [(750, [23, 24, 25, 26, 29, 30, 31, 32, 33, 34, 22, 35, 36], ['A%d' % i for i in range(13)]), (480, [20, 21], ['BS0', 'BS1']),
            (430, [38, 37], ['SDRAM-CLK', 'CKE']), (380, [19, 18, 17, 16], ['SDRAM-CS#', 'RAS#', 'CAS#', 'WE#']), (290, [15, 39], ['LDQM', 'UDQM'])]
    for y, numbers, nets in left:
        pins('U3', W, 770, y, numbers, 20, kind='in')
        labels(770, y, nets)
    pins('U3', W, 770, 240, [40], kind='passive')
    s.noerc((770, 240))
    pins('U3', N, 850, 810, [1, 3, 9, 14, 27, 43, 49], 30)
    pins('U3', S, 850, 180, [54, 52, 46, 41, 28, 12, 6], 30)
    for i, n in enumerate([2, 4, 5, 7, 8, 10, 11, 13, 42, 44, 45, 47, 48, 50, 51, 53]):
        y = 750 - 30 * i
        pins('U3', E, 1110, y, [n])
        wire(s, (1110, y), (1280, y))
        name(s, (1120, y), 'SDRAM-D%d' % i)
        r = res(s, 'R%d' % (119 + i), 1280, y, first='SDRAM-D%d' % i)
        r.designator.place(1299, y + 5, 'br', font=TEXT, color=INK)
        r.value.place(1303, y + 5, 'bl', font=TEXT, color=INK)
        wire(s, (1310, y), (1420, y))
        name(s, (1330, y), 'D%d' % i)
    rail(s, (850, 850), 'VCC3V3')
    wire(s, (850, 850), (1420, 850))
    for x in range(850, 1031, 30):
        wire(s, (x, 810), (x, 850))
    wire(s, (850, 180), (1030, 180))
    gnd(s, (1030, 180))
    caps(850, 1120, 50, ['C%d' % i for i in range(3, 10)], 820)
    s.text(1120, 855, 'Decoupling of the supply pins of U3', 'bl', font=TEXT, color=INK)

    # ---- capacitors between the planes
    heading(s, 1110, 1465, 220, 'PLANE STITCHING', 'VCC3V3 plane to GND plane')
    rail(s, (1140, 180), 'VCC3V3')
    wire(s, (1140, 180), (1420, 180))
    caps(180, 1140, 70, ['C%d' % i for i in range(155, 160)], 150)

    # ---- notes
    heading(s, 35, 650, 120, 'NOTES')
    para(s, 35, 35, 650, 115,
         '1. The signals of this sheet go to U1 on sheet 6.\n'
         '2. U4 holds the bitstream: master SPI x4, M[2:0] = 001 (sheet 6). Vivado: CONFIG_MODE SPIx4, BITSTREAM.CONFIG.SPI_BUSWIDTH 4.\n'
         '3. R2, R6 and R7 hold IO2 (WP#), IO3 (HOLD#) and CS# high while nothing drives them: PUDC_B (sheet 6) turns the FPGA pull-ups off.\n'
         '4. X3 has its own FPGA pins. The detect switch (pin A) is not used: firmware finds a card by its reply to CMD8 and ACMD41.\n'
         '5. U3 has 13 row, 10 column and 2 bank address bits: set the controller to 10 column bits. Refresh: 8192 cycles in 64 ms.\n'
         '6. U3 runs at 143 MHz maximum at CL3, 0 to 70 C ambient.\n'
         '7. R119 to R134: 22 ohm in series with each data line. Their positions come from simulation: do not move them.\n'
         '8. C155 to C159: return path of the SDRAM bus between the VCC3V3 plane and the GND plane. Do not move or remove them.')
    return s


if __name__ == '__main__':
    run(draw)
