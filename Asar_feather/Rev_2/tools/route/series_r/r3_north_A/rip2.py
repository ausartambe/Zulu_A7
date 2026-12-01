"""precise rip set for approach A"""
from common import *
import design as D
DN = ['D%d' % i for i in range(8)]


def near(a, b, e=2e-3):
    return abs(a[0] - b[0]) < e and abs(a[1] - b[1]) < e


def seg_is(t, a, b):
    p, q = (t['x1'], t['y1']), (t['x2'], t['y2'])
    return (near(p, a) and near(q, b)) or (near(p, b) and near(q, a))


def keep_box(x, y, xmax):
    return x <= xmax + 1e-6 and y <= 16.2


# per net: max x of kept escape copper (tracks with both ends at x <= it and y <= 16.2 are kept)
KEEPX = {'D0': 28.8, 'D1': 0, 'D2': 27.775, 'D3': 0, 'D4': 29.0, 'D5': 0, 'D6': 0, 'D7': 29.125,
         'WE#': 28.775, 'A3': 29.15, 'SD-CMD': 29.0, 'A2': 28.45, 'BS1': 29.05, 'LDQM': 27.4906, 'RAS#': 29.225}
SDCMD_KEEP = [((36.05, 14.025), (37.35, 12.75)), ((37.35, 12.75), (37.645, 12.62)), ((37.645, 12.62), (37.75, 12.6))]


def rip(M):
    rt, rv = [], []
    for t in M['tracks']:
        n = t['net']
        if n in KEEPX:
            xm = KEEPX[n]
            ymax = 17.0 if n == 'BS1' else 16.2
            kept = max(t['x1'], t['x2']) <= xm + 1e-6 and max(t['y1'], t['y2']) <= ymax
            if n in ('D3', 'D5', 'D6', 'D1'):
                kept = False
            if n == 'SD-CMD' and any(seg_is(t, a, b) for a, b in SDCMD_KEEP):
                kept = True
            if n == 'BS1' and max(t['x1'], t['x2']) <= xm + 1e-6:
                kept = True
            if not kept:
                rt.append(t)
        elif n == 'FLASH-D01' and any(seg_is(t, a, b) for a, b in D.FLASH_D01_REMOVE):
            rt.append(t)
        elif n == 'CHAN20' and seg_is(t, *D.CHAN20_OLD):
            rt.append(t)
        elif n == 'GND' and t['layer'] == L4 and seg_is(t, *D.GND_OLD_TRACK):
            rt.append(t)
    for v in M['vias']:
        n = v['net']
        if n in KEEPX:
            xm = KEEPX[n]
            kept = v['x'] <= xm + 1e-6 and v['y'] <= (17.0 if n == 'BS1' else 16.2)
            if n in ('D3', 'D5', 'D6', 'D1'):
                kept = False
            if n == 'SD-CMD' and near((v['x'], v['y']), (37.645, 12.62)):
                kept = True
            if not kept:
                rv.append(v)
        elif n == 'GND' and any(near((v['x'], v['y']), p) for p in D.GND_OLD_VIAS):
            rv.append(v)
    return rt, rv
