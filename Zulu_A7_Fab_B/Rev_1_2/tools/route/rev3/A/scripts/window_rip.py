"""window_rip.py <out.json> x0,y0,x1,y1 NET[,NET...]: a local window rip -- every after_rip track of the given nets
with an end or its midpoint inside the window and every via of them inside it (board objects of base_cur or kept
pieces of the prep rip), as an extra rip file for build_model.py / compose_a.py."""
import json
import sys

import ageo as X


def main():
    out = sys.argv[1]
    x0, y0, x1, y1 = [float(v) for v in sys.argv[2].split(',')]
    nets = set(sys.argv[3].split(','))
    M = json.load(open(X.PREP + '/after_rip.json'))

    def inw(x, y):
        return x0 <= x <= x1 and y0 <= y <= y1
    T = [t for t in M['tracks'] if t['net'] in nets and (inw(t['x1'], t['y1']) or inw(t['x2'], t['y2']) or
                                                        inw((t['x1'] + t['x2']) / 2, (t['y1'] + t['y2']) / 2))]
    V = [v for v in M['vias'] if v['net'] in nets and inw(v['x'], v['y'])]
    json.dump({'remove': T, 'remove_vias': V, '_meta': {'window': [x0, y0, x1, y1], 'nets': sorted(nets)}},
              open(out, 'w', newline='\n'), indent=0)
    from collections import Counter
    print('window rip: %d tracks %s, %d vias %s -> %s' % (len(T), dict(Counter(t['net'] for t in T)), len(V),
                                                         dict(Counter(v['net'] for v in V)), out))


if __name__ == '__main__':
    main()
