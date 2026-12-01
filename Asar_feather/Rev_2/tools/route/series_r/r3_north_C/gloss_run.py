"""Gloss the plan's new copper (gloss.py = r2_north_A/r3/gloss_new.py, octilinear chain rebuild with exact clearance,
anchors fixed) and fold the result back into the plan.  Repeats until nothing changes.
    python gloss_run.py <plan_in.json> <plan_out.json> [--max-grow 0.10]"""
import copy, subprocess, sys
from common import *

src, dst = sys.argv[1], sys.argv[2]
grow = sys.argv[sys.argv.index('--max-grow') + 1] if '--max-grow' in sys.argv else '0.10'
plan = load(src)
for rnd in range(6):
    M = load(os.path.join(HERE, 'model_parts.json'))
    rk = {tk(t) for t in plan['remove']}
    M['tracks'] = [t for t in M['tracks'] if tk(t) not in rk] + [dict(t, new=1) for t in plan['tracks']]
    rv = {vk(v) for v in plan['remove_vias']}
    M['vias'] = [v for v in M['vias'] if vk(v) not in rv] + [dict(v, span=vspan(v)) for v in plan['vias']]
    fn = os.path.join(HERE, 'runs', '_gloss_model.json')
    save(M, fn)
    out = os.path.join(HERE, 'runs', '_gloss_plan.json')
    r = subprocess.run([sys.executable, os.path.join(HERE, 'gloss.py'), '--model', fn, '--out', out, '--max-grow', grow],
                       capture_output=True, text=True)
    print('round %d:' % (rnd + 1), r.stdout.strip().replace('\n', ' | '), r.stderr[-500:])
    g = load(out)
    if not g['remove'] or {tk(t) for t in g['remove']} == {tk(t) for t in g['tracks']}:
        break
    gr = {tk(t) for t in g['remove']}
    plan['tracks'] = [t for t in plan['tracks'] if tk(t) not in gr] + g['tracks']
save(plan, dst, 0)
print('plan tracks', len(plan['tracks']))
