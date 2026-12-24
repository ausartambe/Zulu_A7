"""xp.py -- offline plan of the Rev 7 finishing pass: part files -> model, checks, pictures, resistances.    python -B xp.py CMD ...

  check  PART.json ...                     every gate below on base + parts; exit 1 on a failure
  export OUT.json PART.json ...            model with the copper areas painted as 0.04 mm strips (flag 'strip'), for render.py and copper.py
  draw   OUT.png LAYER x0 y0 x1 y1 SCALE PART.json ...      picture (human_route/render.py)
  res    NET REF-PAD REF-PAD PART.json ... resistance in mOhm, before and after
  net    NET [LAYER] PART.json ...         objects of a net after the parts
  free   LAYER NET x0 y0 x1 y1 W PART...   largest free gap map is not given; use 'gapto'
  gapto  NET LAYER W x1 y1 x2 y2 PART ...  nearest foreign copper of a trial track (x1 y1 = x2 y2: a land of diameter W)

PART file (mm, origin = lower left corner, seen from the top on every layer):
  {"name": "..", "remove": [track ..], "remove_vias": [via ..], "tracks": [{net layer w x1 y1 x2 y2}], "vias": [{net x y size hole from to}],
   "moves": [{"ref": "C41", "layer": "Top Layer", "pads": {"1": [x, y], "2": [x, y]}}],
   "polys": [{"name": "PWR_..", "net": "..", "layer": "..", "clr": 0.15, "minw": 0.20, "outline": [[x, y] ..]}]}
Base = human_route/saved_model.json (the saved board, 2026-12-23) with the lands of the 19 C0603 capacitors 0.85 mm across (were 1.00).
Checks: clearance (0.09, SDRAM 0.10 / CLK 0.20 on L3 / L4, areas: own clr), hole to hole 0.24, edge 0.40 for new copper, X3 keep-outs,
no through via over an SMD pad, no land of a new via nearer than 0.10 to a foreign or own SMD pad unless it lies fully inside a power pad
(laser in pad), via types, every net in one piece (areas included), dead ends, vias that join one layer, width by net rule, off-45 tracks.
"""
import collections, json, math, os, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
HR = HERE + '/../human_route/'
_c = os.getcwd(); os.chdir(HR + 'verify/geom'); sys.path[:0] = [HR + 'verify/geom', HR]
import gl, conn; os.chdir(_c)
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as N
STACK, SH, W, H, k = gl.STACK, gl.SH, 68.58, 25.4, 50
LANDS = ['C87', 'C88', 'C94', 'C99', 'C100', 'C101', 'C102', 'C103', 'C104', 'C105', 'C106', 'C13', 'C82', 'C84', 'C147', 'C148', 'C150', 'C151', 'C168']
LAND_H = 0.85      # all 19 parts with footprint C0603, so board and library stay equal
KO = json.load(open(HERE + '/../x3_molex/final2/keepouts.json'))
VT = {('Top Layer', 'L2-GND'): (.30, .15), ('L2-GND', 'L3-SIG'): (.30, .15), ('L4-SIG', 'L5-VCC3V3'): (.30, .15), ('L5-VCC3V3', 'Bottom Layer'): (.30, .15),
      ('L3-SIG', 'L4-SIG'): (.27, .15), ('Top Layer', 'Bottom Layer'): (.35, .20)}
r3 = lambda v: round(v + 0.0, 3)
TP0 = json.dumps(gl.TP)      # the saved pads; apply() replaces gl.TP by the moved ones
tkey = lambda t: (t['net'], t['layer'], r3(t['w'])) + tuple(sorted([(r3(t['x1']), r3(t['y1'])), (r3(t['x2']), r3(t['y2']))]))
vkey = lambda v: (v['net'], r3(v['x']), r3(v['y']), v['span'][0], v['span'][-1])


def span(v):
    if 'span' in v: return v['span']
    i, j = STACK.index(v['from']), STACK.index(v['to']); return STACK[i:j + 1]


def base(lands=True):
    M = json.load(open(HR + 'saved_model.json')); M['tp'] = json.loads(TP0); M['polys'] = []
    if lands:
        n = 0
        for q in M['tp']:
            if q['ref'] in LANDS:
                for s in q['layers'].values():
                    a = 'h'      # the land's own height, whatever the part's rotation
                    assert abs(s[a] - 1.0) < 1e-3, (q['ref'], s); s[a] = LAND_H; n += 1
        assert n == 38, n
    return M


