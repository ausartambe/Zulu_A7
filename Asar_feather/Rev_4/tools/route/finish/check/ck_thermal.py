"""ck_thermal.py [--g 0.125] [--h 12] [--p 0.5]  -- steady-state conduction model of the whole board (six copper layers, five dielectrics,
every via barrel, the copper coverage of each layer from the route model + the PcbDoc regions), still air on both faces, U8's power put
into its exposed pad on the Bottom.  Before the pass and on the saved board.  An estimate with stated assumptions, not a measurement:

  copper 385 W/mK; dielectric through-plane 0.30 W/mK (FR4 / 1080 resin-rich prepreg, no number in the repo), in-plane 0.80 W/mK
  lumped into the copper sheets; lasers copper filled, buried / through barrels 20 um plated (copper.py's assumption)
  h = 12 W/m2K on each face (natural convection ~6-8 + radiation ~5 for a small horizontal board at ~40 K rise), ambient = 0
  components, solder mask and headers carry no heat (conservative); U8 junction = EP average + P x theta_JC(bottom) 4 K/W (assumed,
  not in the repo; UFD28 class value)

Prints EP rise per watt, the share of heat leaving through each path, and U8 + U7 together.  Writes <scratch>/ck_thermal.json.
"""
import math
import sys

import numpy as np
from scipy import sparse
from scipy.sparse.linalg import splu

sys.dont_write_bytecode = True
import ck_common as K  # noqa: E402

a = sys.argv[1:]
opt = lambda k, d: float(a[a.index(k) + 1]) if k in a else d
g, h, P = opt('--g', 0.125), opt('--h', 12.0), opt('--p', 0.5)
KCU, KZ, KXY = 385.0, 0.30, 0.80


def model(M, R):
    G = K.Grid(0, 0, K.W, K.H, g)
    G2 = K.Grid(0, 0, G.nx * g, G.ny * g, g / 2)
    nl = len(K.STACK)
    N = G.nx * G.ny
    node = lambda l, j, i: l * N + j * G.nx + i
    rows, cols, val = [], [], []
    cov = {}
    for l, L in enumerate(K.STACK):
        c2 = K.layer_copper(G2, M, R, L, None)
        c = c2[:G.ny * 2, :G.nx * 2].reshape(G.ny, 2, G.nx, 2).mean(axis=(1, 3))
        cov[L] = c
        # in-plane: copper sheet + half of each neighbouring dielectric's in-plane conduction (W/K per square = k t)
        dz = (K.DIEL[l - 1] / 2 if l > 0 else 0) + (K.DIEL[l] / 2 if l < nl - 1 else 0)
        kt = KCU * K.THICK[L] * 1e-3 * c + KXY * dz * 1e-3
        ids = np.arange(N).reshape(G.ny, G.nx) + l * N
        for A, B, ka, kb in ((ids[:, :-1], ids[:, 1:], kt[:, :-1], kt[:, 1:]), (ids[:-1], ids[1:], kt[:-1], kt[1:])):
            rows.append(A.ravel()); cols.append(B.ravel()); val.append((2 * ka * kb / (ka + kb)).ravel())
    # through-plane dielectric between layer l and l+1
    area = (g * 1e-3) ** 2
    for l in range(nl - 1):
        ids = np.arange(N)
        rows.append(ids + l * N); cols.append(ids + (l + 1) * N); val.append(np.full(N, KZ * area / (K.DIEL[l] * 1e-3)))
    # via barrels and drilled pads
    nv = 0
    for v in M['vias'] + [dict(p, hole=p['drill'], size=p['w']) for p in M['pads'] if p['all']]:
        ls = v['layers']
        i, j = G.ij(v['x'], v['y'])
        if not (0 <= i < G.nx and 0 <= j < G.ny):
            continue
        filled = v['hole'] < 0.16 and ls != ['L3-SIG', 'L4-SIG'] and 'drill' not in v
        Ab = math.pi * (v['hole'] / 2) ** 2 if filled else math.pi * (v['hole'] - K.PLATE) * K.PLATE
        for la, lb in zip(ls, ls[1:]):
            ia, ib = K.STACK.index(la), K.STACK.index(lb)
            rows.append(np.array([node(ia, j, i)])); cols.append(np.array([node(ib, j, i)]))
            val.append(np.array([KCU * Ab * 1e-6 / (K.DIEL[min(ia, ib)] * 1e-3)]))
        nv += 1
    r = np.concatenate(rows); c = np.concatenate(cols); v = np.concatenate(val)
    W = sparse.coo_matrix((np.concatenate([v, v]), (np.concatenate([r, c]), np.concatenate([c, r]))), shape=(nl * N, nl * N)).tocsr()
    conv = np.zeros(nl * N)
    conv[:N] = h * area
    conv[(nl - 1) * N:] = h * area
    Lm = (sparse.diags(np.asarray(W.sum(axis=1)).ravel() + conv) - W).tocsc()
    return G, N, Lm, cov, nv, conv


