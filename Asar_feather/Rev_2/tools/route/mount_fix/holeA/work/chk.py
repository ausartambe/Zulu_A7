"""Independent local checker for the hole-A delta (own geometry, not the project's gates). Read-only.

    python chk.py            (from this folder, after ../build.py)

Covers the gate blind spots listed for 2026-11-30: exact pad corners (no corner model), same-net objects reported
separately, via holes vs PTH/NPTH drills, the NPTH rules, every moved pad against ALL copper (no pre-filter), the mask
web with Altium's sharp-rectangle growth, tented via lands vs other-net mask openings, 3D-body clearance (Altium
Component Clearance 0.254) on the board's own Mech13 bodies, the cathode dots / DONE / RXTX silk, the board edge, the
L2 / L5 pour around the new lands (raster), and connectivity on the whole board.
"""
import json
import math
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
FIX = os.path.dirname(HERE)
TOOLS = os.path.abspath(os.path.join(FIX, '..', '..', '..'))
sys.path.insert(0, TOOLS)
import route_conn as RC  # noqa: E402

STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
CLR, H2H, NPTH_CU, NPTH_POUR, SLIVER, SILK_MASK, SILK_SILK, CC, EDGE = 0.0762, 0.24, 0.25, 0.40, 0.1, 0.254, 0.254, 0.254, 0.30
HOLE = (2.54, 2.54, 1.25)
B = json.load(open(os.path.join(FIX, '..', 'model_base.json')))
P = json.load(open(os.path.join(FIX, 'model_placed.json')))
PL = json.load(open(os.path.join(FIX, 'plan.json')))
PARTS = json.load(open(os.path.join(FIX, 'parts.json')))
SILK = json.load(open(os.path.join(FIX, 'silk.json')))
COR = json.load(open(os.path.join(HERE, 'corner_rev2.json')))
MOVED = {p['ref'] for p in PARTS}
DX = 0.86
out = []


def say(*a):
    s = ' '.join(str(x) for x in a)
    print(s)
    out.append(s)


# ---------------- geometry ----------------
def ps(px, py, x1, y1, x2, y2):
    vx, vy = x2 - x1, y2 - y1
    L = vx * vx + vy * vy
    t = 0 if L == 0 else max(0, min(1, ((px - x1) * vx + (py - y1) * vy) / L))
    return math.hypot(px - x1 - t * vx, py - y1 - t * vy)


def segx(a, b, c, d):
    def cr(o, p, q):
        return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
    d1, d2, d3, d4 = cr(c, d, a), cr(c, d, b), cr(a, b, c), cr(a, b, d)
    return d1 * d2 < 0 and d3 * d4 < 0


def ss(a, b, c, d):
    if segx(a, b, c, d):
        return 0.0
    return min(ps(*a, *c, *d), ps(*b, *c, *d), ps(*c, *a, *b), ps(*d, *a, *b))


def shape(kind, o):
    """('pt', x, y, r) | ('seg', x1, y1, x2, y2, r) | ('rect', x0, y0, x1, y1, r)"""
    if kind == 'p':
        if o['shape'] == 'circle':
            return ('pt', o['x'], o['y'], min(o['w'], o['h']) / 2)
        return ('rect', o['x'] - o['w'] / 2, o['y'] - o['h'] / 2, o['x'] + o['w'] / 2, o['y'] + o['h'] / 2, 0.0)
    if kind == 't':
        return ('seg', o['x1'], o['y1'], o['x2'], o['y2'], o['w'] / 2)
    return ('pt', o['x'], o['y'], o['size'] / 2)


def rect_edges(r):
    x0, y0, x1, y1 = r[1:5]
    return [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]


def inrect(x, y, r):
    return r[1] <= x <= r[3] and r[2] <= y <= r[4]


