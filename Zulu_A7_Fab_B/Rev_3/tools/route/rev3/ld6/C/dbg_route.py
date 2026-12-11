import json, math, sys, os
sys.dont_write_bytecode = True
T = 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_3/tools'
sys.path.insert(0, T); sys.path.insert(0, T + '/route/rev3/ld6/harness'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import router as R
import route_conn as C
import numpy as np
from route_try import model_for
M = model_for((28.0, 20.6, 0))
B = R.Board(M)
Rt = R.Router(B, 3000000)
isl = C.islands(M)['FT-RXTX-LED']
src = [i for i in isl if any(M['pads'][p]['ref'] == 'U2' for p in i['pads'])][0]
win = (int(15.0 / R.G), int(25.0 / R.G), int(22.0 / R.G), int(40.0 / R.G))
S = R.island_mask(B, M, src, win)
print({l: int(m.sum()) for l, m in S.items()})
tx, ty, tl = float(sys.argv[1]), float(sys.argv[2]), sys.argv[3]
yy, xx = np.mgrid[win[0]:win[1], win[2]:win[3]]
dmask = {tl: (xx * R.G - tx) ** 2 + (yy * R.G - ty) ** 2 <= 0.05 ** 2}
r = Rt.route('FT-RXTX-LED', S, dmask, win)
if not r:
    print('NO', Rt.why); sys.exit()
path, ev = r
vs = [(p[0], round(p[1], 3), round(p[2], 3), p[3]) for p in path if p[3]]
print('vias', vs, 'len cells', len(path))
