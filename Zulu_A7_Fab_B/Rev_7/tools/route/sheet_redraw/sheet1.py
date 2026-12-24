"""Sheet 2 of 7, zulu_a7_1: power supplies.  Energy runs from left (USB, battery) to right (rails)."""
from symbols import *


def draw(src):
    s = open_sheet(src, 1)
    P, W0 = s.parts, s.before

    # ---- U8, pins ordered by function
    ic(s, 'U8', 540, 180, 860, 740,
       left={25: 700, 23: 520, 22: 500, 21: 420, 15: 370, 2: 260, 20: 240, 1: 210, 28: 200},
       right={4: 690, 6: 660, 19: 590, 17: 550, 9: 440, 14: 400, 12: 360, 7: 280, 8: 190},
       top={26: 570, 24: 620, 5: 690, 18: 760, 11: 830}, bottom={3: 600, 27: 620, 10: 640, 13: 660, 16: 680, 29: 700},
       extra=[('text', 700, 464, 'USB PowerPath, Li-ion charger,', 'tc', 0, TEXT), ('text', 700, 452, '2 bucks, 1 buck-boost', 'tc', 0, TEXT)])
    title_of(P['U8'], 700, 470, 'bc', font=('Arial', 14))
    U = P['U8'].pins

    # ---- rails
    heading(s, 35, 500, 900, 'SUPPLY RAILS')
    table(s, 35, 888, (65, 135, 135, 60, 70), [
        ('Rail', 'Source', 'Voltage', 'Limit', 'Start order'),
        ('USB5V0', 'X1', '5 V', 'see R103', '-'),
        ('VBATT', 'X4, 1-cell LiPo', '3.0 to 4.2 V', '-', '-'),
        ('VU', 'U8 PowerPath', 'USB: 3.4 to 4.7 V, else VBATT', '-', '-'),
        ('VCC1V0', 'U7 buck', '1.00 V', '1.5 A', '1'),
        ('VCC1V8', 'U8 buck 2', '1.80 V', '0.4 A', '2'),
        ('VCC3V3', 'U8 buck-boost', '3.34 V', '1 A', '3')])

    # ---- USB and battery input
    heading(s, 35, 500, 752, 'USB AND BATTERY INPUT')
    shell = ['MH1', 'MH2', 'MP1', 'MP2', 'MP3', 'MP4', 'MS1', 'MS2']
    P['X1'].pin_type({n: 'passive' for n in P['X1'].pins})
    ic(s, 'X1', 60, 570, 130, 715, right={**{i + 1: 700 - 10 * i for i in range(5)}, **{n: 650 - 10 * i for i, n in enumerate(shell)}}, hide=shell,
       extra=[('text', 125, 615, 'SHELL', 'mr', 0, PIN)])
    title_of(P['X1'], 60, 717, 'bl')
    X = P['X1'].pins
    wire(s, X['1'], U['25'])
    name(s, (240, 700), 'USB5V0')
    lab(s, X['2'], 'USB_D_N', 60)
    lab(s, X['3'], 'USB_D_P', 60)
    s.noerc(X['4'])
    wire(s, X['5'], (180, 660), (180, 570))
    for n in shell:
        wire(s, X[n], (180, X[n].xy[1]))
    gnd(s, (180, 570))
    cap(s, 'C150', 420, 700, first='USB5V0')
    gnd(s, (420, 670))
    ic(s, 'X4', 60, 490, 130, 535, right={1: 520, 2: 500})
    title_of(P['X4'], 60, 537, 'bl')
    s.text(240, 511, 'Pin 1 is +. JST PH has no polarity', 'tl', font=TEXT, color=INK)
    s.text(240, 501, 'standard: check the battery plug.', 'tl', font=TEXT, color=INK)
    wire(s, P['X4'].pins['1'], U['23'])
    name(s, (240, 520), 'VBATT')
    wire(s, P['X4'].pins['2'], (210, 500))
    gnd(s, (210, 500))
    cap(s, 'C151', 420, 520, first='VBATT')
    gnd(s, (420, 490))
    s.noerc(U['22'])

    # ---- status
    heading(s, 35, 500, 452, 'STATUS')
    rail(s, (220, 420), 'VU')
    wire(s, (220, 420), (240, 420))
    res(s, 'R108', 240, 420, first='VU')
    wire(s, (270, 420), (330, 420))
    name(s, (280, 420), 'LD4_A')
    led(s, 'LD4', 330, 420)
    wire(s, (360, 420), U['21'])
    name(s, (420, 420), 'PWR_CHRG')
    s.text(35, 416, 'LD4 on: battery is charging', 'bl', font=TEXT, color=INK)
    rail(s, (220, 370), 'VCC3V3')
    wire(s, (220, 370), (240, 370))
    res(s, 'R107', 240, 370, first='VCC3V3')
    wire(s, (270, 370), U['15'])
    name(s, (420, 370), 'PWR_PGOODALL')
    led(s, 'LD3', 340, 370, 'v')
    gnd(s, (340, 340))
    s.text(35, 366, 'LD3 on: VCC1V8 and VCC3V3', 'bl', font=TEXT, color=INK)
    s.text(35, 356, 'are good (VCC1V0 is not', 'bl', font=TEXT, color=INK)
    s.text(35, 346, 'monitored)', 'bl', font=TEXT, color=INK)

    # ---- programming
    heading(s, 35, 500, 280, 'CHARGE AND INPUT CURRENT')
    wire(s, U['2'], (330, 260))
    name(s, (425, 260), 'PWR_CLPROG')
    cap(s, 'C161', 330, 260, first='PWR_CLPROG')
    wire(s, (330, 230), (380, 230))
    res(s, 'R103', 380, 260, 'v', first='PWR_CLPROG')
    gnd(s, (380, 230))
    wire(s, U['20'], (440, 240))
    name(s, (445, 240), 'PWR_PROG')
    res(s, 'R102', 440, 240, 'v', first='PWR_PROG')
    gnd(s, (440, 210))
    para(s, 35, 200, 300, 270, 'R103 sets the USB input limit: about 470 mA typical.\nR102 sets the charge current: 1022 V / 4.12 kohm = 248 mA.')
    rail(s, (490, 210), 'VU')
    wire(s, U['1'], (490, 210), (490, 200), U['28'])

    # ---- grounded pins
    wire(s, U['3'], (600, 140), (700, 140), U['29'])
    for n in ('27', '10', '13', '16'):
        wire(s, U[n], (U[n].xy[0], 140))
    gnd(s, (700, 140))

    # ---- VU, the output of the power path
    heading(s, 540, 1000, 900, 'SYSTEM RAIL VU')
    wire(s, U['26'], (570, 870))
    ind(s, 'L8', 570, 870, first='PWR_SW')
    name(s, (570, 785), 'PWR_SW', rot=1)
    wire(s, (610, 870), (620, 870), (620, 830))
    wire(s, U['24'], (620, 830))
    for n in ('5', '18', '11'):
        wire(s, U[n], (U[n].xy[0], 830))
    for ref, x in (('C147', 640), ('C167', 710), ('C160', 780), ('C148', 850), ('C78', 920), ('C149', 990)):
        cap(s, ref, x, 830, first='VU')
        if x < 860:
            gnd(s, (x, 800))
    wire(s, (850, 800), (990, 800))
    rail(s, (1010, 830), 'VU')

    # ---- 1.0 V core supply
    heading(s, 1040, 1465, 900, 'CORE SUPPLY VCC1V0', '1.00 V, 1.5 A')
    ic(s, 'U7', 1070, 790, 1150, 850, left={1: 830, 3: 810}, right={5: 830, 4: 810}, bottom={2: 1110})
    title_of(P['U7'], 1070, 852, 'bl')
    V = P['U7'].pins
    wire(s, (620, 830), V['1'])
    wire(s, V['3'], (1030, 810), (1030, 830))
    gnd(s, V['2'])
    ind(s, 'L3', 1200, 830, first=next(p for p in ('1', '2') if W0['L3', p] is None))
    wire(s, V['5'], (1200, 830))
    wire(s, (1240, 830), (1440, 830))
    wire(s, V['4'], (1260, 810), (1260, 830))
    cap(s, 'C84', 1320, 830, first='VCC1V0')
    gnd(s, (1320, 800))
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
    heading(s, 900, 1465, 470, 'BUCK-BOOST, VCC3V3', '3.34 V, 1 A')
    wire(s, U['9'], (1000, 440))
    name(s, (900, 440), 'PWR_SWAB3')
    ind(s, 'L1', 1000, 440, 'v', first='PWR_SWAB3')
    wire(s, U['14'], (1000, 400))
    name(s, (900, 400), 'PWR_SWCD3')
    wire(s, U['12'], (1440, 360))
    wire(s, U['7'], (1280, 280))
    name(s, (900, 280), 'PWR_FB3')
    wire(s, U['8'], (1280, 190))
    name(s, (900, 190), 'PWR_VC3')
    res(s, 'R115', 1000, 360, 'v', first='VCC3V3')
    wire(s, (1000, 330), (1000, 280))
    res(s, 'R116', 1040, 280, 'v', first='PWR_FB3')
    gnd(s, (1040, 250))
    res(s, 'R118', 1090, 360, 'v', first='VCC3V3')
    wire(s, (1090, 330), (1090, 310))
    wire(s, (1090, 320), (1150, 320))
    name(s, (1095, 320), 'PWR_FB3_FF')
    cap(s, 'C166', 1090, 310, first='PWR_FB3_FF')
    cap(s, 'C165', 1180, 280, first='PWR_FB3')
    wire(s, (1180, 250), (1180, 230))
    wire(s, (1180, 240), (1245, 240))
    name(s, (1185, 240), 'PWR_VC3_RC')
    res(s, 'R117', 1180, 230, 'v', first='PWR_VC3_RC')
    wire(s, (1180, 200), (1180, 190))
    cap(s, 'C164', 1280, 280, first='PWR_FB3')
    wire(s, (1280, 250), (1280, 190))
    cap(s, 'C80', 1320, 360, first='VCC3V3')
    gnd(s, (1320, 330))
    rail(s, (1440, 360), 'VCC3V3')

    # ---- notes
    heading(s, 35, 500, 110, 'NOTES')
    para(s, 35, 35, 500, 105,
         '1. Intended start-up order: VCC1V0, VCC1V8, VCC3V3. U7 (EN) and U8 (ENALL) start when VU rises; with SEQ on GND, U8 starts buck 1, buck 2 and the buck-boost in turn.\n'
         '2. The I2C port of U8 is not used: DVCC, SCL and SDA are on GND. LDO3V3 on VU: the 3.3 V LDO inside U8 is off.\n'
         '3. NTC on GND: no battery temperature sensing. GATE open: the internal ideal diode carries the battery current. Without USB, VU is up to 0.2 V below VBATT.\n'
         '4. LD4 on: charging. Off: charge complete or no USB. Fast blinking: bad battery.\n'
         '5. USB alone feeds light FPGA designs only. A heavy design needs the battery as well.')
    return s


if __name__ == '__main__':
    run(draw)
