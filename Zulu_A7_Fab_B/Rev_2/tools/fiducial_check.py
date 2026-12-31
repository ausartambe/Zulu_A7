"""fiducial_check.py [PcbDoc] [--before OLD.PcbDoc]   -- the six fiducials in the saved board, read from the file (read-only).
Each: free round pad 1.0 mm, no hole, no net, solder mask opening 2.0 mm, no paste. Around it: no copper of any kind (tracks, vias, pads, arcs, fills,
poured areas, teardrops) nearer than 0.55 mm to the dot, no other mask opening nearer than 0.10 mm to its opening, no print nearer than 0.10 mm.
Places and sizes stand in release_constants.py. Without an argument the board must be the pinned one.
With --before: everything else on the board (parts, pads, vias, tracks, texts, rules) is the same but the name C7. Exit 1 on a failure."""
import argparse, collections, math, os, struct, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/route/expert', HERE + '/route/expert/silk']
import olefile, regions, fab_facts as ff, release_constants as RC
U = 2.54e-6
FID, GAP, RULE = RC.FIDUCIALS, RC.FIDUCIAL_GAP, 'Clearance_FIDUCIAL'
DOT, RIM = RC.FIDUCIAL_DOT, (RC.FIDUCIAL_MASK - RC.FIDUCIAL_DOT) / 2     # diameter of the dot, mask opening past its edge
LAY = {1: 'Top', 32: 'Bottom', 74: 'Multi'}


def pads(o):
    """Every pad of the board. raw: its main record; tail: its size-and-shape record (rounded corners, slotted holes), empty for a plain pad."""
    d = o.openstream('Pads6/Data').read(); i = 0; comps = [regions.props(r).get('SOURCEDESIGNATOR', '') for r in regions.recs(o.openstream('Components6/Data').read())]
    while i < len(d):
        n = struct.unpack_from('<I', d, i + 1)[0]; name = d[i + 6:i + 6 + d[i + 5]].decode('latin1'); i += 5 + n; b = None
        for k in range(5):
            n = struct.unpack_from('<I', d, i)[0]; q = d[i + 4:i + 4 + n]; i += 4 + n
            if k == 3: b = q
            if k == 4: tail = bytes(q)
        I = lambda z: struct.unpack_from('<i', b, z)[0] * U; c = struct.unpack_from('<H', b, 7)[0]
        yield dict(name=name, ref=None if c == 0xFFFF else comps[c], layer=LAY.get(b[0], b[0]), net=struct.unpack_from('<H', b, 3)[0], x=I(13), y=I(17), sx=I(21), sy=I(25), hole=I(45), shape=b[49], paste=I(86), mask=I(90), flags=(b[101], b[102]), raw=bytes(b), tail=tail)


def org(o):
    b = {}
    for r in regions.recs(o.openstream('Board6/Data').read()):
        for k, v in regions.props(r).items(): b.setdefault(k, v)
    return [float(b[k].replace('mil', '')) * .0254 for k in ('ORIGINX', 'ORIGINY')]


def rules(o):
    d = o.openstream('Rules6/Data').read(); i = 0; R = []
    while i < len(d): n = struct.unpack_from('<I', d, i + 2)[0]; R.append(regions.props(d[i + 6:i + 6 + n])); i += 6 + n
    return R


def seg(p, a, b):
    vx, vy = b[0] - a[0], b[1] - a[1]; L = vx * vx + vy * vy; t = 0 if L == 0 else max(0, min(1, ((p[0] - a[0]) * vx + (p[1] - a[1]) * vy) / L))
    return math.hypot(p[0] - a[0] - t * vx, p[1] - a[1] - t * vy)


def poly(p, rings):
    ins = False; m = 99
    for q in rings:
        for a, b in zip(q, q[1:] + q[:1]):
            m = min(m, seg(p, a, b))
            if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < a[0] + (p[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1]): ins = not ins
    return 0.0 if ins else m


