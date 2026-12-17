"""i2c_load.py : loading of an X5 tap behind the 200 ohm Pmod resistors.  Lumped RC; C values marked (est) are estimates, not measured."""
VDD, RS, RP = 3.3, 200.0, 4700.0
CT = 0.12            # pF/mm, 0.0762 mm track between planes / over a plane (est)
def cap(conn_mm, fpga_mm, cable_mm=200, dev=10.0, pmod=0.0):
    """pF: tracks, vias 3 x 0.4, J1 hole 1.5, X5 land + contact 1.0 (all est), FPGA pin 8 (est), cable 0.08 pF/mm (est), one target 10 (I2C max)"""
    return CT * (conn_mm + fpga_mm) + 1.2 + 1.5 + 1.0 + 8.0 + 0.08 * cable_mm + dev + pmod
for name, sda, scl in (('3/4', (14.38, 20.90), (14.72, 13.05)), ('9/10', (25.57, 8.77), (19.96, 13.13))):
    for sig, (a, b) in (('SDA', sda), ('SCL', scl)):
        for rp2, what, dev, pm in ((None, 'one target', 10, 0), (10e3, 'one target with its own 10k', 10, 0), (None, 'two targets + 200 mm more cable', 36, 0), (4700., 'same, with a second 4.7k', 36, 0)):
            r = RP if rp2 is None else RP * rp2 / (RP + rp2); c = cap(a, b, 200, dev, pm)
            i = VDD / (r + RS + 25)
            print('pins %-4s %s %-34s C %5.1f pF  Rp %4.0f  tr(30-70%%) %4.0f ns  low driven by FPGA: %.2f mA, bus %.3f V; by target: %.2f mA' % (
                name, sig, what, c, r, .8473 * (r) * c * 1e-3, i * 1e3, i * (RS + 25), (VDD - .1) / r * 1e3))
print('C limit at Rp 4.7k: %.0f pF for 300 ns (400 kHz), %.0f pF for 1000 ns (100 kHz), %.0f pF for 120 ns (1 MHz)' % tuple(t / .8473 / 4.7 for t in (300, 1000, 120)))
print('lowest total pull-up for bus low <= 0.40 V from the FPGA side: %.0f ohm; for VIL 0.99 V: %.0f ohm' % tuple((RS + 25) * (VDD - v) / v for v in (.4, .99)))
