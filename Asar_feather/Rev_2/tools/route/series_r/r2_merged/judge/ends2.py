"""dangling ends: endpoints of tracks that touch no other same-net copper (strict: at the endpoint, overlap >= 0.02)
and via usage: vias whose layers have no same-net copper (dangling via layers). Compare base vs placed on all nets."""
import json,sys,math
from collections import Counter,defaultdict
sys.path.insert(0,'C:/Users/tambe/Documents/Electronics/Zulu_A7/Asar_feather/Rev_2/tools')
import route_conn as C
def endinfo(M):
    T=M['tracks'];V=M['vias'];P=M['pads']
    bynet=defaultdict(lambda:([],[],[]))
    for i,t in enumerate(T): bynet[t['net']][0].append(i)
    for v in V: bynet[v['net']][1].append(v)
    for p in P: bynet[p['net']][2].append(p)
    dang=[];exact=Counter()
    for i,t in enumerate(T):
        ti,vv,pp=bynet[t['net']]
        for x,y in ((t['x1'],t['y1']),(t['x2'],t['y2'])):
            ok=False;ex=False
            for j in ti:
                if j==i: continue
                u=T[j]
                if u['layer']!=t['layer']: continue
                d=C.seg_dist(u['x1'],u['y1'],u['x2'],u['y2'],x,y)
                if d<=u['w']/2-0.02+1e-9: ok=True
                if d<1e-3: ex=True
            for v in vv:
                if t['layer'] in v['span']:
                    d=math.hypot(v['x']-x,v['y']-y)
                    if d<=v['size']/2-0.02: ok=True
                    if d<1e-3: ex=True
            for p in pp:
                if t['layer'] in p['layers'] or p['drill']:
                    d=C.pad_point(p,x,y)
                    if d<=-0.0+1e-9 : ok=True
                    if d<=1e-3: ex=True
            if not ok: dang.append((t['net'],t['layer'],round(x,4),round(y,4)))
    return dang
if __name__=='__main__':
    base=set(endinfo(json.load(open(sys.argv[1]))))
    for f in sys.argv[2:]:
        d=endinfo(json.load(open(f)))
        new=[x for x in d if x not in base]
        print(f,'dangling ends',len(d),'base',len(base),'NEW',len(new))
        for x in new: print('   NEW',x)
