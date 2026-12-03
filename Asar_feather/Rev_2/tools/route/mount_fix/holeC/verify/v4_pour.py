"""Verifier step 4: L2 / L5 pour after the delta, 5 um raster of the SAVED poured regions in a window round the new
through vias: refill the removed VCC3V3 stack antipads on L2 is ignored (conservative: only adds copper), cut the new
antipads (Clearance_Plane_ThruVia 0.175 + via radius 0.175), then: islands that lose their link to the window edge,
the narrowest new neck, and the landing of each new L5-Bottom laser (land r 0.15 entirely on copper?)."""
from vgeo import *
import numpy as np
from matplotlib.path import Path
from scipy import ndimage

st = load_state()
b = st['b']
RES = 0.005
X0, Y0, X1, Y1 = 35.0, 0.5, 44.5, 8.0
nx, ny = int((X1 - X0) / RES), int((Y1 - Y0) / RES)
xs = X0 + (np.arange(nx) + 0.5) * RES
ys = Y0 + (np.arange(ny) + 0.5) * RES
XX, YY = np.meshgrid(xs, ys)
pts = np.c_[XX.ravel(), YY.ravel()]
fails = []
for pour in b['pours']:
    inside = np.zeros(len(pts), bool)
    for ring in pour.rings:
        inside ^= Path(ring).contains_points(pts)
    cu0 = inside.reshape(ny, nx)
    cu1 = cu0.copy()
    cuts = []
    for v in st['PL']['vias']:
        if v['from'] == 'Top Layer' and v['to'] == 'Bottom Layer' and v['net'] != pour.net:
            r = 0.175 + v['size'] / 2
            m = (XX - v['x']) ** 2 + (YY - v['y']) ** 2 <= r * r
            cuts.append((v['net'], v['x'], v['y'], int(m.sum()), int((m & cu0).sum())))
            cu1 &= ~m
    lab0, n0 = ndimage.label(cu0)
    lab1, n1 = ndimage.label(cu1)

    def edge_labels(lab):
        e = set(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]])) - {0}
        return e
    e0, e1 = edge_labels(lab0), edge_labels(lab1)
    iso0 = [k for k in range(1, n0 + 1) if k not in e0]
    iso1 = [k for k in range(1, n1 + 1) if k not in e1]
    area_removed = (cu0 & ~cu1).sum() * RES * RES
    print('%s: window islands not reaching the window edge before %d, after %d; copper removed %.3f mm2; cuts %s' % (
        pour.desc, len(iso0), len(iso1), area_removed, cuts))
    for k in iso1:
        yy, xx = np.nonzero(lab1 == k)
        print('   isolated island after: area %.4f mm2 at (%.3f,%.3f)' % (len(xx) * RES * RES, xs[xx].mean(), ys[yy].mean()))
    if len(iso1) > len(iso0):
        fails.append('%s: new isolated island(s)' % pour.desc)
    # necks: copper that survives an opening of radius w/2 -- report the narrowest new constriction near the cuts
    for w in (0.0762, 0.10, 0.15):
        k = int(round(w / 2 / RES))
        yy, xx = np.ogrid[-k:k + 1, -k:k + 1]
        disk = xx * xx + yy * yy <= k * k
        op0 = ndimage.binary_opening(cu0, structure=disk)
        op1 = ndimage.binary_opening(cu1, structure=disk)
        lost0 = (cu0 & ~op0)
        lost1 = (cu1 & ~op1)
        new_lost = lost1 & ~lost0
        a = new_lost.sum() * RES * RES
        if a > 0:
            yy2, xx2 = np.nonzero(new_lost)
            print('   neck < %.4f created: %.4f mm2 near (%.3f,%.3f)-(%.3f,%.3f)' % (w, a, xs[xx2].min(), ys[yy2].min(), xs[xx2].max(), ys[yy2].max()))
        else:
            print('   no new neck narrower than %.4f' % w)
    # lasers on this pour's layer
    for v in st['PL']['vias']:
        if NAME[pour.layer] in (v['from'], v['to']) and v['net'] == pour.net and not (v['from'] == 'Top Layer' and v['to'] == 'Bottom Layer'):
            r = v['size'] / 2
            m = (XX - v['x']) ** 2 + (YY - v['y']) ** 2 <= r * r
            frac = (m & cu1).sum() / m.sum()
            # distance from centre to the nearest non-copper pixel
            dd = np.sqrt((XX - v['x']) ** 2 + (YY - v['y']) ** 2)[~cu1].min()
            print('   laser %s (%.3f,%.3f) land on copper %.1f %%, nearest pour edge %.3f from centre' % (v['net'], v['x'], v['y'], 100 * frac, dd))
            if frac < 0.999:
                fails.append('laser not fully on pour %s' % v)
print('FAILS:' if fails else 'STEP4 PASS')
for f in fails:
    print('  ', f)
