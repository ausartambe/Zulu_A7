"""explore.py [balls] -- routes the I2C pair for several ball / order choices on top of pmod.py; prints length and vias"""
import sys, json
from multiprocessing import Pool
from alib import *
from pmod import pmod, R26
def run(a):
    sda, scl, first, via = a
    pm = {sda: 'I2C-SDA', scl: 'I2C-SCL'}
    drop = ['FT-PWREN#', 'UART_FT_DTR#']
    rip = []
    own = {'P19': 'FT-PWREN#', 'M18': 'UART_FT_DTR#', 'N19': 'BTN', 'M19': 'LED2', 'N18': 'LED1', 'P17': 'LED0_R', 'R18': 'LED0_G', 'N17': 'LED0_B'}
    free = [b for b in ('M18', 'P19') if b not in pm]
    for b in (sda, scl):
        if own[b] not in drop:
            rip.append(own[b]); pm[free.pop(0)] = own[b]
    D = Design({'j1_d': 2.54, 'x5': 'SE_E_0.40', 'parts': {'R26': R26}, 'drop_nets': drop, 'pin_map': pm})
    pmod(D)
    for n in drop + rip: D.drop(n)
    win = (44, 0.4, 68.2, 17)
    c = {'stack_top': via, 'stack_bot': via, 'buried': via * .6, 'through': via * .8}
    o = []
    for n, b, p in ([('I2C-SDA', sda, '3'), ('I2C-SCL', scl, '4')][::1 if first == 'SDA' else -1]):
        r = D.search(n, [('pad', 'U1', b)], [('pad', 'X5', p)], win, cost=c, pops=12000000)
        o.append((n, b, r or D.why))
        if not r: break
    return a, o
if __name__ == '__main__':
    C = []
    for x, y in (('P19', 'M18'), ('P19', 'N19'), ('N19', 'M18'), ('P19', 'M19'), ('N19', 'M19')):
        for s, c in ((x, y), (y, x)):
            for f in ('SDA', 'SCL'):
                C.append((s, c, f, 1.6))
    with Pool(6) as p:
        for a, o in p.imap_unordered(run, C):
            print(a, *['\n    %s' % (q,) for q in o], flush=True)
