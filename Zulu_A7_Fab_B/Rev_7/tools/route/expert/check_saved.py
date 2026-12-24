"""check_saved.py MODEL.json PcbDoc [--plan PART.json ...]   -- the saved board with its poured areas and teardrops, exact geometry.
MODEL.json = route_model.py's reading of the same file (tracks, vias, pads).  Tests: tracks / vias / pads equal the plan; every copper region of the file
against foreign copper (0.09, own rule of the area less 0.002) and other regions; regions against the board edge and X3 keep-outs; nets in one piece with
the regions counted as copper; every GND piece of Top / Bottom tied to L2 by a via or a through pad."""
import collections, json, math, os, sys
sys.dont_write_bytecode = True
import xp, regions
from xp import gl, conn, STACK, SH, KO
CLR = {'GND_TOP': .20, 'GND_BOTTOM': .20}
PLANE = {'L2-GND': 'GND', 'L5-VCC3V3': 'VCC3V3'}
SDN = lambda L, a, b: 0 if L not in ('L3-SIG', 'L4-SIG') else .20 if 'SDRAM-CLK' in (a, b) else .10 if a in gl.SD or b in gl.SD else 0


class Shape:
    """polygon with holes; edges in a 0.5 mm grid"""
    def __init__(s, r):
        s.r = r; s.rings = [r['pts']] + r['holes']; s.E = [(a, b) for q in s.rings for a, b in zip(q, q[1:] + q[:1]) if a != b]; s.g = collections.defaultdict(list)
        for i, (a, b) in enumerate(s.E):
            for x in range(int(min(a[0], b[0]) / .5), int(max(a[0], b[0]) / .5) + 1):
                for y in range(int(min(a[1], b[1]) / .5), int(max(a[1], b[1]) / .5) + 1): s.g[(x, y)].append(i)
        xs = [p[0] for p in r['pts']]; ys = [p[1] for p in r['pts']]; s.bb = (min(xs), min(ys), max(xs), max(ys))
        s.row = collections.defaultdict(list)
        for a, b in s.E:
            for y in range(int(min(a[1], b[1]) / .5), int(max(a[1], b[1]) / .5) + 1): s.row[y].append((a, b))

    def inside(s, x, y):
        c = False
        for (x1, y1), (x2, y2) in s.row.get(int(y / .5), ()):
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
        return c

    def dist(s, o, lim=.45):
        """distance of a convex object (points, radius) to the copper of the region; 0 when they meet"""
        if o.bb[0] > s.bb[2] + lim or o.bb[2] < s.bb[0] - lim or o.bb[1] > s.bb[3] + lim or o.bb[3] < s.bb[1] - lim: return 9.
        if any(s.inside(*p) for p in o.pts): return 0.
        I = set()
        for x in range(int((o.bb[0] - lim) / .5), int((o.bb[2] + lim) / .5) + 1):
            for y in range(int((o.bb[1] - lim) / .5), int((o.bb[3] + lim) / .5) + 1): I.update(s.g.get((x, y), ()))
        d = 9.; oe = gl.edges(o)
        for i in I:
            a, b = s.E[i]
            if o.n > 2 and gl.inside(a, o.pts): return 0.
            for c, e in oe: d = min(d, gl.segseg(a, b, c, e))
        return max(0., d - o.r)


