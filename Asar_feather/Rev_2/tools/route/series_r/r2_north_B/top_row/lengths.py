"""Per-bit lengths along the copper (read-only).   python lengths.py [model_placed.json]

before: Dn U1 ball -> U3 ball on model_base.json (the board as saved)
after : SDRAM-Dn U3 ball -> R pad 1, Dn U1 ball -> R pad 2, and the total (ball to ball, R excluded)
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design  # noqa: E402
from gates import net_graph_len  # noqa: E402

BALL = {0: 'A8', 1: 'B9', 2: 'B8', 3: 'C9', 4: 'C8', 5: 'D9', 6: 'D8', 7: 'E9'}


def main():
    B = json.load(open(os.path.join(HERE, '..', 'model_base.json')))
    M = json.load(open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'model_placed.json')))
    rows = []
    print('bit  R     U3   SDRAM-Dn (U3->R1)  vias | Dn after (U1->R2) vias | Dn before (U1->U3) vias | after total')
    for bit in range(8):
        ref = design.REF_OF_BIT[bit]
        dn, sd = 'D%d' % bit, 'SDRAM-D%d' % bit
        u1b = [p for p in B['pads'] if p['ref'] == 'U1' and p['net'] == dn][0]
        u3b = [p for p in B['pads'] if p['ref'] == 'U3' and p['net'] == dn][0]
        before, bv = net_graph_len(B, dn, u1b, u3b)
        ball = [p for p in M['pads'] if p['ref'] == 'U3' and p['pad'] == BALL[bit]][0]
        u1 = [p for p in M['pads'] if p['ref'] == 'U1' and p['net'] == dn][0]
        p1 = [p for p in M['pads'] if p['ref'] == ref and p['pad'] == '1'][0]
        p2 = [p for p in M['pads'] if p['ref'] == ref and p['pad'] == '2'][0]
        a, av = net_graph_len(M, sd, ball, p1)
        b, bv2 = net_graph_len(M, dn, u1, p2)
        f = lambda v: '%.2f' % v if v is not None else 'OPEN'  # noqa: E731
        tot = a + b if a is not None and b is not None else None
        print('D%-2d %s %-3s  %8s mm %8s       | %8s mm %4s     | %8s mm %4s       | %s mm' % (
            bit, ref, BALL[bit], f(a), av, f(b), bv2, f(before), bv, f(tot)))
        rows.append(dict(bit=bit, ref=ref, sdram_mm=a, sdram_vias=av, dn_after_mm=b, dn_after_vias=bv2,
                         dn_before_mm=before, dn_before_vias=bv))
    json.dump(rows, open(os.path.join(HERE, 'lengths.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
