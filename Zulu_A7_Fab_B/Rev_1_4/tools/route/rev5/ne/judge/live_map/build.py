"""build.py -- judge's proof of a polish order: approach C (I2C on Top only, no via) with the APPLIED pin map SDA = P19, SCL = M19, LED2 = M18.
The two lanes of C stay; only the nets on them change places.  At X5 the inner line (SCL) turns west through the gap between pads 2 and 3 and
reaches pad 4 from the west, the outer line (SDA) enters pad 3 from the east: no crossing, no via.  SCL then encloses pad 3, so the SDA
pull-up R137 sits on the outer line at the south-west corner of J1.   usage: build.py [addon]"""
import importlib.util, json, os, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); NE = os.path.dirname(os.path.dirname(HERE)); sys.path.insert(0, NE)
s = importlib.util.spec_from_file_location('cbuild', os.path.join(NE, 'C', 'build.py')); C = importlib.util.module_from_spec(s); s.loader.exec_module(C)
from alib import Design, T
import pmod_ne as P
SDA, SCL = 'I2C-SDA', 'I2C-SCL'; W = .1016
def r0201(ref, pat, x, y, n1, n2): return {'ref': ref, 'pattern': pat, 'x': x, 'y': y, 'rot': 90, 'layer': 'TOP', 'nets': {'1': n1, '2': n2}}
PARTS = [r0201('R137', 'R0201', 61.50, 6.90, 'VCC3V3', SDA), r0201('R138', 'R0201', 62.2, 23.4, SCL, 'VCC3V3'), r0201('C169', 'C0201', 61.35, 20.8, 'GND', 'VCC3V3')]
def i2c(D):
    D.line(SCL, T, (50.9, 10.9), (51.4, 10.9), (52.15, 11.65), (57.485, 11.65), (58.335, 10.8), (59.38, 10.8), (62.435, 7.745), (62.7, 7.745))
    D.line(SCL, T, (62.7, 7.745), (67.445, 7.745), (67.6, 7.9), (67.6, 17.55), (67.45, 17.7), (65.3, 17.7), (65.1, 17.9), (65.1, 21.4), (64.9, 21.6),
           (62.4, 21.6), (62.2, 21.8), (62.2, 23.1), (63.405, 23.1), w=W)
    D.line(SDA, T, (50.9, 9.9), (50.97, 9.97), (53.78, 9.97), (53.9, 9.85), (53.9, 8.45), (54.0, 8.35), (57.8, 8.35), (59.15, 9.7), (60.23, 9.7),
           (60.83, 9.1), (60.83, 8.98), (62.315, 7.495), (62.7, 7.495))
    D.line(SDA, T, (62.7, 7.495), (67.565, 7.495), (67.86, 7.79), (67.86, 17.65), (67.56, 17.95), (65.55, 17.95), (65.35, 18.15), (65.35, 21.8),
           (65.05, 22.1), (63.405, 22.1), w=W)
    D.line(SDA, T, (61.5, 7.2), (61.5, 7.3), (62.005, 7.805))
def power(D):
    D.cutvia('GND', 57.65, 11.05); D.via('GND', 'thru', 57.625, 11.05)      # 0.025 west: SCL then has 0.10 to both vias it passes between
    D.line('VCC3V3', T, (61.35, 21.1), (63.405, 21.1), w=.25); D.line('VCC3V3', T, (61.75, 21.1), (61.75, 21.5), w=.2); D.via('VCC3V3', 'thru', 61.75, 21.5)
    D.line('VCC3V3', T, (62.2, 23.7), (62.2, 24.3), w=.2); D.via('VCC3V3', 'thru', 62.2, 24.3)
    D.line('VCC3V3', T, (61.5, 6.6), (62.05, 6.05), (62.4, 6.05), w=.2); D.via('VCC3V3', 'thru', 62.4, 6.05)
    D.line('GND', T, (61.35, 20.5), (61.55, 20.3), (63.0, 20.3), (63.2, 20.1), (64.65, 20.1), w=.2); D.via('GND', 'thru', 64.65, 20.1)
    for y in (18.8, 24.4): D.line('GND', T, (66.05, y), (67.28, y), w=.3); D.via('GND', 'thru', 66.05, y)
def make(addon):
    spec = json.loads(json.dumps(C.SPEC)); spec['pin_map'] = {'P19': SDA, 'M19': SCL, 'M18': 'LED2'}; spec['new_parts'] = PARTS
    if addon: spec['parts'].update({k: P.PARTS[k] for k in ('R93', 'R94')})
    D = Design(spec); P.pmod(D, r26=False)
    if addon: P.cts(D); P.rxd(D)
    for n in C.SPEC['drop_nets']+['LED2']: D.drop(n)
    C.ja7(D); C.ja4(D); i2c(D); power(D); C.led2(D); return spec, D
pre = 'addon_' if sys.argv[1:] == ['addon'] else ''; S, D = make(bool(pre))
json.dump(S, open(HERE+'/%sspec.json' % pre, 'w', newline='\n'), indent=1); json.dump(D.plan(), open(HERE+'/%splan.json' % pre, 'w', newline='\n'), indent=0)
