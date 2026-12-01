"""rip rules: returns (tracks_removed, vias_removed) for model M"""
from common import *
DN = ['D%d' % i for i in range(8)]
CA = ['WE#', 'A3', 'A2', 'RAS#', 'LDQM', 'BS1', 'SD-CMD']
XC = 29.15


def in_u1(x, y):
    return x <= XC and y <= 16.2


def broad(M):
    rt, rv = [], []
    for t in M['tracks']:
        if t['net'] in DN and not (in_u1(t['x1'], t['y1']) and in_u1(t['x2'], t['y2'])):
            rt.append(t)
        elif t['net'] in CA and max(t['x1'], t['x2']) > XC:
            rt.append(t)
    for v in M['vias']:
        if v['net'] in DN and not in_u1(v['x'], v['y']):
            rv.append(v)
        elif v['net'] in CA and v['x'] > XC:
            rv.append(v)
    # C143-2 GND hop
    for v in M['vias']:
        if v['net'] == 'GND' and abs(v['y'] - 15.2) < 1e-3 and (abs(v['x'] - 31.7) < 1e-3 or abs(v['x'] - 32.0999) < 1e-3):
            rv.append(v)
    for t in M['tracks']:
        if t['net'] == 'GND' and t['layer'] == L4 and abs(t['y1'] - 15.2) < 1e-3 and abs(t['x1'] - 31.7) < 1e-3:
            rt.append(t)
    return rt, rv


def ripped_model(M, fn=broad):
    rt, rv = fn(M)
    a, b = {id(t) for t in rt}, {id(v) for v in rv}
    R = dict(M)
    R['tracks'] = [t for t in M['tracks'] if id(t) not in a]
    R['vias'] = [v for v in M['vias'] if id(v) not in b]
    return R, rt, rv


if __name__ == '__main__':
    M = load('model_parts.json')
    R, rt, rv = ripped_model(M)
    from collections import Counter
    print('ripped tracks', Counter(t['net'] for t in rt))
    print('ripped vias', Counter(v['net'] for v in rv))
    save(R, 'model_fixed.json')
