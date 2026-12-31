"""indep.py <base_moved> <plan> : own check in plain geometry (no project code; pads as rectangles): clearance of the new copper, hole gaps, connectivity of touched nets."""
import json, sys, math
class G:
    """segment swept by radius r, or a filled rectangle"""
    def __init__(s, kind, c, r=0.0): s.k, s.c, s.r = kind, c, r
    def segs(s):
        if s.k == 's': return [s.c]
        a, b, c, d = s.c; return [(a, b, c, b), (c, b, c, d), (c, d, a, d), (a, d, a, b)]
    def has(s, x, y): return s.k == 'b' and s.c[0] <= x <= s.c[2] and s.c[1] <= y <= s.c[3]
    def distance(s, o):
        if o.has(*s.c[:2]) or s.has(*o.c[:2]): return 0.0
        return max(0.0, min(sd(p, q) for p in s.segs() for q in o.segs()) - s.r - o.r)
    def intersects(s, o): return s.distance(o) < 1e-6
def pd(x, y, t):
    dx, dy = t[2] - t[0], t[3] - t[1]; n = dx * dx + dy * dy
    u = 0 if n == 0 else max(0, min(1, ((x - t[0]) * dx + (y - t[1]) * dy) / n))
    return math.hypot(x - t[0] - u * dx, y - t[1] - u * dy)
def sd(p, q):
    o = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    a, b, c, d = p[:2], p[2:], q[:2], q[2:]
    if o(a, b, c) * o(a, b, d) < 0 and o(c, d, a) * o(c, d, b) < 0: return 0.0
    return min(pd(*a, q), pd(*b, q), pd(*c, p), pd(*d, p))
B=json.load(open(sys.argv[1])); P=json.load(open(sys.argv[2]))
ALL=['Top Layer','L2-GND','L3-SIG','L4-SIG','L5-VCC3V3','Bottom Layer']
k=lambda o:json.dumps([o.get(q) for q in('net','layer','x1','y1','x2','y2','x','y')]+[(o.get('span')or[o.get('from')])[0]])
rm={k(o) for o in P['remove']+P['remove_vias']}
O=[]
for p in B['pads']: O.append((p['net'],set(p['layers']),G('b',(p['x']-p['w']/2,p['y']-p['h']/2,p['x']+p['w']/2,p['y']+p['h']/2)),0,p,p['drill']))
n0=0
for new,T in((0,B['tracks']),(1,P['tracks'])):
    for t in T:
        if not new and k(t) in rm: n0+=1; continue
        O.append((t['net'],{t['layer']},G('s',(t['x1'],t['y1'],t['x2'],t['y2']),t['w']/2),new,t,0))
for new,V in((0,B['vias']),(1,P['vias'])):
    for v in V:
        if not new and k(v) in rm: n0+=1; continue
        s=v.get('span') or [v['from'],v['to']]; a,b=ALL.index(s[0]),ALL.index(s[-1])
        O.append((v['net'],set(ALL[a:b+1]),G('s',(v['x'],v['y'],v['x'],v['y']),v['size']/2),new,v,v['hole']))
print('removed',n0,'of',len(rm))
mv={'J1','R26','X5','R137','R138'}
S=[i for i,o in enumerate(O) if o[3] or o[4].get('ref') in mv]
mn=(9,);hh=(9,)
for i in S:
    a=O[i]
    for j,b in enumerate(O):
        if i==j or not(a[1]&b[1]): continue
        if a[0]!=b[0] or not a[0]:
            if a[4].get('ref') and a[4].get('ref')==b[4].get('ref'): continue
            d=a[2].distance(b[2]); mn=min(mn,(d,a[0],b[0],str(a[4])[:150],str(b[4])[:150]))
        if a[5] and b[5] and (a[4]['x'],a[4]['y'])!=(b[4]['x'],b[4]['y']) and a[4].get('ref')!=b[4].get('ref','-'):
            hh=min(hh,(math.hypot(a[4]['x']-b[4]['x'],a[4]['y']-b[4]['y'])-a[5]/2-b[5]/2,a[0],b[0]))
print('min clearance of new/moved copper %.4f'%mn[0],mn[1:]); print('min hole gap',hh)
for net in sorted({o[0] for o in O if o[3]}):
    I=[i for i,o in enumerate(O) if o[0]==net]; par={i:i for i in I}
    def f(x):
        while par[x]!=x: x=par[x]
        return x
    pl={'GND':'L2-GND','VCC3V3':'L5-VCC3V3'}.get(net)
    for a in I:
        for b in I:
            if a<b and O[a][1]&O[b][1] and (pl in O[a][1]&O[b][1] or O[a][2].intersects(O[b][2])): par[f(a)]=f(b)
    g={f(i) for i in I if 'ref' in O[i][4]}
    print(net,'pads',sum('ref' in O[i][4] for i in I),'islands',len(g), 'loose copper',len({f(i) for i in I}-g))
