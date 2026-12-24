"""saved.py PART.json ...  -- print and solder-mask check of the SAVED board (read-only).
Print comes from the PcbDoc, the parts from tools/route/illustration/comps.json (comps_from_board.py), the pads from the part files that are on
the board; run check_saved.py first, it proves that the saved pads are those.
Silk of texts and free lines: 0.254 to pad copper, 0.254 to other silk, 0.250 to the board edge, none under a part body.
Mask: web between the openings of two pads; different nets below 0.10 mm are listed, touching ones fail.  Mask left beside copper of another net: exposed copper fails.  Exit 1 on a failure."""
import sys; sys.dont_write_bytecode = True
import sk; from sk import *
sk.BC.COMPS = R + '/tools/route/illustration/comps.json'
T, L = overlay(); M, PADS, OPEN, BOD, VIA = world(sys.argv[1:]); bad = 0
P = [t for t in T if t['shown']] + L; S = [(q, shape(q)) for q in P]
print('%d printed texts, %d printed lines and dots, %d pads' % (sum(t['shown'] for t in T), len(L), len(M['pads'])))
for q, o in S:
    if q['kind'] != 'text' and q['ref']: continue                      # drawn with its footprint
    s = q['layer'].split()[0]; b = o.bb; near = lambda X: min(((gl.gap(o, p), p.lab) for p in X), key=lambda z: z[0])
    mates = [p for z, p in S if z is not q and z['layer'].split()[0] == s and not (q['kind'] == z['kind'] == 'line' and q['ref'] == z['ref'])]
    m = {'pad': near(PADS[s]), 'silk': near(mates), 'body': near(BOD[s]), 'edge': (min(b[0], b[1], W - b[2], H - b[3]), '')}
    F = [k for k, lim in (('pad', .254), ('silk', .254), ('edge', .25)) if m[k][0] < lim - 1e-4] + (['body'] if m['body'][0] <= 1e-6 else [])
    if F: bad += 1; print('SILK', o.lab, '; '.join('%s %.3f %s' % ((k,) + m[k]) for k in F))
for s in OPEN:
    O = OPEN[s]; web = []
    for i, a in enumerate(O):
        for b in O[i + 1:]:
            if max(a.bb[0] - b.bb[2], b.bb[0] - a.bb[2], a.bb[1] - b.bb[3], b.bb[1] - a.bb[3]) > .12: continue
            g = gl.gap(a, b)
            if a.net != b.net and g < .10: web.append((g, a.lab, a.net, b.lab, b.net))
    web.sort(key=lambda z: z[0]); f = [w for w in web if w[0] < .001 and not (a_ := w[1].split('-')[0]) == w[3].split('-')[0]]; bad += len(f)
    print('%s mask: %d webs under 0.10 mm between different nets, %d touching between two parts; smallest' % (s, len(web), len(f)))
    for w in web[:8]: print('   %.3f  %s (%s) / %s (%s)' % w)
obs, _ = gl.build(M, True)
for s in OPEN:                                                         # copper of another net beside an opening: the mask left between them
    C = [o for o in obs[s + ' Layer'] if o.k != 'p']; near = []
    for a in OPEN[s]:
        for b in C:
            if a.net == b.net or max(a.bb[0] - b.bb[2], b.bb[0] - a.bb[2], a.bb[1] - b.bb[3], b.bb[1] - a.bb[3]) > .05: continue
            g = gl.gap(a, b)
            if g < .044: near.append((g, a.lab, a.net, b.net))
    near.sort(key=lambda z: z[0]); f = [z for z in near if z[0] <= 0]; bad += len(f)
    print('%s mask beside foreign copper: %d under 0.044 mm, %d under 0.03 mm, %d exposed; smallest %s' % (s, len(near), sum(z[0] < .03 for z in near), len(f), ', '.join('%.4f %s (%s) / %s' % z for z in near[:5])))
print('PASS' if not bad else 'FAIL %d' % bad); sys.exit(bool(bad))
