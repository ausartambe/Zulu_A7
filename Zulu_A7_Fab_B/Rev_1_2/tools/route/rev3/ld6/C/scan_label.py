"""scan_label.py -- planner C: for given LD6 / R136 / dot, every label anchor (rot 0/90/180/270, 0.025 grid) that
passes the gate's label rules (opening metric, 0.254 to pads / text / silk, not over a body, <= 1.00 from LD6's body).
python -B scan_label.py '<spec json>'   spec: {"LD6":{..},"R136":{..},"dot":[x,y] or null}"""
import json, math, sys
sys.dont_write_bytecode = True
import cand as K
S = K.S
spec = json.loads(sys.argv[1])
ld6, r136 = spec['LD6'], spec['R136']
newpads = K.pads_for(ld6, r136)
bo, parts = K.bodies(newpads, ld6, r136)
cur = {'LD6': K.L.CUR_PLACE['LD6']}
dot = spec.get('dot') or K.L.owned_move(33.725, 19.945, 'LD6', {'LD6': dict(ld6, layer='TOP')}, cur)
G, idx = K.geom_with(newpads, parts, dot, {'x': 0, 'y': 0, 'rot': 0})
T = S.shown_texts(G, {})
others = [u for u in T if u['idx'] != idx]
base = [u for u in T if u['idx'] == idx][0]
ld6b = G['bodies']['Top']['LD6'][0]
res = []
for rot in (0, 90, 180, 270):
    for i in range(-140, 141):
        for j in range(-100, 101):
            x = round(ld6['x'] + 0.025 * i, 4); y = round(ld6['y'] + 0.025 * j, 4)
            t = dict(base, x=x, y=y, rot=float(rot))
            b = S.box_of(t)
            if S.bgap(b, ld6b) > 1.0:
                continue
            gs = S.text_gaps(G, t, others, 'opening', near=1.0)
            if all(g >= (r - 1e-6 if r > 0 else 0.0) for g, w, r in gs):
                gc = S.text_gaps(G, t, others, 'copper', near=1.0)
                if not all(g >= (r - 1e-6 if r > 0 else 0.0) for g, w, r in gc):
                    continue
                wr = min(((g - r, g, w) for g, w, r in gs if r > 0))
                parts_ = {}
                for p in G['pads']:
                    if p['side'] == 'Top' and p['ref']:
                        parts_[p['ref']] = min(parts_.get(p['ref'], 9), S.bgap(b, p['cu']))
                for r_, bs in G['bodies'].get('Top', {}).items():
                    for bb in bs:
                        parts_[r_] = min(parts_.get(r_, 9), S.bgap(b, bb))
                near = sorted((round(g, 4), r_) for r_, g in parts_.items())[:2]
                res.append((round(wr[0], 4), x, y, rot, wr[2], round(S.bgap(b, ld6b), 3), near))
res.sort(key=lambda r: -r[0])
print('LD6 %s R136 %s dot %s: %d label anchors pass' % (ld6, r136, [round(v, 3) for v in dot], len(res)))
okn = [r for r in res if r[6][0][1] == 'LD6']
print('  of which LD6 is the nearest part: %d' % len(okn))
for r in (okn or res)[:12]:
    print('  slack %.4f at (%.3f, %.3f) rot %d worst %s, %.3f from LD6 body, nearest %s' % r)
