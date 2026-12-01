"""Run gloss_new.py on (model_pre + plan, plan tracks flagged new) and fold its result back into the plan.
    python gloss_fold.py plan_in.json plan_out.json [--max-grow 0.10]"""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, '..', '..', 'thru_vip_noplug')))
import vip_check as V
pin, pout = sys.argv[1], sys.argv[2]
grow = sys.argv[sys.argv.index('--max-grow') + 1] if '--max-grow' in sys.argv else '0.10'
P = json.load(open(pin))
M = V.apply_plan(json.load(open(os.path.join(HERE, 'model_pre.json'))), dict(P, tracks=[], vias=[]))
M['tracks'] += [dict(t, new=True) for t in P['tracks']]
M['vias'] += [dict({k: v[k] for k in v if k not in ('from', 'to')}, span=V.span_of(v)) for v in P['vias']]
json.dump(M, open(os.path.join(HERE, 'gloss_in.json'), 'w'))
r = subprocess.run([sys.executable, os.path.join(HERE, 'gloss_new.py'), '--model', os.path.join(HERE, 'gloss_in.json'),
                    '--out', os.path.join(HERE, 'gloss_out.json'), '--clear', '0.077', '--max-grow', grow], capture_output=True, text=True)
print(r.stdout, r.stderr)
G = json.load(open(os.path.join(HERE, 'gloss_out.json')))
rk = {V.tkey(t) for t in G['remove']}
tracks = [t for t in P['tracks'] if V.tkey(t) not in rk] + G['tracks']
out = dict(P, tracks=tracks)
json.dump(out, open(pout, 'w'), indent=0)
print('folded: removed %d, added %d -> %d tracks' % (len(G['remove']), len(G['tracks']), len(tracks)))
