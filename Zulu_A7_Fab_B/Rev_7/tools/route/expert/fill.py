"""fill.py -- GND fill of Top and Bottom on the planned copper: raster forecast (0.02 mm) and stitching vias.
python -B fill.py plan  OUT.json PART.json ...     choose stitching vias for the fill of base + parts, write them as a part file, print what is left
python -B fill.py stat  PART.json ...              pieces, their ties, and how much fill meets every stitching via (parts include the stitching part)
python -B fill.py show  OUT.png LAYER PART.json ... picture of the forecast (parts may include the stitching part)
Fill: 0.20 mm to foreign copper, 0.25 to through-hole pads, 0.30 to the USB pair, 0.40 from the edge, neck 0.20, pieces under 0.80 mm2 dropped (IslandAreaThreshold of the two areas), none in the
FPGA field and its south fan-out on Top (x 41.3..51.5, y 0.4..17.0) nor in the X3 keep-outs.  Ties: Top by Top-L2 lasers 0.30/0.15, Bottom by through vias 0.35/0.20."""
import json, math, sys
import numpy as np
from scipy import ndimage as N
import xp
from xp import gl, STACK, SH, k, nx, ny, W, H, KO, paint
CLR, TH, USB, NECK, AMIN, SP = .20, .25, .30, .20, .80, 3.0
FIELD = (41.3, .4, 51.5, 17.0); T, B = 'Top Layer', 'Bottom Layer'
TEXTS = json.load(open(xp.HERE + '/silk/boxes.json'))
yy, xx = np.mgrid[0:ny, 0:nx]; X = (xx + .5) / k; Y = H - (yy + .5) / k
edge = np.minimum(np.minimum(X, W - X), np.minimum(Y, H - Y))
box = lambda z, g=0.: (X > z[0] - g) & (X < z[2] + g) & (Y > z[1] - g) & (Y < z[3] + g)
dist = lambda a: N.distance_transform_edt(~a) / k if a.any() else np.full(a.shape, 99.)


def fill(obs, A, L):
    o = [x for x in obs[L] if x.net != 'GND']; e = .5 / k
    a = ~paint([x for x in o if not (x.k == 'p' and x.src['drill']) and x.net not in ('USB_D_P', 'USB_D_N')], CLR + e)
    a &= ~paint([x for x in o if x.k == 'p' and x.src['drill']], TH + e)
    a &= ~paint([x for x in o if x.net in ('USB_D_P', 'USB_D_N')], USB + e)
    for p, m in A.values():
        if p['layer'] == L: a &= dist(m) >= CLR
    a &= edge >= .40
    if L == T:
        a &= ~box(FIELD)
        for z in KO['areas']: a &= ~box(z)
        for z in KO['fills']: a &= ~box(z, CLR)
    own = paint([x for x in obs[L] if x.net == 'GND' and x.k == 'p'])      # relief ring round GND pads is left out of the forecast; the pads stay joined by it
    r = NECK / 2 * k; D = N.distance_transform_edt(a) >= r; a &= N.distance_transform_edt(~D) <= r
    return a


def ties(M, L, extra=()):
    o = [gl.O('v', '', [(v['x'], v['y'])], .06, None, -1, '') for v in list(M['vias']) + list(extra) if v['net'] == 'GND' and L in v['span'] and 'L2-GND' in v['span']]
    o += [gl.O('v', '', [(q['x'], q['y'])], .4, None, -1, '') for q in M['tp'] if q['net'] == 'GND' and q['drill']]
    return paint(o)


def kept(M, obs, A, L):
    """the fill that surely stays: without GND pads and their relief rings (solid pads stay), pieces of AMIN or more that hold a GND via to L2"""
    g = fill(obs, A, L) & ~paint([x for x in obs[L] if x.net == 'GND' and x.k == 'p' and '%s-%s' % (x.src['ref'], x.src['pad']) not in ('U2-EP', 'U8-29')], .20 + .5 / k)
    D = N.distance_transform_edt(g) >= NECK / 2 * k; g &= N.distance_transform_edt(~D) <= NECK / 2 * k; lab, n = N.label(g); ar = N.sum(g, lab, np.arange(n + 1)) / k / k
    t = set(np.unique(lab[paint([gl.O('v', '', [(v['x'], v['y'])], .06, None, -1, '') for v in M['vias'] if v['net'] == 'GND' and L in v['span'] and 'L2-GND' in v['span']]) & (lab > 0)]))
    return np.isin(lab, [i for i in range(1, n + 1) if ar[i] >= AMIN and i in t])


