"""Check the Rev 5 pin file (vivado/zulu_a7_fab_b_rev5_pins.xdc) and IO harness against the schematic, ball by ball.

    python -B tools/stemma5_pins_check.py [--sch <folder with the SchDocs>] [--io <Vivado report_io file>] [--log <run log>]

Exit code 0 = every check passed.  Reads only.
The netlist comes from Asar_feather/Rev_1/tools/sch_netlist.py.  If the schematic is still the Rev 4 one (net FT-PWREN#
present), the five plan D pin changes are applied to the netlist in memory first; if it is the Rev 5 one, it is used as it is.
Package data (which balls exist, their names and banks) comes from vivado/zulu_a7_io.rpt, or from --io when given.
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REV = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(REV))
sys.path.insert(0, os.path.join(REPO, 'Asar_feather', 'Rev_1', 'tools'))
import sch_netlist  # noqa: E402

CHANGES = {('U1', 'P19'): ('FT-PWREN#', 'I2C-SDA'), ('U1', 'M19'): ('LED2', 'I2C-SCL'),
           ('U1', 'M18'): ('UART_FT_DTR#', 'LED2'), ('U2', '60'): ('FT-PWREN#', None),
           ('U2', '43'): ('UART_FT_DTR#', None)}
NO_PORT = {'G3': 'AIN15_P', 'G2': 'AIN15_N', 'H2': 'AIN16_P', 'J2': 'AIN16_N', 'E18': 'PUDC_B'}
bad = []


def check(ok, text):
    print('%-4s %s' % ('ok' if ok else 'FAIL', text))
    if not ok:
        bad.append(text)


def port(net):
    return net.replace('#', '_N').replace('-', '_')


def io_report(path):
    """{ball: [signal, pin name, use, standard, bank, drive, slew, voltage, constraint, pull]}"""
    out = {}
    for line in open(path, encoding='latin-1'):
        if re.match(r'\| [A-Z]+\d+ +\|', line):
            c = [s.strip() for s in line.split('|')]
            out[c[1]] = [c[2], c[4], c[5], c[6], c[7], c[8], c[9], c[12], c[13], c[14]]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sch', default=os.path.join(REV, 'Imported zulu_a7.PrjPcb'))
    ap.add_argument('--xdc', default=os.path.join(REV, 'vivado', 'zulu_a7_fab_b_rev5_pins.xdc'))
    ap.add_argument('--top', default=os.path.join(REV, 'vivado', 'zulu_a7_fab_b_rev5_top.v'))
    ap.add_argument('--io')
    ap.add_argument('--log')
    a = ap.parse_args()

    nets = sch_netlist.build(a.sch)
    pin = {p: n for n, v in nets.items() for p in v}
    pins_of = {}
    if 'FT-PWREN#' in nets:
        print('schematic: Rev 4 netlist, the five plan D pin changes applied in memory')
        for p, (old, new) in CHANGES.items():
            check(pin[p] == old, '%s-%s is %s in the Rev 4 schematic' % (p + (old,)))
            pin[p] = new or 'N$%s-%s' % p
    else:
        print('schematic: Rev 5 netlist, used as it is')
        for p, (old, new) in CHANGES.items():
            n = pin.get(p)
            alone = n is None or (n.startswith('N$') and len(nets[n]) == 1)
            check(n == new if new else alone, '%s-%s is %s' % (p + (new or 'unconnected',)))
    for p, n in pin.items():
        pins_of.setdefault(n, []).append(p)
    check('FT-PWREN#' not in pins_of and 'UART_FT_DTR#' not in pins_of, 'nets FT-PWREN# and UART_FT_DTR# are gone')
    check(pin[('U1', 'N19')] == 'BTN', 'BTN is on N19')

    spec = os.path.join(HERE, 'route', 'rev5', 'stemma', 'D', 'spec.json')
    if os.path.exists(spec):
        s = json.load(open(spec))
        check(s['pin_map'] == {k[1]: v[1] for k, v in CHANGES.items() if k[0] == 'U1'}, 'D/spec.json has the same pin map')
        base = json.load(open(os.path.join(HERE, 'route', 'rev5', 'stemma', 'base.json')))
        pcb = {p['pad']: p['net'] for p in base['pads'] if p['ref'] == 'U1'}
        diff = {b for b, n in pcb.items() if (s['pin_map'].get(b) or n) != pin[('U1', b)]
                and not pin[('U1', b)].startswith('N$')}
        check(len(pcb) == 238 and not diff, 'U1 pads of the Rev 4 board plus D/spec.json pin_map agree (%d pads) %s'
              % (len(pcb), sorted(diff) or ''))

    pkg = io_report(a.io or os.path.join(REPO, 'vivado', 'zulu_a7_io.rpt'))
    user = {b for b, c in pkg.items() if c[1].startswith('IO_')}
    check(len(user) == 106, 'the package has 106 user I/O balls (%d)' % len(user))

    xdc = open(a.xdc).read()
    rows = re.findall(r'^set_property -dict \{PACKAGE_PIN (\S+) +IOSTANDARD (\S+)([^}]*)\} \[get_ports \{(\S+)\}\]  '
                      r';# (\S+)  bank (\d+)  (\S+)$', xdc, re.M)
    check(len(rows) == len(re.findall(r'^[^#\n]*PACKAGE_PIN', xdc, re.M)) == 101, '%d PACKAGE_PIN lines read' % len(rows))
    balls = {r[0]: r for r in rows}
    check(len(balls) == len({r[3] for r in rows}) == len(rows), 'no ball and no port is used twice')
    wrong = [r for r in rows if not (pin.get(('U1', r[0])) == r[4] and port(r[4]) == r[3] and r[1] == 'LVCMOS33'
                                     and pkg[r[0]][1] == r[6] and pkg[r[0]][1].endswith('_' + r[5]))]
    check(not wrong, 'all %d balls: schematic net, port name, LVCMOS33, pin name and bank agree %s'
          % (len(rows), [(r[0], r[3], pin.get(('U1', r[0]))) for r in wrong] or ''))
    left = {b: pin.get(('U1', b)) for b in user - set(balls)}
    check(left == NO_PORT and set(balls) <= user, '101 + 5 = 106 user balls; without a port: %s' % sorted(left.items()))
    vcco = {b: pin[('U1', b)] for b, c in pkg.items() if c[1].startswith(('VCCO_', 'CFGBVS'))}
    check(set(vcco.values()) == {'VCC3V3'}, '%d VCCO balls and CFGBVS are on VCC3V3' % (len(vcco) - 1))
    check(not re.search(r'^[^#\n]*PULL(UP|DOWN|TYPE)', xdc, re.M), 'no pull constraint')

    top = open(a.top).read()
    ports = dict((m[1], m[0]) for m in re.findall(r'^  (input|output|inout) +wire (\w+),?$', top, re.M))
    check(set(ports) == {r[3] for r in rows}, 'harness ports = XDC ports (%d)' % len(ports))
    used = [p for p in ports if len(re.findall(r'\b%s\b' % p, re.sub(r'//.*', '', top))) < 2]
    check(not used, 'every harness port is used in the logic %s' % (used or ''))
    for p in ('I2C_SCL', 'I2C_SDA'):
        check(ports.get(p) == 'inout' and re.search(r"assign %s = \w+ \? 1'b0 : 1'bz;" % p, top) is not None,
              '%s is inout and drives 0 or Z only' % p)

    if a.io:
        wrong = [(b, c) for b, c in pkg.items() if b in user and not (
            (c[0] == balls[b][3] and c[3] == 'LVCMOS33' and c[8] == 'FIXED') if b in balls else c[0] == '')]
        wrong += [(b, c) for b, c in pkg.items() if b not in user and c[0] in ports]
        check(not wrong, 'Vivado IO report: 101 ports placed, FIXED, LVCMOS33, on these balls %s' % (wrong or ''))
        for b in ('P19', 'M19', 'M18', 'N19'):
            print('     ', b, pkg[b])
    if a.log:
        t = open(a.log, encoding='latin-1').read()
        n = [len(re.findall(r'^%s:' % k, t, re.M)) for k in ('ERROR', 'CRITICAL WARNING', 'WARNING')]
        check(n[:2] == [0, 0], 'Vivado log: %d errors, %d critical warnings, %d warnings' % tuple(n))
    print('PASS' if not bad else 'FAIL: %d' % len(bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