def near(key, table):
    """a key that differs by at most 0.0015 mm per number"""
    if key in table: return key
    for q in table:
        if q[:1] != key[:1]: continue
        f = lambda z: [y for x in z for y in (x if isinstance(x, tuple) else (x,))]
        a, b = f(key), f(q)
        if len(a) == len(b) and all((x == y) if isinstance(x, str) else not isinstance(y, str) and abs(x - y) < 0.0016 for x, y in zip(a, b)): return q


def apply(M, parts):
    err = []
    for P in parts:
        T = collections.defaultdict(list); V = collections.defaultdict(list)
        for i, t in enumerate(M['tracks']): T[tkey(t)].append(i)
        for i, v in enumerate(M['vias']): V[vkey(v)].append(i)
        kt, kv = set(), set()
        for t in P.get('remove', []):
            q = near(tkey(t), T); l = [i for i in T.get(q, []) if i not in kt]
            if l: kt.add(l[0])
            else: err.append('%s: track to remove not found %s' % (P['name'], tkey(t)))
        for v in P.get('remove_vias', []):
            v = dict(v, span=span(v)); q = near(vkey(v), V); l = [i for i in V.get(q, []) if i not in kv]
            if l: kv.add(l[0])
            else: err.append('%s: via to remove not found %s' % (P['name'], vkey(v)))
        M['tracks'] = [t for i, t in enumerate(M['tracks']) if i not in kt] + [dict(t, new=P['name']) for t in P.get('tracks', [])]
        M['vias'] = [v for i, v in enumerate(M['vias']) if i not in kv] + [dict(v, span=span(v), new=P['name']) for v in P.get('vias', [])]
        M['polys'] += [dict(p, part=P['name']) for p in P.get('polys', [])]
        for m in P.get('moves', []):
            ps = [q for q in M['tp'] if q['ref'] == m['ref']]
            if sorted(q['pad'] for q in ps) != sorted(m['pads']): err.append('%s: pads of %s' % (P['name'], m['ref'])); continue
            ax = lambda a, b: abs(a[0] - b[0]) > abs(a[1] - b[1])
            o = {q['pad']: (q['x'], q['y']) for q in ps}; turn = ax(o['1'], o['2']) != ax(m['pads']['1'], m['pads']['2'])
            if abs(math.dist(o['1'], o['2']) - math.dist(m['pads']['1'], m['pads']['2'])) > 2e-3: err.append('%s: pad pitch of %s %.4f' % (P['name'], m['ref'], math.dist(o['1'], o['2'])))
            for q in ps:
                s = dict(next(iter(q['layers'].values()))); s['rot'] = (s['rot'] + (90 if turn else 0)) % 360
                q['x'], q['y'] = m['pads'][q['pad']]; q['layers'] = {m['layer']: s}; q['moved'] = 1
    gl.TP = M['tp']; conn.TP = M['tp']
    M['pads'] = []                                   # the plain pad list of the other tools, rebuilt
    old = {(p['ref'], p['pad'], i): p for i, p in enumerate(json.load(open(HR + 'saved_model.json'))['pads'])}
    for q in M['tp']:
        p = dict(next(v for (a, b, i), v in old.items() if i == q['model']))
        if q.get('moved') or q['ref'] in LANDS:
            s = next(iter(q['layers'].values())); w, h = (s['w'], s['h']) if s['rot'] % 180 < 45 else (s['h'], s['w'])
            p.update(x=q['x'], y=q['y'], w=w, h=h, layers=list(q['layers']))
        M['pads'].append(p)
    return err


# ---------------------------------------------------------------------------------------------- areas on a 0.02 mm raster
ny, nx = int(H * k), int(W * k)
P2 = lambda x, y: (x * k - .5, (H - y) * k - .5)


def paint(obs, grow=0.0):
    im = Image.new('1', (nx, ny)); d = ImageDraw.Draw(im)
    for o in obs:
        r = (o.r + grow) * k; q = [P2(*p) for p in o.pts]
        if o.n > 2: d.polygon(q, fill=1)
        if r > 0:
            for a, b in ([(q[0], q[0])] if o.n == 1 else [(q[0], q[1])] if o.n == 2 else list(zip(q, q[1:] + q[:1]))):
                L = math.dist(a, b)
                if L > 0:
                    ux, uy = (b[1] - a[1]) / L * r, -(b[0] - a[0]) / L * r
                    d.polygon([(a[0] + ux, a[1] + uy), (b[0] + ux, b[1] + uy), (b[0] - ux, b[1] - uy), (a[0] - ux, a[1] - uy)], fill=1)
                for z in (a, b): d.ellipse([z[0] - r, z[1] - r, z[0] + r, z[1] + r], fill=1)
    return np.array(im, bool)


