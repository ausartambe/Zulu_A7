"""l5webs.py -- L5-VCC3V3 pour webs narrower than 0.20 mm within 1.0 mm of each new via that crosses L5 (read-only).
    python -B l5webs.py"""
import collections
import sys

import numpy as np
from scipy import ndimage

sys.dont_write_bytecode = True
import rd  # noqa: E402

A, Z = rd.load(rd.BEFORE), rd.load(rd.SAVED)
vk = lambda v: (round(v['x'], 3), round(v['y'], 3))
old = {vk(v) for v in A['vias'] if 'L5-VCC3V3' in v['span']}
new = sorted({vk(v) for v in Z['vias'] if 'L5-VCC3V3' in v['span']} - old)
print('new via sites crossing L5:', len(new))
for x, y in new:
    box = (x - 1.0, y - 1.0, x + 1.0, y + 1.0)
    res = []
    for k, M in (('before', A), ('after', Z)):
        R = rd.Raster(0.005, box)
        m = rd.layer_copper(M, 'L5-VCC3V3', R, what=('regions',), net='VCC3V3')
        d = ndimage.distance_transform_edt(m)
        er = d > 20
        thin = m & ~(ndimage.distance_transform_edt(~er) <= 20)
        lab, n = ndimage.label(thin, structure=np.ones((3, 3)))
        sp = []
        for i, sl in enumerate(ndimage.find_objects(lab), 1):
            q = lab[sl] == i
            if q.sum() * 2.5e-5 >= 0.002:
                sp.append(round(2 * 0.005 * d[sl][q].max(), 3))
        res.append((k, round(m.sum() * 2.5e-5, 3), sorted(sp)))
    print('  (%.3f, %.3f): %s' % (x, y, '  '.join('%s cu %.3f mm2 thin webs (max width each) %s' % r for r in res)))
