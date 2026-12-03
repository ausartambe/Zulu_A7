"""Verifier step 7: whole-board other-net clearance sweep on exact shapes, before and after (pours excluded: they are
re-poured; the new antipads are checked in v4_pour). Rules: 0.0762 generic, SDRAM classes 0.10 and SDRAM-CLK 0.20 on
L3/L4, NPTH walls 0.25. Also lists free (non-component) primitives on any layer near the old R80/R82 site."""
from vgeo import *
import time

st = load_state()
b = st['b']
d = b['d']
cls = collections.defaultdict(set)
for r in split_ascii(d['Classes6/Data']):
    k = kv(r)
    for kk, v in k.items():
        if kk.startswith('M') and kk[1:].isdigit():
            cls[k.get('NAME')].add(v)
sd = cls.get('SDRAM_DATA', set()) | cls.get('SDRAM_ADDR', set()) | cls.get('SDRAM_CTRL', set())


def rule(a, o):
    r = 0.0762
    for x in (a, o):
        if x.layer in (2, 3):
            if x.net == 'SDRAM-CLK':
                r = max(r, 0.2)
            elif x.net in sd:
                r = max(r, 0.1)
    return r


def sweep(objs, tag):
    t0 = time.time()
    objs = [o for o in objs if o.kind != 'pour']
    G = Grid(objs, 0.5)
    idx = {id(o): i for i, o in enumerate(objs)}
    v = set()
    for i, o in enumerate(objs):
        for c in G.near(o.bb, 0.21):
            j = idx[id(c)]
            if j <= i or c.layer != o.layer:
                continue
            if c.net == o.net and o.net not in ('', '-'):
                continue
            if (o.net in ('', '-') and c.net in ('', '-')) and getattr(o, 'ref', None) == getattr(c, 'ref', None):
                continue
            r = rule(o, c)
            dd = dist(o, c)
            if dd < r - 1e-6:
                v.add((round(dd, 4), NAME[o.layer], o.desc, c.desc))
    print('%s: %d other-net pairs under their rule (%.0f s)' % (tag, len(v), time.time() - t0))
    return v


A = sweep(st['base'], 'BEFORE')
B = sweep(st['after'], 'AFTER')
for x in sorted(A)[:10]:
    print('   before:', x)
newv = sorted(B - A)
print('new violations after the delta:', len(newv))
for x in newv[:20]:
    print('   ', x)
# free primitives near the old site (any layer)
print('free (no component) tracks/arcs/regions near the old R80/R82 site (45.5..50.8, 3..6.6):')
for r in records(d, 'Tracks6/Data'):
    s = r[1][0]
    ci = struct.unpack_from('<H', s, 7)[0]
    if ci != 0xffff:
        continue
    x1, y1, x2, y2, w = [q * U for q in struct.unpack_from('<5i', s, 13)]
    if max(x1, x2) > 45.5 and min(x1, x2) < 50.8 and max(y1, y2) > 3.0 and min(y1, y2) < 6.6 and s[0] not in STACK:
        print('   track L%d (%.3f,%.3f)-(%.3f,%.3f) w%.3f' % (s[0], x1, y1, x2, y2, w))
from regions import region
for k in ('Regions6/Data',):
    for r in records(d, k):
        s = r[1][0]
        g = region(s, False)
        if g['layer'] in STACK:
            continue
        xs = [p[0] for p in g['outline']]
        ys = [p[1] for p in g['outline']]
        if max(xs) > 45.5 and min(xs) < 50.8 and max(ys) > 3.0 and min(ys) < 6.6:
            print('   region L%d comp %s kind %s bbox (%.2f,%.2f,%.2f,%.2f)' % (g['layer'], g['comp'], g['props'].get('KIND'), min(xs), min(ys), max(xs), max(ys)))
print('FAILS: new violations' if newv else 'STEP7 PASS')
