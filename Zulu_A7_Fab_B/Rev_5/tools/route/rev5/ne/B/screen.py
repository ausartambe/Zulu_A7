"""B/screen.py <out.json> [workers] -- all six maps of {SDA, SCL, LED2} on {P19, M19, M18}, routed on B's nudged copper (build.nudge: BTN,
CHAN-CLK, LED0_R, CHAN22 already moved), both I2C orders, at 0.10 mm and where blocked at 0.09; then LED2 to R84.  Cheapest complete result."""
import concurrent.futures as cf
import itertools
import json
import sys
sys.dont_write_bytecode = True
import build as BB  # noqa: E402
import study_lanes as Q  # noqa: E402
from build import Design, L3, P, T, X  # noqa: E402
ESC = (53.325, 12.425)             # M19's escape is drawn by hand up to here (the 25 um raster cannot see its 0.100 mm gaps)


def run(a):
    sda, scl, led, first = a
    s = BB.spec(r26=True); s['pin_map'] = {sda: BB.SDA, scl: BB.SCL, led: 'LED2'}
    D = Design(s)
    P.pmod(D); P.cts(D); P.rxd(D)
    for n in ('FT-PWREN#', 'UART_FT_DTR#', 'LED2'):
        D.drop(n)
    BB.nudge(D); X.power(D); X.pullups(D)
    if led != 'M19':
        n = s['pin_map']['M19']
        D.line(n, T, (50.9, 10.8999), (51.0501, 11.05), (51.908, 11.05), (52.0, 11.142)); D.via(n, 'stop', 52.0, 11.142)
        D.line(n, L3, (52.0, 11.142), (52.028, 11.142), (53.306, 12.42), ESC)
    o = {'SDA': sda, 'SCL': scl, 'LED2': led, 'first': first}
    for n in (first, 'SCL' if first == 'SDA' else 'SDA'):
        net, ball = 'I2C-' + n, sda if n == 'SDA' else scl
        src = [('pad', 'U1', ball)]
        if ball == 'M19':
            src = [('pt', L3) + ESC]
        for c in (0.10, 0.09):
            r = D.search(net, src, X.END[net], Q.WIN, clear=c, margin=0.002 if c > .095 else 0.0)
            if r:
                break
        if not r:
            o['blocked'] = n + ': ' + str(D.why)
            return o
        o[n + '_r'] = {'clear': c, 'len': round(r[0] + (3.1 if ball == 'M19' else 0), 1), 'vias': r[1] + (2 if ball == 'M19' else 0), 'path': r[2]}
    r = Q.led2(D, led)
    if not r:
        o['blocked'] = 'LED2'
        return o
    o['led2'] = {k: r[k] for k in ('clear', 'len', 'holes')}
    o['vias'] = o['SDA_r']['vias'] + o['SCL_r']['vias'] + r['holes']
    return o


if __name__ == '__main__':
    J = [m + (f,) for m in itertools.permutations(('P19', 'M19', 'M18')) for f in ('SDA', 'SCL')]
    with cf.ProcessPoolExecutor(int(sys.argv[2]) if len(sys.argv) > 2 else 4) as ex:
        R = list(ex.map(run, J))
    json.dump(R, open(sys.argv[1], 'w', newline='\n'), indent=1)
    for o in R:
        print(o['SDA'], o['SCL'], o['LED2'], o['first'], 'BLOCKED ' + o['blocked'] if 'blocked' in o else 'vias %d' % o['vias'],
              ' | '.join('%s %s mm %s vias @%s' % (n, o[n]['len'], o[n]['vias'], o[n]['clear']) for n in ('SDA_r', 'SCL_r') if n in o), o.get('led2', ''))
