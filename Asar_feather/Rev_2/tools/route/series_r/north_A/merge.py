"""Merge router plans into a model as fixed copper:  python merge.py <model_in> <model_out> plan1.json [plan2.json ...]
A plan's 'remove' / 'remove_vias' are applied first (track by net/layer/rounded ends, via by net/x/y/hole)."""
import json
import sys

STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']


def tkey(t):
    return (t['net'], t['layer'], frozenset({(round(t['x1'], 3), round(t['y1'], 3)), (round(t['x2'], 3), round(t['y2'], 3))}))


def vkey(v):
    return (v['net'], round(v['x'], 3), round(v['y'], 3), round(v['hole'], 3), v.get('from') or v['span'][0],
            v.get('to') or v['span'][-1])


def apply(M, P):
    rm = {tkey(t) for t in P.get('remove', [])}
    M['tracks'] = [t for t in M['tracks'] if tkey(t) not in rm]
    rv = {vkey(v) for v in P.get('remove_vias', [])}
    M['vias'] = [v for v in M['vias'] if vkey(v) not in rv]
    M['tracks'] = M['tracks'] + [{k: t[k] for k in ('net', 'layer', 'w', 'x1', 'y1', 'x2', 'y2')} for t in P['tracks']]
    for v in P['vias']:
        sp = v.get('span') or STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]
        M['vias'].append({'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole'], 'span': sp})
    return M


if __name__ == '__main__':
    M = json.load(open(sys.argv[1]))
    for f in sys.argv[3:]:
        M = apply(M, json.load(open(f)))
    json.dump(M, open(sys.argv[2], 'w'))
