"""result.py -- planner B: measured numbers for RESULT.md from a gate run + the twin plan.

    python -B result.py <gate_out_dir> <plan.json>
"""
import hashlib
import json
import math
import os
import sys
from collections import Counter

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import blib as B  # noqa: E402

L = B.L


def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


def main():
    gd, pp = sys.argv[1], sys.argv[2]
    g = json.load(open(os.path.join(gd, 'gate.json')))
    P = json.load(open(pp))
    print('verdict', g['verdict'])
    for k, c in g['checks'].items():
        print('%-5s %-17s %s' % (c['status'], k, c['summary']))
    for f in (B.BASE_MOVED, pp, os.path.join(HERE, 'spots.json')):
        print('md5', md5(f), f)
    sp = lambda v: tuple(L.span(v)[i] for i in (0, -1))  # noqa: E731
    print('tracks removed', len(P['remove']), 'added', len(P['tracks']))
    print('vias removed by span', dict(Counter(sp(v) for v in P['remove_vias'])))
    print('vias added by span', dict(Counter(sp(v) for v in P['vias'])))
    nets = sorted({o['net'] for k in ('remove', 'remove_vias', 'tracks', 'vias') for o in P[k]})
    print('nets touched', len(nets), nets)
    tl = lambda ts: sum(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) for t in ts)  # noqa: E731
    for n in nets:
        print('  %-8s -%2d t (%.2f mm) +%2d t (%.2f mm)  -%d v +%d v' % (
            n, sum(1 for t in P['remove'] if t['net'] == n), tl([t for t in P['remove'] if t['net'] == n]),
            sum(1 for t in P['tracks'] if t['net'] == n), tl([t for t in P['tracks'] if t['net'] == n]),
            sum(1 for v in P['remove_vias'] if v['net'] == n), sum(1 for v in P['vias'] if v['net'] == n)))
    j = g['checks']['jtag']
    print('jtag', j['summary'])


if __name__ == '__main__':
    main()