def pour(M, obs, thermal=None):
    """{name: (poly, mask)} in the order given (earlier = higher priority); solid on own copper; dead pieces dropped"""
    out = {}
    for p in M['polys']:
        L, o = p['layer'], obs[p['layer']]
        im = Image.new('1', (nx, ny)); ImageDraw.Draw(im).polygon([P2(*q) for q in p['outline']], fill=1); a = np.array(im, bool)
        a &= ~paint([x for x in o if x.net != p['net'] or not x.net], p['clr'] + .5 / k)
        for q, m in out.values():
            if q['layer'] == L and q['net'] != p['net']: a &= N.distance_transform_edt(~m) > max(p['clr'], q['clr']) * k
        e = int(round(.40 * k)); b = np.zeros_like(a); b[e:-e, e:-e] = 1; a &= b
        if L == 'Top Layer':
            for x0, y0, x1, y1 in [z[:4] for z in KO['areas']]: a[int((H - y1) * k):int(math.ceil((H - y0) * k)), int(x0 * k):int(math.ceil(x1 * k))] = 0
        r = p.get('minw', .2) / 2 * k; D = N.distance_transform_edt(a) >= r; a &= N.distance_transform_edt(~D) <= r
        own = paint([x for x in o if x.net == p['net']]); lab, n = N.label(a, np.ones((3, 3))); keep = set(np.unique(lab[own & a])) - {0}
        a = np.isin(lab, list(keep)); out[p['name']] = (p, a)
    return out