def run(M, path, quiet=False):
    F = collections.OrderedDict((k, []) for k in ('area clearance', 'area to area', 'area edge / keep-out', 'planes', 'planned areas', 'teardrops', 'open nets', 'loose GND pieces')); R, P, nets = regions.load(path)
    S = [Shape(r) for r in R if r['layer'] in STACK and r['stream'] == 'ShapeBasedRegions6' and not r['keepout']]
    obs, nn, E, info = conn.graph(M); d = conn.partition(nn + len(S), E, info); near = collections.Counter(); low = collections.defaultdict(lambda: 9.); plane = {'L2-GND': nn - 2, 'L5-VCC3V3': nn - 1}
    pname = lambda r: P[r['poly']]['name'] if r['poly'] is not None and r['poly'] < len(P) else 'teardrop'
    for i, s in enumerate(S):
        r = s.r; L = r['layer']; nm = pname(r); lim = CLR.get(nm, run.clr.get(nm, .09))
        if L in PLANE:                                 # the plane: solid piece of the right net, joined only to what it really touches
            if r['net'] != PLANE[L]: F['planes'].append('%s region of net %s' % (SH[L], r['net']))
            d.u(nn + i, plane[L])
        for o in obs[L]:
            if o.net == r['net'] and o.net:
                if s.dist(o, .05) <= 1e-6: d.u(o.uid, nn + i)
                continue
            g = s.dist(o); low[nm] = min(low[nm], g); need = max(lim, SDN(L, r['net'], o.net))
            if nm.startswith('GND_'):
                q = 'USB pair' if o.net in ('USB_D_P', 'USB_D_N') else 'drilled pad' if o.k == 'p' and o.src['drill'] else ''
                if q: need = .30 if q == 'USB pair' else .25; low[nm + ' to ' + q] = min(low[nm + ' to ' + q], g)
            if g < need - .002: F['area clearance'].append('%s %s %.4f < %.2f %s %s' % (SH[L], nm, g, need, o.net, o.lab))
        if min(s.bb[0], s.bb[1], xp.W - s.bb[2], xp.H - s.bb[3]) < (.248 if L in PLANE else .398): F['area edge / keep-out'].append('%s edge %s' % (nm, s.bb))
        if L == 'Top Layer':
            for z in KO['areas']:
                if s.dist(gl.O('k', '', [(z[0] + .003, z[1] + .003), (z[2] - .003, z[1] + .003), (z[2] - .003, z[3] - .003), (z[0] + .003, z[3] - .003)], 0, None, -1, '')) <= 0: F['area edge / keep-out'].append('%s keep-out %s' % (nm, z))
    for i, s in enumerate(S):
        for j in range(i):
            t = S[j]
            if t.r['layer'] != s.r['layer'] or s.bb[0] > t.bb[2] + .3 or t.bb[0] > s.bb[2] + .3 or s.bb[1] > t.bb[3] + .3 or t.bb[1] > s.bb[3] + .3: continue
            a, b = (s, t) if len(s.E) < len(t.E) else (t, s); g = 9.
            for p, q in a.E:
                g = min(g, b.dist(gl.O('t', '', [p, q], 0, None, -1, '')))
                if g <= 0: break
            if s.r['net'] == t.r['net']:
                if g <= 1e-6: d.u(nn + i, nn + j)
            else:
                lim = max(CLR.get(pname(s.r), run.clr.get(pname(s.r), .09)), CLR.get(pname(t.r), run.clr.get(pname(t.r), .09)))
                if g < lim - .002: F['area to area'].append('%s %.4f < %.2f %s / %s near %s' % (SH[s.r['layer']], g, lim, pname(s.r), pname(t.r), s.r['pts'][0]))
    for L, n in PLANE.items():
        c = [s for s in S if s.r['layer'] == L]; w = [s for s in c if regions.area(s.r['pts']) > 1000]
        if len(w) != 1: F['planes'].append('%s: %d plane pieces, one expected' % (SH[L], len(w)))
        for o in obs[L]:                               # every via and drilled pad of the plane net must meet the pour
            if o.net == n and o.k in 'vp' and not any(s.dist(o, .05) <= 1e-6 for s in c): F['planes'].append('%s: %s %s does not meet the plane' % (SH[L], o.net, o.lab))
    if run.want:                                       # the planned areas: name, net, layer, outline points, one poured piece of the forecast size
        for nm, (net, L, out, size) in run.want.items():
            q = [i for i, p in enumerate(P) if p['name'] == nm]
            if len(q) != 1: F['planned areas'].append('%s: %d areas of that name' % (nm, len(q))); continue
            p = P[q[0]]; c = [s for s in S if s.r['poly'] == q[0]]; ar = sum(regions.area(s.r['pts']) - sum(map(regions.area, s.r['holes'])) for s in c)
            if nets[int(p['NET'])] != net or any(s.r['layer'] != L for s in c): F['planned areas'].append('%s: net %s layers %s' % (nm, nets[int(p['NET'])], {s.r['layer'] for s in c}))
            mil = lambda z: float(z.replace('mil', '')) * .0254; V = [(mil(p['VX%d' % i]) - run.org[0], mil(p['VY%d' % i]) - run.org[1]) for i in range(len([z for z in p if z[:2] == 'VX' and z[2:].isdigit()]))]
            if any(min(math.dist(a, b) for b in V) > .003 for a in out) or any(min(math.dist(a, b) for b in out) > .003 for a in V): F['planned areas'].append('%s: outline differs' % nm)
            if (nm.startswith('PWR') and len(c) != 1) or ar < .9 * size: F['planned areas'].append('%s: %d pieces, %.2f mm2, forecast %.2f' % (nm, len(c), ar, size))
        if not any(pname(s.r) == 'teardrop' for s in S): F['teardrops'].append('no teardrop on the board')
    for net, g in conn.pins(d, info).items():
        if net and len(g) > 1: F['open nets'].append('%s: %d pieces %s' % (net, len(g), [sorted(x[0] for x in z)[:3] for z in g][:4]))
    for i, s in enumerate(S):
        if s.r['net'] == 'GND' and s.r['layer'] in ('Top Layer', 'Bottom Layer') and d.f(nn + i) != d.f(plane['L2-GND']): F['loose GND pieces'].append('%s %s %.2f mm2 at %s' % (SH[s.r['layer']], pname(s.r), regions.area(s.r['pts']), s.r['pts'][0]))
    if not quiet:
        c = collections.defaultdict(lambda: [0, 0.])
        for s in S: k = (SH[s.r['layer']], pname(s.r), s.r['net'] if s.r['net'] else ''); k = k if k[1] != 'teardrop' else k[:2] + ('*',); c[k][0] += 1; c[k][1] += regions.area(s.r['pts']) - sum(map(regions.area, s.r['holes']))
        for k in low:
            if ' to ' in k: print('  smallest gap %-28s %.4f' % (k, low[k]))
        for k, v in sorted(c.items()): print('  %-4s %-18s %-8s %4d pieces %8.2f mm2  nearest foreign copper %s' % (*k, v[0], v[1], '%.4f' % low[k[1]] if low[k[1]] < 9 else '-'))
        for k, v in F.items():
            print('  %-22s %s' % (k, 'PASS' if not v else 'FAIL %d' % len(v))); [print('        ', x) for x in v[:12]]
    return not any(F.values()), F


