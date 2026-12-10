"""rx.py [router.py args] -- TARGET router.py with router_a.py's in-process fixes (SDRAM-D0..15, through-via-in-SMD-pad
mask incl. KO pads, vectorised hole-to-hole, blocker fix) and R.EDGE = 0.40 (PCBWay V-score)."""
import sys
sys.path.insert(0, 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_3/tools/route/sync/A')
sys.argv[0] = 'router_a.py'
import router_a  # noqa: E402,F401  (patches router in place)
import router as R  # noqa: E402
R.EDGE = 0.40
if __name__ == '__main__':
    R.main()
