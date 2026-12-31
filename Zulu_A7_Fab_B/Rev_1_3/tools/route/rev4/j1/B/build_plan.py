"""planner B plan builder: python -B build_plan.py <cfg.json> <routes_s.json> <out_plan.json>
rip set copied verbatim from <place>/base_moved.json; adds = manual + simplified router copper; stub prune as
tools/compose_plan.py (dead new items dropped, dead base items removed, trims = remove + shorter track)."""
import json
import sys
sys.dont_write_bytecode = True
import blib as BL
sys.path.insert(0, BL.TOOLS)
import compose_plan as CP
import prune_stubs as PS
import route_conn as C

cfg = json.load(open(sys.argv[1]))
R = json.load(open(sys.argv[2]))
out = sys.argv[3]
base = json.load(open(BL.BDIR + '/' + cfg['place'] + '/base_moved.json'))
tup = lambda L: [(a[0], a[1], tuple(a[2]), tuple(a[3])) for a in L]
rt, rv = BL.rip_set(base, extra_t=tup(cfg.get('extra_rip_t', [])), extra_v=[tuple(v) for v in cfg.get('extra_rip_v', [])],
                    skip_t=tup(cfg.get('skip_rip_t', [])), skip_v=[tuple(v) for v in cfg.get('skip_rip_v', [])])


def fv(v):
    sp = BL.span(v)
    return {'net': v['net'], 'x': round(v['x'], 4), 'y': round(v['y'], 4), 'size': v['size'], 'hole': v['hole'],
            'from': sp[0], 'to': sp[-1]}


def ft(t):
    return {k: (round(t[k], 4) if k in ('x1', 'y1', 'x2', 'y2') else t[k]) for k in ('net', 'layer', 'w', 'x1', 'y1', 'x2', 'y2')}


man = R['manual']
plan = {'moves': [], 'remove': [dict(t) for t in rt], 'remove_vias': [dict(v) for v in rv],
        'tracks': [ft(t) for t in man['tracks']] + [ft(t) for t in R['tracks']],
        'vias': [fv(v) for v in man['vias']] + [fv(v) for v in R['vias']]}
# a new track identical to a removed one cancels out
rk = {CP.tkey(t) for t in plan['remove']}
same = [t for t in plan['tracks'] if CP.tkey(t) in rk]
if same:
    print('note: %d added tracks equal removed ones (kept in both lists)' % len(same))
trims_all = []
for it in range(6):
    M = CP.apply(base, plan)
    dt, dv, nt, nv = PS.analyse(M)
    if not dt and not dv:
        break
    ptk, pvk = {CP.tkey(t) for t in plan['tracks']}, {CP.vkey(v) for v in plan['vias']}
    trims = [t for t in nt if t.get('trimmed')]
    dtk, dvk = {CP.tkey(t) for t in dt}, {CP.vkey(v) for v in dv}
    plan['tracks'] = [t for t in plan['tracks'] if CP.tkey(t) not in dtk]
    plan['vias'] = [v for v in plan['vias'] if CP.vkey(v) not in dvk]
    plan['remove'] += [t for t in dt if CP.tkey(t) not in ptk]
    plan['remove_vias'] += [v for v in dv if CP.vkey(v) not in pvk]
    plan['tracks'] += [{k: v for k, v in t.items() if k != 'trimmed'} for t in trims]
    trims_all += trims
    print('prune pass %d: %d dead tracks (%d trimmed): %s; %d dead vias: %s' % (
        it + 1, len(dt), len(trims), sorted({(t['net'], t['layer']) for t in dt}), len(dv),
        [(v['net'], v['x'], v['y'], BL.span(v)[0], BL.span(v)[-1]) for v in dv]))
M = CP.apply(base, plan)
dt, dv, _, _ = PS.analyse(M)
oc = C.open_count(C.islands(M))
opens = {k: v for k, v in oc.items() if v}
print('plan: remove %d tracks + %d vias, add %d tracks + %d vias; dead after %d/%d; opens %s' % (
    len(plan['remove']), len(plan['remove_vias']), len(plan['tracks']), len(plan['vias']), len(dt), len(dv), opens))
plan['_note'] = 'planner B (re-pack) %s: rip %s, routes %s' % (cfg['place'], 'blib.rip_set + cfg', sys.argv[2])
json.dump(plan, open(out, 'w', newline='\n'), indent=1)
print('wrote', out)
