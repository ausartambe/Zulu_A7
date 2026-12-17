"""study_pos.py [d,d,...] -- J1 shifts and NE sites of X5: placement + minimum rip through the gate (open nets are expected, the
geometry checks are what counts).  Work files in $NE_SCRATCH/pos; prints.  python -B study_pos.py"""
import concurrent.futures as cf
import json
import os
import subprocess
import sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE + '/harness', HERE]
import r5lib as L  # noqa: E402
import place_ne as P  # noqa: E402
DS = [float(v) for v in sys.argv[1].split(',')] if len(sys.argv) > 1 else [-1.27, -2.04, -2.54, -3.05, -3.81]
SHOW = ('bodies', 'hand_gap', 'webs', 'silk', 'edge', 'margins', 'relief', 'holes', 'drc', 'through_smd', 'planes')


def run(c):
    d, s = c
    o = '%s/pos/%s_%s' % (L.SCRATCH, d, s)
    spec = {'j1_d': d, 'x5': s}
    rt, rv = P.place(spec, o)[2:]
    json.dump(spec, open(o + '/spec.json', 'w'))
    subprocess.run([sys.executable, '-B', HERE + '/gate_ne.py', '%s %s' % c, o + '/spec.json', o + '/rip_min.json', o], capture_output=True, text=True)
    return c, json.load(open(o + '/gate.json'))['checks'], sorted({x['net'] for x in rt + rv}), len(rt), len(rv)


if __name__ == '__main__':
    with cf.ThreadPoolExecutor(4) as ex:
        R = list(ex.map(run, [(d, s) for d in DS for s in L.SITES]))
    for c, g, nets, a, b in R:
        print('=====', c, 'minimum rip %d tracks + %d vias: %s' % (a, b, nets))
        for k in SHOW:
            print(' %-11s %s %s' % (k, g[k]['status'], g[k]['summary'][:430]))
            for x in g[k]['problems'][:6] + g[k]['warnings'][:4]:
                print('       ', x[:230])