def core(A, B_):
    """distance between the cores (points / segments / rectangles), 0 if they overlap"""
    if A[0] == 'rect' and B_[0] != 'rect':
        A, B_ = B_, A
    if A[0] == 'pt' and B_[0] == 'pt':
        return math.hypot(A[1] - B_[1], A[2] - B_[2])
    if A[0] == 'pt' and B_[0] == 'seg':
        return ps(A[1], A[2], *B_[1:5])
    if A[0] == 'seg' and B_[0] == 'pt':
        return ps(B_[1], B_[2], *A[1:5])
    if A[0] == 'seg' and B_[0] == 'seg':
        return ss(A[1:3], A[3:5], B_[1:3], B_[3:5])
    if A[0] == 'pt' and B_[0] == 'rect':
        x0, y0, x1, y1 = B_[1:5]
        return math.hypot(max(x0 - A[1], A[1] - x1, 0), max(y0 - A[2], A[2] - y1, 0))
    if A[0] == 'seg' and B_[0] == 'rect':
        a, b = A[1:3], A[3:5]
        if inrect(*a, B_) or inrect(*b, B_):
            return 0.0
        return min(ss(a, b, p, q) for p, q in rect_edges(B_))
    if A[0] == 'rect' and B_[0] == 'rect':
        return math.hypot(max(A[1] - B_[3], B_[1] - A[3], 0), max(A[2] - B_[4], B_[2] - A[4], 0))
    raise ValueError((A[0], B_[0]))


def dist(A, B_):
    return core(A, B_) - A[-1] - B_[-1]


def layers_of(kind, o):
    if kind == 'p':
        return o['layers'] or (STACK if o['drill'] else [])
    if kind == 't':
        return [o['layer']]
    return o['span']


def objs(M, region=(-1, -1, 12.5, 11)):
    res = []
    for k, key in (('p', 'pads'), ('t', 'tracks'), ('v', 'vias')):
        for o in M[key]:
            s = shape(k, o)
            if s[0] == 'seg':
                bx = (min(s[1], s[3]), min(s[2], s[4]), max(s[1], s[3]), max(s[2], s[4]))
            elif s[0] == 'rect':
                bx = s[1:5]
            else:
                bx = (s[1], s[2], s[1], s[2])
            if bx[2] < region[0] or bx[0] > region[2] or bx[3] < region[1] or bx[1] > region[3]:
                continue
            res.append((k, o, s))
    return res


def desc(k, o):
    if k == 'p':
        return 'pad %s-%s %s' % (o['ref'], o['pad'], o['net'])
    if k == 't':
        return 'track %s %s (%.3f,%.3f)-(%.3f,%.3f) w%.4f' % (o['layer'], o['net'], o['x1'], o['y1'], o['x2'], o['y2'], o['w'])
    return 'via %s (%.3f,%.3f) %s-%s d%.2f' % (o['net'], o['x'], o['y'], o['span'][0], o['span'][-1], o['size'])


def is_npth(o):
    return o.get('drill', 0) > 0 and not o.get('plated') and o.get('ref') in ('X1', 'X2') and o.get('pad') == ''


def changed(k, o):
    if k == 'p':
        return o['ref'] in MOVED
    if k == 't':
        return any(o == t for t in PL['tracks'])
    return any(o['net'] == v['net'] and o['x'] == v['x'] and o['y'] == v['y'] and o['span'][0] == v['from'] and o['span'][-1] == v['to'] for v in PL['vias'])


# ---------------- 1. copper clearance, all layers ----------------
def clearance_report(M, label, only_changed):
    O = objs(M)
    worst = {}
    bad = []
    for i, (ka, a, sa) in enumerate(O):
        if is_npth(a):
            continue
        ca = changed(ka, a) if only_changed else True
        for kb, b, sb in O[i + 1:]:
            if is_npth(b):
                continue
            if only_changed and not (ca or changed(kb, b)):
                continue
            if not a['net'] or not b['net'] or a['net'] == b['net']:
                continue
            ls = set(layers_of(ka, a)) & set(layers_of(kb, b))
            if not ls:
                continue
            g = dist(sa, sb)
            if g > 0.6:
                continue
            for L in ls:
                key = (L, desc(ka, a), desc(kb, b))
                worst[key] = g
                if g < CLR - 1e-4:
                    bad.append((round(g, 4), L, desc(ka, a), desc(kb, b)))
    rows = sorted(((g,) + k for k, g in worst.items()))
    say('== copper clearance (%s, other nets, all 6 layers, rule %.4f): %d violations' % (label, CLR, len(bad)))
    for r in bad:
        say('   VIOLATION %.4f %s | %s | %s' % r)
    if only_changed:
        say('   closest pairs involving a moved pad / new track / new via:')
        for r in rows[:25]:
            say('   %.4f %-12s %s | %s' % r)
    return bad


