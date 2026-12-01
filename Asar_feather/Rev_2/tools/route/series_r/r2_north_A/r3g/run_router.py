"""router_nb.py (north_B copy of tools/router.py, narrower last window) with the through via removed from the menu
unless --allow-through, so nothing this job routes puts a through via near an SMD pad (owner rule).
    python run_router.py --model M --nets A,B --clear 0.077 --out o.json [--seed s.json] [--checkpoint c.json] ..."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import router_nb as router  # noqa: E402

if '--allow-through' in sys.argv:
    sys.argv.remove('--allow-through')
else:
    del router.VIAS['through']
    for kinds in router.PLANE_VIAS.values():
        for l in list(kinds):
            kinds[l] = tuple(k for k in kinds[l] if k != 'through')
router.main()
