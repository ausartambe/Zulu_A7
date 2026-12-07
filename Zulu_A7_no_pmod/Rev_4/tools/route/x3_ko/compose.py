"""compose.py <out_plan.json> <route_plan.json> [more plans ...] [--protect work/manual.json]

ONE emit-ready plan relative to the f13a8769 copper (tools/route/x3_ko/base_model.json, a frozen copy of release_gate/model.json): rip.json's removals +
the plans' tracks / vias (work/manual.json for the hand VU copper, then the router's output), pruned as Fab B's
compose_x3.py did: prune_stubs (dead stubs, trims) and, read-only from Fab B Rev 2, deadbranch.py (dead branches on
an endpoint graph) to a fixpoint on base - removals + additions. Dead copper the base already carries (none expected)
is never touched. --protect: that plan's items are never pruned or trimmed (the hand VU copper: its L3 strip ends
0.26 mm off the (11.925,9.3) column centre, its 1.10 mm cap overlapping the column land, because a cap centred on the
column would cross TCK; deadbranch's endpoint graph calls that end loose, route_conn / judge measure it joined)."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, TOOLS)
import compose_plan as CP  # noqa: E402
import prune_stubs as PS  # noqa: E402
import route_conn as C  # noqa: E402
REPO = os.path.dirname(os.path.dirname(os.path.dirname(TOOLS)))
sys.path.insert(0, os.path.join(REPO, 'Zulu_A7_Fab_B', 'Rev_2', 'tools', 'route', 'sync', 'A'))
import deadbranch as DB  # noqa: E402

BASE = os.path.join(TOOLS, 'route', 'x3_ko', 'base_model.json')   # frozen copy of release_gate/model.json (f13a8769, md5 117717d8); a release run rewrites release_gate/
KT = ('net', 'layer', 'w', 'x1', 'y1', 'x2', 'y2')


def ukey(t):
    a, b = (round(t['x1'], 4), round(t['y1'], 4)), (round(t['x2'], 4), round(t['y2'], 4))
    return (t['net'], t['layer'], round(t['w'], 4)) + tuple(sorted((a, b)))


def main():
    args = sys.argv[1:]
    prot_t, prot_v = set(), set()
    if '--protect' in args:
        k = args.index('--protect')
        Pp = json.load(open(args[k + 1]))
        prot_t = {ukey(t) for t in Pp['tracks']}
        prot_v = {CP.vkey(v) for v in Pp['vias']}
        args = args[:k] + args[k + 2:]
    out, routes = args[0], args[1:]
    base = json.load(open(BASE))
    for v in base['vias']:
        v['span'] = list(CP.vspan(v))
    rip = json.load(open(os.path.join(HERE, 'rip.json')))
    plan = {'remove': [{k: t[k] for k in KT} for t in rip['remove']],
            'remove_vias': [dict(v) for v in rip['remove_vias']], 'tracks': [], 'vias': []}
    # the copper the rip leaves dead goes too, as mkmodel.py dropped it from the router's start model: the router never
    # saw it, so new routes may run over it
    A = json.load(open(os.path.join(HERE, 'after_rip_noko.json')))
    adt, adv, _, _ = PS.analyse(A)
    plan['remove'] += [{k: t[k] for k in KT} for t in adt]
    plan['remove_vias'] += [dict(v) for v in adv]
    print('rip %d tracks %d vias + dead after rip %d tracks %d vias' % (len(rip['remove']), len(rip['remove_vias']),
                                                                       len(adt), len(adv)))
    tk, vk = set(), set()
    for f in routes:
        P = json.load(open(f))
        for t in P['tracks']:
            t = {k: t[k] for k in KT}
            if ukey(t) not in tk:
                tk.add(ukey(t))
                plan['tracks'].append(t)
        for v in P['vias']:
            sp = CP.vspan(v)
            v = {'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole'], 'from': sp[0], 'to': sp[-1]}
            if CP.vkey(v) not in vk:
                vk.add(CP.vkey(v))
                plan['vias'].append(v)
    DB.SKIP_LOOPS = True
    d0t, d0v, _ = DB.analyse(base)
    k0t, k0v = {CP.tkey(t) for t in d0t}, {CP.vkey(v) for v in d0v}
    print('base dead branches (left alone): %d tracks %d vias' % (len(d0t), len(d0v)))
    for it in range(40):
        M = CP.apply(base, plan)
        dt, dv, nt, nv = PS.analyse(M)
        dt = [t for t in dt if ukey(t) not in prot_t]
        dv = [v for v in dv if CP.vkey(v) not in prot_v]
        nt = [t for t in nt if not (t.get('trimmed') and ukey(t) in prot_t)]
        if not dt and not dv and not [t for t in nt if t.get('trimmed')]:
            bt, bv, _ = DB.analyse(M)
            bt = [t for t in bt if CP.tkey(t) not in k0t and ukey(t) not in prot_t]
            bv = [v for v in bv if CP.vkey(v) not in k0v and CP.vkey(v) not in prot_v]
            if not bt and not bv:
                break
            dt, dv, nt = bt, bv, []
            print('pass %d: dead branches %d tracks %d vias: %s' % (it + 1, len(bt), len(bv),
                                                                    ' '.join(sorted({o['net'] for o in bt + bv}))))
        ptk, pvk = {CP.tkey(t) for t in plan['tracks']}, {CP.vkey(v) for v in plan['vias']}
        trims = [t for t in nt if t.get('trimmed')]
        for t in trims:
            print('   trim %s' % ({k: t[k] for k in KT},))
        dtk, dvk = {CP.tkey(t) for t in dt}, {CP.vkey(v) for v in dv}
        plan['tracks'] = [t for t in plan['tracks'] if CP.tkey(t) not in dtk]
        plan['vias'] = [v for v in plan['vias'] if CP.vkey(v) not in dvk]
        plan['remove'] += [{k: t[k] for k in KT} for t in dt if CP.tkey(t) not in ptk]
        plan['remove_vias'] += [dict(v) for v in dv if CP.vkey(v) not in pvk]
        plan['tracks'] += [{k: t[k] for k in KT} for t in trims]
        print('pass %d: %d dead tracks (%d trimmed), %d dead vias' % (it + 1, len(dt), len(trims), len(dv)))
    M = CP.apply(base, plan)
    dt, dv, _, _ = PS.analyse(M)
    bt, bv, _ = DB.analyse(M)
    dt += [t for t in bt if CP.tkey(t) not in k0t]
    dv += [v for v in bv if CP.vkey(v) not in k0v]
    flagged_prot = [t for t in dt if ukey(t) in prot_t] + [v for v in dv if CP.vkey(v) in prot_v]
    dt = [t for t in dt if ukey(t) not in prot_t]
    dv = [v for v in dv if CP.vkey(v) not in prot_v]
    print('protected items the prune still flags (kept): %d %s' % (len(flagged_prot), flagged_prot))
    oc = C.open_count(C.islands(M))
    plan['remove_vias'] = [{'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole'],
                            'span': list(CP.vspan(v))} for v in plan['remove_vias']]
    plan['_meta'] = {'rip': 'tools/route/x3_ko/rip.json', 'routes': [os.path.basename(f) for f in routes],
                     'relative_to': 'Zulu_a7_no_pmod.PcbDoc md5 f13a87691605f29b8f749591b8dc76ac copper '
                                    '(tools/route/x3_ko/base_model.json)'}
    print('composed: remove %d tracks + %d vias, add %d tracks + %d vias; dead after: %d tracks %d vias; open %d %s' % (
        len(plan['remove']), len(plan['remove_vias']), len(plan['tracks']), len(plan['vias']), len(dt), len(dv),
        sum(oc.values()), oc))
    json.dump(plan, open(out, 'w'), indent=1)


if __name__ == '__main__':
    main()
