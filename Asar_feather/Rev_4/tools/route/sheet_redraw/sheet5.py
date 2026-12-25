"""Sheet 6 of 7, asar_a7_5: the 138 signal, configuration, analog and unused balls of U1, grouped by function.

Every ball is a gate of its own.  One row of a table = net, ball, pin name of the package; an empty line is a gap in the
drawing.  The pin names are those of AMD's package file for the XC7A35T-CPG236, the pin types those of UG475.  The signal
name printed in each row is the gate text of U1, which is the port name in vivado/asar_feather_pins.xdc.
"""
from symbols import *

COLUMN, WIDE = (35, 525, 1015), 450                       # left edges of the three columns and their width
START, HOT, PIN_LONG = 25, 125, 30                        # from the edge of the column: start of the wires, hot spots; pin length
NAME, FUNC = 5, 120                                       # from the edge of the body: signal name, pin name of the package

# net, ball, pin name; '-' = open pin; '+20' = 20 units more to the next row, an empty line = 10 more
CONFIG = '''
RST#          V10  PROGRAM_B_0
FPGA-INIT#    U11  INIT_B_0
FPGA-DONE     U12  DONE_0
+20
VCC3V3        V11  CFGBVS_0
+30
PUDC_B        E18  IO_L3P_T0_DQS_PUDC_B_14
+30
CFG-M0        V12  M0_0
+30
CFG-M1        W11  M1_0
+30
CFG-M2        U10  M2_0
'''
BRIDGE = '''
CLK-12M-FPGA  L17  IO_L12P_T1_MRCC_14

FPGA-TCK      C8   TCK_0
FPGA-TMS      W9   TMS_0
FPGA-TDI      W10  TDI_0
FPGA-TDO      W8   TDO_0

UART_FT_TXD   K17  IO_L12N_T1_MRCC_14
UART_FT_RXD   G19  IO_L4N_T0_D05_14
UART_FT_RTS#  L18  IO_L8P_T1_D11_14
UART_FT_CTS#  B16  IO_L13N_T2_MRCC_16
UART_FT_DTR#  M18  IO_L11P_T1_SRCC_14

FT-PWREN#     P19  IO_L10P_T1_D14_14
'''
FLASH = '''
FLASH-CS#     K19  IO_L6P_T0_FCS_B_14
FPGA-CCLK     C11  CCLK_0
FLASH-D00     D18  IO_L1P_T0_D00_MOSI_14
FLASH-D01     D19  IO_L1N_T0_D01_DIN_14
FLASH-D02     G18  IO_L2P_T0_D02_14
FLASH-D03     F18  IO_L2N_T0_D03_14
'''
SDCARD = '''
SD-CLK        V17  IO_L19N_T3_A09_D25_VREF_14
SD-CMD        V16  IO_L19P_T3_A10_D26_14
SD-DAT0       W18  IO_L16P_T2_CSI_B_14
SD-DAT1       H19  IO_L4P_T0_D04_14
SD-DAT2       P17  IO_L13N_T2_MRCC_14
SD-DAT3       W16  IO_L20P_T3_A08_D24_14
'''
LEDS = '''
LED0_R        U17  IO_L18P_T2_A12_D28_14
LED0_G        R18  IO_L14N_T2_SRCC_14
LED0_B        N17  IO_L13P_T2_MRCC_14
LED1          N18  IO_L9P_T1_DQS_14
LED2          M19  IO_L11N_T1_SRCC_14
BTN           N19  IO_L9N_T1_DQS_D13_14
'''
# in the order of the X2 pins: 7 to 16 on the 16-pin row, 20 to 28 on the 12-pin row
HEADER = '''
CHAN0         A18  IO_L19N_T3_VREF_16
CHAN1         B18  IO_L19P_T3_16
CHAN2         C17  IO_L14P_T2_SRCC_16
CHAN3         B17  IO_L14N_T2_SRCC_16
CHAN4         C15  IO_L11P_T1_SRCC_16
CHAN5         C16  IO_L13P_T2_MRCC_16
CHAN6         D17  IO_0_14
CHAN7         G17  IO_L5N_T0_D07_14
CHAN8         H17  IO_L5P_T0_D06_14
CHAN-CLK      P18  IO_L14P_T2_SRCC_14

CHAN14        J19  IO_L6N_T0_D08_VREF_14
CHAN15        R19  IO_L10N_T1_D15_14
CHAN16        W14  IO_L22N_T3_A04_D20_14
CHAN17        U16  IO_L23N_T3_A02_D18_14
CHAN18        W15  IO_L21N_T3_DQS_A06_D22_14
CHAN19        V14  IO_L24N_T3_A00_D16_14
CHAN20        V13  IO_L24P_T3_A01_D17_14
CHAN21        U15  IO_L23P_T3_A03_D19_14
CHAN22        U14  IO_25_14
'''
SPARE = '''
-             E19  IO_L3N_T0_DQS_EMCCLK_14
-             J17  IO_L7P_T1_D09_14
-             J18  IO_L7N_T1_D10_14
-             K18  IO_L8N_T1_D12_14
-             T17  IO_L17P_T2_A14_D30_14
-             T18  IO_L17N_T2_A13_D29_14
-             U18  IO_L18N_T2_A11_D27_14
-             U19  IO_L15P_T2_DQS_RDWR_B_14
-             V15  IO_L21P_T3_DQS_14
-             V19  IO_L15N_T2_DQS_DOUT_CSO_B_14
-             W13  IO_L22P_T3_A05_D21_14
-             W17  IO_L20N_T3_A07_D23_14
-             W19  IO_L16N_T2_A15_D31_14
-             A16  IO_L12P_T1_MRCC_16
-             A17  IO_L12N_T1_MRCC_16
-             B15  IO_L11N_T1_SRCC_16
-             U3   IO_L9P_T1_DQS_34
-             W6   IO_L13N_T2_MRCC_34
-             W7   IO_L13P_T2_MRCC_34
'''
SDRAM = '''
A0            T2   IO_L1N_T0_34
A1            T3   IO_L2N_T0_34
A2            U2   IO_L9N_T1_DQS_34
A3            T1   IO_L3P_T0_DQS_34
A4            R3   IO_L2P_T0_34
A5            R2   IO_L1P_T0_34
A6            P3   IO_L12N_T1_MRCC_35
A7            N3   IO_L12P_T1_MRCC_35
A8            M3   IO_L8N_T1_AD14N_35
A9            N2   IO_L10P_T1_AD15P_35
A10           W5   IO_L12P_T1_MRCC_34
A11           N1   IO_L10N_T1_AD15N_35
A12           L3   IO_L8P_T1_AD14P_35

BS0           V7   IO_L19N_T3_VREF_34
BS1           V8   IO_L14N_T2_SRCC_34

SDRAM-CLK     M1   IO_L9N_T1_DQS_AD7N_35
CKE           M2   IO_L9P_T1_DQS_AD7P_35
SDRAM-CS#     W4   IO_L12N_T1_MRCC_34
RAS#          V4   IO_L11N_T1_SRCC_34
CAS#          P1   IO_L19N_T3_VREF_35
WE#           V5   IO_L16N_T2_34

LDQM          U8   IO_L14P_T2_SRCC_34
UDQM          L2   IO_L5N_T0_AD13N_35

D0            V2   IO_L5P_T0_34
D1            U1   IO_L3N_T0_DQS_34
D2            U4   IO_L11P_T1_SRCC_34
D3            W2   IO_L5N_T0_34
D4            U5   IO_L16P_T2_34
D5            W3   IO_L6N_T0_VREF_34
D6            V3   IO_L6P_T0_34
D7            U7   IO_L19P_T3_34
D8            L1   IO_L6N_T0_VREF_35
D9            K3   IO_L7N_T1_AD6N_35
D10           K2   IO_L5P_T0_AD13P_35
D11           J1   IO_L3N_T0_DQS_AD5N_35
D12           J3   IO_L7P_T1_AD6P_35
D13           H1   IO_L3P_T0_DQS_AD5P_35
D14           A14  IO_L6P_T0_16
D15           A15  IO_L6N_T0_VREF_16
'''
XADC = '''
AIN15_P       G3   IO_L1P_T0_AD4P_35
AIN15_N       G2   IO_L1N_T0_AD4N_35
AIN16_P       H2   IO_L2P_T0_AD12P_35
AIN16_N       J2   IO_L2N_T0_AD12N_35
+30
VCCADC        C13  VCCADC_0
+30
GNDADC        C12  GNDADC_0
GNDADC        A12  VP_0
GNDADC        B13  VN_0
GNDADC        B12  VREFP_0
GNDADC        A13  VREFN_0
'''
UNUSED = '''
-             D2   MGTPTXP0_216
-             D1   MGTPTXN0_216
-             B2   MGTPTXP1_216
-             A2   MGTPTXN1_216
-             B8   MGTREFCLK0P_216
-             A8   MGTREFCLK0N_216
-             B10  MGTREFCLK1P_216
-             A10  MGTREFCLK1N_216

GND           B4   MGTPRXP0_216
GND           A4   MGTPRXN0_216
GND           B6   MGTPRXP1_216
GND           A6   MGTPRXN1_216
GND           A11  DXP_0
GND           B11  DXN_0
'''

