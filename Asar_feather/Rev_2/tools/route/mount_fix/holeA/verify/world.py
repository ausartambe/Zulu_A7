"""Base and after copper worlds with exact shapes, built from MY KiCad dump (kc_base.json) and the designer's
parts.json / plan.json (applied here independently).  Pours are kept apart (check4_pour.py re-pours them)."""
import json
import math
import os

from geo import Cap, Poly, rot_about, translate, compose

HERE = os.path.dirname(os.path.abspath(__file__))
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
K = json.load(open(os.path.join(HERE, 'kc_base.json')))
PLAN = json.load(open(os.path.join(HERE, '..', 'plan.json')))
PARTS = json.load(open(os.path.join(HERE, '..', 'parts.json')))
HOLE_A = (2.54, 2.54)


def part_transforms():
    """ref -> point transform, derived from parts.json from/to pads (rigid; rotation from the rot change)."""
    out = {}
    fps = {f['ref']: f for f in K['fps']}
    for m in PARTS:
        dr = m['to']['rot'] - m['from']['rot']
        if m['to']['layer'] != m['from']['layer']:
            raise SystemExit('flip not handled')
        if 'origin' in m:
            o0 = fps[m['ref']]['pos']          # the real footprint origin from my dump
            o1 = m['origin']['to']
            f = compose(rot_about(o0, dr), translate(o1[0] - o0[0], o1[1] - o0[1]))
        else:
            k = sorted(m['from']['pads'])[0]
            a, b = m['from']['pads'][k], m['to']['pads'][k]
            f = compose(rot_about(a, dr), translate(b[0] - a[0], b[1] - a[1]))
        # verify every pad lands on its 'to'
        for k, (x, y) in m['from']['pads'].items():
            p = f((x, y))
            t = m['to']['pads'][k]
            assert math.hypot(p[0] - t[0], p[1] - t[1]) < 5e-4, (m['ref'], k, p, t)
        out[m['ref']] = f
    return out


TF = part_transforms()


def via_layers(v):
    a, z = sorted((STACK.index(v['top']), STACK.index(v['bot'])))
    return STACK[a:z + 1]


