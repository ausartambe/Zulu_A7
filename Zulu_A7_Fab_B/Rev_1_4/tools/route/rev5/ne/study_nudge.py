"""study_nudge.py [workers] -- the pair screen of study_lanes.py again, with the two kept nets that pinch U1's east exit allowed to
move LOCALLY: BTN between ball N19 and its buried via (54.6, 12.8), CHAN-CLK between ball P18 and its buried via (53.1, 10.85).
All 24 routing orders of the four wires, cheapest total.  Writes study_nudge_results.json; prints."""
import concurrent.futures as cf
import itertools
import json
import os
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from study_lanes import Design, L, design, go  # noqa: E402,F401
from alib import L3  # noqa: E402
LOC = {'BTN': ('N19', (54.6, 12.8)), 'CHAN-CLK': ('P18', (53.1, 10.85))}
BOX = (50.0, 9.5, 55.0, 13.2)


def loosen(D, nets=('BTN', 'CHAN-CLK')):
    """take the local copper between ball and buried via out (the vias at the far end stay)"""
    for n in nets:
        x, y = LOC[n][1]
        vi = [v for v in D.vi if v['net'] == n and abs(v['x'] - x) + abs(v['y'] - y) < .002]
        D.drop(n, (49.8, 9.8, 54.62, 12.82))
        D.tr += [t for t in D.M['tracks'] if t['net'] == n and t['layer'] == 'L4-SIG' and t not in D.tr]
        D.vi += [v for v in vi if v not in D.vi]


def local(D, n):
    ball, (x, y) = LOC[n]
    for c in (0.10, 0.09):
        r = D.search(n, [('pad', 'U1', ball)], [('pt', L3, x, y)], (49.6, 9.3, 55.4, 13.6), clear=c, margin=0.002 if c > .095 else 0.0)
        if r:
            return dict(clear=c, len=r[0], holes=r[1], path=r[2], cost=round(D.rr.total, 2))
    return None


def run(a):
    case, sda, scl, order = a
    led = ({'P19', 'M19', 'M18'} - {sda, scl}).pop()
    D = design(case, {sda: 'I2C-SDA', scl: 'I2C-SCL', led: 'LED2'})
    loosen(D)
    o = {'case': case, 'SDA': sda, 'SCL': scl, 'LED2': led, 'order': order, 'r': {}}
    for n in order:
        r = local(D, n) if n in LOC else go(D, 'I2C-' + n, sda if n == 'SDA' else scl, '3' if n == 'SDA' else '4')
        if not r:
            o['blocked'] = n
            return o
        o['r'][n] = r
    o['cost'] = round(sum(r['cost'] for r in o['r'].values()), 2)
    return o


if __name__ == '__main__':
    jobs = [(c, s, u, q) for c in 'bd' for s, u in (('P19', 'M19'), ('M19', 'P19'), ('M19', 'M18'), ('M18', 'M19'))
            for q in itertools.permutations(('SDA', 'SCL', 'BTN', 'CHAN-CLK'))]
    with cf.ProcessPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 5) as ex:
        R = list(ex.map(run, jobs))
    out = []
    for c, s, u in sorted({j[:3] for j in jobs}):
        ok = sorted((o for o in R if (o['case'], o['SDA'], o['SCL']) == (c, s, u) and 'cost' in o), key=lambda o: o['cost'])
        print('== %s SDA %s SCL %s: %d of 24 orders complete' % (c, s, u, len(ok)))
        for o in ok[:2]:
            out.append(o)
            print('  cost %.1f order %s' % (o['cost'], o['order']))
            for n in ('SDA', 'SCL', 'BTN', 'CHAN-CLK'):
                r = o['r'][n]
                print('     %-8s %.1f mm %d holes @%.2f  %s' % (n, r['len'], r['holes'], r['clear'], r['path']))
    json.dump(out, open(os.path.dirname(os.path.abspath(__file__)) + '/study_nudge_results.json', 'w', newline='\n'), indent=1)
