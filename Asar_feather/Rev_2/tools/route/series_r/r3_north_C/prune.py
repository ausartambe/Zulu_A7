"""Prune dead copper of the re-routed nets: every object not on a shortest copper path between two of the net's pads is
dead (stricter than the r2_review leaf-pruning rule, which keeps dead branches containing a small cycle); dead plan objects are dropped from the plan, dead model objects
(kept U1 escapes the router no longer uses, e.g. a via-in-ball stack whose net now leaves the ball on Top) are added
to the plan's remove lists.  Then a plan track with one dangling end (ends2 rule) is cut back to its last touch point.
    python prune.py <plan_in.json> <plan_out.json>"""
import copy, math, sys
from collections import defaultdict
from common import *
import route_conn as C

NETS = set(RIPNETS + PARTIAL + ['SDRAM-D%d' % i for i in range(8)])


def touch(M, a, b):
    P, T, V = M['pads'], M['tracks'], M['vias']
    def lay(n):
        k, i = n
        return set(P[i]['layers']) if k == 'p' else {T[i]['layer']} if k == 't' else set(vspan(V[i]))
    if not lay(a) & lay(b):
        return False
    (ka, ia), (kb, ib) = sorted([a, b])
    if ka == 'p' and kb == 'p':
        return False
    if ka == 'p' and kb == 't':
        t = T[ib]; return C.pad_seg(P[ia], (t['x1'], t['y1'], t['x2'], t['y2'])) <= t['w'] / 2 + 1e-4
    if ka == 'p' and kb == 'v':
        return C.pad_point(P[ia], V[ib]['x'], V[ib]['y']) <= V[ib]['size'] / 2 + 1e-4
    if ka == 't' and kb == 't':
        x, y = T[ia], T[ib]
        return C.seg_seg((x['x1'], x['y1'], x['x2'], x['y2']), (y['x1'], y['y1'], y['x2'], y['y2'])) <= (x['w'] + y['w']) / 2 + 1e-4
    if ka == 't' and kb == 'v':
        t, v = T[ia], V[ib]; return C.seg_dist(t['x1'], t['y1'], t['x2'], t['y2'], v['x'], v['y']) <= (t['w'] + v['size']) / 2 + 1e-4
    v1, v2 = V[ia], V[ib]; return math.hypot(v1['x'] - v2['x'], v1['y'] - v2['y']) <= (v1['size'] + v2['size']) / 2 + 1e-4


