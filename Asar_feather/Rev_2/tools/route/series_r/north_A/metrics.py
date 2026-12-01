"""Per-bit copper metrics: python metrics.py <model_after> [model_before (default ../model_base.json)]
SDRAM-Dn: track length (U3 ball pad to R pad 1) and vias; Dn: total track length and via count, before and after.
Track length is the sum of segment lengths of the net (each net is a tree after pruning)."""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def stats(M, net):
    L = sum(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) for t in M['tracks'] if t['net'] == net)
    by = {}
    for t in M['tracks']:
        if t['net'] == net:
            by[t['layer']] = by.get(t['layer'], 0) + math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1'])
    V = [v for v in M['vias'] if v['net'] == net]
    return L, len(V), by


def main():
    A = json.load(open(sys.argv[1]))
    B = json.load(open(sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, '..', 'model_base.json')))
    print('%-4s %10s %6s | %10s %6s -> %10s %6s  %s' % ('bit', 'SDRAM-Dn', 'vias', 'Dn before', 'vias', 'Dn after',
                                                       'vias', 'after by layer'))
    rows = []
    for n in range(8):
        s = stats(A, 'SDRAM-D%d' % n)
        b = stats(B, 'D%d' % n)
        a = stats(A, 'D%d' % n)
        rows.append(dict(bit=n, sdram_len=round(s[0], 3), sdram_vias=s[1], dn_before=round(b[0], 3), vias_before=b[1],
                         dn_after=round(a[0], 3), vias_after=a[1]))
        print('D%-3d %10.3f %6d | %10.3f %6d -> %10.3f %6d  %s' % (n, s[0], s[1], b[0], b[1], a[0], a[1],
                                                                 {k[:3]: round(v, 2) for k, v in a[2].items()}))
    return rows


if __name__ == '__main__':
    main()
