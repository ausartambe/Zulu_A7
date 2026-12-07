"""rx.py [router.py args] -- Rev 4's tools/router.py with R.EDGE = 0.40 (PCBWay V-score; router.py default 0.30).
Rev 4's router already carries the through-via-in-SMD-pad mask (KO pads count as SMD pads) and SDRAM-D0..15."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import router as R  # noqa: E402
R.EDGE = 0.40
if __name__ == '__main__':
    R.main()