def dead(M, net):
    idx = [('p', i) for i, p in enumerate(M['pads']) if p['net'] == net] + \
          [('t', i) for i, t in enumerate(M['tracks']) if t['net'] == net] + \
          [('v', i) for i, v in enumerate(M['vias']) if v['net'] == net]
    adj = defaultdict(set)
    for i in range(len(idx)):
        for j in range(i + 1, len(idx)):
            if touch(M, idx[i], idx[j]):
                adj[idx[i]].add(idx[j]); adj[idx[j]].add(idx[i])
    # useful = lies on some SIMPLE path between two of the net's pads (Menger: two vertex-disjoint paths from the
    # object, one to each pad; unit node capacities, max-flow 2).  Leaf-pruning alone keeps dead branches that contain
    # a small cycle (a via touching two short tracks), and "on a shortest path" would wrongly drop staircase corners.
    from collections import deque
    pads = [n for n in idx if n[0] == 'p']
    alive = set(idx); ch = True
    while ch:                                   # cheap first pass: leaf pruning
        ch = False
        for n in list(alive):
            if n[0] != 'p' and len(adj[n] & alive) <= 1:
                alive.discard(n); ch = True

    def flow2(X, a, b):
        cap = defaultdict(int)
        nodes = [n for n in alive]
        for v in nodes:
            cap[((v, 0), (v, 1))] = 2 if v == X else 1
            for w in adj[v]:
                if w in alive:
                    cap[((v, 1), (w, 0))] = 1
        T_ = ('T',)
        cap[((a, 1), T_)] = 1
        cap[((b, 1), T_)] = 1
        out = defaultdict(list)
        for (u, w) in list(cap):
            out[u].append(w); out[w].append(u)
        f = 0
        S_ = (X, 0)
        for _ in range(2):
            prev = {S_: None}; q = deque([S_])
            while q and T_ not in prev:
                u = q.popleft()
                for w in out[u]:
                    if w not in prev and cap[(u, w)] > 0:
                        prev[w] = u; q.append(w)
            if T_ not in prev:
                break
            w = T_
            while prev[w] is not None:
                u = prev[w]; cap[(u, w)] -= 1; cap[(w, u)] += 1; w = u
            f += 1
        return f == 2
    useful = set(pads)
    # a via whose end layer meets no same-net copper is a blind stub (e.g. a Top-L2 laser left alone in a ball pad)
    T_, V_, P_ = M['tracks'], M['vias'], M['pads']
    def end_ok(i, L):
        v = V_[i]
        for k, j in adj[('v', i)]:
            if k == 't' and T_[j]['layer'] == L:
                return True
            if k == 'p' and L in (P_[j]['layers'] or STACK):
                return True
            if k == 'v' and L in vspan(V_[j]) and math.hypot(V_[j]['x'] - v['x'], V_[j]['y'] - v['y']) < 1e-3:
                return True
        return False
    ch = True
    while ch:
        ch = False
        for n in list(alive):
            if n[0] == 'v':
                sp = vspan(V_[n[1]])
                if not all(end_ok(n[1], L) for L in (sp[0], sp[-1])):
                    alive.discard(n); ch = True
                    for w in list(adj[n]):
                        adj[w].discard(n)
                    adj[n] = set()
    for X in alive:
        if X[0] == 'p':
            continue
        if any(flow2(X, a, b) for ai, a in enumerate(pads) for b in pads[ai + 1:]):
            useful.add(X)
    return [n for n in idx if n not in useful]


_S = None


def start_dangling():
    """free track ends already present in the start model (r2_merged + S1): not ours to cut"""
    global _S
    if _S is None:
        S = load(START)
        fix = {vk(v) for v in load(S1FIX)['remove_vias_add']}
        S['vias'] = [v for v in S['vias'] if vk(v) not in fix]
        _S = set()
        by = defaultdict(list)
        for t in S['tracks']:
            by[(t['net'], t['layer'])].append(t)
        for t in S['tracks']:
            if t['net'] not in NETS:
                continue
            for x, y in ((t['x1'], t['y1']), (t['x2'], t['y2'])):
                ok = any(u is not t and C.seg_dist(u['x1'], u['y1'], u['x2'], u['y2'], x, y) <= u['w'] / 2 - 0.02 + 1e-9
                         for u in by[(t['net'], t['layer'])]) or                     any(v['net'] == t['net'] and t['layer'] in vspan(v) and math.hypot(v['x'] - x, v['y'] - y) <= v['size'] / 2 - 0.02
                        for v in S['vias']) or                     any(p['net'] == t['net'] and t['layer'] in (p['layers'] or STACK) and C.pad_point(p, x, y) <= 1e-9 for p in S['pads'])
                if not ok:
                    _S.add((t['net'], t['layer'], round(x, 3), round(y, 3)))
    return _S


