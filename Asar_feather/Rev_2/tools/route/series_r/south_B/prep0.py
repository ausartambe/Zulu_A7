"""south_B step 0: the renet model with every D8..D15 copper object removed (strategy B: the bits are rebuilt from
U1's balls), except D12's U1-side in-pad stack at J3 (27.90, 10.93), kept as a fan-out the router may use.

    python prep0.py  -> model_rip0.json, rip_dn.json ({remove, remove_vias} in emit_copper keys)
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SR = os.path.dirname(HERE)
BITS = ['D%d' % i for i in range(8, 16)]
KEEP_VIA = [('D12', 27.9, 10.93)]


def main():
    global BITS
    if len(sys.argv) > 1:
        BITS = sys.argv[1].split(',')          # bits being rebuilt; the others keep their copper and their U3 pad net
    M = json.load(open(os.path.join(SR, 'model_renet.json')))
    BALL = {'D8': 'E1', 'D9': 'D2', 'D10': 'D1', 'D11': 'C2', 'D12': 'C1', 'D13': 'B2', 'D14': 'B1', 'D15': 'A2'}
    for p in M['pads']:
        for b, ball in BALL.items():
            if b not in BITS and p['ref'] == 'U3' and p['pad'] == ball:
                p['net'] = b                    # not rebuilt: U3 pad back on Dn (as saved)
    # D8 keeps its U1-side run (U1-L1 across the gap and down U3's D/E channel to (34.525, 8.80)); only the last
    # segment into E1 (now SDRAM-D8) goes -- the new Dn joins the kept run there
    def keep(t):
        return t['net'] == 'D8' and not (abs(t['x2'] - 34.95) < 1e-3 and abs(t['y2'] - 8.375) < 1e-3)
    rm_t = [t for t in M['tracks'] if t['net'] in BITS and not keep(t)]
    rm_v = [v for v in M['vias'] if v['net'] in BITS and not any(
        v['net'] == n and abs(v['x'] - x) < 1e-3 and abs(v['y'] - y) < 1e-3 for n, x, y in KEEP_VIA)]
    ids_t, ids_v = {id(t) for t in rm_t}, {id(v) for v in rm_v}
    M['tracks'] = [t for t in M['tracks'] if id(t) not in ids_t]
    M['vias'] = [v for v in M['vias'] if id(v) not in ids_v]
    json.dump(M, open(os.path.join(HERE, 'model_rip0.json'), 'w'))
    json.dump({'remove': rm_t, 'remove_vias': rm_v}, open(os.path.join(HERE, 'rip_dn.json'), 'w'), indent=0)
    print('removed %d tracks, %d vias of %s' % (len(rm_t), len(rm_v), ' '.join(BITS)))


if __name__ == '__main__':
    main()
