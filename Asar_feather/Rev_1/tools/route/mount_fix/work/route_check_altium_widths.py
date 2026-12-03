"""route_check.py with router.WIDTH_OVERRIDE = the board's Altium Width rule for VU (Width_PWR_U8, min 0.2 mm; the Rev 1
Rules6 rule is identical to Rev 2's, compare.txt), as the 2026-11-23 NO-PLUG gates and the Rev 2 mount_fix gate 5 did.
The router's own table asks 1.1 mm for VU on inner layers; the board's VU L3 / L5 legs are 0.25 mm today.
Rev 1 copy of Rev_2/tools/route/mount_fix/holeA/work/route_check_altium_widths.py: it runs Rev_2/tools/route_check.py
and router.py (the corrected 2026-11-30 gate set, read-only), as Rev_1/tools/route/npth_fix/gates.sh does.
    python route_check_altium_widths.py plan.json model.json --clear 0.0762"""
import os
import sys

sys.dont_write_bytecode = True
T2 = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', '..', 'Rev_2',
                                   'tools'))
sys.path.insert(0, T2)
import router as R  # noqa: E402
import route_check  # noqa: E402
assert os.path.dirname(os.path.abspath(route_check.__file__)) == T2
R.WIDTH_OVERRIDE.update({'VU': [0.2, 0.2], 'USB5V0': [0.2, 0.2]})
print('router.WIDTH_OVERRIDE', R.WIDTH_OVERRIDE, '(route_check from %s)' % T2)
sys.exit(route_check.main())
