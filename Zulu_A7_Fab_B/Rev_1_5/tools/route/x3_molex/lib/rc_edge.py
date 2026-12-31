"""rc_edge.py PLAN MODEL EDGE -- the board's own tools/route_check.py with another edge limit for the added copper.

Two things of that tool do not fit this board and would fail good copper, so they are taken out of the source before it runs (the file
itself is not touched; a source that no longer holds them stops the run): the 1.2 mm squares at the board corners (the outline is a
plain rectangle without radii; Rev 5's route_check5.py dropped them too), and X1's shell slots MS1 / MS2 (0.60 x 1.30) as round 1.30 holes.
"""
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..')))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo as G  # noqa: E402

CORNER = '''        for cx, cy in ((0, 0), (W, 0), (0, H), (W, H)):
            if abs(x - cx) < 1.2 + r and abs(y - cy) < 1.2 + r:
                return False
'''
SLOT = ("math.hypot(p['x'] - v['x'], p['y'] - v['y']) - p['drill'] / 2 - v['hole'] / 2", "HOLE_GAP('v', v, 'p', p)")
path = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'route_check.py'))
with open(path) as fh:
    src = fh.read()
if src.count(CORNER) != 1 or src.count(SLOT[0]) != 1:
    raise SystemExit('tools/route_check.py has changed: rc_edge.py no longer fits it')
RC = {'__name__': 'route_check', '__file__': path, 'HOLE_GAP': G.hole_gap}
exec(compile(src.replace(CORNER, '').replace(*SLOT), path, 'exec'), RC)
RC['R'].EDGE = float(sys.argv.pop(3))
sys.argv[0] = 'route_check.py'
sys.exit(RC['main']())
