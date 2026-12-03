"""Check 4b: analyse the pour rasters saved by check4_pour.py (pour_L2.npz, pour_L5.npz): where my base re-pour
differs from Altium's saved fill, thin-neck erosion base vs after at several radii, and a picture (pour_corner.png)."""
import numpy as np
from scipy import ndimage
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

G = 0.005
X0, Y0 = 0.0, 0.0
CH = (1.5, 2.3, 8.7, 7.5)          # the touched region (all layers), from NOTES.md plus margin


def blobs(m, top=6):
    lab, n = ndimage.label(m)
    if n == 0:
        return []
    sizes = ndimage.sum(m, lab, range(1, n + 1))
    sl = ndimage.find_objects(lab)
    out = []
    for k in np.argsort(-sizes)[:top]:
        s = sl[k]
        out.append((round(float(sizes[k]) * G * G, 4), round(X0 + s[1].start * G, 3), round(X0 + s[1].stop * G, 3),
                    round(Y0 + s[0].start * G, 3), round(Y0 + s[0].stop * G, 3)))
    return out


def islands(m, k):
    if k:
        yy, xx = np.mgrid[-k:k + 1, -k:k + 1]
        m = ndimage.binary_erosion(m, structure=(xx * xx + yy * yy <= k * k))
    lab, n = ndimage.label(m)
    border = set(np.unique(np.concatenate([lab[-1 - k, :], lab[:, -1 - k]]))) - {0}
    out = []
    sl = ndimage.find_objects(lab)
    for c in range(1, n + 1):
        if c in border:
            continue
        s = sl[c - 1]
        out.append((round(float((lab[s] == c).sum()) * G * G, 4), round(s[1].start * G, 2), round(s[1].stop * G, 2),
                    round(s[0].start * G, 2), round(s[0].stop * G, 2)))
    return n, len(border), sorted(out, reverse=True)


fig, axs = plt.subplots(2, 2, figsize=(16, 13))
for row, L in enumerate(('L2', 'L5')):
    z = np.load('pour_%s.npz' % L)
    S, B, A = z['saved'], z['base'], z['after']
    print('== %s' % L)
    d = S ^ B
    i0, i1 = int(CH[0] / G), int(CH[2] / G)
    j0, j1 = int(CH[1] / G), int(CH[3] / G)
    dz = np.zeros_like(d)
    dz[j0:j1, i0:i1] = d[j0:j1, i0:i1]
    print('  saved-vs-my-base differences: total %.4f mm2; inside the touched region %.4f mm2' % (d.sum() * G * G, dz.sum() * G * G))
    print('    largest blobs (mm2, x0, x1, y0, y1):', blobs(d))
    print('    in the touched region:', blobs(dz))
    print('    saved-only (Altium removed more) in region %.4f, base-only %.4f' % ((dz & S).sum() * G * G, (dz & B).sum() * G * G))
    for k, r in ((0, 0.0), (10, 0.05), (16, 0.08), (20, 0.10)):
        for name, m in (('saved', S), ('base', B), ('after', A)):
            n, nb, isl = islands(m, k)
            print('  erode r %.2f %-5s: comps %d, border %d, islands %d %s' % (r, name, n, nb, len(isl), isl[:5]))
    ch = A ^ B
    print('  base->after: removed %.4f mm2, added %.4f mm2; blobs %s' % ((B & ~A).sum() * G * G, (A & ~B).sum() * G * G, blobs(ch, 8)))
    ext = [0, 11.5, 0, 9.6]
    ax = axs[row][0]
    ax.imshow(S.astype(int) + 2 * B.astype(int), origin='lower', extent=ext, cmap='viridis')
    ax.set_title('%s: saved fill (1) / my base re-pour (2) / both (3)' % L)
    ax = axs[row][1]
    img = np.zeros(A.shape + (3,))
    img[..., 1] = A
    img[..., 0] = B & ~A
    img[..., 2] = A & ~B
    ax.imshow(img, origin='lower', extent=ext)
    ax.set_title('%s after re-pour (green); red = base-only, blue = after-only' % L)
    for a in axs[row]:
        a.add_patch(plt.Circle((2.54, 2.54), 2.5, fill=False, color='w', ls='--'))
        a.set_xlim(0, 10)
        a.set_ylim(0, 9)
plt.tight_layout()
plt.savefig('pour_corner.png', dpi=90)
print('wrote pour_corner.png')
