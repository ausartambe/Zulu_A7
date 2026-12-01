"""Part gates for the new 0201s (south_A):
  1. body_check (tools/body_check.py bodies; comps.json + the new parts as R0201 on TOP) for the new refs:
     nominal body to every other Top body >= 0.26 mm (Component Clearance 0.254), body over / near pads (--gap 0.26
     for the body-body test, body_check's own 0.10 for body-pad), max-tolerance overlaps;
  2. a new pad under the U1 or U3 body (nominal and maximum outline) -> fail;
  3. new pad copper to printing Top Overlay silk (silk.json from the PcbDoc: texts, tracks (exact segment distance),
     arcs, fills) >= 0.26 mm.
    python part_gates.py <model_with_parts.json> parts.json
"""
import json
import sys

from geom import body_check
from geom import COMPS, bgap, rbox, silk_gap


def main():
    M = json.load(open(sys.argv[1]))
    parts = json.load(open(sys.argv[2]))
    refs = {p['ref'] for p in parts}
    D = json.loads(json.dumps(COMPS))
    D['comps'] = [c for c in D['comps'] if c['ref'] not in refs] + [
        {'ref': p['ref'], 'layer': 'TOP', 'rot': float(p['rot']), 'pattern': 'R0201'} for p in parts]
    built = body_check.build(M, D)
    res = body_check.check(built, refs, 0.10)
    bb = []                                   # body-body at the 0.26 requirement
    top = built['Top']
    for r in sorted(refs):
        for o, d in top.items():
            if o == r:
                continue
            for x in top[r]['body']:
                for y in d['body']:
                    g = bgap(x, y)
                    if g < 1.0:
                        bb.append((round(g, 4), r, o))
    bb.sort()
    fails = 0
    print('1. bodies (nominal R0201 0.60 x 0.30) -- nearest other Top bodies:')
    for g, r, o in bb[:10]:
        print('   %-5s %-6s %.4f %s' % (r, o, g, 'FAIL' if g < 0.26 else 'ok'))
    fails += sum(1 for g, _, _ in bb if g < 0.26)
    print('   body_check findings for the new refs (body-body < 0.10, max overlaps, body over/near pads): %d' % len(res))
    for x in res:
        print('     ', x)
    fails += len(res)
    print('2. new pads under U1 / U3 bodies:')
    under = 0
    for r in sorted(refs):
        for p in [q for q in M['pads'] if q['ref'] == r]:
            pb = rbox(p['x'], p['y'], p['w'], p['h'])
            for big in ('U1', 'U3'):
                for b in top[big]['body'] + top[big]['bodyt']:
                    g = bgap(pb, b)
                    if g < 0:
                        under += 1
                        print('   %s-%s under %s (%.3f)' % (r, p['pad'], big, g))
    print('   %d (min gap to U1/U3 bodies: %.4f)' % (under, min(
        bgap(rbox(p['x'], p['y'], p['w'], p['h']), b) for p in M['pads'] if p['ref'] in refs
        for big in ('U1', 'U3') for b in top[big]['bodyt'])))
    fails += under
    print('3. new pad to printing Top silk (>= 0.26):')
    sg = []
    for p in M['pads']:
        if p['ref'] in refs:
            sg.append((round(silk_gap(rbox(p['x'], p['y'], p['w'], p['h'])), 4), '%s-%s' % (p['ref'], p['pad'])))
    sg.sort()
    for g, n in sg[:6]:
        print('   %-7s %.4f %s' % (n, g, 'FAIL' if g < 0.26 else 'ok'))
    fails += sum(1 for g, _ in sg if g < 0.26)
    print('PART GATES: %s (%d findings)' % ('PASS' if not fails else 'FAIL', fails))
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
