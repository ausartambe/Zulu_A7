"""fix_checks.py -- fix round 2026-12-11: measure the three geometry fixes on a plan (read-only; prints, and writes <out.json>).

    python -B tools/route/rev4/jtag/final/fix_checks.py <base_moved.json> <plan.json> <out.json>

  junctions   every end of every ADDED track: the directions of all same-net same-layer tracks meeting there (shared
              end within 0.01 mm, or the end on another track's interior = T) and the smallest angle between two of
              them; a 2-track bend reports its interior angle.  Ends inside a pad / via land only are not junctions.
  projected   for every ADDED via: the projected (XY) hole gap to every other-net via, ANY span (centre distance minus
              the two hole radii); negative = overlap.  Plus the different-net disjoint-span overlap rows of the whole
              result (fab_facts' loop, one row per net pair and place).
  segments    added tracks shorter than 0.06 mm; added tracks not at 0 / 45 / 90 deg (off-45).
  margins     the changed items' (G1 TCK, G2 GND strap, G3 VU branch) minimum gap to other-net copper on a shared layer
              (judge.gap, JP pads per layer), and the C11-2 gap of the GND strap.
"""
# NE study copy (2026-12-16): paths relative.  Was: Rev 5 STEMMA harness copy (2026-12-15) of the Rev 4 file of the same name: paths re-pointed to Rev_5 / scratch copies.
import json
import math
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import jtaglib as L  # noqa: E402
sys.path.insert(1, L.TOOLS)
import judge as J  # noqa: E402
import compose_plan as CP  # noqa: E402

JOIN = 0.01


def ang(dx, dy):
    return math.degrees(math.atan2(dy, dx)) % 360.0


def on_interior(x, y, t):
    dx, dy = t['x2'] - t['x1'], t['y2'] - t['y1']
    Ln = math.hypot(dx, dy)
    if Ln == 0:
        return False
    k = ((x - t['x1']) * dx + (y - t['y1']) * dy) / Ln
    d = abs((x - t['x1']) * dy - (y - t['y1']) * dx) / Ln
    return d <= t['w'] / 2 + 1e-4 and JOIN < k < Ln - JOIN


def junctions(Res, added):
    by = {}
    for t in Res['tracks']:
        by.setdefault((t['net'], t['layer']), []).append(t)
    rows = []
    for a in added:
        for (x, y) in ((a['x1'], a['y1']), (a['x2'], a['y2'])):
            dirs = []
            for t in by[(a['net'], a['layer'])]:
                e1 = math.hypot(t['x1'] - x, t['y1'] - y) <= JOIN
                e2 = math.hypot(t['x2'] - x, t['y2'] - y) <= JOIN
                if e1 and not e2:
                    dirs.append(ang(t['x2'] - x, t['y2'] - y))
                elif e2 and not e1:
                    dirs.append(ang(t['x1'] - x, t['y1'] - y))
                elif not e1 and not e2 and on_interior(x, y, t):
                    dirs += [ang(t['x2'] - x, t['y2'] - y), ang(t['x1'] - x, t['y1'] - y)]
            if len(dirs) < 2:
                continue
            ds = sorted(dirs)
            gaps = [(ds[(i + 1) % len(ds)] - ds[i]) % 360.0 for i in range(len(ds))]
            if len(ds) == 2:
                gaps = [min(gaps)]
            rows.append({'net': a['net'], 'layer': a['layer'], 'at': [round(x, 4), round(y, 4)], 'n': len(ds),
                         'dirs': [round(d, 2) for d in ds], 'min_angle': round(min(gaps), 3)})
    seen, out = set(), []
    for r in rows:
        k = (r['net'], r['layer'], tuple(r['at']))
        if k not in seen:
            seen.add(k)
            out.append(r)
    return sorted(out, key=lambda r: r['min_angle'])


def spanix(v):
    s = L.span(v)
    return L.STACK.index(s[0]), L.STACK.index(s[-1])


def projected(Res, added_v):
    out = []
    for a in added_v:
        best = None
        for b in Res['vias']:
            if b['net'] == a['net']:
                continue
            d = math.hypot(a['x'] - b['x'], a['y'] - b['y'])
            if d > 1.0:
                continue
            g = d - a['hole'] / 2 - b['hole'] / 2
            if best is None or g < best[0]:
                best = (round(g, 4), '%s (%.4f, %.4f) %s-%s' % (b['net'], b['x'], b['y'], *L.span(b)[::len(L.span(b)) - 1]))
        out.append({'via': '%s (%.4f, %.4f) %s-%s' % (a['net'], a['x'], a['y'], a['from'], a['to']), 'min_gap': best})
    rows = []
    hv = sorted(Res['vias'], key=lambda v: v['x'])
    for i, a in enumerate(hv):
        for b in hv[i + 1:]:
            if b['x'] - a['x'] > 0.5:
                break
            if a['net'] == b['net'] or abs(b['y'] - a['y']) > 0.5:
                continue
            ia, ib = spanix(a), spanix(b)
            if ia[0] <= ib[1] and ib[0] <= ia[1]:
                continue
            ov = (a['hole'] + b['hole']) / 2 - math.hypot(a['x'] - b['x'], a['y'] - b['y'])
            if ov > 0:
                rows.append((tuple(sorted((a['net'], b['net']))), round((a['x'] + b['x']) / 2, 1), round((a['y'] + b['y']) / 2, 1),
                             round(ov, 4)))
    uniq = {}
    for r in rows:
        k = r[:3]
        if k not in uniq or r[3] > uniq[k][3]:
            uniq[k] = r
    return out, sorted(uniq.values(), key=lambda r: -r[3])


