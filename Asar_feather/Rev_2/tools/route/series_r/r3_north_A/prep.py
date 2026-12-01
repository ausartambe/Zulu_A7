"""build the hand copper and the router model.
   writes hand.json (tracks, vias with span), rip.json, model_route.json"""
import sys
from common import *
import design as D
import rip2


def hand():
    ht, hv = [], []
    for b, pts in D.STUBS.items():
        ht += path('SDRAM-D%d' % b, pts, T)
    for b, deep in D.PAD2_STACK.items():
        x, y = pad_xy(ref_of_bit(b), 2)
        hv += stack('D%d' % b, x, y, T, deep)
    ht += path('FLASH-D01', D.FLASH_D01_NEW, T)
    ht += path('CHAN20', D.CHAN20_NEW, L3, W)
    gx, gy = D.GND_NEW
    hv += stack('GND', gx, gy, 'L2-GND', B)
    ht += path('SD-CMD', D.SDCMD_TOP, T)
    hv += stack('SD-CMD', D.SDCMD_VIA[0], D.SDCMD_VIA[1], T, L3)
    ht += path('SD-CMD', D.SDCMD_L3_NEW, L3, W)
    for n, runs in D.U1_HAND.items():
        for layer, pts in runs:
            ht += path(n, pts, layer)
    return ht, hv


if __name__ == '__main__':
    M = load('model_parts.json')
    rt, rv = rip2.rip(M)
    from collections import Counter
    print('rip tracks', dict(Counter(t['net'] for t in rt)))
    print('rip vias', dict(Counter(v['net'] for v in rv)))
    ht, hv = hand()
    a, b = {id(t) for t in rt}, {id(v) for v in rv}
    R = dict(M)
    R['tracks'] = [t for t in M['tracks'] if id(t) not in a] + ht
    R['vias'] = [v for v in M['vias'] if id(v) not in b] + hv
    save({'tracks': ht, 'vias': hv}, 'hand.json', 1)
    save({'remove': rt, 'remove_vias': rv}, 'rip.json', 1)
    save(R, 'model_route.json')
    import route_conn as C
    isl = C.islands(R)
    oc = C.open_count(isl)
    print('open:', sum(oc.values()), dict(sorted(oc.items())))