def sites(M, obs, A, through):
    ok = edge >= .40 + (.175 if through else .15) + .01
    for z in KO['areas']: ok &= ~box(z, .19 if through else .16)
    for z in KO['fills']: ok &= ~box(z, .30)
    for z in TEXTS:                                     # no via under a printed name (silk/boxes.json, written by silk/boxes.py)
        if through or z['side'] == 'Top': ok &= ~box(z['box'], .19 if through else .16)
    hol = paint([gl.O('h', '', [(v['x'], v['y'])], v['hole'] / 2, None, -1, '') for v in M['vias']] +
                [gl.O('h', '', o.pts if o.n < 3 else [(o.src['x'], o.src['y'])], float(o.src['drill'][-1 if o.src['drill'][0] != 'oval' else 2]) / 2 if o.src['drill'] else 0, None, -1, '') for o in obs[T] if o.k == 'p' and o.src['drill']])
    ok &= dist(hol) >= .24 + (.10 if through else .075) + .03
    r = .175 if through else .15
    for L in (STACK if through else STACK[:2]):
        f = [o for o in obs[L] if o.net != 'GND' and not (L == 'L5-VCC3V3' and False)]
        if L in ('L3-SIG', 'L4-SIG'):
            ok &= dist(paint([o for o in f if o.net in gl.SD])) >= r + .10 + .02
            ok &= dist(paint([o for o in f if o.net == 'SDRAM-CLK'])) >= r + .20 + .02
        ok &= dist(paint(f)) >= r + .09 + .02
    for L in ((T, B) if through else (T,)):
        ok &= dist(paint([o for o in obs[L] if o.k == 'p'])) >= r + .10 + .02
        for p, m in A.values():
            if p['layer'] == L and p['net'] != 'GND': ok &= dist(m) >= r + CLR
    return ok


def plan(parts):
    M = xp.base(); e = xp.apply(M, parts); assert not e, e
    obs, _ = gl.build(M, True); A = xp.pour(M, gl.build(M, False)[0]); V = []; occ = np.zeros((ny, nx), bool); rep = {}
    for L, thru in ((B, True), (T, False)):
        S = sites(M, obs, A, thru); g = fill(obs, A, L); own = paint([o for o in obs[L] if o.net == 'GND'])
        lab, n = N.label(g | own, np.ones((3, 3))); ar = N.sum(g, lab, np.arange(n + 1)) / k / k
        def tied(): return set(np.unique(lab[ties(M, L, V) & (lab > 0)])) - {0}
        def put(j, i):
            nonlocal occ
            x, y = round((i + .5) / k * 40) / 40, round((H - (j + .5) / k) * 40) / 40        # 0.025 mm grid
            V.append(dict(net='GND', x=x, y=y, size=.35 if thru else .30, hole=.20 if thru else .15, span=STACK if thru else STACK[:2])); occ |= (X - x) ** 2 + (Y - y) ** 2 < .65 ** 2
        t = tied(); lost = 0.; n0 = len(V); D = N.distance_transform_edt(g) / k; room = D >= (.175 if thru else .15) + .02
        grid = (np.abs((X * 40) % 1 - .5) > .28) & (np.abs((Y * 40) % 1 - .5) > .28)
        for i in range(1, n + 1):
            if ar[i] < AMIN or i in t: continue
            m = S & room & (lab == i) & ~occ
            if m.any(): put(*np.unravel_index(np.argmax(np.where(m, np.minimum(D, 1.0) + .05 * grid, 0)), m.shape))
            else: lost += ar[i]
        n1 = len(V); live = np.isin(lab, [i for i in range(1, n + 1) if ar[i] >= AMIN]) & g
        for _ in range(300):
            dt = dist(ties(M, L, V)); m = S & room & live & ~occ & (dt >= SP)
            if not m.any(): break
            put(*np.unravel_index(np.argmax(np.where(m, dt, 0)), m.shape))
        dt = dist(ties(M, L, V)); t = tied(); keep = np.isin(lab, [i for i in t if ar[i] >= AMIN]) & g
        rep[L] = 'fill %.0f mm2 in %d pieces; vias for loose pieces %d, for spacing %d; dropped pieces >= 1 mm2 without a place %.1f mm2; farthest fill point from a tie %.1f mm, mean %.2f' % (
            keep.sum() / k / k, len(set(np.unique(lab[keep]))), n1 - n0, len(V) - n1, lost, dt[keep].max(), dt[keep].mean())
    return V, rep