def main():
    a = argparse.ArgumentParser(); a.add_argument('pcb', nargs='?', default=RC.PCB); a.add_argument('--before'); a = a.parse_args()
    if os.path.abspath(a.pcb) == os.path.abspath(RC.PCB):
        try: RC.check_board(a.pcb)
        except ValueError as e: print('FAIL %s' % e); sys.exit(1)
    o = olefile.OleFileIO(a.pcb); ox, oy = org(o); P = list(pads(o)); bad = []
    def ok(c, t):
        print('%-4s %s' % ('ok' if c else 'FAIL', t)); c or bad.append(t)
    free = {p['name']: p for p in P if p['ref'] is None}
    ok(sorted(k for k in free if k.startswith('FD')) == sorted(FID) and sum(p['name'].startswith('FD') for p in P) == 6, 'six free pads FD1 to FD6')
    R, PL, nets = regions.load(a.pcb); g = ff.read_board(a.pcb)
    import sk
    T, L = sk.overlay(a.pcb); ink = [(q['layer'].split()[0], q.get('text') or q.get('ref') or 'line', sk.shape(q)) for q in [t for t in T if t['shown']] + L]
    for n, (side, x, y) in FID.items():
        p = free.get(n)
        if not p: ok(False, n + ' missing'); continue
        px, py = p['x'] - ox, p['y'] - oy
        ok(p['layer'] == side and math.hypot(px - x, py - y) < .003 and abs(p['sx'] - DOT) < .002 and abs(p['sy'] - DOT) < .002 and p['shape'] == 1 and p['hole'] == 0 and p['net'] == 0xFFFF,
           '%s %s at %.3f, %.3f, round %.3f x %.3f, hole %.2f, no net' % (n, p['layer'], px, py, p['sx'], p['sy'], p['hole']))
        ok(p['flags'] == (2, 2) and abs(p['mask'] - RIM) < .002 and p['paste'] <= -DOT / 2, '%s mask %+.3f, paste %+.3f (set by hand: %s)' % (n, p['mask'], p['paste'], p['flags'] == (2, 2)))
        D = []; M = []; full = {'Top': 'Top Layer', 'Bottom': 'Bottom Layer'}[side]; q = (px, py)
        for v in g['vias']:
            if side in v['span']: D.append((math.hypot(v['x'] - p['x'], v['y'] - p['y']) - v['size'] / 2, 'via', v['net']))
            if side in v['span']: M.append((D[-1][0] - RC.FIDUCIAL_MASK / 2, 'via ' + str(v['net'])))     # as if every via were open: the safe side
        for t in g['tracks']:
            if t['layer'] == side: D.append((seg((p['x'], p['y']), (t['x1'], t['y1']), (t['x2'], t['y2'])) - t['width'] / 2, 'track', t['net']))
        for z in P:
            if z is p or z['layer'] not in (side, 'Multi'): continue
            r = z['raw']; sx, sy = [struct.unpack_from('<i', r, k)[0] * U for k in ((37, 41) if z['layer'] == 'Multi' and side == 'Bottom' else (21, 25))]; ro = math.radians(struct.unpack_from('<d', r, 52)[0])
            dx, dy = p['x'] - z['x'], p['y'] - z['y']; u, w = dx * math.cos(ro) + dy * math.sin(ro), -dx * math.sin(ro) + dy * math.cos(ro)
            if r[51 if z['layer'] == 'Multi' and side == 'Bottom' else 49] == 1: m = min(sx, sy) / 2; e = math.hypot(max(abs(u) - sx / 2 + m, 0), max(abs(w) - sy / 2 + m, 0)) - m     # round or oblong
            else: e = math.hypot(max(abs(u) - sx / 2, 0), max(abs(w) - sy / 2, 0))     # any other shape as a rectangle: the safe side
            D.append((e, 'pad %s-%s' % (z['ref'], z['name']), '')); M.append((e - z['mask'] - RC.FIDUCIAL_MASK / 2, D[-1][1]))
        for r in R:
            if r['layer'] == full and not r['keepout']: D.append((poly(q, [r['pts']] + r['holes']), 'area ' + ((PL[r['poly']]['name'] if r['poly'] is not None and r['poly'] < len(PL) else '') or 'teardrop'), r['net']))
        for r in ff.simple_records(o.openstream('Arcs6/Data').read(), 1):
            if LAY.get(r[0]) == side: I = lambda z: struct.unpack_from('<i', r, z)[0] * U; D.append((abs(math.hypot(I(13) - p['x'], I(17) - p['y']) - I(21)) - I(41) / 2, 'arc', ''))     # as a full circle: the safe side
        for r in ff.simple_records(o.openstream('Fills6/Data').read(), 6):
            if LAY.get(r[0]) == side: x1, y1, x2, y2 = [v * U for v in struct.unpack_from('<4i', r, 13)]; D.append((math.hypot(max(x1 - p['x'], 0, p['x'] - x2), max(y1 - p['y'], 0, p['y'] - y2)), 'fill', ''))
        D.sort(key=lambda z: z[0]); d = D[0]
        ok(d[0] - DOT / 2 >= GAP - .002, '%s nearest copper %.3f mm from the dot: %s %s' % (n, d[0] - DOT / 2, d[1], d[2] or ''))
        m = min(M); ok(m[0] >= .10, '%s nearest other mask opening %.3f mm: %s' % (n, m[0], m[1]))
        dot = sk.gl.O('t', '', [q, q], RC.FIDUCIAL_MASK / 2, None, -1, n); s = min(((sk.gl.gap(dot, z), t) for l, t, z in ink if l == side), default=(9, ''))
        ok(s[0] >= .10, '%s nearest print %.3f mm from the opening: %s' % (n, s[0], s[1]))
    Q = rules(o); r = [z for z in Q if z.get('NAME') == RULE]
    c = {z['NAME']: int(z['PRIORITY']) for z in Q if z.get('RULEKIND') == 'Clearance'}
    ok(len(r) == 1 and r[0].get('ENABLED') == 'TRUE', 'rule %s: %s' % (RULE, {k: r[0].get(k) for k in ('SCOPE1EXPRESSION', 'GAP', 'GENERICCLEARANCE', 'PRIORITY')} if r else 'missing'))
    if r: ok(all(c[RULE] < v for k, v in c.items() if k.startswith(('Clearance_GND_FILL', 'Clearance_PWR'))), 'it stands before the rules of the ground fill')
    if a.before:
        b = olefile.OleFileIO(a.before); B = list(pads(b)); k = lambda z: (z['ref'], z['name'], z['raw'][:62]); w = lambda A: collections.Counter(k(z) for z in A if not (z['ref'] is None and z['name'] in FID))
        ok(w(P) == w(B), 'all %d other pads the same' % len(B)); h = ff.read_board(a.before); f = lambda t: collections.Counter(repr(sorted(z.items(), key=lambda i: i[0])) for z in t)
        for nm in ('vias', 'tracks', 'arcs'): ok(f(g[nm]) == f(h[nm]), '%s the same' % nm)
        cm = lambda z: collections.Counter(tuple(regions.props(r).get(j) for j in ('SOURCEDESIGNATOR', 'X', 'Y', 'ROTATION', 'LAYER', 'PATTERN')) for r in regions.recs(z.openstream('Components6/Data').read()))
        ok(cm(o) == cm(b), 'parts the same'); T0, L0 = sk.overlay(a.before); t = lambda A: collections.Counter((z['layer'], z['text'], round(z['x'], 3), round(z['y'], 3), z['rot'], round(z['h'], 3), z['shown'], z['ref']) for z in A)
        ok(sorted((t(T) - t(T0)).elements()) and all(z[1] == 'C7' for z in list((t(T) - t(T0)).elements()) + list((t(T0) - t(T)).elements())) and len(list((t(T) - t(T0)).elements())) == 1, 'texts the same but C7: %s' % list((t(T) - t(T0)).elements()))
        v = lambda z: {x['NAME']: {i: j for i, j in x.items() if i not in ('PRIORITY', 'UNIQUEID')} for x in rules(z)}; x, y = v(o), v(b); ok({i: j for i, j in x.items() if i != RULE} == y, 'all %d other rules the same' % len(y))
        teard = lambda path: collections.Counter((z['layer'], z['net'], round(regions.area(z['pts']), 4)) for z in regions.load(path)[0] if z['poly'] is None or z['poly'] == 0xFFFF)
        ok(teard(a.pcb) == teard(a.before), 'teardrops the same')
    print('PASS' if not bad else 'FAIL %d' % len(bad)); sys.exit(bool(bad))


if __name__ == '__main__': main()
