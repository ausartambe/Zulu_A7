"""compose_a.py <out_plan.json> <route_plan.json> [route_plan.json ...] [--rip extra_rip.json ...]

ONE emit-ready plan, removals keyed to base_cur copper (= base_new copper), applied to prep/base_new.json (pads moved):
  rip      prep/rip.json (remove / remove_vias, and its kept pieces of split tracks as additions) + extra rips (board
           objects of base_cur; an extra rip may also name a kept piece, which is then simply not added back)
  routes   hand copper and router passes, de-duplicated; router ends that T-join a track off its centreline are first
           snapped onto it (prep/scripts/compose_rev3.snap_tjunctions)
  prune    to a fixpoint on base_new - removals + additions: tools/prune_stubs.analyse (dead ends, trims), then
           tools/route/sync/A/leafprune.crumbs, then deadbranch.analyse (branches not in base_cur's own dead set);
           dead plan items leave the plan, dead board items join the removals, trims become remove + shorter track.
moves stays [] (base_new already has the pads moved); final_plan.json adds the component moves for the emitter."""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
A = os.path.dirname(HERE)
PREP = os.path.join(os.path.dirname(A), 'prep')
TOOLS = os.path.abspath(os.path.join(A, '..', '..', '..'))
sys.path.insert(0, TOOLS)
sys.path.insert(0, TOOLS + '/route/sync/A')
sys.path.insert(0, PREP + '/scripts')
import compose_plan as CP  # noqa: E402
import prune_stubs as PS  # noqa: E402
import route_conn as C  # noqa: E402
import leafprune as LP  # noqa: E402
import deadbranch as DB  # noqa: E402
import compose_rev3 as CR  # noqa: E402

KT = ('net', 'layer', 'w', 'x1', 'y1', 'x2', 'y2')


def vclean(v):
    sp = CP.vspan(v)
    return {'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole'], 'from': sp[0], 'to': sp[-1]}


def split_at_vias(base, plan):
    """The router (and hand work) may drop a via onto the interior of an existing same-net track (a stack joining two
    islands where their tracks cross or overlap, a plane tie on a pad stub). prune_stubs only trims a dead end back to
    via centres lying ON a track's centreline (1e-4), so such a track would be judged dead whole and the prune would
    cascade through the net. Split every such track at the foot of the perpendicular from the via centre (exactly on
    its centreline: no copper moves): a board track is removed and re-added as two pieces, a plan track is replaced."""
    n = 0
    stacks = {}
    for v in plan['vias']:
        stacks.setdefault((v['net'], round(v['x'], 4), round(v['y'], 4)), set()).update(CP.vspan(v))
    for _ in range(500):
        M = CP.apply(base, plan)
        ptk = {CP.tkey(t): i for i, t in enumerate(plan['tracks'])}
        done = False
        for (net, x, y), layers in stacks.items():
            for t in M['tracks']:
                if t['net'] != net or t['layer'] not in layers:
                    continue
                dx, dy = t['x2'] - t['x1'], t['y2'] - t['y1']
                L = math.hypot(dx, dy)
                if L < 0.03:
                    continue
                k = ((x - t['x1']) * dx + (y - t['y1']) * dy) / L
                if not (0.01 < k < L - 0.01):
                    continue
                d = abs((x - t['x1']) * dy - (y - t['y1']) * dx) / L
                if d > t['w'] / 2:
                    continue
                px, py = round(t['x1'] + k * dx / L, 4), round(t['y1'] + k * dy / L, 4)
                a = dict(t, x2=px, y2=py)
                b = dict(t, x1=px, y1=py)
                key = CP.tkey(t)
                if key in ptk:
                    plan['tracks'][ptk[key]] = {kk: a[kk] for kk in KT}
                else:
                    plan['remove'].append({kk: t[kk] for kk in KT})
                    plan['tracks'].append({kk: a[kk] for kk in KT})
                plan['tracks'].append({kk: b[kk] for kk in KT})
                n += 1
                done = True
                break
            if done:
                break
        if not done:
            break
    return n