def source(G, N, M, ref, pn, power):
    p = [q for q in M['pads'] if q['ref'] == ref and q['pad'] == pn][0]
    l = K.STACK.index('Bottom Layer' if p['layers'] == ['Bottom Layer'] else 'Top Layer')
    ii, jj = np.meshgrid(np.arange(G.nx), np.arange(G.ny))
    cx, cy = G.x0 + (ii + .5) * g, G.y0 + (jj + .5) * g
    m = (np.abs(cx - p['x']) <= p['w'] / 2) & (np.abs(cy - p['y']) <= p['h'] / 2)
    q = np.zeros(len(K.STACK) * N)
    k = l * N + np.flatnonzero(m.ravel())
    q[k] = power / len(k)
    return q, k


out = {}
for tag, mp, pp in (('before', K.BEFORE_MODEL, K.BEFORE_PCB), ('saved', K.SAVED_MODEL, K.SAVED_PCB)):
    M, R = K.load_model(mp), K.load_regions(pp)
    G, N, Lm, cov, nv, conv = model(M, R)
    lu = splu(Lm, permc_spec='COLAMD')
    q, kep = source(G, N, M, 'U8', '29', 1.0)
    T = lu.solve(q)
    ep = float(T[kep].mean())
    # U7: SOT23-5, power into its GND pin 2 and the pins (spread over all five pads)
    qu = np.zeros_like(q)
    for pn in '12345':
        qq, kk = source(G, N, M, 'U7', pn, 1.0 / 5)
        qu += qq
    Tu = lu.solve(qu)
    mutual = float(Tu[kep].mean())                       # EP rise per watt in U7
    loss_top = float((T[:N] * conv[:N]).sum()); loss_bot = float((T[-N:] * conv[-N:]).sum())
    Tb = T.reshape(len(K.STACK), G.ny, G.nx)
    mean_rise = float(T[:N].mean() + T[-N:].mean()) / 2
    res = dict(ep_rise_K_per_W=round(ep, 2), u7_to_ep_K_per_W=round(mutual, 2), heat_out_top=round(loss_top, 3), heat_out_bottom=round(loss_bot, 3),
               board_mean_rise_K_per_W=round(mean_rise, 2), layer_max=[round(float(Tb[l].max()), 2) for l in range(len(K.STACK))],
               bottom_cu_cov=round(float(cov['Bottom Layer'].mean()), 4), vias=nv)
    out[tag] = res
    print('%-7s g %.3f h %.0f: EP rise %.2f K/W (theta EP-ambient, U8 alone);  U7 -> EP mutual %.2f K/W;  board mean %.2f K/W; heat out Top %.0f %% / Bottom %.0f %%' % (
        tag, g, h, ep, mutual, mean_rise, 100 * loss_top, 100 * loss_bot))
    print('        layer peak rise per W in U8: %s;  Bottom copper coverage %.1f %%' % (
        ', '.join('%s %.1f' % (L[:3], m) for L, m in zip(K.STACK, res['layer_max'])), 100 * res['bottom_cu_cov']))
    for pu8, pu7 in ((0.3, 0.0), (0.5, 0.0), (0.5, 0.13)):
        tj = ep * pu8 + mutual * pu7 + pu8 * 4.0
        print('        U8 %.2f W + U7 %.2f W: EP +%.1f K, junction +%.1f K above ambient (theta_JC 4 K/W assumed), U8 + U7 heat only' % (pu8, pu7, ep * pu8 + mutual * pu7, tj))
K.dump('ck_thermal_g%s_h%s.json' % (g, h), out)
