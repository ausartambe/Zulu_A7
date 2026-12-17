"""study_lanes.py [workers] -- lane and pin screen of the NE study.  Can SDA / SCL / LED2 on {P19, M19, M18} (and N18, G19, B16 as a
benchmark) reach X5-3 / X5-4 (site NE_E_0.40, J1 -2.54) without touching any kept net?
  case a  today's copper, J1 moved, R26 / R93 / R94 where they are      b  a + R26 south, JA1 / PMOD-1 shortened
  case c  b + R93 moved, CTS# branch gone                              d  c + R94 moved, RXD branch gone
FT-PWREN#, UART_FT_DTR# copper is gone in every case, LED2's when LED2 leaves M19; a benchmark ball's own net is gone too.
Optimum of length + 2 mm per hole (laser stack 2 holes, buried 1, through 1) + 4 mm for a microvia over a pad, at 0.10 mm clearance and,
where that is blocked, at the 0.09 rule.  Blocked: the path through the least movable copper at 0.09 and the nets it crosses (GND, VCC*,
VU, USB, SDRAM, XADC are never crossed).  Pairs are routed in both orders, the cheaper one counts; then LED2 to R84.
Writes study_lanes_results.json (here) and prints a table."""
import concurrent.futures as cf
import json
import math
import os
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from alib import B, COST, Design, F, JL, L, MARGIN, R, T  # noqa: E402
import pmod_ne as P  # noqa: E402
import numpy as np  # noqa: E402
WIN = (46.5, 6.0, 68.5, 25.4)
FIX = ('I2C-', 'GND', 'VCC', 'VU', 'USB', 'AIN', 'ANALOG', 'VBAT', 'VREF', 'NetL')
CASES = 'abcd'


def design(case, pins, led_moves=True, drop=()):
    parts = {'a': (), 'b': ('R26',), 'c': ('R26', 'R93'), 'd': ('R26', 'R93', 'R94')}[case]
    D = Design({'j1_d': -2.54, 'x5': 'NE_E_0.40', 'drop_nets': ['FT-PWREN#', 'UART_FT_DTR#'], 'pin_map': pins, 'parts': {k: P.PARTS[k] for k in parts}})
    P.pmod(D, r26=case != 'a')
    if case in 'cd':
        P.cts(D)
    if case == 'd':
        P.rxd(D)
    for n in ('FT-PWREN#', 'UART_FT_DTR#') + (('LED2',) if led_moves else ()) + tuple(drop):
        D.drop(n)
    return D


def go(D, net, ball, pin):
    for c in (0.10, 0.09):
        r = D.search(net, [('pad', 'U1', ball)], [('pad', 'X5', pin)], WIN, clear=c, margin=0.002 if c > .095 else 0.0)
        if r:
            return dict(clear=c, len=r[0], holes=r[1], path=r[2], cost=round(D.rr.total, 2))
    return None


def led2(D, ball, clear=(0.10, 0.09)):
    """LED2 from its new ball to R84 (drop LED2 first)"""
    pad = next(p['pad'] for p in D.M['pads'] if p['ref'] == 'R84' and p['net'] == 'LED2')
    for c in clear:
        r = D.search('LED2', [('pad', 'U1', ball)], [('pad', 'R84', pad)], (27, 4, 56, 24.9), clear=c)
        if r:
            return dict(clear=c, len=r[0], holes=r[1], path=r[2], cost=round(D.rr.total, 2))
    return None


def blockers(D, net, ball, pin):
    M = D.model()
    mov = lambda n: not n.startswith(FIX) and n not in R.SDRAM  # noqa: E731
    R.CLEAR, R.MARGIN = 0.09, 0.0
    F0 = dict(M, tracks=[t for t in M['tracks'] if not mov(t['net'])], vias=[v for v in M['vias'] if not mov(v['net'])])
    bd = R.Board(F0)
    for o in M['tracks'] + M['vias']:
        bd.nid.setdefault(o['net'], len(bd.nid) + 1)
    bd.net_by_nid = {i: n for n, i in bd.nid.items()}
    rr = R.Router(bd, 1)
    rr.out_t = [t for t in M['tracks'] if mov(t['net'])]
    rr.out_v = [dict(v, **{'from': v['span'][0], 'to': v['span'][-1]}) for v in M['vias'] if mov(v['net'])]
    rr.rip(set())
    rr.soft = 0.5
    R.VIA_COST.update(COST)
    wi = (int(WIN[1] / R.G), min(bd.H, int(WIN[3] / R.G) + 1), int(WIN[0] / R.G), min(bd.W, int(WIN[2] / R.G) + 1))

    def cell(ref, pad):
        p = next(p for p in M['pads'] if p['ref'] == ref and p['pad'] == pad)
        a = np.zeros((wi[1] - wi[0], wi[3] - wi[2]), bool)
        a[int(round(p['y'] / R.G)) - wi[0], int(round(p['x'] / R.G)) - wi[2]] = True
        return {T: a}
    r = F.route(rr, net, cell('U1', ball), cell('X5', pin), wi, base=True)
    if not r:
        return {'blocked': 'even with every movable net gone: ' + rr.why}
    v = [(q[3], round(q[1], 2), round(q[2], 2)) for q in r[0] if q[3]]
    return {'least_rip_crosses': sorted(rr.blockers(net, r[0], tight=True)), 'vias': v}