def strips(A):
    """runs of the mask as tracks 0.04 mm wide (two raster rows), inside the area"""
    T = []
    for p, a in A.values():
        b = a[: ny // 2 * 2].reshape(ny // 2, 2, nx).all(axis=1)
        for j in np.flatnonzero(b.any(axis=1)):
            e = np.flatnonzero(np.diff(np.r_[0, b[j].astype(np.int8), 0])); y = H - (2 * j + 1) / k
            for x0, x1 in zip(e[::2], e[1::2]):
                if x1 - x0 >= 2: T.append(dict(net=p['net'], layer=p['layer'], w=2 / k, x1=x0 / k + 1 / k, y1=y, x2=max(x0 / k + 1 / k, x1 / k - 1 / k), y2=y, strip=p['name']))
    return T


# ---------------------------------------------------------------------------------------------- checks
def check(parts, quiet=False):
    M = base(); F = collections.OrderedDict(); F['apply'] = apply(M, parts); f = F['clearance'] = []
    obs, nn = gl.build(M, True); obs2, nn, E, info = conn.graph(M)
    isnew = lambda o: (o.src or {}).get('new') or (o.src or {}).get('moved')
    for L in STACK:
        for i, j in gl.pairs(obs[L]):
            a, b = obs[L][i], obs[L][j]
            if a.uid == b.uid or (a.net == b.net and a.net): continue
            g = gl.gap(a, b); r = gl.rule(a.net, b.net, L)
            if g < r + 9e-5 and (isnew(a) or isnew(b) or g < r - 1e-6): f.append('%s %.4f < %.2f  %s %s | %s %s' % (SH[L], g, r, a.net, a.lab, b.net, b.lab))
    A = pour(M, obs2)
    f = F['holes'] = []; Hs = []
    for q in M['tp']:
        if q['drill']:
            if q['drill'][0] == 'oval': w, h = float(q['drill'][1]), float(q['drill'][2]); Hs.append(([(q['x'], q['y'] - (h - w) / 2), (q['x'], q['y'] + (h - w) / 2)], w / 2, 0, 5, q['ref'], 0))
            else: Hs.append(([(q['x'], q['y'])], float(q['drill'][0]) / 2, 0, 5, q['ref'], 0))
    for v in M['vias']: Hs.append(([(v['x'], v['y'])], v['hole'] / 2, STACK.index(v['span'][0]), STACK.index(v['span'][-1]), 'via %s (%.4f, %.4f)' % (v['net'], v['x'], v['y']), v.get('new')))
    Hs.sort(key=lambda a: a[0][0][0])
    for i, a in enumerate(Hs):
        for b in Hs[i + 1:]:
            if b[0][0][0] - a[0][0][0] > 1.6: break
            if not (a[5] or b[5]): continue
            sh = min(a[3], b[3]) - max(a[2], b[2]); d = min(gl.segseg(a[0][0], a[0][-1], b[0][0], b[0][-1]), 9)
            if sh < 0 or (d < 1e-6 and sh == 0): continue
            if d - a[1] - b[1] < .2401: f.append('%.4f %s | %s' % (d - a[1] - b[1], a[4], b[4]))
    f = F['edge / keep-out'] = []
    for L in STACK:
        for o in obs[L]:
            if not isnew(o): continue
            if min(o.bb[0], o.bb[1], W - o.bb[2], H - o.bb[3]) < .3999: f.append('edge %s %s' % (o.net, o.lab))
            if L == 'Top Layer':
                for z in KO['areas']:
                    if gl.gap(o, gl.O('k', '', [(z[0], z[1]), (z[2], z[1]), (z[2], z[3]), (z[0], z[3])], 0, None, -1, '')) <= 1e-6: f.append('keep-out %s %s %s' % (z, o.net, o.lab))
                for z in KO['fills']:
                    if gl.gap(o, gl.O('k', '', [(z[0], z[1]), (z[2], z[1]), (z[2], z[3]), (z[0], z[3])], 0, None, -1, '')) < .09: f.append('keep-out fill %s %s %s' % (z, o.net, o.lab))
    f = F['vias'] = []; site = collections.defaultdict(set)
    for v in M['vias']: site[(v['net'], r3(v['x']), r3(v['y']))].add((v['span'][0], v['span'][-1]))
    pad_o = [o for L in ('Top Layer', 'Bottom Layer') for o in obs[L] if o.k == 'p' and not o.src['drill']]
    lay = lambda o: next(iter(o.src['layers']))
    for v in M['vias']:
        t = VT.get((v['span'][0], v['span'][-1]))
        if not t or abs(t[0] - v['size']) > 1e-3 or abs(t[1] - v['hole']) > 1e-3: f.append('type %s' % (vkey(v),))
        o = gl.O('v', v['net'], [(v['x'], v['y'])], v['size'] / 2, v, -1, '')
        thru = len(v['span']) == 6
        for p in pad_o:
            if abs(p.src['x'] - v['x']) > 4 or abs(p.src['y'] - v['y']) > 4 or not (thru or lay(p) in v['span']): continue
            if not (v.get('new') or p.src.get('moved')): continue
            g = gl.gap(o, p)
            if thru and g < 0.0999: f.append('through via %s (%.3f, %.3f) %.3f from pad %s' % (v['net'], v['x'], v['y'], g, p.lab))
            elif not thru and g < 0.0999 and not (p.net == v['net'] and gl.depth((v['x'], v['y']), p) >= (.125 if p.src['ref'] == 'U8' else .15) - 1e-6 and p.src['ref'] in ('U8', 'U7', 'U2')):
                f.append('laser %s (%.3f, %.3f) %.3f from pad %s' % (v['net'], v['x'], v['y'], g, p.lab))
    f = F['plane webs'] = []                         # copper left between the antipad of a new through via and header-pin antipads, plane edge, other antipads
    for L, pn in (('L2-GND', 'GND'), ('L5-VCC3V3', 'VCC3V3')):
        rad = lambda v: v['size'] / 2 + (.175 if len(v['span']) == 6 else .09)
        old = [(v['x'], v['y'], rad(v), v['net'], len(v['span'])) for v in M['vias'] if v['net'] != pn and L in v['span']]
        old += [(q['x'], q['y'], .859, q['ref'] + '-' + q['pad'], 9) for q in M['tp'] if q['drill'] and q['net'] != pn and q['ref'] in ('X2', 'JP4', 'JP3', 'J1')]
        for v in M['vias']:
            if not v.get('new') or v['net'] == pn or len(v['span']) != 6: continue
            e = min(v['x'], v['y'], W - v['x'], H - v['y']) - .25 - rad(v)
            if e < .0999: f.append('%s %s (%.3f, %.3f) %.3f to the plane edge' % (SH[L], v['net'], v['x'], v['y'], e))
            for x, y, r, n, m in old:
                g = math.dist((x, y), (v['x'], v['y'])) - r - rad(v)
                if -.03 < g < .0762 and math.dist((x, y), (v['x'], v['y'])) > 1e-6: f.append('%s %s (%.3f, %.3f) %.3f to %s' % (SH[L], v['net'], v['x'], v['y'], g, n))
    f = F['vias']
    for s, t in site.items():
        if ('L3-SIG', 'L4-SIG') in t and len(t) > 1 and any(v.get('new') and (v['net'], r3(v['x']), r3(v['y'])) == s for v in M['vias']): f.append('new laser stacked on a buried via %s' % (s,))
    # connection: contacts + areas + planes
    d = conn.partition(nn + 4000, E, info); piece = {}; q = nn; touch = collections.defaultdict(set)
    for nm, (p, a) in A.items():
        lab, n = N.label(a, np.ones((3, 3)))
        for i in range(1, n + 1): piece[(nm, i)] = q + i
        q += n
        for o in obs2[p['layer']]:
            if o.net != p['net']: continue
            x0, y0, x1, y1 = o.bb; s = np.s_[max(0, int((H - y1) * k) - 1):int((H - y0) * k) + 2, max(0, int(x0 * k) - 1):int(x1 * k) + 2]
            if not lab[s].any(): continue
            m = np.zeros_like(lab[s], bool); jj, ii = np.nonzero(lab[s])
            for j, i in zip(jj, ii):
                if not m[j, i] and gl.depth(((i + s[1].start + .5) / k, H - (j + s[0].start + .5) / k), o) > 0.01: touch[(o.uid, p['layer'])].add(lab[s][j, i]); d.u(o.uid, piece[(nm, lab[s][j, i])]); break
    f = F['open nets'] = []
    for net, g in conn.pins(d, info).items():
        if len(g) > 1 and net: f.append('%s: %d pieces %s' % (net, len(g), sorted([sorted(x[0] for x in z)[:4] for z in g], key=len)[:4]))
    f = F['dead copper'] = []; byl = {(o.uid, L): o for L in STACK for o in obs2[L]}; con = collections.defaultdict(lambda: collections.defaultdict(set))
    for w, a, b, L, X, Y in E: con[a][L].add(b); con[b][L].add(a)
    alive = set(info); ch = True
    while ch:
        ch = False
        for u in list(alive):
            o = info[u]
            if o.k == 'p': continue
            if o.k == 'v' and str(o.src.get('new')).startswith('stitch'): continue          # ties of the GND fill: judged by fill.py and on the saved board
            if o.k == 'v': bad = sum(1 for L in o.src['span'] if (u, L) in touch or any(b in alive or b >= nn - 2 for b in con[u][L])) < 2
            else:
                L = o.src['layer']; nb = [byl[(b, L)] for b in con[u][L] if b in alive and (b, L) in byl]
                pin = lambda p: any(gl.depth(p, y) > -o.r for y in nb) or any(a[min(ny - 1, int((H - p[1]) * k)), min(nx - 1, int(p[0] * k))] for q, a in A.values() if q['net'] == o.net and q['layer'] == L)
                bad = not all(pin(p) for p in o.pts)
            if bad:
                alive.discard(u); ch = True
                F['dead copper'].append('%s %s%s' % (o.net, o.lab, '' if o.src.get('new') else ' (old object, now dead)'))
    f = F['areas'] = []
    for nm, (p, a) in A.items():
        n = N.label(a, np.ones((3, 3)))[1]
        if n != 1: f.append('%s is poured in %d pieces' % (nm, n))
    f = F['style'] = []
    for t in M['tracks']:
        if not t.get('new'): continue
        L = math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']); a = math.degrees(math.atan2(t['y2'] - t['y1'], t['x2'] - t['x1'])) % 45
        if L < .002: f.append('zero length %s' % (tkey(t),))
        elif L > .03 and min(a, 45 - a) > .3: f.append('off 45 degrees %s' % (tkey(t),))
        lo = .10 if t['net'] in gl.SD and t['layer'] == 'Bottom Layer' else .20 if t['net'] in ('VCC3V3', 'VU', 'VBATT', 'USB5V0', 'PWR_SW', 'PWR_SW1', 'PWR_SW2', 'PWR_SWAB3', 'PWR_SWCD3', 'NetL3_1') else .15 if t['net'] in ('VCC1V0', 'VCC1V8', 'VCCADC') else .0762
        if t['w'] < lo - 1e-6: f.append('width %.4f under %.2f %s' % (t['w'], lo, tkey(t)))
    ok = not any(F.values())
    if not quiet:
        print('VERDICT', 'PASS' if ok else 'FAIL', '| tracks', len(M['tracks']), 'vias', len(M['vias']))
        for n, x in F.items():
            print('  %-16s %s' % (n, 'PASS' if not x else 'FAIL %d' % len(x)))
            for y in x[:12]: print('       ', y)
        for nm, (p, a) in A.items(): print('  area %-16s %-8s %-7s %.2f mm2' % (nm, p['net'], SH[p['layer']], a.sum() / k / k))
        n = len([p for p in M['tp'] if p.get('moved')]) // 2; print('  parts moved %d; changed copper: +%d tracks +%d vias' % (n, sum(1 for t in M['tracks'] if t.get('new')), sum(1 for v in M['vias'] if v.get('new'))))
    return ok, F, M, A


def model(parts, with_strips=True):
    M = base(); e = apply(M, parts); assert not e, e
    A = pour(M, gl.build(M, False)[0]); T = strips(A) if with_strips else []
    return {'board': M['board'], 'planes': M['planes'], 'pads': M['pads'], 'tracks': M['tracks'] + T, 'vias': M['vias']}


def main():
    c, a = sys.argv[1], sys.argv[2:]; J = [json.load(open(x)) for x in (a[1:] if c == 'export' else a) if x.endswith('.json')]; a0 = [x for x in a if not x.endswith('.json')]
    if c == 'check': sys.exit(0 if check(J)[0] else 1)
    if c == 'export':
        json.dump(model(J), open(a[0], 'w'))
    if c == 'draw':
        import subprocess, tempfile
        q = a0[0] + '.model.json'; json.dump(model(J), open(q, 'w')); subprocess.run([sys.executable, '-B', HR + 'render.py', q, a0[1], a0[0]] + a0[2:7] + ['--plain'], check=True); os.remove(q)
    if c == 'res':
        sys.path.insert(0, HERE + '/../x3_molex/lib'); sys.path.insert(0, HERE + '/../..'); import copper as K
        for nm, M in (('before', dict(base(False))), ('after', model(J))):
            print(nm, '%s %s -> %s: %.1f mOhm' % (a0[0], a0[1], a0[2], K.Field(M, a0[0], .025).resistance(tuple(a0[1].rsplit('-', 1)), tuple(a0[2].rsplit('-', 1)))))
    if c == 'net':
        M = base(); print(apply(M, J)); L = a0[1] if len(a0) > 1 else None
        for p in M['pads']:
            if p['net'] == a0[0] and (not L or L in p['layers']): print('pad', p['ref'], p['pad'], r3(p['x']), r3(p['y']), r3(p['w']), r3(p['h']), [SH[x] for x in p['layers']][:1], 'TH' if p['drill'] else '')
        for t in M['tracks']:
            if t['net'] == a0[0] and (not L or t['layer'] == L): print('track', SH[t['layer']], json.dumps({x: t[x] for x in ('net', 'layer', 'w', 'x1', 'y1', 'x2', 'y2')}), t.get('new', ''))
        for v in M['vias']:
            if v['net'] == a0[0] and (not L or L in v['span']): print('via', json.dumps({'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole'], 'from': v['span'][0], 'to': v['span'][-1]}), v.get('new', ''))
    if c == 'gapto':
        M = base(); print(apply(M, J)); net, L = a0[0], a0[1]; w, x1, y1, x2, y2 = map(float, a0[2:7]); obs, _ = gl.build(M, True)
        o = gl.O('t', net, [(x1, y1), (x2, y2)] if (x1, y1) != (x2, y2) else [(x1, y1)], w / 2, None, -1, '')
        for LL in (STACK if L == 'ALL' else [L]):
            q = sorted(((gl.gap(o, b) - gl.rule(net, b.net, LL), gl.gap(o, b), b) for b in obs[LL] if b.net != net or not b.net), key=lambda z: z[0])[:5]
            print(SH[LL], ' ; '.join('%.3f %s %s' % (g, b.net, b.lab) for _, g, b in q))


if __name__ == '__main__': main()
