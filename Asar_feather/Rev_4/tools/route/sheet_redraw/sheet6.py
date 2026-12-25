"""Sheet 7 of 7, asar_a7_6: FPGA power.  Left the balls of U1, in the middle and at the right the capacitors of each supply.

Same circuit as Fab B Rev 7 sheet 7 (same 49 capacitors on the same nets); the bank subtitles follow the Asar ball map."""
import re

from symbols import *

PITCH, FIRST = 60, 30                                     # capacitors: distance, first one from the start of its heading
COLUMN, WIDTH = (510, 1020), 445                          # left ends and width of the two columns
ROW = 900, 760, 620, 480, 340                             # rules of the headings
CASE = {22: '0805', 4.7: '0603', .47: '0201'}             # nominal uF and case size, as in the notes
UG483 = {'VCC1V0': (147, '147 uF (VCCINT 100, VCCBRAM 47)'), 'VCC1V8': (47, '47 uF (VCCAUX)'),
         'VCC3V3': (94, '94 uF (bank 0: 47, other banks: 47)')}
OUTPUT = {'VCC1V0': 'C84', 'VCC1V8': 'C82', 'VCC3V3': 'C80'}      # 22 uF at each regulator output, sheet 2


def natural(name):
    """Order of balls and references: A3 before A19."""
    return name[0], int(name[1:])


def capacitors(s, nets, net):
    """{reference: nominal uF} of the capacitors from this net to ground on a sheet."""
    return {p.ref: float(re.fullmatch(r'([\d.]+)uF', p.value.printed.split()[0])[1]) for p in s.parts.values()
            if re.fullmatch(r'C\d+', p.ref) and {nets[p.ref, n] for n in p.pins} == {net, 'GND'}}


def group(s, column, row, slot, text, net, refs, sub=None, end=None):
    """Capacitors of one supply below their heading: supply symbol, first capacitor and ground symbol in one line."""
    x0 = COLUMN[column] + slot * PITCH
    heading(s, x0, end or COLUMN[column] + WIDTH, ROW[row], text, sub)
    x, y = x0 + FIRST, ROW[row] - 40
    for i, ref in enumerate(refs):
        if s.before[ref, '1'] != net or s.before[ref, '2'] != 'GND':
            raise KitError('%s is not from %s to GND' % (ref, net))
        cap(s, ref, x + i * PITCH, y, first=net, length=30)
    if len(refs) > 1:
        for v in (y, y - 30):
            wire(s, (x, v), (x + (len(refs) - 1) * PITCH, v))
    rail(s, (x, y), net)
    gnd(s, (x, y - 30))


def balls(s, name, x, y, left, right, word):
    """Gate of U1: 140 wide, first pin row at y; left and right are lists of balls, None leaves a row free."""
    at = [{b: y - 10 * i for i, b in enumerate(v) if b} for v in (left, right)]
    p = s.parts[name]
    longer = {n: (q.xy[0] + 10 * DIRS[q.dir][0], q.xy[1] + 10 * DIRS[q.dir][1], q.dir, 30, None, None) for n, q in p.pins.items()}
    p.redraw([], longer)                                  # pins 30 long before the move: part and pins then make the same move
    ic(s, name, x, y - 10 * max(len(left), len(right)), x + 140, y + 10, left=at[0], right=at[1])
    kind = next(r for r in p.rec.kids if r.kind == 41 and r.get('Name') == 'Comment')
    kind.put('IsHidden', None)                            # the type of the FPGA, printed under the gate name
    s.dirty = True
    for q in p.texts:
        if q.name == 'Comment':
            q.place(x, y + 12, 'bl', font=TEXT, color=INK)
        elif q.name == 'POWER' and p.gate == 1:           # printed text of the first gate only
            q.place(x + 28, y + 23, 'bl', font=TEXT, color=INK)
    p.designator.place(x, y + 23, 'bl', font=(*TEXT, 'b'), color=INK)
    if p.gate != 1:
        s.text(x + 28, y + 23, word, 'bl', font=TEXT, color=INK)
    return p


def refs(a, b):
    return ['C%d' % i for i in range(a, b + 1)]


