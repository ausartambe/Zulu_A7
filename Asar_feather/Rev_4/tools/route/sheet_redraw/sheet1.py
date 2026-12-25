"""Sheet 2 of 7, asar_a7_1: power supplies.  Energy runs from left (USB, battery) to right (rails).

Started from Fab B Rev 7 sheet1.py; Asar differs in X1 (Amphenol micro-B, six shell pins, drawn at the bottom of the symbol),
R26 (EN pull-up: U7 EN and U8 ENALL sit on the Feather EN net, X2 pin 18) and its notes.

    python -B sheet1.py <folder with the seven originals> <output folder>
"""
from symbols import *


def comment(p):
    """Print the stored value (parameter Comment) of a part that prints another parameter (PartName) instead."""
    r = next(r for r in p.rec.kids if r.kind == 41 and r.get('Name') == 'Comment')
    if r.flag('IsHidden'):
        r.put('IsHidden', None)
        p.sheet.dirty = True
    return next(t for t in p.texts if t.name == 'Comment')


def chip_title(p, x, y, just='bl', font=TEXT):
    """Reference (bold) over the type (PartName), from (x, y) = lower edge.  The order code (Comment) stays hidden, as in the
    original: printing both repeated the type on two lines."""
    kind = next(t for t in p.texts if t.name == 'PartName')
    kind.place(x, y, just, font=font, color=INK)
    p.designator.place(x, y + font[1], just, font=(font[0], font[1], 'b'), color=INK)
    return p


