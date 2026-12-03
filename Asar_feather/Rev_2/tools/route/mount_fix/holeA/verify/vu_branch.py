"""Which VU pads hang on the moved through via?  Union-find of VU copper only (after world) with and without it."""
import collections
from geo import dist
import world as W
after, _, _ = W.build(True)
def comps(objs):
    n = len(objs); par = list(range(n))
    def f(a):
        while par[a] != a:
            par[a] = par[par[a]]; a = par[a]
        return a
    for i in range(n):
        for j in range(i + 1, n):
            o, p = objs[i], objs[j]
            same = (o.layer == p.layer and dist(o, p, cap=0.01) <= 1e-4) or (o.kind == 'via' and p.kind == 'via' and o.vi == p.vi) or (o.kind == 'pad' and p.kind == 'pad' and o.pi == p.pi)
            if same:
                par[f(i)] = f(j)
    g = collections.defaultdict(list)
    for i in range(n):
        g[f(i)].append(objs[i])
    return [sorted({'%s-%s' % (o.ref, o.pad) for o in c if o.kind == 'pad'}) for c in g.values()]
vu = [o for o in after if o.net == 'VU']
print('VU groups with the via:', [c for c in comps(vu)])
print('VU groups without it  :', [c for c in comps([o for o in vu if not (o.kind == 'via' and o.changed)])])