def dangling_cut(M, plan):
    """shorten tracks of the re-routed nets with a free end (no same-net copper overlapping it by >= 0.02, not in a pad /
    via): a plan track is edited in place, a kept model track is removed and (if anything is left) re-added shortened"""
    ptk = {tk(t) for t in plan['tracks']}
    changed = 0
    for t in [t for t in M['tracks'] if t['net'] in NETS]:
        others = [u for u in M['tracks'] if u['net'] == t['net'] and u['layer'] == t['layer'] and u is not t]
        vv = [v for v in M['vias'] if v['net'] == t['net'] and t['layer'] in vspan(v)]
        pp = [p for p in M['pads'] if p['net'] == t['net'] and t['layer'] in (p['layers'] or STACK)]

        def held(x, y):
            return any(C.seg_dist(u['x1'], u['y1'], u['x2'], u['y2'], x, y) <= u['w'] / 2 - 0.02 + 1e-9 for u in others) or                 any(math.hypot(v['x'] - x, v['y'] - y) <= v['size'] / 2 - 0.02 for v in vv) or                 any(C.pad_point(p, x, y) <= 1e-9 for p in pp)
        e1, e2 = held(t['x1'], t['y1']), held(t['x2'], t['y2'])
        if e1 == e2:
            continue
        (fx, fy), (hx, hy) = ((t['x2'], t['y2']), (t['x1'], t['y1'])) if e1 else ((t['x1'], t['y1']), (t['x2'], t['y2']))
        if (t['net'], t['layer'], round(fx, 3), round(fy, 3)) in start_dangling():
            continue
        best = (hx, hy)
        for k in range(1, 400):
            s_ = k / 400.0
            x, y = hx + (fx - hx) * s_, hy + (fy - hy) * s_
            if held(x, y):
                best = (x, y)
        nt = {kk: t[kk] for kk in ('net', 'layer', 'w', 'x1', 'y1', 'x2', 'y2')}
        bx, by = round(best[0], 4), round(best[1], 4)
        if e1:
            nt['x2'], nt['y2'] = bx, by
        else:
            nt['x1'], nt['y1'] = bx, by
        keep = math.hypot(nt['x2'] - nt['x1'], nt['y2'] - nt['y1']) >= t['w']   # a stub shorter than its width goes
        if tk(t) in ptk:
            plan['tracks'] = [u for u in plan['tracks'] if tk(u) != tk(t)] + ([nt] if keep else [])
        else:
            plan['remove'].append({kk: t[kk] for kk in ('net', 'layer', 'w', 'x1', 'y1', 'x2', 'y2')})
            if keep:
                plan['tracks'].append(nt)
        changed += 1
        print('  cut free end of %s %s (%.3f,%.3f) back to (%.3f,%.3f)%s' % (t['net'], t['layer'], fx, fy, bx, by,
                                                                            '' if keep else ' (track removed)'))
        return changed                          # one at a time: the model is rebuilt by the caller
    return changed


plan = load(sys.argv[1])
MP = load(os.path.join(HERE, 'model_parts.json'))
for rnd in range(8):
    M = apply(copy.deepcopy(MP), plan)
    ptk = {tk(t) for t in plan['tracks']}
    pvk = {vk(v) for v in plan['vias']}
    n = 0
    for net in sorted(NETS):
        for k, i in dead(M, net):
            o = M['tracks'][i] if k == 't' else M['vias'][i]
            if k == 't':
                if tk(o) in ptk:
                    plan['tracks'] = [t for t in plan['tracks'] if tk(t) != tk(o)]
                else:
                    plan['remove'].append({kk: o[kk] for kk in ('net', 'layer', 'w', 'x1', 'y1', 'x2', 'y2')})
            else:
                if vk(o) in pvk:
                    plan['vias'] = [v for v in plan['vias'] if vk(v) != vk(o)]
                else:
                    sp = vspan(o)
                    plan['remove_vias'].append({'net': o['net'], 'x': o['x'], 'y': o['y'], 'size': o['size'], 'hole': o['hole'],
                                                'span': sp, 'from': sp[0], 'to': sp[-1]})
            print('  dead %s %s %s' % (net, k, {kk: o[kk] for kk in o if kk in ('layer', 'x1', 'y1', 'x2', 'y2', 'x', 'y', 'span')}))
            n += 1
    M = apply(copy.deepcopy(MP), plan)
    n += dangling_cut(M, plan)
    if not n:
        break
save(plan, sys.argv[2], 0)
print('prune: plan remove %d, remove_vias %d, tracks %d, vias %d' % (len(plan['remove']), len(plan['remove_vias']),
                                                                   len(plan['tracks']), len(plan['vias'])))
