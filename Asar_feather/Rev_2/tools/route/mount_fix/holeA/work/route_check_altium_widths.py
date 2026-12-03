"""route_check.py with router.WIDTH_OVERRIDE = the board's Altium Width rule for VU (Width_PWR_U8, min 0.2 mm), as the
2026-11-23 NO-PLUG gates did (route/thru_vip_noplug/gates.txt: 'with router.WIDTH_OVERRIDE {VU: [0.2, 0.2]} = the Altium
rule'). The router's own table asks 1.1 mm for VU on inner layers; the board's VU L3 / L5 legs are 0.25 mm today.
    python route_check_altium_widths.py plan.json model.json --clear 0.0762"""
import os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..')))
import router as R  # noqa: E402
import route_check  # noqa: E402
R.WIDTH_OVERRIDE.update({'VU': [0.2, 0.2], 'USB5V0': [0.2, 0.2]})
print('router.WIDTH_OVERRIDE', R.WIDTH_OVERRIDE)
sys.exit(route_check.main())