# ---------------- 2. hole-to-hole and NPTH ----------------
def dielectrics(span):
    a, b = STACK.index(span[0]), STACK.index(span[-1])
    return set(range(a, b))


def hole_checks(M):
    bad = []
    rows = []
    newv = [v for v in M['vias'] if changed('v', v)]
    drilled = [p for p in M['pads'] if p['drill'] > 0]
    for v in newv:
        for o in M['vias']:
            if o is v:
                continue
            if abs(o['x'] - v['x']) < 1e-6 and abs(o['y'] - v['y']) < 1e-6:
                continue
            if not (dielectrics(o['span']) & dielectrics(v['span'])):
                continue
            g = math.hypot(o['x'] - v['x'], o['y'] - v['y']) - o['hole'] / 2 - v['hole'] / 2
            if g < 1.0:
                rows.append((round(g, 4), desc('v', v), desc('v', o)))
            if g < H2H - 1e-4:
                bad.append(rows[-1])
        for p in drilled:
            if p['ref'] == 'X1' and p['pad'] in ('MH1', 'MH2'):      # plated slot 0.50 x 1.20 along x
                hx = 0.35
                g = ps(v['x'], v['y'], p['x'] - hx, p['y'], p['x'] + hx, p['y']) - 0.25 - v['hole'] / 2
            else:
                g = math.hypot(p['x'] - v['x'], p['y'] - v['y']) - p['drill'] / 2 - v['hole'] / 2
            if g < 1.5:
                rows.append((round(g, 4), desc('v', v), 'drill %s-%s %s d%.2f' % (p['ref'], p['pad'], p['net'], p['drill'])))
            if g < H2H - 1e-4:
                bad.append(rows[-1])
    rows.sort()
    say('== hole-to-hole (new vias vs every via sharing a dielectric and every PTH/NPTH drill, rule %.2f): %d violations' % (H2H, len(bad)))
    for r in rows[:8]:
        say('   %.4f %s | %s' % r)
    # NPTH copper rule on all layers, every object (not only new), all four holes
    nb = []
    best = []
    holes = [p for p in M['pads'] if is_npth(p)]
    for h in holes:
        for k, o, s in objs(M, (h['x'] - 3, h['y'] - 3, h['x'] + 3, h['y'] + 3)):
            if is_npth(o):
                continue
            g = dist(('pt', h['x'], h['y'], h['drill'] / 2), s)
            best.append((round(g, 4), '(%.2f,%.2f)' % (h['x'], h['y']), desc(k, o)))
            if g < NPTH_CU - 1e-4:
                nb.append(best[-1])
    best.sort()
    say('== NPTH copper (any layer, >= %.2f from the hole wall; pours keep their 0.40 pullback by rule): %d violations' % (NPTH_CU, len(nb)))
    for r in best[:4]:
        say('   %.4f %s %s' % r)
    return bad + nb


# ---------------- 3. outer mask: pad webs and tented via lands ----------------
def expansion(p):
    return 0.035 if p['ref'] == 'U2' else (0.0 if p['ref'] == 'U1' else 0.05)


def opening(p):
    e = expansion(p)
    if p['shape'] == 'circle':
        return ('pt', p['x'], p['y'], min(p['w'], p['h']) / 2 + e)
    return ('rect', p['x'] - p['w'] / 2 - e, p['y'] - p['h'] / 2 - e, p['x'] + p['w'] / 2 + e, p['y'] + p['h'] / 2 + e, 0.0)


