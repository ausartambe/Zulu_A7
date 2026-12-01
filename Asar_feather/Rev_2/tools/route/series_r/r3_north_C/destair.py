"""Straighten router staircases left in the plan (segments shorter than their width): a POLYLINE here is a maximal
run of plan tracks (same net, layer, width) joined end to end where exactly two track ends meet and no via / pad of
the net covers the joint (gloss.py's chains also demand that no same-net track touches the run's interior, which a
0.025 mm staircase of 0.10 mm tracks always does, so gloss leaves them).  Each polyline is rebuilt with gloss.rebuild
(octilinear DP over its own vertices, doglegs and Z shapes, exact clearance against all other-net copper, anchors
fixed) and kept when it has fewer segments and grows by <= 10 %.
    python destair.py <plan_in.json> <plan_out.json>"""
import collections, copy, math, sys
from common import *
import gloss as GL

plan = load(sys.argv[1])
MP = load(os.path.join(HERE, 'model_parts.json'))
total = collections.Counter()
for rnd in range(4):
    M = apply(copy.deepcopy(MP), plan)
    keyset = {tk(t) for t in plan['tracks']}
    space = GL.Space(M)
    idx_new = [i for i, t in enumerate(M['tracks']) if tk(t) in keyset]
    ends = collections.defaultdict(list)
    for i in idx_new:
        t = M['tracks'][i]
        ends[(t['net'], t['layer'], GL.key(t['x1'], t['y1']))].append((i, 0))
        ends[(t['net'], t['layer'], GL.key(t['x2'], t['y2']))].append((i, 1))
    allends = collections.Counter()
    for i, t in enumerate(M['tracks']):
        allends[(t['net'], t['layer'], GL.key(t['x1'], t['y1']))] += 1
        allends[(t['net'], t['layer'], GL.key(t['x2'], t['y2']))] += 1
    covered = set()
    for v in M['vias']:
        for L in vspan(v):
            covered.add((v['net'], L, GL.key(v['x'], v['y'])))

    def free(k):
        net, layer, kk = k
        if allends[k] != 2 or len(ends[k]) != 2:
            return False
        if k in covered:
            return False
        x, y = kk[0] * GL.EPS, kk[1] * GL.EPS
        for p in M['pads']:
            if p['net'] == net and layer in (p['layers'] or STACK) and GL.C.pad_point(p, x, y) < 1e-6:
                return False
        a, b = ends[k]
        return M['tracks'][a[0]]['w'] == M['tracks'][b[0]]['w']
    used = set()
    changed = 0
    for i0 in idx_new:
        if i0 in used:
            continue
        t0 = M['tracks'][i0]
        # walk to one end of the polyline
        seq = [i0]
        pts = [(t0['x1'], t0['y1']), (t0['x2'], t0['y2'])]
        for side in (0, 1):
            while True:
                p = pts[0] if side == 0 else pts[-1]
                k = (t0['net'], t0['layer'], GL.key(*p))
                if not free(k):
                    break
                nxt = [e for e in ends[k] if e[0] not in seq]
                if not nxt:
                    break
                j, e = nxt[0]
                t = M['tracks'][j]
                q = (t['x2'], t['y2']) if e == 0 else (t['x1'], t['y1'])
                if side == 0:
                    seq.insert(0, j); pts.insert(0, q)
                else:
                    seq.append(j); pts.append(q)
        used.update(seq)
        w = t0['w']
        if not any(GL.seglen(a, b) < w - 1e-6 for a, b in zip(pts, pts[1:])):
            continue
        skip = {space.track_ids[i] for i in seq}
        new = GL.rebuild(space, t0['net'], t0['layer'], w, pts, skip)
        if new is None:
            total['no_rebuild'] += 1
            continue
        L0 = sum(GL.seglen(a, b) for a, b in zip(pts, pts[1:]))
        L1 = sum(GL.seglen(a, b) for a, b in zip(new, new[1:]))
        if len(new) - 1 >= len(seq) or L1 > L0 * 1.10 + 1e-6:
            total['no_gain'] += 1
            continue
        drop = {tk(M['tracks'][i]) for i in seq}
        plan['tracks'] = [t for t in plan['tracks'] if tk(t) not in drop]
        for a, b in zip(new, new[1:]):
            nt = dict(net=t0['net'], layer=t0['layer'], w=w, x1=round(a[0], 4), y1=round(a[1], 4), x2=round(b[0], 4), y2=round(b[1], 4))
            plan['tracks'].append(nt)
            space.add_track(nt)
        for i in seq:
            space.remove(space.track_ids.pop(i))
        total['rebuilt'] += 1
        total['segments_removed'] += len(seq) - (len(new) - 1)
        changed += 1
    print('round %d: rebuilt %d' % (rnd + 1, changed))
    if not changed:
        break
save(plan, sys.argv[2], 0)
mic = sum(1 for t in plan['tracks'] if math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) < t['w'] - 1e-6)
print(dict(total), 'plan tracks', len(plan['tracks']), 'shorter than width', mic)