run.clr = {}; run.want = {}; run.org = (0, 0)


def main():
    a = sys.argv[1:]; M = json.load(open(a[0])); ok = True; parts = []
    if '--plan' in a: parts = [json.load(open(x)) for x in a[a.index('--plan') + 1:]]
    B = xp.base(lands=bool(parts) or '--lands' in a); e = xp.apply(B, parts); assert not e, e
    run.clr = {p['name']: p['clr'] for p in B['polys']}
    M['tp'] = B['tp']; M['polys'] = []
    if B['polys']:
        import fill, olefile
        from emit_expert import GND_AREAS
        A = xp.pour(B, gl.build(B, False)[0]); run.want = {n: (p['net'], p['layer'], [tuple(q) for q in p['outline']], m.sum() / xp.k ** 2) for n, (p, m) in A.items()}
        ob = gl.build(B, True)[0]
        for n, L, o in GND_AREAS: run.want[n] = ('GND', L, o, fill.kept(B, ob, A, L).sum() / xp.k ** 2)
        b = {}; [b.setdefault(k, v) for r in regions.recs(olefile.OleFileIO(a[1]).openstream('Board6/Data').read()) for k, v in regions.props(r).items()]
        run.org = tuple(float(b[z].replace('mil', '')) * .0254 for z in ('ORIGINX', 'ORIGINY'))
    if parts:
        near = lambda x, Y: any(all(abs(p - q) < .0016 for p, q in zip(x[1], y)) for y in Y.get(x[0], ()))
        for nm, A, Q in (('tracks', M['tracks'], B['tracks']), ('vias', M['vias'], B['vias'])):
            key = (lambda t: ((t['net'], t['layer'], round(t['w'], 3)), [z for q in sorted([(t['x1'], t['y1']), (t['x2'], t['y2'])], key=lambda q: (round(q[0], 2), round(q[1], 2))) for z in q])) if nm == 'tracks' else (lambda v: ((v['net'], v['span'][0], v['span'][-1], round(v['size'], 3), round(v['hole'], 3)), [v['x'], v['y']]))
            g = [collections.defaultdict(list), collections.defaultdict(list)]
            for h, Z in zip(g, (A, Q)):
                for t in Z: h[key(t)[0]].append(key(t)[1])
            m1 = [key(t) for t in A if not near(key(t), g[1])]; m2 = [key(t) for t in Q if not near(key(t), g[0])]
            print('  %-7s saved %d plan %d; not in plan %d, missing %d' % (nm, len(A), len(Q), len(m1), len(m2))); ok &= not m1 and not m2 and len(A) == len(Q); [print('      ', x) for x in (m1[:4] + m2[:4])]
        # pads: side, place, size and net of every pad against the planned pads (moved parts and 0.85 mm lands included)
        T = collections.defaultdict(list); w = []
        for q in B['tp']:
            z = next(iter(q['layers'].values())); W2, H2 = (z['w'], z['h']) if round(z['rot']) % 180 == 0 else (z['h'], z['w']); T[(q['ref'], q['pad'])].append((q['x'], q['y'], W2, H2, q['net'], [] if q['drill'] else sorted(q['layers'])))
        for q in M['pads']:
            if not q['ref'] and q['pad'][:2] == 'FD': continue     # fiducials (2026-12-24): tools/fiducial_check.py
            c = [t for t in T[(q['ref'], q['pad'])] if max(abs(t[0] - q['x']), abs(t[1] - q['y'])) < .0021 and t[4] == q['net'] and (not t[5] or t[5] == sorted(q['layers'])) and (t[5] == [] or max(abs(t[2] - q['w']), abs(t[3] - q['h'])) < .003)]
            if c: T[(q['ref'], q['pad'])].remove(c[0])
            else: w.append((q['ref'], q['pad'], q['x'], q['y'], q['w'], q['h'], q['net'], q['layers'], 'plan', T[(q['ref'], q['pad'])][:1]))
        rest = [k for k, v in T.items() if v]; print('  pads    %d saved, %d not as planned, %d planned ones missing' % (len(M['pads']), len(w), len(rest))); ok &= not w and not rest; [print('      ', x) for x in w[:6]]
    r, F = run(M, a[1]); print('VERDICT', 'PASS' if r and ok else 'FAIL'); sys.exit(0 if r and ok else 1)


if __name__ == '__main__': main()
