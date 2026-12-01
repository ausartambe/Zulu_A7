"""Gates on the new resistors that the shared tools do not cover (read-only):

    python part_gate.py <model_placed.json>

1. Bodies: each new R0201 as a 0.66 x 0.36 mm box (0.60 x 0.30 body + tolerance) centred on its pads, turned with the
   part; >= 0.26 mm (Component Clearance 0.254) from every other Top body of tools/body_check.py (nominal and maximum
   boxes, as body_check checks body_body) and from each other; the gap to their maximum-tolerance boxes is reported
   too (it must not overlap); not under U1's or U3's body.
2. Silk: every new pad >= 0.26 mm from every printing Top Overlay object (silk.json from silk.py, read from the PcbDoc
   like tools/route/led_labels/find_spots.py).
3. Pad to pad: every new pad >= 0.15 mm from every pad of another part on Top (any net).
Also writes comps_with_parts.json (tools/route/body_gate/comps.json + the 8 resistors) for tools/body_check.py --comps.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, TOOLS)
import body_check  # noqa: E402

BOX = (0.66, 0.36)


def gap(a, b):
    return body_check.gap(a, b)


def main():
    M = json.load(open(sys.argv[1]))
    parts = json.load(open(os.path.join(HERE, 'parts.json')))
    refs = {p['ref'] for p in parts}
    D = json.load(open(body_check.COMPS))
    D['comps'] = [c for c in D['comps'] if c['ref'] not in refs] + \
        [{'ref': p['ref'], 'layer': 'TOP', 'rot': float(p['rot']), 'pattern': 'R0201'} for p in parts]
    json.dump(D, open(os.path.join(HERE, 'comps_with_parts.json'), 'w'), indent=0)
    top = body_check.build(M, D)['Top']
    mine = {}
    for p in parts:
        cx, cy = (p['pad1'][0] + p['pad2'][0]) / 2, (p['pad1'][1] + p['pad2'][1]) / 2
        L, W = BOX if p['rot'] % 180 == 0 else BOX[::-1]
        mine[p['ref']] = (cx - L / 2, cy - W / 2, cx + L / 2, cy + W / 2)
    bad = 0
    print('1. bodies (0.66 x 0.36 box) >= 0.26 to every other Top body, none under U1/U3')
    for r, b in sorted(mine.items()):
        rows, rowt = [], []
        for o, v in top.items():
            if o == r:
                continue
            ob = mine.get(o)
            for x in ([ob] if ob else v['body']):
                rows.append((round(gap(b, x), 4), o))
            for x in ([] if ob else v['bodyt']):
                rowt.append((round(gap(b, x), 4), o))
        rows.sort()
        rowt.sort()
        g, o = rows[0]
        gt, ot = rowt[0]
        under = [u for u in ('U1', 'U3') if any(gap(b, x) < 0 for x in top[u]['body'] + top[u]['bodyt'])]
        ok = g >= 0.26 and gt >= 0 and not under
        bad += not ok
        print('   %-5s nearest nominal body %-5s %.4f | nearest max-tolerance body %-5s %.4f  %s%s' % (
            r, o, g, ot, gt, 'ok' if ok else 'FAIL', (' under ' + ','.join(under)) if under else ''))
    print('2. pads >= 0.26 from printing Top Overlay silk')
    silk = json.load(open(os.path.join(HERE, 'silk.json')))
    for p in M['pads']:
        if p['ref'] not in refs:
            continue
        pb = (p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2)
        g, k = min((gap(pb, b), k) for k, b in silk)
        ok = g >= 0.26
        bad += not ok
        print('   %s-%s nearest silk %.4f (%s) %s' % (p['ref'], p['pad'], g, k, 'ok' if ok else 'FAIL'))
    print('3. new pads >= 0.15 from pads of other parts (Top)')
    worst = 9
    for p in M['pads']:
        if p['ref'] not in refs:
            continue
        pb = (p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2)
        for q in M['pads']:
            if q['ref'] == p['ref'] or not (q['drill'] or 'Top Layer' in (q['layers'] or [])):
                continue
            qb = (q['x'] - q['w'] / 2, q['y'] - q['h'] / 2, q['x'] + q['w'] / 2, q['y'] + q['h'] / 2)
            g = gap(pb, qb)
            if g < worst:
                worst, wp = g, (p['ref'] + '-' + p['pad'], q['ref'] + '-' + q['pad'])
            if g < 0.15:
                bad += 1
                print('   FAIL %s-%s to %s-%s %.4f' % (p['ref'], p['pad'], q['ref'], q['pad'], g))
    print('   min %.4f (%s to %s)' % (worst, *wp))
    print('PART_GATE: %s' % ('PASS' if not bad else 'FAIL (%d)' % bad))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