def beside(D):
    """share of SDA's length that has SCL on the same layer within 0.6 mm"""
    s, u = [[t for t in D.nt if t['net'] == n] for n in ('I2C-SDA', 'I2C-SCL')]
    tot = near = 0.0
    for t in s:
        n = max(1, int(JL.tlen(t) / .05))
        for k in range(n):
            x, y = t['x1'] + (t['x2'] - t['x1']) * (k + .5) / n, t['y1'] + (t['y2'] - t['y1']) * (k + .5) / n
            tot += JL.tlen(t) / n
            if any(q['layer'] == t['layer'] and R.C.seg_dist(q['x1'], q['y1'], q['x2'], q['y2'], x, y) < .6 for q in u):
                near += JL.tlen(t) / n
    return round(near / tot, 2) if tot else 0


def single(a):
    case, ball = a
    b0 = {p['pad']: p['net'] for p in L.load_base()['pads'] if p['ref'] == 'U1'}
    out = {'case': case, 'ball': ball, 'was': b0[ball]}
    for pin in '34':
        pins = {ball: 'I2C-SDA' if pin == '3' else 'I2C-SCL'}
        D = design(case, pins, led_moves=ball == 'M19', drop=(b0[ball],) if ball in ('N18', 'G19', 'B16') else ())
        net = pins[ball]
        out['X5-' + pin] = go(D, net, ball, pin) or blockers(D, net, ball, pin)
    return out


def pair(a):
    case, sda, scl = a
    led = ({'P19', 'M19', 'M18'} - {sda, scl}).pop()
    best = None
    for first in ('SDA', 'SCL'):
        pins = {sda: 'I2C-SDA', scl: 'I2C-SCL', led: 'LED2'}
        D = design(case, pins, led_moves=led != 'M19')
        o = {'case': case, 'SDA': sda, 'SCL': scl, 'LED2': led, 'first': first}
        for n in ((first, 'SCL') if first == 'SDA' else (first, 'SDA')):
            ball, pin = (sda, '3') if n == 'SDA' else (scl, '4')
            o[n + '_r'] = go(D, 'I2C-' + n, ball, pin)
            if not o[n + '_r']:
                o[n + '_blocked'] = blockers(D, 'I2C-' + n, ball, pin)
                break
        o['ok'] = bool(o.get('SDA_r') and o.get('SCL_r'))
        if o['ok']:
            o['cost'] = round(o['SDA_r']['cost'] + o['SCL_r']['cost'], 2)
            o['beside'] = beside(D)
            if led == 'M19':
                o['LED2_r'] = 'unchanged'
            else:
                pad = next(p['pad'] for p in D.M['pads'] if p['ref'] == 'R84' and p['net'] == 'LED2')
                r = None
                for c in (0.10, 0.09):
                    r = r or D.search('LED2', [('pad', 'U1', led)], [('pad', 'R84', pad)], (27, 4, 56, 24.9), clear=c)
                o['LED2_r'] = dict(len=r[0], holes=r[1]) if r else 'blocked'
        if best is None or (o['ok'], -o.get('cost', 0)) > (best['ok'], -best.get('cost', 0)):
            best = o
    return best


if __name__ == '__main__':
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    pr = [(c, s, u) for c in CASES for s, u in (('P19', 'M19'), ('M19', 'P19'), ('P19', 'M18'), ('M18', 'P19'), ('M19', 'M18'), ('M18', 'M19'))]
    sg = [(c, b) for c in CASES for b in ('P19', 'M19', 'M18', 'N18', 'G19', 'B16')]
    with cf.ProcessPoolExecutor(n) as ex:
        RP, RS = list(ex.map(pair, pr)), list(ex.map(single, sg))
    json.dump({'pairs': RP, 'singles': RS}, open(os.path.dirname(os.path.abspath(__file__)) + '/study_lanes_results.json', 'w', newline='\n'), indent=1)
    sh = lambda r: 'blocked' if not r or 'len' not in r else '%.1f mm %d holes @%.2f' % (r['len'], r['holes'], r['clear'])  # noqa: E731
    for o in RP:
        print('%s SDA %s SCL %s LED2 %s: %s' % (o['case'], o['SDA'], o['SCL'], o['LED2'], 'SDA %s | SCL %s | total %s beside %s | LED2 %s' % (
            sh(o['SDA_r']), sh(o['SCL_r']), o['cost'], o['beside'], o['LED2_r']) if o['ok'] else 'BLOCKED after %s: %s' % (o['first'], {k: v for k, v in o.items() if 'blocked' in k})))
    for o in RS:
        print('%s %s (%s): %s' % (o['case'], o['ball'], o['was'], ' | '.join('X5-%s %s' % (p, sh(o['X5-' + p]) if 'len' in o['X5-' + p] else o['X5-' + p]) for p in '34')))
