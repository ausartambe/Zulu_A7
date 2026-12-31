"""finish_pdf.py  -- docs/rev7_finishing_pass.pdf: the board before and after the finishing pass, from docs/rev7_compare/finish_*.png.
Page 1 and 2 = Top and Bottom, page 3 = what changed, in a short table."""
import os
import pymupdf as F
D = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/../../../docs') + '/'
W, H = 842, 1050; INK = (.12, .12, .12); GREY = (.42, .42, .42)
TITLE = 'Zulu A7 Fab B Rev 7: finishing pass of 2026-12-24'
ROWS = [('0603 capacitor bank', 'no solder mask between a 3.3 V and a 1.0 V row', '0.15 mm mask web'),
        ('U2 core, PLL and PHY pins', 'capacitors 9 to 15 mm away', '0.8 to 3.1 mm; pin 64 6.6 mm'),
        ('FPGA core supply, L3 to the balls', '58.5 mOhm', 'about 25 mOhm'),
        ('Battery path, X4 to the charger', '50.5 mOhm', '31 mOhm'),
        ('Switch nodes of the charger supply', 'four hop to L4 and back', 'three on Bottom only, PWR_SW1 still hops'),
        ('12 MHz clock behind its series resistor', '52 mm', '18 mm'),
        ('Ground fill on Top / Bottom', 'none', '534 / 535 mm2, 78 stitching vias'),
        ('Teardrops', 'none', '770'),
        ('Tracks / vias', '2679 / 1013', '2550 / 1084'),
        ('Track length', '4553 mm', '4308 mm'),
        ('Printed names', 'J1, X4, X5 and JTAG without names', 'JTAG, BAT + and -, I2C, PMOD, GND, 3V3'),
        ('Layer stack in the file', 'JLCPCB values', 'the thicknesses agreed with PCBWay'),
        ('Altium DRC', '0 violations, 0 warnings', '0 violations, 0 warnings')]


def main():
    doc = F.open()
    for s in ('top', 'bottom'):
        pg = doc.new_page(width=W, height=H); im = D + 'rev7_compare/finish_%s.png' % s; x = F.Pixmap(im); w = W - 60; h = w * x.height / x.width
        pg.insert_text((30, 40), TITLE, fontsize=16, fontname='hebo', color=INK)
        pg.insert_image(F.Rect(30, 58, 30 + w, 58 + h), filename=im)
        pg.insert_text((30, 58 + h + 18), 'Copper seen through the green mask, drawn from the saved board file.', fontsize=9, fontname='helv', color=GREY)
    pg = doc.new_page(width=W, height=H); pg.insert_text((30, 40), TITLE, fontsize=16, fontname='hebo', color=INK); y = 76
    for i, r in enumerate([('', 'Before', 'After')] + ROWS):
        for x, t in zip((30, 300, 560), r): pg.insert_text((x, y), t, fontsize=10.5, fontname='hebo' if i == 0 or x == 30 else 'helv', color=INK)
        pg.draw_line((30, y + 8), (W - 30, y + 8), color=(.8, .8, .8), width=.6); y += 26
    pg.insert_text((30, y + 8), 'Resistances are computed from the layout, not measured on a board.', fontsize=9, fontname='helv', color=GREY)
    doc.save(D + 'rev7_finishing_pass.pdf', garbage=4, deflate=True, deflate_images=True); print(D + 'rev7_finishing_pass.pdf', doc.page_count, 'pages')


if __name__ == '__main__': main()
