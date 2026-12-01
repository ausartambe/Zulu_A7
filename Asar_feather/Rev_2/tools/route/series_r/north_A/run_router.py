"""tools/router.py with the through via (0.35/0.20) removed from the via menu, so nothing this job routes can put a
through via near an SMD pad (owner rule); laser microvias and the buried L3-L4 via stay. Same arguments as router.py.
    python run_router.py --model M --nets A,B --clear 0.077 --out plan.json [--seed s.json] [--rip N] ..."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', '..', '..')))
import router  # noqa: E402

if '--allow-through' in sys.argv:
    sys.argv.remove('--allow-through')
else:
    del router.VIAS['through']
    for kinds in router.PLANE_VIAS.values():
        for l in list(kinds):
            kinds[l] = tuple(k for k in kinds[l] if k != 'through')
router.main()