# ---------------------------------------------------------------- electrical type of a ball (user I/O by its name IO_..)
TYPES = {'io': 'C11 U11 U12', 'out': 'W8 D2 D1 B2 A2', 'power': 'C13 C12', 'passive': 'A11 B11',
         'in': 'V10 V11 V12 W11 U10 C8 W9 W10 A12 B13 B12 A13 B8 A8 B10 A10 B4 A4 B6 A6'}
TYPE = {b: t for t, v in TYPES.items() for b in v.split()}


def balls(s, x, y, rows, x1, wires=True, long=PIN_LONG, func=FUNC):
    """Body up to x1 and one gate for each row, hot spots at x, the first at y.  Returns {ball: y}."""
    at, y1 = {}, y + 10
    for line in rows.strip().split('\n'):
        if len(line) < 4:
            y -= int(line or 10)
            continue
        net, ball, pin = line.split()
        if (s.before['U1', ball] or '-') != net:
            raise KitError('%s is on %s, not on %s' % (ball, s.before['U1', ball], net))
        p, b = s.ball[ball], x + long
        p.at(x, y, pin=ball)
        p.redraw([('text', b + func, y, pin, 'ml', 0, PIN)], {ball: (x, y, W, long, False, True)}, color=INK)
        p.pin_type({ball: 'io' if pin.startswith('IO_') else TYPE[ball]})
        p.pin_text(font=PIN, color=INK, number_gap=14)
        p.value.place(b + NAME, y, 'ml', font=PIN, color=INK)
        if wires:
            lab(s, p.pins[ball], net, HOT - START)
        at[ball] = y
        del s.ball[ball]                                  # every ball once
        y -= 10
    s.rect(x + long, y, x1, y1, color=INK, fill=BODY)
    return at


