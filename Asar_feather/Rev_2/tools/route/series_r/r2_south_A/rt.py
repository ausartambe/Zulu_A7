"""router.py with NO through vias (owner rule: no through via in or near an SMD pad; the job adds none at all).
Same arguments as tools/router.py.   python rt.py --model M --nets A,B --clear 0.077 --out plan.json ..."""
import os
import sys

TOOLS = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
sys.path.insert(0, TOOLS)
import router  # noqa: E402

del router.VIAS['through']
for net, per in router.PLANE_VIAS.items():
    for l in list(per):
        per[l] = tuple(k for k in per[l] if k != 'through')
        if not per[l]:
            del per[l]

if __name__ == '__main__':
    router.main()