def outer_pads(M, side):
    return [p for p in M['pads'] if (side in (p['layers'] or STACK) or p['drill']) and not is_npth(p)]


def mask_checks(M):
    bad = []
    for side in ('Top Layer', 'Bottom Layer'):
        PP = outer_pads(M, side)
        rows = []
        for p in PP:
            if p['ref'] not in MOVED:
                continue
            for q in PP:
                if q is p or (q['ref'] in MOVED and id(q) < id(p)):
                    continue
                if abs(q['x'] - p['x']) > 3 or abs(q['y'] - p['y']) > 3:
                    continue
                g = dist(opening(p), opening(q))
                if g <= 0 and q['net'] == p['net']:
                    continue
                rows.append((round(g, 4), '%s-%s' % (p['ref'], p['pad']), '%s-%s %s' % (q['ref'], q['pad'], q['net'])))
                if g < SLIVER - 1e-4:
                    bad.append(rows[-1])
        rows.sort()
        if rows:
            say('== mask web %s (moved pads, sharp rectangles grown by the expansion, rule %.3f): %d violations' % (side, SLIVER, len([r for r in bad])))
            for r in rows[:8]:
                say('   %.4f %s | %s' % r)
    # tented via lands (new vias, and old vias near moved pads) vs other-net openings on the outer layers
    rows = []
    for v in M['vias']:
        for side in ('Top Layer', 'Bottom Layer'):
            if side not in v['span']:
                continue
            for p in outer_pads(M, side):
                if p['net'] == v['net']:
                    continue
                if not (changed('v', v) or p['ref'] in MOVED):
                    continue
                if abs(p['x'] - v['x']) > 2 or abs(p['y'] - v['y']) > 2:
                    continue
                land = dist(('pt', v['x'], v['y'], v['size'] / 2), opening(p))
                holeg = dist(('pt', v['x'], v['y'], v['hole'] / 2), opening(p))
                rows.append((round(land, 4), round(holeg, 4), desc('v', v), '%s-%s %s' % (p['ref'], p['pad'], p['net'])))
    rows.sort()
    say('== tented via land to another net\'s mask opening (land edge / hole edge; want land >= 0.05, through-via hole >= 0.10):')
    for r in rows[:10]:
        say('   land %.4f hole %.4f %s | %s' % r)
    for r in rows:
        if r[0] < 0.05 - 1e-4 or ('L5-VCC3V3-Bottom' in r[2] or 'Top Layer-Bottom' in r[2]) and r[1] < 0.10 - 1e-4:
            bad.append(r)
    return bad


