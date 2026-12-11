"""regions.py -- planner C scratch: connected free regions per routing layer for a 0.0762 FT-RXTX-LED track.
python -B regions.py x y rot  "x1,y1 x2,y2 ..." """
import json, math, sys, os
sys.dont_write_bytecode = True
T = 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_3/tools'
sys.path.insert(0, T); sys.path.insert(0, T + '/route/rev3/ld6/harness'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import router as R
from scipy import ndimage
import numpy as np
from route_try import model_for
x, y, rot = map(float, sys.argv[1:4])
pts = [tuple(map(float, p.split(','))) for p in sys.argv[4].split()]
if len(sys.argv) > 5:
    R.MARGIN = float(sys.argv[5])
M = model_for((x, y, rot))
B = R.Board(M)
Rt = R.Router(B)
win = (int(15.0 / R.G), int(25.0 / R.G), int(22.0 / R.G), int(40.0 / R.G))
D = Rt.dist('FT-RXTX-LED', win)
for l in R.ROUTE:
    free = D[l] >= R.width('FT-RXTX-LED', l) / 2 + R.MARGIN
    lab, n = ndimage.label(free, structure=np.ones((3, 3)))
    ids = []
    for (px, py) in pts:
        i, j = int(round(py / R.G)) - win[0], int(round(px / R.G)) - win[2]
        ids.append(int(lab[i, j]))
    print('%-13s %s' % (l, ' '.join('%s:%d' % ('%.2f,%.2f' % p, k) for p, k in zip(pts, ids))))
