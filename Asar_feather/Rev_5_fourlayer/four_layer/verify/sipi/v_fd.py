"""Independent 2D quasi-TEM field solver (written for this review, not derived from sipi/fs2d.py).

Node-based finite differences on a graded tensor grid, permittivity per cell, Laplace solved with a sparse direct
solver. Capacitance from the energy quadratic form C_ij = eps0 * phi_i^T K phi_j (K = stiffness), so charge is never
summed on conductor surfaces. L from the vacuum solve: L = eps0 mu0 C0^-1. Bottom boundary z = 0 is ground (the plane);
lid at z = H is ground (far away); x = +-X is Neumann.

Geometry: dielectric regions are rectangles with er (later entries override), conductors are rectangles.
"""
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as spl
E0 = 8.8541878128e-12; C0 = 299792458.0


def grid(breaks, lo, hi, fine, coarse, r=1.15):
    b = sorted(set([lo, hi] + [min(max(x, lo), hi) for x in breaks]))
    out = [b[0]]
    for a, c in zip(b[:-1], b[1:]):
        L = c - a
        if L <= 0: continue
        # graded from both ends toward the middle
        pts = [0.0]; h = fine; s = 0.0
        left = []
        while s + h < L / 2:
            s += h; left.append(s); h = min(h * r, coarse)
        mid = left + [L - x for x in reversed(left)]
        mid = sorted(set([round(x, 10) for x in mid if 0 < x < L]))
        for x in mid + [L]:
            out.append(a + x)
    out = np.unique(np.round(out, 10))
    return out


def solve(diel, conds, X=6.0, H=None, fine=None, vacuum=False):
    """diel: list of (x0, x1, z0, z1, er); conds: list of dicts x0 x1 z0 z1 [gnd]. Returns C matrix (F/m) of signals."""
    sig = [c for c in conds if not c.get('gnd')]
    if H is None:
        H = max([d[3] for d in diel] + [c['z1'] for c in conds]) + 5.0
    if fine is None:
        fine = min(0.003, min(c['z1'] - c['z0'] for c in conds) / 5, min(c['x1'] - c['x0'] for c in conds) / 10)
    xb = [0.0]; zb = []
    for c in conds: xb += [c['x0'], c['x1']]; zb += [c['z0'], c['z1']]
    for d in diel: xb += [d[0], d[1]]; zb += [d[2], d[3]]
    x = grid([v for v in xb if -X < v < X], -X, X, fine, 0.25)
    z = grid([v for v in zb if 0 < v < H], 0.0, H, fine, 0.25)
    nx, nz = len(x), len(z)
    xc = 0.5 * (x[1:] + x[:-1]); zc = 0.5 * (z[1:] + z[:-1])
    er = np.ones((nx - 1, nz - 1))
    if not vacuum:
        for x0, x1, z0, z1, e in diel:
            er[np.ix_((xc > x0) & (xc < x1), (zc > z0) & (zc < z1))] = e
    dx = np.diff(x); dz = np.diff(z)
    # bilinear-element-free 5-point FV: edge conductance = mean eps of the two cells sharing the edge * width / length
    N = nx * nz
    I = lambda i, j: i * nz + j
    rows = []; cols = []; vals = []
    # horizontal edges (i,j)-(i+1,j)
    ep = np.zeros((nx - 1, nz + 1)); ep[:, 1:-1] = er * dz[None, :] / 2
    gx = (ep[:, :-1] + ep[:, 1:]) / dx[:, None]      # (nx-1, nz)
    eq = np.zeros((nx + 1, nz - 1)); eq[1:-1, :] = er * dx[:, None] / 2
    gz = (eq[:-1, :] + eq[1:, :]) / dz[None, :]      # (nx, nz-1)
    ii, jj = np.meshgrid(np.arange(nx - 1), np.arange(nz), indexing='ij')
    a = (ii * nz + jj).ravel(); b = ((ii + 1) * nz + jj).ravel(); g = gx.ravel()
    ii, jj = np.meshgrid(np.arange(nx), np.arange(nz - 1), indexing='ij')
    a = np.concatenate([a, (ii * nz + jj).ravel()]); b = np.concatenate([b, (ii * nz + jj + 1).ravel()]); g = np.concatenate([g, gz.ravel()])
    K = sp.coo_matrix((np.concatenate([g, g, -g, -g]), (np.concatenate([a, b, a, b]), np.concatenate([a, b, b, a]))), shape=(N, N)).tocsr()
    lab = np.full((nx, nz), -1)
    lab[:, 0] = -2; lab[:, -1] = -2
    for c in conds:
        m = np.ix_((x >= c['x0'] - 1e-9) & (x <= c['x1'] + 1e-9), (z >= c['z0'] - 1e-9) & (z <= c['z1'] + 1e-9))
        lab[m] = -2 if c.get('gnd') else sig.index(c)
    lab = lab.ravel(); fr = lab == -1; fx = ~fr
    lu = spl.splu(K[fr][:, fr].tocsc()); Kfx = K[fr][:, fx]
    phis = []
    for k in range(len(sig)):
        ph = np.zeros(N); ph[fx] = (lab[fx] == k).astype(float)
        ph[fr] = lu.solve(-(Kfx @ ph[fx]))
        phis.append(ph)
    n = len(sig); C = np.zeros((n, n))
    for i in range(n):
        Ki = K @ phis[i]
        for j in range(n):
            C[i, j] = E0 * phis[j] @ Ki
    return C


def line(diel, conds, **kw):
    C = solve(diel, conds, **kw); Cv = solve(diel, conds, vacuum=True, **kw)
    L = np.linalg.inv(Cv) / C0 ** 2
    o = {'C': C, 'L': L}
    if C.shape[0] == 1:
        o['Z0'] = float(np.sqrt(L[0, 0] / C[0, 0])); o['ps_mm'] = float(np.sqrt(L[0, 0] * C[0, 0]) * 1e9)
    else:
        Ls, Lm = L[0, 0], L[0, 1]; Cs, Cm = C[0, 0], -C[0, 1]
        o['Z0'] = float(np.sqrt(Ls / Cs)); o['kL'] = Lm / Ls; o['kC'] = Cm / Cs
        o['Kb'] = 0.25 * (o['kL'] + o['kC'])
        # general (asymmetric) lines: kL, kC with geometric means
        o['kL_g'] = L[0, 1] / np.sqrt(L[0, 0] * L[1, 1]); o['kC_g'] = -C[0, 1] / np.sqrt(C[0, 0] * C[1, 1])
        o['Kb_g'] = 0.25 * (o['kL_g'] + o['kC_g'])
        o['Z1'] = float(np.sqrt(L[0, 0] / C[0, 0])); o['Z2'] = float(np.sqrt(L[1, 1] / C[1, 1]))
    return o