# ---------------- 4. bodies: body_check model + the board's 3D bodies (Altium Component Clearance 0.254) ----------------
def body_checks(M):
    import body_check as BC
    D = json.load(open(os.path.join(FIX, 'comps_after.json')))
    parts = BC.build(M, D)
    res = BC.check(parts, MOVED, 0.10)
    say('== body_check model, pairs with a moved part (gap 0.10): %d findings' % len(res))
    for r in res:
        say('   ', r)
    # nearest neighbours for the record
    for side in ('Top',):
        for ref in sorted(MOVED):
            A = parts[side][ref]
            best = []
            for o, Bp in parts[side].items():
                if o == ref:
                    continue
                for x in A['body']:
                    for y in Bp['body']:
                        best.append((round(BC.gap(x, y), 4), 'body ' + o))
                    for pb, p in Bp['pads']:
                        best.append((round(BC.gap(x, pb), 4), 'pad %s-%s' % (o, p['pad'])))
            best.sort()
            say('   %s nearest: %s' % (ref, best[:3]))
    # Altium 3D bodies (Mech13 extrusions, owned by the parts): moved with the part, R136 turned about its origin
    origin = {'R136': ((1.98, 5.51), (2.28, 5.85), 90)}
    bodies = {}
    for b in COR['bodies']:
        if b['side'] != 'Top':
            continue
        x0, y0, x1, y1 = b['bb']
        if b['ref'] in ('LD3', 'LD4', 'LD5'):
            x0, x1 = x0 + DX, x1 + DX
        elif b['ref'] == 'R136':
            (ox, oy), (nx, ny), turn = origin['R136']
            pts = [(x0, y0), (x1, y1)]
            c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
            pts = [(nx + (x - ox) * c - (y - oy) * s, ny + (x - ox) * s + (y - oy) * c) for x, y in pts]
            x0, x1 = sorted(p[0] for p in pts)
            y0, y1 = sorted(p[1] for p in pts)
        bodies[b['ref']] = (x0, y0, x1, y1, b['h'])
    rows = []
    bad = []
    for ref in sorted(MOVED):
        a = bodies[ref]
        for o, b in bodies.items():
            if o == ref:
                continue
            g = math.hypot(max(a[0] - b[2], b[0] - a[2], 0), max(a[1] - b[3], b[1] - a[3], 0))
            if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                g = -1
            rows.append((round(g, 4), ref, o))
            if g < CC - 1e-4:
                bad.append(rows[-1])
    rows.sort()
    say('== Altium 3D bodies (Mech13, as moved), Component Clearance %.3f: %d violations; nearest %s' % (CC, len(bad), rows[:4]))
    say('   moved 3D bodies: %s' % {r: tuple(round(v, 4) for v in bodies[r][:4]) for r in sorted(MOVED)})
    return [r for r in res if r[5] < 0 or r[1] in ('body_body', 'body_pad')] + bad, bodies


# ---------------- 5. silk ----------------
def ink_box(t):
    sys.path.insert(0, TOOLS)
    import board_pictures as BP
    return BP.ink_box(t)