def main():
    args = sys.argv[1:]
    rips = []
    if '--rip' in args:
        k = args.index('--rip')
        rips = args[k + 1:]
        args = args[:k]
    out, routes = args[0], args[1:]
    T = json.load(open(PREP + '/rip.json'))
    base = json.load(open(PREP + '/base_new.json'))
    rip = {'remove': list(T['remove']), 'remove_vias': list(T['remove_vias']), 'tracks': list(T['tracks']),
           'vias': list(T.get('vias', [])), 'moves': []}
    rk = {CP.tkey(t) for t in rip['remove']}
    rvk = {CP.vkey(v) for v in rip['remove_vias']}
    basek = {CP.tkey(t) for t in base['tracks']}
    basevk = {CP.vkey(v) for v in base['vias']}
    for f in rips:
        Rp = json.load(open(f))
        for t in Rp.get('remove', []):
            t = {k: t[k] for k in KT}
            if CP.tkey(t) in basek:
                if CP.tkey(t) not in rk:
                    rk.add(CP.tkey(t))
                    rip['remove'].append(t)
            else:                                         # a kept piece of the prep rip: just do not add it
                n = len(rip['tracks'])
                rip['tracks'] = [p for p in rip['tracks'] if CP.tkey(p) != CP.tkey(t)]
                if len(rip['tracks']) == n:
                    sys.exit('extra rip names a track that is neither on the board nor a kept piece: %s' % t)
        for v in Rp.get('remove_vias', []):
            if CP.vkey(v) not in basevk:
                sys.exit('extra rip names a via not on the board: %s' % v)
            if CP.vkey(v) not in rvk:
                rvk.add(CP.vkey(v))
                rip['remove_vias'].append({'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'],
                                           'hole': v['hole'], 'span': list(CP.vspan(v))})
    route = {'tracks': [], 'vias': []}
    tk, vk = set(), set()
    for f in routes:
        P = json.load(open(f))
        for t in P['tracks']:
            t = {k: t[k] for k in KT}
            if CP.tkey(t) not in tk:
                tk.add(CP.tkey(t))
                route['tracks'].append(t)
        for v in P['vias']:
            v = vclean(v)
            if CP.vkey(v) not in vk:
                vk.add(CP.vkey(v))
                route['vias'].append(v)
    # a router plane tie can land exactly on an existing stack of its net (VCC3V3 at R136-1 found the plane-tied stack
    # (35.575, 19.60)): such vias duplicate board vias that stay, so they are dropped (the track still ends on the stack)
    live_v = {CP.vkey(v) for v in base['vias']} - rvk
    dup = [v for v in route['vias'] if CP.vkey(v) in live_v]
    route['vias'] = [v for v in route['vias'] if CP.vkey(v) not in live_v]
    live_t = {CP.tkey(t) for t in base['tracks']} - rk
    dupt = [t for t in route['tracks'] if CP.tkey(t) in live_t]
    route['tracks'] = [t for t in route['tracks'] if CP.tkey(t) not in live_t]
    if dup or dupt:
        print('dropped %d router vias / %d tracks identical to board copper that stays' % (len(dup), len(dupt)))
    nsnap = CR.snap_tjunctions(base, rip, route)
    keys = {CP.tkey(t) for t in route['tracks']}
    plan = {'moves': [], 'remove': list(rip['remove']), 'remove_vias': list(rip['remove_vias']),
            'tracks': [t for t in rip['tracks'] if CP.tkey(t) not in keys] + route['tracks'],
            'vias': [vclean(v) for v in rip['vias']] + route['vias']}
    nsplit = split_at_vias(base, plan)
    if nsplit:
        print('split %d tracks at added vias that land on their interior' % nsplit)
    if os.environ.get('COMPOSE_PREPRUNE'):          # debug: the merged plan before any pruning, and its opens
        M0 = CP.apply(base, plan)
        print('pre-prune open', C.open_count(C.islands(M0)))
        json.dump(plan, open(os.environ['COMPOSE_PREPRUNE'], 'w'), indent=0)
        return
    DB.SKIP_LOOPS = True
    bc = json.load(open(PREP + '/base_cur.json'))
    d0t, d0v, _ = DB.analyse(bc)
    k0t = {CP.tkey(t) for t in d0t}
    k0v = {CP.vkey(v) for v in d0v}
    for it in range(60):
        M = CP.apply(base, plan)
        dt, dv, nt, nv = PS.analyse(M)
        if not dt and not dv:
            cr = LP.crumbs(M)
            if cr:
                dt, nt = cr, []
                print('pass %d: %d crumbs: %s' % (it + 1, len(cr), ' '.join(sorted({t['net'] for t in cr}))))
            else:
                bt, bv, _ = DB.analyse(M)
                bt = [t for t in bt if CP.tkey(t) not in k0t]
                bv = [v for v in bv if CP.vkey(v) not in k0v]
                if not bt and not bv:
                    break
                dt, dv, nt = bt, bv, []
                print('pass %d: dead branches %d tracks %d vias: %s' % (it + 1, len(bt), len(bv),
                                                                        ' '.join(sorted({o['net'] for o in bt + bv}))))
        ptk, pvk = {CP.tkey(t) for t in plan['tracks']}, {CP.vkey(v) for v in plan['vias']}
        trims = [t for t in nt if t.get('trimmed')]
        dtk = {CP.tkey(t) for t in dt}
        dvk = {CP.vkey(v) for v in dv}
        plan['tracks'] = [t for t in plan['tracks'] if CP.tkey(t) not in dtk]
        plan['vias'] = [v for v in plan['vias'] if CP.vkey(v) not in dvk]
        plan['remove'] += [t for t in dt if CP.tkey(t) not in ptk]
        plan['remove_vias'] += [dict(v) for v in dv if CP.vkey(v) not in pvk]
        plan['tracks'] += [{k: v for k, v in t.items() if k != 'trimmed'} for t in trims]
        print('pass %d: %d dead tracks (%d trimmed), %d dead vias' % (it + 1, len(dt), len(trims), len(dv)))
    M = CP.apply(base, plan)
    dt, dv, _, _ = PS.analyse(M)
    dt += LP.crumbs(M)
    bt, bv, _ = DB.analyse(M)
    dt += [t for t in bt if CP.tkey(t) not in k0t]
    dv += [v for v in bv if CP.vkey(v) not in k0v]
    oc = C.open_count(C.islands(M))
    plan['remove'] = [{k: t[k] for k in KT} for t in plan['remove']]
    plan['remove_vias'] = [{'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole'],
                            'span': list(CP.vspan(v))} for v in plan['remove_vias']]
    plan['tracks'] = [{k: t[k] for k in KT} for t in plan['tracks']]
    plan['vias'] = [vclean(v) for v in plan['vias']]
    plan['_meta'] = {'strategy': 'A (router-first)', 'rip': 'tools/route/rev3/prep/rip.json',
                     'routes': [os.path.basename(f) for f in routes], 'extra_rips': [os.path.basename(f) for f in rips],
                     'snapped_t_junctions': nsnap,
                     'apply_to': 'tools/route/rev3/prep/base_new.json (pads moved; copper = base_cur)',
                     'relative_to': 'zulu_a7_fab_b.PcbDoc md5 e7c1957dae58028baa9ffde699cb468b copper (prep/base_cur.json)'}
    print('composed: remove %d tracks + %d vias, add %d tracks + %d vias; dead after: %d tracks %d vias; open %d %s' % (
        len(plan['remove']), len(plan['remove_vias']), len(plan['tracks']), len(plan['vias']), len(dt), len(dv),
        sum(oc.values()), oc))
    json.dump(plan, open(out, 'w', newline='\n'), indent=1)


if __name__ == '__main__':
    main()
