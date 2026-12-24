"""check.py [silk.json] [other part files ..]: every gap of the silk part against the saved board (read-only), three smallest per item and class.
Rules: pad copper 0.254 (Silk To Solder Mask measures exposed copper), silk 0.254 (text = its box), board edge 0.250, no part body, no planned capacitor.
Mask openings (pads grown by their mask rule) are listed as well.  Exit 1 on a failure.
For the plan: needs the board from before silk.json was applied (saved.py checks the board after it)."""
import sys; sys.dont_write_bytecode = True
from sk import *
a = sys.argv[1:]; PF = a[0] if a else R + '/tools/route/expert/parts/silk.json'; P = json.load(open(PF)); others = a[1:]
T, L = overlay(); now = [t for t in T if t['shown']] + L; after, new, err = apply(T, L, P); M, PADS, OPEN, BOD, VIA = world(others)
R4 = lambda v: '%.3f' % v; bad = list(err); low = {}
side = lambda q: q['layer'].split()[0]; sh = [(q, shape(q)) for q in after]
CAPS = [(25.2, 12.2, 25.4, 14.5), (35.6, 12.3, 36.6, 12.7), (35.5, 17.4, 35.8, 18.4)]      # planned 0201 zones on Top, grown by half a part (0.30)
CAPO = [rect((x0 - .3, y0 - .3, x1 + .3, y1 + .3), 'planned capacitor zone %d' % i) for i, (x0, y0, x1, y1) in enumerate(CAPS)]
def row(q, o, full=True):
    s = side(q); f = lambda S: sorted(((gl.gap(o, p), p.lab) for p in S), key=lambda z: z[0])[:3]
    mates = [p for z, p in sh if side(z) == s and z is not q and not (q['kind'] == z['kind'] == 'line' and q.get('owner', q['ref']) == z.get('owner', z['ref']) and q.get('owner', q['ref']))]
    pad, op, ink, body = f(PADS[s]), f(OPEN[s]), f(mates), f(BOD[s]); b = o.bb; e = min(b[0], b[1], W - b[2], H - b[3]); v = under(b, VIA[s]); cap = f(CAPO)[0] if s == 'Top' else (9, '')
    F = [n for n, c in (('pad', pad[0][0] < .254 - 1e-4), ('silk', ink[0][0] < .254 - 1e-4), ('edge', e < .25 - 1e-6), ('body', body[0][0] <= 1e-6), ('capacitor', cap[0] < .1)) if c]
    if full:
        print('%-4s %-38s ink x %.3f..%.3f y %.3f..%.3f' % ('FAIL' if F else 'ok', o.lab + (' (' + q['new'] + ')' if q.get('new') else ''), b[0], b[2], b[1], b[3]))
        w = lambda n, S: print('       %-9s' % n, ' | '.join('%.3f %s' % z for z in S))
        w('pads', pad); w('openings', op); w('silk', ink); w('bodies', body); print('       edge %.3f; via lands under the box %d (centres %d, through %d)' % ((e,) + v))
    return F, dict(pad=pad[0], opening=op[0], silk=ink[0], body=body[0], edge=(e, 'board edge'))
for q, o in sh:
    n = q.get('new'); F, m = row(q, o, bool(n))
    if n:
        for k, z in m.items(): low.setdefault(k, []).append(z + (o.lab,))
        if F: bad.append((o.lab, F))
    elif F: print('  existing mark, unchanged by this part:', o.lab, F, {k: round(m[k][0], 3) for k in F if k in m})
# a removed or moved record really exists, and nothing else changes
print('printed objects before %d, after %d; moved %d, added %d, hidden %d, removed lines %d' % (len(now), len(after), len(P['texts']['move']), len(P['texts']['add']) + len(P['tracks']['add']), len(P['texts']['hide']), len(P['tracks']['remove'])))
# X2: every name against its pin
print('X2 names: offset of the ink centre from the pin (x)')
pin = {(p['ref'], p['pad']): p for p in M['pads']}; lack = []
for k in range(1, 41):
    p = pin[('X2', str(k))]; c = [o for q, o in sh if q['kind'] == 'text' and side(q) == 'Top' and abs(o.bb[1] - (22.114 if p['y'] > 12 else 2.336)) < .002 and abs((o.bb[0] + o.bb[2]) / 2 - p['x']) < .5]
    if len(c) != 1: lack.append((k, p['net']))
    else: print('  %d %s %+.3f' % (k, c[0].lab[5:], (c[0].bb[0] + c[0].bb[2]) / 2 - p['x']), end=';')
print('\npins without a name:', lack)
for ref, pd, t in [('JP4', '1', 'TDI'), ('JP4', '2', 'TDO'), ('JP4', '3', '3V3'), ('JP3', '1', 'TCK'), ('JP3', '2', 'TMS'), ('JP3', '3', 'GND')]:
    p = pin[(ref, pd)]; c = [o for q, o in sh if o.lab == "text '%s'" % t and abs(o.bb[1] - 18.98) < .002]; net = p['net'].replace('VCC3V3', '3V3')
    print('  %s-%s net %s: %s centre %+.3f' % (ref, pd, p['net'], t, (c[0].bb[0] + c[0].bb[2]) / 2 - p['x'])); bad += [] if net == t and len(c) == 1 else [('net', ref, pd)]
for ref, pd, t in (('J1', '5', 'GND'), ('J1', '6', '3V3'), ('X4', '1', '+'), ('X4', '2', '-'), ('X2', '1', 'GND'), ('X2', '21', 'GND'), ('X2', '2', 'CLK'), ('X2', '30', 'C20'), ('X2', '29', 'C19')): print('  %s-%s net %s printed %s' % (ref, pd, pin[(ref, pd)]['net'], t))
print('SMALLEST of all new items: ' + '; '.join('%s %.3f (%s to %s)' % (k, *min(z, key=lambda y: y[0])[:1], min(z, key=lambda y: y[0])[2], min(z, key=lambda y: y[0])[1]) for k, z in low.items()))
print('SILK CHECK', 'FAIL %s' % bad if bad else 'PASS', '| items checked', len(new), '| other parts', [os.path.basename(x) for x in others]); sys.exit(bool(bad))