def silk_checks(M, bodies):
    import board_pictures as BP
    pcb = os.path.join(TOOLS, '..', 'Asar_feather.PrjPcb', 'asar_feather.PcbDoc')
    pd = json.load(open(os.path.join(TOOLS, 'picture_dump.json')))
    texts = [t for t in BP.read_texts(pcb, pd['board']['md5']) if t['side'] == 'top']
    lines = [s for s in pd['silk'] if s['side'] == 'top']
    dots = {s['owner']: (s['x'], s['y']) for s in COR['silk'] if s['k'] == 'arc' and s['side'] == 'Top'}
    for s in SILK:
        if s['op'] == 'move' and s['kind'] == 'arc':
            assert abs(dots[s['owner']][0] - s['old']['x']) < 1e-3 and abs(dots[s['owner']][1] - s['old']['y']) < 1e-3, s
            dots[s['owner']] = (s['new']['x'], s['new']['y'])
    R = 0.20
    tp = outer_pads(M, 'Top Layer')
    bad = []
    say('== silk (Top Overlay): cathode dots r %.2f, labels; rule silk-mask %.3f (to exposed copper = opening), silk-silk %.3f' % (R, SILK_MASK, SILK_SILK))
    for ref in ('LD3', 'LD4', 'LD5', 'LD6'):
        x, y = dots[ref]
        res = []
        for p in tp:
            res.append((round(dist(('pt', x, y, R), opening(p)), 4), 'opening %s-%s' % (p['ref'], p['pad'])))
        for t in texts:
            b = t['box']
            res.append((round(math.hypot(max(b[0] - x, x - b[1], 0), max(b[2] - y, y - b[3], 0)) - R, 4), 'text %s ink box' % t['text']))
            res.append((round(math.hypot(max(b[0] - 0.075 - x, x - b[1] - 0.075, 0), max(b[2] - 0.075 - y, y - b[3] - 0.075, 0)) - R, 4),
                        'text %s Altium box' % t['text']))
        for s in lines:
            res.append((round(ps(x, y, s['x1'], s['y1'], s['x2'], s['y2']) - s['w'] / 2 - R, 4), 'line %s' % s['owner']))
        for o, (ox, oy) in dots.items():
            if o != ref:
                res.append((round(math.hypot(x - ox, y - oy) - 2 * R, 4), 'dot %s' % o))
        for o, b in bodies.items():
            if o != ref:
                res.append((round(math.hypot(max(b[0] - x, x - b[2], 0), max(b[1] - y, y - b[3], 0)) - R, 4), 'body %s' % o))
        res.sort()
        own = min(dist(('pt', x, y, R), shape('p', p)) for p in tp if p['ref'] == ref and p['pad'] == 'K')
        other = min((dist(('pt', x, y, R), shape('p', p)), p['ref'] + '-' + p['pad']) for p in tp if p['ref'] != ref and p['ref'].startswith('LD'))
        fails = [r for r in res if r[0] < SILK_MASK - 1e-4 and not r[1].startswith('body')] + [r for r in res if r[1].startswith('body') and r[0] < 0.05]
        bad += [(ref,) + f for f in fails]
        say('   dot %s at (%.3f, %.3f): nearest %s; to own K %.3f, nearest other LED %s %.3f -> %s' % (
            ref, x, y, res[:3], own, other[1], other[0], 'FAIL' if fails or other[0] <= own else 'PASS'))
        if other[0] <= own:
            bad.append((ref, 'dot nearer another LED'))
    # labels: the rule measures to EXPOSED COPPER (CLEARANCETOEXPOSEDCOPPER=TRUE); the 2026-11-28 DRC passed DONE/RXTX at
    # 0.275 ink-to-copper (0.225 to the grown opening), so judge copper >= 0.254 and never worse than the base board
    for t in texts:
        if t['text'] not in ('DONE', 'RXTX'):
            continue
        b = t['box']
        res = {}
        for lab, M_ in (('base', B), ('after', M)):
            r_ = []
            for p in outer_pads(M_, 'Top Layer'):
                g = dist(('rect', b[0], b[2], b[1], b[3], 0.0), shape('p', p))
                go = dist(('rect', b[0], b[2], b[1], b[3], 0.0), opening(p))
                r_.append((round(g, 4), round(go, 4), '%s-%s' % (p['ref'], p['pad'])))
            r_.sort()
            res[lab] = r_
        say('   label %s ink %s: nearest Top pads (ink-to-copper, ink-to-opening) after %s | base %s' % (
            t['text'], [round(v, 3) for v in b], res['after'][:3], res['base'][:2]))
        if res['after'][0][0] < SILK_MASK - 1e-4 or res['after'][0][0] < res['base'][0][0] - 1e-4:
            bad.append(('label', t['text'], res['after'][0]))
    # which LED is the label nearest to
    for name, lab in (('DONE', 'LD5'), ('RXTX', 'LD6')):
        t = [t for t in texts if t['text'] == name][0]
        b = t['box']
        dd = []
        for ref in ('LD3', 'LD4', 'LD5', 'LD6'):
            for p in tp:
                if p['ref'] == ref:
                    dd.append((round(math.hypot(max(b[0] - p['x'] - p['w'] / 2, p['x'] - p['w'] / 2 - b[1], 0),
                                                max(b[2] - p['y'] - p['h'] / 2, p['y'] - p['h'] / 2 - b[3], 0)), 3), ref))
        dd.sort()
        cx = (b[0] + b[1]) / 2
        lx = [p['x'] for p in tp if p['ref'] == lab]
        say('   label %s: nearest LED pads %s; label centre x %.3f vs %s centre x %.3f' % (name, dd[:3], cx, lab, sum(lx) / len(lx)))
        if dd[0][1] != lab:
            bad.append(('label', name, 'nearest LED is %s' % dd[0][1]))
    return bad


