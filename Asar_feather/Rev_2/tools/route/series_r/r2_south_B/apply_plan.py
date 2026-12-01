"""Apply plans to a model (emit_copper semantics: remove tracks/vias, add tracks/vias).

    python apply.py <model_in.json> <model_out.json> plan1.json [plan2.json ...] [--ko]   (--ko keeps KO pads)
"""
import json
import sys

STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']


def tk(t):
    return (t['net'], t['layer'], frozenset([(round(t['x1'], 3), round(t['y1'], 3)), (round(t['x2'], 3), round(t['y2'], 3))]))


def vk(v):
    sp = v.get('span') or STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]
    return (v['net'], round(v['x'], 3), round(v['y'], 3), sp[0], sp[-1])


def apply(M, plan):
    rm = {tk(t) for t in plan.get('remove', [])}
    M['tracks'] = [t for t in M['tracks'] if tk(t) not in rm]
    rv = {vk(v) for v in plan.get('remove_vias', [])}
    M['vias'] = [v for v in M['vias'] if vk(v) not in rv]
    M['tracks'] = M['tracks'] + [dict(t) for t in plan.get('tracks', [])]
    M['vias'] = M['vias'] + [dict(v, span=v.get('span') or STACK[STACK.index(v['from']):STACK.index(v['to']) + 1])
                             for v in plan.get('vias', [])]
    return M


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if x != '--ko']
    M = json.load(open(a[0]))
    for f in a[2:]:
        M = apply(M, json.load(open(f)))
    if '--ko' not in sys.argv:
        M['pads'] = [p for p in M['pads'] if p['ref'] != 'KO']
    json.dump(M, open(a[1], 'w'))
    print('tracks %d vias %d' % (len(M['tracks']), len(M['vias'])))