def margin(Res, x, kx):
    lays = {x['layer']} if kx == 't' else set(L.span(x))
    bx = J.bbox(kx, x)
    best = (9.0, '')
    objs = [('p', p) for p in Res['pads']] + [('t', t) for t in Res['tracks']] + [('v', v) for v in Res['vias']]
    for k, o in objs:
        if (o.get('net') or '') == x['net']:
            continue
        lo = set(J.pad_layers(o)) if k == 'p' else ({o['layer']} if k == 't' else set(L.span(o)))
        sh = lays & lo
        if not sh:
            continue
        b = J.bbox(k, o)
        if b[0] > bx[2] + 0.6 or bx[0] > b[2] + 0.6 or b[1] > bx[3] + 0.6 or bx[1] > b[3] + 0.6:
            continue
        for lay in sh:
            oo = L.pad_on_layer(o, lay) if k == 'p' else o
            g = J.gap(kx, x, k, oo)
            if g < best[0]:
                best = (round(g, 4), '%s on %s' % (J.desc(k, oo), lay))
    return best


def main():
    bn, plan, out = sys.argv[1:4]
    Bn, _ = L.strip_ko(json.load(open(bn)))
    P = json.load(open(plan))
    Res = CP.apply(Bn, P)
    for v in Res['vias']:
        v['span'] = L.span(v)
    rep = {'plan': plan, 'md5': L.md5(plan)}
    rep['junctions'] = junctions(Res, P['tracks'])
    rep['acute'] = [r for r in rep['junctions'] if r['min_angle'] < 90.0 - 1e-6]
    rep['via_projected'], rep['projected_overlap_rows'] = projected(Res, P['vias'])
    short = [t for t in P['tracks'] if math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) < 0.06]
    off = [t for t in P['tracks'] if min(abs(((ang(t['x2'] - t['x1'], t['y2'] - t['y1']) + 22.5) % 45.0) - 22.5), 99) > 0.01]
    rep['short_lt_0.06'] = short
    rep['off45'] = len(off)
    def near_g1(o):
        pts = [(o['x'], o['y'])] if 'x' in o else [(o['x1'], o['y1']), (o['x2'], o['y2'])]
        return o['net'] == 'TCK' and any(24.8 <= x <= 25.2 and 11.4 <= y <= 12.35 for x, y in pts)
    sel = {'G1 TCK': near_g1,
           'G2 GND strap': lambda o: o['net'] == 'GND' and o.get('layer') == 'Bottom Layer' and abs(o.get('y1', 0) - 22.15) < 1e-6
           and abs(o.get('x1', 0) - 3.9999) < 1e-6,
           'G3 VU branch': lambda o: o['net'] == 'VU'}
    rep['margins'] = {}
    for name, f in sel.items():
        rows = [(margin(Res, t, 't'), J.desc('t', t)) for t in P['tracks'] if f(t)] + \
               [(margin(Res, dict(v, span=L.span(v)), 'v'), J.desc('v', dict(v, span=L.span(v)))) for v in P['vias'] if f(v)]
        rep['margins'][name] = sorted(rows)
    strap = [t for t in P['tracks'] if sel['G2 GND strap'](t)]
    c112 = [p for p in Res['pads'] if p['ref'] == 'C11' and p['pad'] == '2'][0]
    gv = [v for v in Res['vias'] if v['net'] == 'GND' and abs(v['x'] - 4.6499) < 1e-4 and abs(v['y'] - 22.15) < 1e-4][0]
    rep['strap'] = {'tracks': strap, 'gap_to_C11-2': [round(J.gap('t', t, 'p', c112), 4) for t in strap],
                    'via_land_gap_to_C11-2': round(J.gap('v', gv, 'p', c112), 4)}
    json.dump(rep, open(out, 'w', newline='\n'), indent=1, default=str)
    print('fix_checks %s (%s)' % (os.path.basename(plan), rep['md5'][:8]))
    print('junctions at added-track ends: %d; under 90 deg: %d' % (len(rep['junctions']), len(rep['acute'])))
    for r in rep['junctions'][:8]:
        print('   %7.3f deg  %s %s at %s dirs %s' % (r['min_angle'], r['net'], r['layer'], r['at'], r['dirs']))
    print('added vias, projected hole gap to the nearest other-net via (any span):')
    for r in sorted(rep['via_projected'], key=lambda r: r['min_gap'][0] if r['min_gap'] else 9):
        print('   %s -> %s' % (r['via'], r['min_gap']))
    print('different-net disjoint-span projected overlap rows (result): %d' % len(rep['projected_overlap_rows']))
    for r in rep['projected_overlap_rows']:
        print('   ', r)
    print('added tracks < 0.06 mm: %d; off-45 added tracks: %d' % (len(short), len(off)))
    for name, rows in rep['margins'].items():
        print('%s: min gap %s' % (name, rows[0] if rows else None))
        for r in rows:
            print('     %s' % (r,))
    print('strap', rep['strap'])


if __name__ == '__main__':
    main()