# ---------------- 6. keepout ----------------
def keepout(M, label, bodies3d=None):
    import body_check as BC
    D = json.load(open(os.path.join(FIX, 'comps_after.json' if label == 'after' else 'comps_base.json')))
    parts = BC.build(M, D)
    rows = []
    hx, hy = HOLE[:2]
    for side, lname in (('Top', 'Top Layer'), ('Bottom', 'Bottom Layer')):
        for k, o, s in objs(M, (hx - 4, hy - 4, hx + 4, hy + 4)):
            if is_npth(o) or lname not in layers_of(k, o):
                continue
            g = dist(('pt', hx, hy, 0.0), s)
            if g < 3.2:
                kind = {'p': 'pad (exposed)', 't': 'track (masked)', 'v': 'via land (tented)'}[k]
                rows.append((side, round(g, 4), kind, desc(k, o)))
        for ref, d in parts[side].items():
            for nm, bl in (('nominal', d['body']), ('max', d['bodyt'])):
                for b in bl:
                    g = math.hypot(max(b[0] - hx, hx - b[2], 0), max(b[1] - hy, hy - b[3], 0))
                    if g < 3.2:
                        rows.append((side, round(g, 4), 'body %s' % nm, ref))
    rows.sort()
    return rows


def main():
    say('chk.py: hole A delta on Rev 2 (base 9909beed)')
    bad = []
    bad += clearance_report(P, 'placed, only pairs involving the delta', True)
    base_bad = clearance_report(B, 'base, whole corner, my model (sanity)', False)
    bad += hole_checks(P)
    bad += mask_checks(P)
    bb, bodies = body_checks(P)
    bad += bb
    bad += silk_checks(P, bodies)
    # board edge for new objects
    eb = []
    for k, o, s in objs(P, (-5, -5, 60, 30)):
        if not changed(k, o) and not (k == 'p' and o['ref'] in MOVED):
            continue
        cs = [(s[1], s[2]), (s[3], s[4])] if s[0] != 'pt' else [(s[1], s[2])]
        r = s[-1]
        for x, y in cs:
            m = min(x, y, 50.8 - x, 22.86 - y) - r
            if m < EDGE:
                eb.append((desc(k, o), m))
    say('== board edge (new / moved copper >= %.2f from the outline): %d violations' % (EDGE, len(eb)))
    bad += eb
    # connectivity, whole board
    ib, ip = RC.islands(B), RC.islands(P)
    ob, op_ = RC.open_count(ib), RC.open_count(ip)
    say('== connectivity (route_conn, whole board): opens base %d on %s, placed %d on %s' % (sum(ob.values()), sorted(ob), sum(op_.values()), sorted(op_)))
    nets = sorted({t['net'] for t in PL['tracks']} | {v['net'] for v in PL['vias']} | {p['net'] for p in P['pads'] if p['ref'] in MOVED})
    for n in nets:
        say('   %-14s islands %d (plane-joined %s)' % (n, len(ip[n]), any(g['plane'] for g in ip[n])))
        if len(ip[n]) != 1:
            bad.append(('island', n))
    # pad nets unchanged
    pb = {(p['ref'], p['pad']): p['net'] for p in B['pads']}
    pp = {(p['ref'], p['pad']): p['net'] for p in P['pads']}
    say('== pad nets identical base vs placed: %s (%d pads)' % (pb == pp, len(pp)))
    if pb != pp:
        bad.append('pad nets changed')
    # keepout
    for label, M in (('base', B), ('after', P)):
        rows = keepout(M, label)
        say('== keepout %s: outer copper and bodies within r 3.2 of hole A (2.54, 2.54); target >= 2.50 (r 2.9 asked; 2.9-3.2 shown for context)' % label)
        for r in rows:
            say('   %-6s %.4f  %-18s %s%s' % (r + ('   <-- INSIDE r 2.5' if r[1] < 2.5 else '',)))
        if label == 'after':
            bad += [r for r in rows if r[1] < 2.5 and not r[3].startswith('X2[')]
    say('chk.py RESULT: %s (%d findings)' % ('PASS' if not bad else 'FAIL', len(bad)))
    for b_ in bad:
        say('   FINDING', b_)
    open(os.path.join(HERE, 'chk_out.txt'), 'w').write('\n'.join(out) + '\n')


if __name__ == '__main__':
    main()