def draw(src):
    s = open_sheet(src, 6)
    P, before = s.parts, s.before
    by_name = {}
    for g in ('U1A', 'U1B', 'U1C'):
        for n, q in sorted(P[g].pins.items(), key=lambda v: natural(v[0])):
            by_name.setdefault(q.name, []).append(n)

    # ---- balls of the FPGA
    x0, x1, xl, xr = 35, 450, 140, 340
    heading(s, x0, x1, ROW[0], 'FPGA U1, SUPPLIES', '%d balls' % len(P['U1A'].pins))
    left, right = [], []
    for v in ('VCCINT', 'VCCBRAM', 'VCCAUX', 'VCCBATT'):
        left += by_name[v] + [None] * (6 if v == 'VCCBRAM' else 1)
    for v in ('0', '14', '16', '34', '35'):
        right += by_name['VCCO_' + v] + [None]
    U = balls(s, 'U1A', 170, 850, left[:-1], right[:-1], 'POWER').pins
    for net, x in (('VCC1V0', xl), ('VCC1V8', xl), ('VCC3V3', xr)):
        ys = [q.xy[1] for n, q in U.items() if before['U1', n] == net]
        wire(s, (x, max(ys)), (x, min(ys)))
        rail(s, (x, max(ys)), net)

    def ground(name, x, y, a, b, word):
        """Both rows of balls on one bus round the lower edge of the body, one ground symbol in the middle."""
        balls(s, name, x, y, a, b, word)
        low = y - 10 * max(len(a), len(b)) - 10
        wire(s, (x - 30, y), (x - 30, low), (x + 170, low), (x + 170, y))
        gnd(s, (x + 70, low))

    heading(s, x0, x1, ROW[3], 'FPGA U1, GROUND', '%d balls' % len(P['U1B'].pins))
    g = by_name['GND']
    ground('U1B', 170, ROW[3] - 50, g[:26], g[26:], 'GROUND')
    heading(s, COLUMN[0], COLUMN[0] + WIDTH, ROW[4], 'FPGA U1, UNUSED GTP: SUPPLIES AND MGTRREF', '%d balls' % len(P['U1C'].pins))
    ground('U1C', COLUMN[0] + 150, ROW[4] - 50, by_name['MGTAVCC'], by_name['MGTAVTT'] + by_name['MGTRREF'], 'BANK 216')

    # ---- capacitors, large to small; the subtitles name what each bank serves (ball map on sheet 6)
    half = [c + 135 for c in COLUMN]                      # end of the short headings
    group(s, 0, 0, 0, 'VCCINT', 'VCC1V0', ['C85', 'C140', *refs(87, 91)], 'core logic')
    group(s, 1, 0, 0, 'VCCBRAM', 'VCC1V0', ['C86', 'C92'], 'block RAM', half[1])
    group(s, 1, 0, 3, 'VCCAUX', 'VCC1V8', refs(93, 96), 'auxiliary circuits')
    group(s, 0, 1, 0, 'BANK 14', 'VCC3V3', [*refs(98, 100), *refs(107, 110)], 'header, I2C, UART, flash, microSD, LEDs, button, clock')
    group(s, 1, 1, 0, 'BANK 16', 'VCC3V3', [*refs(101, 102), *refs(111, 114)], 'header, UART, SDRAM')
    group(s, 0, 2, 0, 'BANK 34', 'VCC3V3', [*refs(103, 104), *refs(115, 118)], 'SDRAM')
    group(s, 1, 2, 0, 'BANK 35', 'VCC3V3', [*refs(105, 106), *refs(119, 122)], 'SDRAM, analog inputs')
    group(s, 0, 3, 0, 'BANK 0', 'VCC3V3', ['C97'], 'configuration', half[0])
    group(s, 0, 3, 3, 'VCC1V0 BULK', 'VCC1V0', refs(141, 143))
    group(s, 1, 3, 0, 'VCC1V8 BULK', 'VCC1V8', ['C144'], None, half[1])
    group(s, 1, 3, 3, 'VCC3V3 BULK', 'VCC3V3', refs(145, 146))

    # ---- sums, taken from the values of the parts on this sheet and on sheet 2
    supplies = kit.load(os.path.join(src, FILE % 1 + '.SchDoc'))
    there = supplies.netmap()
    rows = [('Rail', '22 uF capacitors', 'Fitted', 'Required by UG483, Table 2-2')]
    for net, (least, asked) in UG483.items():
        big = [r for r, v in capacitors(s, before, net).items() if v == 22]
        out = capacitors(supplies, there, net)
        if out.get(OUTPUT[net]) != 22:
            raise KitError('%s is not the 22 uF output capacitor of %s on sheet 2: %s' % (OUTPUT[net], net, out))
        if 22 * len(big) + 22 < least:
            raise KitError('%s: %d uF with %s, below %d uF' % (net, 22 * len(big) + 22, OUTPUT[net], least))
        rows.append((net, ', '.join(sorted(big, key=natural)), '%d uF' % (22 * len(big)), asked))
    core = sum(capacitors(s, before, 'VCC1V0').values()) + sum(capacitors(supplies, there, 'VCC1V0').values())
    for net in UG483:
        for ref, v in capacitors(s, before, net).items():
            if CASE.get(v) not in P[ref].lib:
                raise KitError('%s: %g uF in case %s' % (ref, v, P[ref].lib))
    heading(s, COLUMN[1], COLUMN[1] + WIDTH, ROW[4], 'BULK CAPACITANCE', 'nominal values')
    low = table(s, COLUMN[1], ROW[4] - 12, (55, 155, 50, 185), rows)
    para(s, COLUMN[1], low - 50, COLUMN[1] + WIDTH, low - 8,
         'Pairs of 22 uF 0805 parts stand in for the 47 uF and 100 uF parts of the table.\n'
         'With the 22 uF at the output of each regulator (%s, %s, %s on sheet 2) every rail meets it.\n'
         'The 4.7 uF and 0.47 uF counts are those of the table.' % tuple(OUTPUT.values()))

    # ---- notes
    heading(s, x0, COLUMN[0] + WIDTH, 100, 'NOTES')
    para(s, x0, 33, COLUMN[0] + WIDTH, 95,
         '1. Do not add capacitance to VCC1V0: the rail carries about %.0f uF, but the data sheet of its regulator U7 (SC189) advises '
         '30 uF at most for a safe start-up.\n'
         '2. All I/O banks run at 3.3 V: use only I/O standards for a 3.3 V supply, for example LVCMOS33.\n'
         '3. The GTP transceivers (bank 216) are not used: their supplies and MGTRREF are on GND, as UG482 allows.\n'
         '4. VCCBATT is on VCC1V8: an encryption key in the battery-backed memory of U1 is lost at power-off.\n'
         '5. The XADC supply VCCADC and its filter are on sheet 6.\n'
         '6. Case sizes: 22 uF 0805, 4.7 uF 0603, 0.47 uF 0201.' % core)
    return s


if __name__ == '__main__':
    run(draw)