def group(s, col, y, title, sub, rows, **how):
    x = COLUMN[col]
    heading(s, x, x + WIDE, y, title, sub)
    return balls(s, x + HOT, y - 25, rows, x + WIDE, **how)


def draw(src):
    s = open_sheet(src, 5)
    s.ball = {b: p for p in s.parts.values() if p.ref == 'U1' for b in p.pins}

    # ---- U1: its own two texts belong to another gate and do not print here, so the title is part of the symbol
    title = s.parts['U1D']
    look = [(35, 'U1', ('Arial', 14, 'b')), (60, 'XC7A35T-2CPG236I', ('Arial', 14))]
    title.at(35, 905)
    title.redraw([('text', x, 905, text, 'bl', 0, font) for x, text, font in look], color=INK)
    s.text(210, 907, 'Artix-7 FPGA. All bodies on this sheet are parts of U1. The other supply balls and the ground balls are on sheet 7.',
           'bl', font=TEXT, color=INK)

    # ---- configuration with the straps
    at = group(s, 0, 875, 'CONFIGURATION', 'M[2:0] = 001: master SPI, loads from U4', CONFIG, wires=False)
    for net, ball in (('RST#', 'V10'), ('FPGA-INIT#', 'U11'), ('FPGA-DONE', 'U12')):
        lab(s, (160, at[ball]), net, HOT - START, W)
    wire(s, (160, at['V11']), (60, at['V11']), (60, at['V12']), (70, at['V12']))
    rail(s, (60, at['V11']), 'VCC3V3')
    wire(s, (60, at['E18']), (70, at['E18']))
    wire(s, (70, at['W11']), (60, at['W11']), (60, at['U10']))
    wire(s, (70, at['U10']), (60, at['U10']))
    gnd(s, (60, at['U10']))
    for r, ball, first in (('R23', 'E18', 'VCC3V3'), ('R20', 'V12', 'VCC3V3'), ('R21', 'W11', 'GND'), ('R22', 'U10', 'GND')):
        res(s, r, 70, at[ball], first=first)
        wire(s, (100, at[ball]), (160, at[ball]))
        name(s, (110, at[ball]), s.before['U1', ball])

    # ---- tables
    group(s, 0, 585, 'CLOCK, JTAG AND USB UART', 'sheet 5', BRIDGE)
    group(s, 0, 385, 'SPI FLASH U4', 'sheet 4', FLASH)
    group(s, 0, 265, 'MICROSD SOCKET X3', 'sheet 4', SDCARD)
    group(s, 0, 145, 'LEDS AND BUTTON', 'sheet 3', LEDS)
    group(s, 1, 875, 'FEATHER HEADER X2', 'sheet 3, X2 pins 7 to 16 and 20 to 28', HEADER)
    group(s, 2, 875, 'SDRAM U3', 'sheet 4, D0 to D15 through R119 to R134', SDRAM)

    # ---- spare user I/O: open on purpose
    x = COLUMN[1] + HOT - 10                              # longer pins: the cross stands clear of the ball number
    heading(s, COLUMN[1], COLUMN[1] + WIDE, 615, 'SPARE USER I/O', 'not connected; Vivado pulls unused I/O down')
    at = balls(s, x, 590, SPARE, COLUMN[1] + WIDE, wires=False, long=PIN_LONG + 10)
    for ball in at:
        s.noerc((x, at[ball]))

    # ---- XADC with its supply filter: C124 at the beads, C123 at the balls (UG480)
    x = 740
    heading(s, 525, 975, 365, 'XADC', 'inputs from sheet 3: AIN15 = VAUX4, AIN16 = VAUX12')
    at = balls(s, x, 340, XADC, 975, wires=False, func=80)
    for ball in ('G3', 'G2', 'H2', 'J2'):
        lab(s, (x, at[ball]), s.before['U1', ball], x - 550, W)
    v, g = at['C13'], at['C12']
    for ref, y, net in (('L7', v, 'VCC1V8'), ('L6', g, 'GND')):
        wire(s, (550, y), (570, y))
        ind(s, ref, 570, y, first=net)
        wire(s, (610, y), (x, y))
    rail(s, (550, v), 'VCC1V8')
    gnd(s, (550, g))
    cap(s, 'C124', 640, v, first='VCCADC', length=40)
    cap(s, 'C123', 700, v, first='VCCADC', length=40)
    rail(s, (670, v), 'VCCADC')
    gnd(s, (670, g), 'GNDADC')
    wire(s, (730, g), (730, at['A13']), (x, at['A13']))
    for ball in ('A12', 'B13', 'B12'):
        wire(s, (730, at[ball]), (x, at[ball]))

    # ---- unused
    heading(s, 1015, 1465, 385, 'UNUSED BALLS', 'GTP transceivers, thermal diode')
    x = 1130
    at = balls(s, x, 360, UNUSED, 1465, wires=False, long=40)
    for ball in 'D2 D1 B2 A2 B8 A8 B10 A10'.split():
        s.noerc((x, at[ball]))
    wire(s, (x, at['B4']), (1110, at['B4']), (1110, at['B11'] - 10))
    for ball in 'A4 B6 A6 A11 B11'.split():
        wire(s, (x, at[ball]), (1110, at[ball]))
    gnd(s, (1110, at['B11'] - 10))

    if s.ball:
        raise KitError('not drawn: %s' % sorted(s.ball))

    # ---- notes
    heading(s, 525, 975, 145, 'NOTES')
    para(s, 525, 30, 975, 140,
         '1. Each row: net, ball, signal name, package pin name ending in the bank number. The signal name is the port name in '
         'the XDC file, except for configuration (CCLK included), JTAG, XADC and unused balls.\n'
         '2. 3.3 V banks, CFGBVS high. XDC: CFGBVS VCCO, CONFIG_VOLTAGE 3.3, CONFIG_MODE SPIx4.\n'
         '3. PUDC_B high: the pull-ups of the I/O balls are off during configuration.\n'
         '4. After configuration, FCS_B and D00 to D03 are user I/O; CCLK is reached only through STARTUPE2. The microSD card has '
         'balls of its own; W18 is CSI_B, which master SPI does not use.\n'
         '5. UART names are seen from U2: TXD, RTS# and DTR# are inputs of U1; RXD and CTS# are outputs.\n'
         '6. VREFP and VREFN on GNDADC: the XADC uses its on-chip reference. VP and VN are not used.\n'
         '7. Unused GTP transceivers as in UG482: transmitters and clock inputs open, receivers on GND.\n'
         '8. F_SCL and F_SDA also serve STEMMA QT port X5. The I2C pull-ups are on the devices.')
    return s


if __name__ == '__main__':
    run(draw)