def draw(src):
    s = open_sheet(src, 1)
    P, W0 = s.parts, s.before

    # ---- U8, pins ordered by function
    ic(s, 'U8', 540, 200, 860, 740,
       left={25: 715, 23: 540, 22: 520, 21: 440, 15: 400, 2: 300, 20: 280, 1: 250, 28: 220},
       right={4: 690, 6: 660, 19: 590, 17: 550, 9: 450, 14: 410, 12: 370, 7: 300, 8: 220},
       top={26: 570, 24: 620, 5: 690, 18: 760, 11: 830}, bottom={3: 600, 27: 620, 10: 640, 13: 660, 16: 680, 29: 700},
       extra=[('text', 700, 452, 'USB PowerPath, Li-ion charger,', 'tc', 0, TEXT), ('text', 700, 440, '2 bucks, 1 buck-boost', 'tc', 0, TEXT)])
    U = P['U8'].pins
    comment(P['U8']).place(700, 466, 'tc', font=TEXT, color=INK)
    next(t for t in P['U8'].texts if t.name == 'PartName').place(700, 468, 'bc', font=('Arial', 14), color=INK)
    P['U8'].designator.place(700, 482, 'bc', font=('Arial', 14, 'b'), color=INK)

    # ---- rails
    heading(s, 35, 500, 905, 'SUPPLY RAILS')
    low = table(s, 35, 893, (55, 140, 135, 75, 60), [
        ('Rail', 'Source', 'Voltage', 'Limit', 'Start order'),
        ('USB5V0', 'X1; X2 pin 19 (USB)', '5 V', '465 mA input', '-'),
        ('VBATT', 'X4 LiPo; X2 pin 17 (BAT)', '3.0 to 4.2 V', '248 mA charge', '-'),
        ('VU', 'U8 PowerPath', 'USB: 3.4 to 4.7 V, else VBATT', '-', 'always on'),
        ('VCC1V0', 'U7 buck', '1.00 V', '1.5 A *', '1'),
        ('VCC1V8', 'U8 buck 2', '1.80 V', '0.4 A', '2'),
        ('VCC3V3', 'U8 buck-boost; X2 pin 2 (3V)', '3.34 V', '1 A', '3')])
    s.text(35, low - 8, '* rating of U7; about 0.7 A keeps VCCINT in spec at U1, see OPERATING LIMITS.', 'ml', font=SMALL, color=INK)

    # ---- USB and battery input
    heading(s, 35, 500, 758, 'USB AND BATTERY INPUT')
    shell = ['MH1', 'MH2', 'MP1', 'MP2', 'MP3', 'MP4']
    P['X1'].pin_type({n: 'passive' for n in P['X1'].pins})
    ic(s, 'X1', 60, 650, 180, 725, right={i + 1: 715 - 10 * i for i in range(5)}, bottom={n: 70 + 20 * i for i, n in enumerate(shell)}, hide=shell,
       extra=[('text', 120, 655, 'SHELL', 'bc', 0, PIN)])
    title_of(P['X1'], 60, 727, 'bl')
    X = P['X1'].pins
    wire(s, X['1'], U['25'])
    name(s, (280, 715), 'USB5V0')
    lab(s, X['2'], 'USB_D_N', 60)
    lab(s, X['3'], 'USB_D_P', 60)
    s.noerc(X['4'])
    wire(s, X['5'], (220, 675), (220, 610), (70, 610), X['MH1'])
    for n in shell[1:]:
        wire(s, X[n], (X[n].xy[0], 610))
    gnd(s, (220, 610))
    para(s, 240, 610, 400, 680, 'X1 is an Amphenol 10118193-0001LF. ID is open. MP1 to MP4 are the SMT shell pads, MH1 and MH2 the '
         'shell legs in plated slots; all on GND.')
    cap(s, 'C150', 420, 715, first='USB5V0')
    gnd(s, (420, 685))
    ic(s, 'X4', 60, 510, 180, 555, right={1: 540, 2: 520})
    title_of(P['X4'], 60, 557, 'bl')
    para(s, 260, 500, 400, 533, 'Pin 1 is +. JST PH has no polarity standard: check the battery plug.')
    wire(s, P['X4'].pins['1'], U['23'])
    name(s, (240, 540), 'VBATT')
    wire(s, P['X4'].pins['2'], (240, 520))
    gnd(s, (240, 520))
    cap(s, 'C151', 420, 540, first='VBATT')
    gnd(s, (420, 510))
    s.noerc(U['22'])

    # ---- status
    heading(s, 35, 500, 470, 'STATUS')
    rail(s, (220, 440), 'VU')
    wire(s, (220, 440), (240, 440))
    res(s, 'R108', 240, 440, first='VU')
    wire(s, (270, 440), (330, 440))
    name(s, (280, 440), 'LD4_A')
    led(s, 'LD4', 330, 440)
    wire(s, (360, 440), U['21'])
    name(s, (420, 440), 'PWR_CHRG')
    para(s, 35, 415, 205, 446, 'LD4 on: charging. Off: charge done or no USB. Fast blink: bad battery.')
    rail(s, (220, 400), 'VCC3V3')
    wire(s, (220, 400), (240, 400))
    res(s, 'R107', 240, 400, first='VCC3V3')
    wire(s, (270, 400), U['15'])
    name(s, (420, 400), 'PWR_PGOODALL')
    led(s, 'LD3', 340, 400, 'v')
    gnd(s, (340, 370))
    para(s, 35, 355, 205, 406, 'LD3 on: VCC1V8 and VCC3V3 are good (230 ms after the last one). VCC1V0 is not watched.')

    # ---- charge current, input current, enable
    heading(s, 35, 500, 325, 'CHARGE, INPUT LIMIT AND ENABLE')
    wire(s, U['2'], (280, 300))
    name(s, (425, 300), 'PWR_CLPROG')
    cap(s, 'C161', 280, 300, first='PWR_CLPROG')
    res(s, 'R103', 330, 300, 'v', first='PWR_CLPROG')
    wire(s, U['20'], (380, 280))
    name(s, (425, 280), 'PWR_PROG')
    res(s, 'R102', 380, 280, 'v', first='PWR_PROG')
    wire(s, (280, 270), (280, 250), (380, 250))          # one ground for the three
    wire(s, (330, 270), (330, 250))
    gnd(s, (330, 250))
    rail(s, (470, 250), 'VU')
    wire(s, (470, 250), U['1'])
    res(s, 'R26', 470, 250, 'v', first='VU', side='l')
    wire(s, (470, 220), U['28'])
    name(s, (485, 220), 'EN')
    para(s, 35, 235, 265, 315,
         'R103 sets the USB input limit and R102 the charge current (see OPERATING LIMITS).\n'
         'R26 pulls EN, the Feather EN pin (X2 pin 18), up to VU.')

    # ---- grounded pins
    wire(s, U['3'], (600, 160), (700, 160), U['29'])
    for n in ('27', '10', '13', '16'):
        wire(s, U[n], (U[n].xy[0], 160))
    gnd(s, (700, 160))

    # ---- VU, the output of the power path
    heading(s, 540, 1000, 905, 'SYSTEM RAIL VU')
    wire(s, U['26'], (570, 870))
    ind(s, 'L8', 570, 870, first='PWR_SW')
    name(s, (570, 785), 'PWR_SW', rot=1)
    wire(s, (610, 870), (620, 870), (620, 830))
    wire(s, U['24'], (620, 830))
    for n in ('5', '18', '11'):
        wire(s, U[n], (U[n].xy[0], 830))
    for ref, x in (('C147', 640), ('C167', 710), ('C160', 780), ('C148', 850), ('C78', 910), ('C149', 980)):
        cap(s, ref, x, 830, first='VU')
        if x < 850:
            gnd(s, (x, 800))
    wire(s, (850, 800), (980, 800))
    gnd(s, (910, 800))
    rail(s, (1010, 830), 'VU')

    # ---- 1.0 V core supply
    heading(s, 1040, 1465, 905, 'CORE SUPPLY VCC1V0', '1.00 V, 1.5 A')
    ic(s, 'U7', 1100, 790, 1180, 850, left={1: 830, 3: 810}, right={5: 830, 4: 810}, bottom={2: 1140})
    chip_title(P['U7'], 1100, 852)
    V = P['U7'].pins
    wire(s, (620, 830), V['1'])
    wire(s, V['3'], (1030, 810))
    name(s, (1035, 810), 'EN')
    gnd(s, V['2'])
    ind(s, 'L3', 1240, 830, first=next(p for p in ('1', '2') if W0['L3', p] is None))
    wire(s, V['5'], (1240, 830))
    wire(s, (1280, 830), (1440, 830))
    wire(s, V['4'], (1300, 810), (1300, 830))
    cap(s, 'C84', 1370, 830, first='VCC1V0')
    gnd(s, (1370, 800))
    rail(s, (1440, 830), 'VCC1V0')

    # ---- buck 1
    heading(s, 900, 1465, 720, 'BUCK 1, NO LOAD', '0.8 V, only holds the first start-up slot')
    wire(s, U['4'], (980, 690))
    name(s, (900, 690), 'PWR_SW1')
    ind(s, 'L9', 980, 690, first='PWR_SW1')
    wire(s, (1020, 690), (1100, 690))
    cap(s, 'C168', 1100, 690, first='PWR_FB1')
    gnd(s, (1100, 660))
    wire(s, U['6'], (1050, 660), (1050, 690))
    name(s, (900, 660), 'PWR_FB1')

    # ---- buck 2
    heading(s, 900, 1465, 620, 'BUCK 2, VCC1V8', '1.80 V, 0.4 A')
    wire(s, U['19'], (980, 590))
    name(s, (900, 590), 'PWR_SW2')
    ind(s, 'L2', 980, 590, first='PWR_SW2')
    wire(s, (1020, 590), (1440, 590))
    cap(s, 'C163', 1100, 590, first='VCC1V8')
    wire(s, (1100, 560), (1100, 550))
    res(s, 'R113', 1180, 590, 'v', first='VCC1V8')
    wire(s, (1180, 560), (1180, 550))
    wire(s, U['17'], (1180, 550))
    name(s, (900, 550), 'PWR_FB2')
    res(s, 'R114', 1180, 550, 'v', first='PWR_FB2')
    gnd(s, (1180, 520))
    cap(s, 'C82', 1320, 590, first='VCC1V8')
    gnd(s, (1320, 560))
    rail(s, (1440, 590), 'VCC1V8')

    # ---- buck-boost
    heading(s, 900, 1465, 475, 'BUCK-BOOST, VCC3V3', '3.34 V, 1 A')
    wire(s, U['9'], (1000, 450))
    name(s, (900, 450), 'PWR_SWAB3')
    ind(s, 'L1', 1000, 450, 'v', first='PWR_SWAB3')
    wire(s, U['14'], (1000, 410))
    name(s, (900, 410), 'PWR_SWCD3')
    wire(s, U['12'], (1440, 370))
    wire(s, U['7'], (1280, 300))
    name(s, (900, 300), 'PWR_FB3')
    wire(s, U['8'], (1280, 220))
    name(s, (900, 220), 'PWR_VC3')
    res(s, 'R115', 1000, 370, 'v', first='VCC3V3')
    wire(s, (1000, 340), (1000, 300))
    res(s, 'R116', 1040, 300, 'v', first='PWR_FB3')
    gnd(s, (1040, 270))
    res(s, 'R118', 1090, 370, 'v', first='VCC3V3', side='l')
    wire(s, (1090, 340), (1090, 330))
    wire(s, (1090, 330), (1160, 330))
    name(s, (1100, 330), 'PWR_FB3_FF')
    cap(s, 'C166', 1090, 330, first='PWR_FB3_FF')
    cap(s, 'C165', 1180, 300, first='PWR_FB3')
    wire(s, (1180, 270), (1180, 250))
    wire(s, (1180, 260), (1245, 260))
    name(s, (1185, 260), 'PWR_VC3_RC')
    res(s, 'R117', 1180, 250, 'v', first='PWR_VC3_RC')
    cap(s, 'C164', 1280, 300, first='PWR_FB3')
    wire(s, (1280, 270), (1280, 220))
    cap(s, 'C80', 1320, 370, first='VCC3V3')
    gnd(s, (1320, 340))
    rail(s, (1440, 370), 'VCC3V3')

    # ---- limits a user must respect
    heading(s, 900, 1465, 195, 'OPERATING LIMITS')
    table(s, 900, 183, (100, 205, 260), [
        ('Limit', 'Value', 'Comes from'),
        ('USB input current', '465 mA typical (425 to 489 mA)', 'R103, with U8 in 1x mode (I2C off)'),
        ('Charge current', '248 mA = 1022 V / 4.12 kohm', 'R102'),
        ('FPGA core current', 'about 0.7 A keeps VCCINT in spec at the balls', 'worst case: U7 regulates at its own pin, plane drop not sensed'),
        ('Ambient, still air', 'about 30 C at the 1.8 W typical load', 'U8 heat: above it, charging slows')])

    # ---- notes
    heading(s, 35, 520, 200, 'NOTES')
    para(s, 35, 28, 520, 195,
         '1. Start-up: U7 and U8 start when EN rises. SEQ on GND makes U8 run buck 1, buck 2 and the buck-boost in turn, so the '
         'rails come up VCC1V0, VCC1V8, VCC3V3, the Artix-7 order. Buck 1 carries no load; it only holds the first slot. The '
         'power-down order is not controlled.\n'
         '2. EN low switches the three regulators off; the PowerPath and the charger keep running. Pull EN to GND only: driving it '
         'high while the board has neither USB nor battery exceeds the rating of U8.\n'
         '3. The I2C port of U8 is off (DVCC, SCL and SDA on GND), so R103 alone sets the USB input limit (1x mode), below the '
         '500 mA of USB 2.0; the EEPROM U10 (sheet 5) of the FT2232HQ should declare 500 mA to the host. Tying LDO3V3 to VU switches off '
         'the 3.3 V LDO inside U8.\n'
         '4. NTC on GND: no battery temperature sensing, so use a protected 1-cell LiPo. GATE open: the battery current flows '
         'through the ideal diode inside U8, so without USB, VU is up to 0.2 V below VBATT.\n'
         '5. USB alone gives about 2 W after conversion: enough for light FPGA designs. A heavy design needs the battery as well. '
         'Without a battery U8 runs outside its data sheet (it asks for a large capacitor on BAT; C151 is 4.7 uF): test that before '
         'relying on it.\n'
         '6. Heat: designs above the 1.8 W typical load need airflow, a host board or a heatsink on U1. Measure U8 and U1 at '
         'bring-up.')
    return s


if __name__ == '__main__':
    run(draw)