def build(after):
    objs, holes = [], []
    rm_t = set()
    rm_v = set()
    if after:
        for t in PLAN['remove']:
            rm_t.add((t['net'], t['layer'], round(t['w'], 4), tuple(sorted([(round(t['x1'], 4), round(t['y1'], 4)),
                                                                           (round(t['x2'], 4), round(t['y2'], 4))]))))
        for v in PLAN['remove_vias']:
            rm_v.add((v['net'], round(v['x'], 4), round(v['y'], 4), round(v['size'], 4), round(v['hole'], 4),
                      v['span'][0], v['span'][-1]))
    for i, p in enumerate(K['pads']):
        f = TF.get(p['ref']) if after else None
        ch = f is not None
        pos = f(p['pos']) if f else tuple(p['pos'])
        if p['attr'] == 3:   # NPTH
            holes.append({'kind': 'npth', 'x': pos[0], 'y': pos[1], 'r': p['drill'][0] / 2, 'span': STACK,
                          'id': 'NPTH %s-%s' % (p['ref'], p['pad']), 'changed': ch, 'net': ''})
            continue
        if p['drill'][0] > 0:
            holes.append({'kind': 'pth', 'x': pos[0], 'y': pos[1], 'r': min(p['drill']) / 2,
                          'slot': p['drill'], 'span': STACK, 'id': 'PTH %s-%s' % (p['ref'], p['pad']),
                          'changed': ch, 'net': p['net']})
        for L, pl in p['poly'].items():
            for g in pl:
                P = Poly(g['outline'], g['holes'])
                if f:
                    P = P.moved(f)
                P.__dict__.update(kind='pad', layer=L, net=p['net'], ref=p['ref'], pad=p['pad'], attr=p['attr'],
                                  changed=ch, id='pad %s-%s %s' % (p['ref'], p['pad'], L), pos=pos, pi=i)
                objs.append(P)
    for t in K['tracks']:
        key = (t['net'], t['layer'], round(t['w'], 4), tuple(sorted([(round(t['a'][0], 4), round(t['a'][1], 4)),
                                                                     (round(t['b'][0], 4), round(t['b'][1], 4))])))
        if key in rm_t:
            continue
        objs.append(Cap(t['a'], t['b'], t['w'] / 2, kind='track', layer=t['layer'], net=t['net'], changed=False,
                        id='track %s %s (%.4f,%.4f)-(%.4f,%.4f) w%.4f' % (t['net'], t['layer'], t['a'][0], t['a'][1],
                                                                         t['b'][0], t['b'][1], t['w'])))
    vias = []
    for v in K['vias']:
        Ls = via_layers(v)
        key = (v['net'], round(v['pos'][0], 4), round(v['pos'][1], 4), round(v['size'], 4), round(v['hole'], 4), Ls[0], Ls[-1])
        if key in rm_v:
            continue
        vias.append(dict(net=v['net'], x=v['pos'][0], y=v['pos'][1], size=v['size'], hole=v['hole'], span=Ls, changed=False))
    if after:
        for t in PLAN['tracks']:
            objs.append(Cap((t['x1'], t['y1']), (t['x2'], t['y2']), t['w'] / 2, kind='track', layer=t['layer'],
                            net=t['net'], changed=True,
                            id='NEW track %s %s (%.4f,%.4f)-(%.4f,%.4f) w%.4f' % (t['net'], t['layer'], t['x1'], t['y1'],
                                                                                 t['x2'], t['y2'], t['w'])))
        for v in PLAN['vias']:
            Ls = STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]
            vias.append(dict(net=v['net'], x=v['x'], y=v['y'], size=v['size'], hole=v['hole'], span=Ls, changed=True))
    for j, v in enumerate(vias):
        vid = '%svia %s (%.4f,%.4f) %.2f/%.2f %s-%s' % ('NEW ' if v['changed'] else '', v['net'], v['x'], v['y'],
                                                       v['size'], v['hole'], v['span'][0], v['span'][-1])
        for L in v['span']:
            objs.append(Cap((v['x'], v['y']), (v['x'], v['y']), v['size'] / 2, kind='via', layer=L, net=v['net'],
                            changed=v['changed'], id=vid + ' @' + L, vi=j, span=v['span'], hole=v['hole'], size=v['size']))
        holes.append({'kind': 'via', 'x': v['x'], 'y': v['y'], 'r': v['hole'] / 2, 'span': v['span'], 'id': vid,
                      'changed': v['changed'], 'net': v['net'], 'vi': j})
    return objs, holes, vias


def zones():
    out = {}
    for z in K['zones']:
        for L, pl in z['filled'].items():
            out[L] = (z['net'], [Poly(g['outline'], g['holes'], layer=L, net=z['net'], kind='pour', id='pour ' + L) for g in pl])
    return out


def outline():
    segs = []
    for d in K['drawings']:
        if d['layer'] != 'Edge.Cuts':
            continue
        if d['t'] == 'seg':
            segs.append(Cap(d['a'], d['b'], 0.0, id='edge'))
        elif d['t'] == 'arc':
            c, r = d['c'], d['r']
            a0 = math.atan2(d['a'][1] - c[1], d['a'][0] - c[0])
            a1 = math.atan2(d['b'][1] - c[1], d['b'][0] - c[0])
            am = math.atan2(d['m'][1] - c[1], d['m'][0] - c[0])
            # walk from a0 to a1 through am
            def norm(x):
                return x % (2 * math.pi)
            span = norm(a1 - a0)
            if not (norm(am - a0) < span):
                span = span - 2 * math.pi
            n = 180
            pts = [(c[0] + r * math.cos(a0 + span * k / n), c[1] + r * math.sin(a0 + span * k / n)) for k in range(n + 1)]
            for k in range(n):
                segs.append(Cap(pts[k], pts[k + 1], 0.0, id='edge-arc'))
    return segs
