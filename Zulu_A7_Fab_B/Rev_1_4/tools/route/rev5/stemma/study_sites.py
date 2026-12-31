"""study_sites.py -- static limits of J1 (north shift d) and of the X5 sites on the Rev 5 board, computed from base.json and the
placement engine (no routing).  Prints the numbers; read-only.   python -B study_sites.py"""
import sys
sys.dont_write_bytecode = True
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'harness'))
import r5lib as L  # noqa: E402
import judge as J  # noqa: E402
import gate_rev5 as GT  # noqa: E402
M = L.load_base()
PAD = {(p['ref'], p['pad']): p for p in M['pads']}
bx = lambda p: (p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2)  # noqa: E731


def bgap(a, b):
    dx, dy = max(b[0] - a[2], a[0] - b[2]), max(b[1] - a[3], a[1] - b[3])
    return round((max(dx, 0) ** 2 + max(dy, 0) ** 2) ** .5 if max(dx, dy) > 0 else max(dx, dy), 3)


G = GT.run_geom(M, L.build({})['comps'], L.SCRATCH)
texts = [t for t in GT.S.shown_texts(G, {}) if t['layer'] == 33 and t['x'] > 52]
for t in texts:
    print('text %-6r %s box %s' % (t['text'], t['kind'], [round(v, 3) for v in GT.S.box_of(t)]))
parts = GT.body_rows(M, L.build({})['comps'])[0]
print('X2 bodies near x > 58:', [(k, [tuple(round(u, 2) for u in b) for b in v['body'] if b[2] > 58]) for k, v in parts['Top'].items() if k.startswith('X2')])
for d in (0, 2.54, 3.05, 3.81, 4.17, 4.45, 5.01):
    b = L.build({'j1_d': d}) if d else L.build({})
    P = {(p['ref'], p['pad']): p for p in b['base_moved']['pads']}
    p1 = P[('J1', '1')]
    body = (L.J1_BODY[0], L.J1_BODY[1] + d, L.J1_BODY[2], L.J1_BODY[3] + d)
    nb = sorted((bgap(bx(q), bx(p)), '%s-%s' % q0) for j in range(1, 13) for q0, p in P.items() if q0[0] != 'J1' and 'Bottom Layer' in p['layers'] and not p['drill']
                for q in [P[('J1', str(j))]] if bgap(bx(q), bx(p)) < 1.37)
    print('d %.2f body y %.2f..%.2f inset N %.2f | land N %.2f | X2-1 land %.2f X2-2 %.2f | body to X2-1 land %.2f | texts %s | module y %.2f..%.2f, past N edge %.2f | Bottom SMD lands < 1.37: %s' % (
        d, body[1], body[3], L.H - body[3], L.H - bx(p1)[3], min(bgap(bx(P[('J1', str(j))]), bx(PAD[('X2', '1')])) for j in range(1, 13)),
        min(bgap(bx(P[('J1', str(j))]), bx(PAD[('X2', '2')])) for j in range(1, 13)), bgap(body, bx(PAD[('X2', '1')])),
        sorted((bgap(body, GT.S.box_of(t)), t['text']) for t in texts)[:2], 12.7 + d - 10.16, 12.7 + d + 10.16, 12.7 + d + 10.16 - L.H, nb))
for s, v in list(L.SITES.items()):
    for d in (2.54, 3.05, 3.81, 4.17):
        b = L.build({'j1_d': d, 'x5': v})
        P = {(p['ref'], p['pad']): p for p in b['base_moved']['pads']}
        xp = [p for p in b['base_moved']['pads'] if p['ref'] == 'X5']
        hb = L.rot_box(L.X5_BODY, v['x'], v['y'], v['rot'])
        body = (L.J1_BODY[0], L.J1_BODY[1] + d, L.J1_BODY[2], L.J1_BODY[3] + d)
        land = (min(bx(p)[0] for p in xp), min(bx(p)[1] for p in xp), max(bx(p)[2] for p in xp), max(bx(p)[3] for p in xp))
        o = {'housing': [round(u, 3) for u in hb], 'lands': [round(u, 3) for u in land], 'housing-J1 body': bgap(hb, body),
             'lands-J1 lands': min(bgap(bx(p), bx(P[('J1', str(j))])) for p in xp for j in range(1, 13)),
             'lands-X2-21': min(bgap(bx(p), bx(PAD[('X2', '21')])) for p in xp), 'housing-X2-21 land': bgap(hb, bx(PAD[('X2', '21')])),
             'housing-labels': sorted((bgap(hb, GT.S.box_of(t)), t['text']) for t in texts)[:2],
             'lands-labels': sorted((min(bgap(bx(p), GT.S.box_of(t)) for p in xp), t['text']) for t in texts)[:2],
             'X2 body': sorted((bgap(hb, q), k) for k, vv in parts['Top'].items() if k.startswith('X2') for q in vv['body'])[:1],
             'Bottom parts under lands': sorted({p['ref'] for p in M['pads'] if not p['drill'] and 'Bottom Layer' in p['layers'] and bgap(bx(p), land) < 0}),
             'through vias / TH under lands or body': [J.desc('v', q) for q in M['vias'] if 'Top Layer' in q['span'] and min(
                 bgap((q['x'] - q['size'] / 2, q['y'] - q['size'] / 2, q['x'] + q['size'] / 2, q['y'] + q['size'] / 2), bx(p)) for p in xp) < 0.09],
             'Top copper in lands': sorted({t['net'] for t in M['tracks'] if t['layer'] == 'Top Layer' and min(J.gap('p', dict(p, net='?'), 't', t) for p in xp) < 0.09})}
        print(s, d)
        for k, q in o.items():
            print('     %-28s %s' % (k, q))
        if d == 2.54:
            print('     pads %s' % {p['pad']: (p['x'], p['y']) for p in xp})
