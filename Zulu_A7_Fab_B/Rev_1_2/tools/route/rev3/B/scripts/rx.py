"""rx.py [router.py args]: TARGET router.py with router_a.py's in-process fixes (SDRAM-D0..15, through-via-in-SMD-pad
mask incl. KO pads, vectorised hole-to-hole, blocker fix) and R.EDGE = 0.40 (same as tools/route/x3_3m/A/scripts/rx.py)."""
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, '..', '..', '..', 'sync', 'A')))
sys.argv[0] = 'router_a.py'
import router_a  # noqa: E402,F401  (patches router in place)
import router as R  # noqa: E402
R.EDGE = 0.40
if __name__ == '__main__':
    R.main()
