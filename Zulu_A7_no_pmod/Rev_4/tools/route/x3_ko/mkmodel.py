"""mkmodel.py <out.json> [--keep-dead]: router start model = after_rip.json (with KO pads) minus the dead copper the rip
leaves (prune_stubs.analyse on after_rip_noko), so the router starts from live islands only."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import prune_stubs as PS  # noqa: E402
import compose_plan as CP  # noqa: E402
M = json.load(open(os.path.join(HERE, 'after_rip.json')))
A = json.load(open(os.path.join(HERE, 'after_rip_noko.json')))
if '--keep-dead' not in sys.argv:
    dt, dv, _, _ = PS.analyse(A)
    kt, kv = {CP.tkey(t) for t in dt}, {CP.vkey(v) for v in dv}
    M['tracks'] = [t for t in M['tracks'] if CP.tkey(t) not in kt]
    M['vias'] = [v for v in M['vias'] if CP.vkey(v) not in kv]
    print('dropped dead: %d tracks %d vias' % (len(dt), len(dv)))
json.dump(M, open(sys.argv[1], 'w'))
