"""ck_usbz.py -- 2-D electrostatic cross-section of the USB pair on Top over L2 (docs/outer_prepreg.md: 0.10 mm lines, 0.20 mm gap,
0.071 mm 1080 prepreg, Er 4.1-4.32, 0.035 mm copper), without and with the new Top GND fill at the 0.30 mm rule (both sides, and one side
only), to see what the fill does to the differential impedance and to the pair's balance.  Finite differences, 2.5 um cells, no solder
mask (the mask lowers every case by about the same few ohm).

    python -B ck_usbz.py [--er 4.2] [--w 0.10] [--s 0.20] [--h 0.071] [--t 0.035]
    validation: --w 0.30 --s 2.0 --t 0.005 gives Z11 against Hammerstad-Jensen 30 ohm (w/h 4.2, Er 4.2)
"""
import sys

import numpy as np
from scipy import sparse
from scipy.sparse.linalg import spsolve

sys.dont_write_bytecode = True
a = sys.argv[1:]
ER = float(a[a.index('--er') + 1]) if '--er' in a else 4.2
d = 0.0025
H = float(a[a.index('--h') + 1]) if '--h' in a else 0.071
T = float(a[a.index('--t') + 1]) if '--t' in a else 0.035
Wt = float(a[a.index('--w') + 1]) if '--w' in a else 0.10
S = float(a[a.index('--s') + 1]) if '--s' in a else 0.20
X0, X1, YT = -1.6, 1.6, 0.9
nx, ny = int((X1 - X0) / d) + 1, int(YT / d) + 1
xs = X0 + np.arange(nx) * d
ys = np.arange(ny) * d
C0 = 299792458.0


def conductors(fill):
    """label grid: 0 free, 1 / 2 the lines, 3 ground (L2 at y=0 and the coplanar fill)"""
    lab = np.zeros((ny, nx), int)
    lab[0, :] = 3
    yc = (ys >= H) & (ys <= H + T)
    for k, xc in ((1, -(S / 2 + Wt / 2)), (2, S / 2 + Wt / 2)):
        xm = np.abs(xs - xc) <= Wt / 2
        lab[np.ix_(yc, xm)] = k
    if fill:
        for side in fill:                                 # side -1 west of line 1, +1 east of line 2; fill edge 0.30 from the line edge
            edge = S / 2 + Wt + 0.30
            xm = (xs <= -edge) if side < 0 else (xs >= edge)
            lab[np.ix_(yc, xm)] = 3
    return lab


def solve(lab, er, drive):
    eps = np.where(ys[:, None] < H, er, 1.0) * np.ones((1, nx))
    N = nx * ny
    idx = np.arange(N).reshape(ny, nx)
    fixed = lab > 0
    V = np.zeros((ny, nx))
    for k, v in drive.items():
        V[lab == k] = v
    rows, cols, vals = [], [], []
    diag = np.zeros(N)
    rhs = np.zeros(N)
    for dj, di in ((0, 1), (1, 0)):
        a_ = idx[:ny - dj, :nx - di].ravel(); b_ = idx[dj:, di:].ravel()
        ea = eps[:ny - dj, :nx - di].ravel(); eb = eps[dj:, di:].ravel()
        w = 2 * ea * eb / (ea + eb)
        fa = fixed.ravel()[a_]; fb = fixed.ravel()[b_]
        for p, q, fp, fq in ((a_, b_, fa, fb), (b_, a_, fb, fa)):
            m = ~fp
            np.add.at(diag, p[m], w[m])
            mm = m & ~fq
            rows.append(p[mm]); cols.append(q[mm]); vals.append(-w[mm])
            mf = m & fq
            np.add.at(rhs, p[mf], w[mf] * V.ravel()[q[mf]])
    free = ~fixed.ravel()
    A = sparse.coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(N, N)).tocsr() + sparse.diags(diag)
    fi = np.flatnonzero(free)
    loc = np.full(N, -1); loc[fi] = np.arange(len(fi))
    Ar = A[fi][:, fi]
    x = spsolve(Ar.tocsc(), rhs[fi])
    Vf = V.ravel().copy(); Vf[fi] = x
    Vg = Vf.reshape(ny, nx)
    # charge on each conductor: sum of eps*(Vc - Vneighbour) over its boundary links (per unit length, eps0 factored out)
    Q = {}
    for k in (1, 2):
        m = lab == k
        q = 0.0
        for dj, di in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            sh = np.roll(np.roll(m, dj, 0), di, 1)
            nb = sh & ~m & (lab == 0)
            src = np.roll(np.roll(nb, -dj, 0), -di, 1)
            e1 = eps[src]; e2 = eps[nb]
            q += float(np.sum(2 * e1 * e2 / (e1 + e2) * (Vg[src] - Vg[nb])))
        Q[k] = q * 8.854e-12
    return Q


def matrix(lab, er):
    C = np.zeros((2, 2))
    for j in (1, 2):
        Q = solve(lab, er, {j: 1.0, 3 - j: 0.0, 3: 0.0})
        C[0, j - 1], C[1, j - 1] = Q[1], Q[2]
    return C


def report(name, fill):
    lab = conductors(fill)
    C = matrix(lab, ER)
    Ca = matrix(lab, 1.0)
    L = np.linalg.inv(Ca) / C0 ** 2
    # modal impedance for the differential drive (+1 / -1): Zdiff = V/I with Z = sqrt(L C^-1) per line pair in the balanced case
    Zodd = np.sqrt((L[0, 0] - L[0, 1]) / (C[0, 0] - C[0, 1]))
    Zeven = np.sqrt((L[0, 0] + L[0, 1]) / (C[0, 0] + C[0, 1]))
    Zodd2 = np.sqrt((L[1, 1] - L[1, 0]) / (C[1, 1] - C[1, 0]))
    Zse = np.sqrt(L[0, 0] / C[0, 0])
    print('%-34s Z11 (other line grounded) %.1f ohm' % (name, Zse))
    print('%-34s Zdiff %.1f ohm (line 1) / %.1f (line 2)   Zcomm %.1f ohm   C11 %.2f  C22 %.2f pF/m  imbalance %.2f %%' % (
        name, 2 * Zodd, 2 * Zodd2, Zeven / 2, C[0, 0] * 1e12, C[1, 1] * 1e12, 100 * (C[0, 0] - C[1, 1]) / C[0, 0]))


print('USB pair on Top: w %.2f, gap %.2f, h %.3f, t %.3f, Er %.2f, grid %.4f mm' % (Wt, S, H, T, ER, d))
report('no fill (before the pass)', [])
report('fill 0.30 mm both sides', [-1, 1])
report('fill 0.30 mm one side (line 1)', [-1])
