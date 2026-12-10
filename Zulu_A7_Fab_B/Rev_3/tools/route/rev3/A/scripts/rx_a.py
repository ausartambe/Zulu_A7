"""rx_a.py [router.py args] -- rx.py (tools/router.py + tools/route/sync/A/router_a.py fixes: SDRAM-D0..15, no through
via in an SMD pad, vectorised hole-to-hole, blocker fix; R.EDGE = 0.40) plus one via kind for GND plane ties of
Bottom-side pads:

  stack_gnd_bot  L2>L3 0.30/0.15 + L3>L4 0.27/0.15 + L4>L5 0.30/0.15 + L5>Bottom 0.30/0.15 at one point (the mirror of
                 router.py's stack_tie for VCC3V3): a Bottom pad reaches the L2 GND pour without a through via, so it
                 may sit in or right next to the pad and under Top copper (C8-1 under the VU neck, U3-6 under X4-2,
                 R86-1 under X1-MP2). Tried before 'through' for a Bottom-layer GND tie. Cost 1.5 (as stack_tie).
"""
import sys
sys.path.insert(0, 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_3/tools/route/sync/A')
sys.argv[0] = 'router_a.py'
import router_a  # noqa: E402,F401  (patches router in place)
import router as R  # noqa: E402

R.EDGE = 0.40
R.VIAS['stack_gnd_bot'] = ([('L2-GND', 'L3-SIG', 0.30, 0.15), ('L3-SIG', 'L4-SIG', 0.27, 0.15),
                            ('L4-SIG', 'L5-VCC3V3', 0.30, 0.15), ('L5-VCC3V3', 'Bottom Layer', 0.30, 0.15)],
                           R.STACK[1:6], ('Bottom Layer',))
R.VIA_COST['stack_gnd_bot'] = 1.5
R.PLANE_VIAS['GND']['Bottom Layer'] = ('stack_gnd_bot', 'through')
if __name__ == '__main__':
    R.main()