def main():
    c, a = sys.argv[1], sys.argv[2:]
    if c == 'stat':
        P = [json.load(open(x)) for x in a]; M = xp.base(); e = xp.apply(M, P); assert not e, e; obs, _ = gl.build(M, True); A = xp.pour(M, gl.build(M, False)[0]); G = {}
        for L in (T, B):
            g = fill(obs, A, L); own = paint([o for o in obs[L] if o.net == 'GND']); lab, n = N.label(g | own, np.ones((3, 3))); ar = N.sum(g, lab, np.arange(n + 1)) / k / k; t = set(np.unique(lab[ties(M, L) & (lab > 0)])) - {0}
            big = [i for i in range(1, n + 1) if ar[i] >= AMIN]; G[L] = np.isin(lab, [i for i in big if i in t]) & g; dt = dist(ties(M, L)); loose = [(round(ar[i], 2), [round(float(q), 2) for q in (X[lab == i].mean(), Y[lab == i].mean())]) for i in big if i not in t]
            print(SH[L], 'fill %.1f mm2, %d pieces of %.2f mm2 or more, smallest %.2f; loose (dead copper, removed by Altium): %s; farthest point from a tie %.1f mm, mean %.2f' % (G[L].sum() / k / k, len(big), AMIN, min(ar[i] for i in big), loose, dt[G[L]].max(), dt[G[L]].mean()))
        for v in M['vias']:
            if not str(v.get('new')).startswith('stitch'): continue
            r = v['size'] / 2; ring = ((X - v['x']) ** 2 + (Y - v['y']) ** 2 < (r + .05) ** 2) & ((X - v['x']) ** 2 + (Y - v['y']) ** 2 > r * r); c = [G[L][ring].mean() for L in (T, B) if L in v['span']]
            if max(c) < .5: print('  stands without fill:', v['x'], v['y'], v['size'], ['%.2f' % q for q in c])
            elif min(c) < .5: print('  fill on one side only:', v['x'], v['y'], ['%.2f' % q for q in c])
        return
    P = [json.load(open(x)) for x in a if x.endswith('.json') and not (c == 'plan' and x == a[0])]
    if c == 'plan':
        V, rep = plan(P); json.dump({'name': 'stitch', 'vias': [dict(net=v['net'], x=v['x'], y=v['y'], size=v['size'], hole=v['hole'], **{'from': v['span'][0], 'to': v['span'][-1]}) for v in V]}, open(a[0], 'w'), indent=0)
        for L, r in rep.items(): print(SH[L], r)
        print(len(V), 'stitching vias:', sum(len(v['span']) == 6 for v in V), 'through,', sum(len(v['span']) == 2 for v in V), 'laser')
    else:
        from PIL import Image
        L = a[1]; M = xp.base(); e = xp.apply(M, P); assert not e, e; obs, _ = gl.build(M, True); A = xp.pour(M, gl.build(M, False)[0]); g = fill(obs, A, L)
        own = paint([o for o in obs[L] if o.net == 'GND']); lab, n = N.label(g | own, np.ones((3, 3))); ar = N.sum(g, lab, np.arange(n + 1)) / k / k; t = set(np.unique(lab[ties(M, L) & (lab > 0)])) - {0}
        g &= np.isin(lab, [i for i in t if ar[i] >= AMIN]); im = np.full((ny, nx, 3), (18, 60, 40), np.uint8); im[g] = (150, 95, 40) if L == T else (60, 90, 150)
        for p, m in A.values():
            if p['layer'] == L: im[m] = (225, 60, 60)
        im[paint([o for o in obs[L] if o.k == 't' and o.net != 'GND'])] = (235, 170, 90) if L == T else (120, 160, 235); im[own] = (190, 190, 190); im[paint([o for o in obs[L] if o.k == 'p'])] = (240, 215, 120)
        im[paint([o for o in obs[L] if o.k == 'v'])] = (230, 230, 230); im[paint([gl.O('h', '', o.pts[:1], .09, None, -1, '') for o in obs[L] if o.k == 'v'])] = 0
        if L == B and '--flip' in a: im = im[:, ::-1]
        Image.fromarray(im).save(a[0]); print(a[0], im.shape)


if __name__ == '__main__': main()
