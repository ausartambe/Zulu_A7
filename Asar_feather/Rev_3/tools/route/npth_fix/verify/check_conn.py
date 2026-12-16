from geom import *
TOL=1e-4
def analyse(b,net):
    O=[o for o in b['objs'] if o.net==net]
    n=len(O); par=list(range(n))
    def f(i):
        while par[i]!=i: par[i]=par[par[i]]; i=par[i]
        return i
    # vias: same via record appears per layer; join them by position+span
    for i in range(n):
        for j in range(i+1,n):
            A,Bo=O[i],O[j]
            if A.kind=='via' and Bo.kind=='via' and A.a==Bo.a and getattr(A,'span',None)==getattr(Bo,'span',None):
                par[f(i)]=f(j); continue
            if A.layer!=Bo.layer: continue
            if A.kind!='pour' and Bo.kind!='pour' and (A.bb[2]<Bo.bb[0]-TOL or Bo.bb[2]<A.bb[0]-TOL or A.bb[3]<Bo.bb[1]-TOL or Bo.bb[3]<A.bb[1]-TOL): continue
            if dist(A,Bo,R=0.5)<=TOL: par[f(i)]=f(j)
    # pads on multiple layers (TH) -> same pad object per layer: join
    key={}
    for i,o in enumerate(O):
        if o.kind=='pad': 
            k=(o.ref,o.pad)
            if k in key: par[f(i)]=f(key[k])
            else: key[k]=i
    groups={}
    for i in range(n): groups.setdefault(f(i),[]).append(O[i])
    # dangling track ends
    dang=[]
    for o in O:
        if o.kind!='track': continue
        for e in (o.a,o.b):
            P=Cap(*e,*e,0.0)
            hit=any(q is not o and q.layer==o.layer and dist(P,q,R=0.2)<=q_tol(q,o) for q in O)
            if not hit: dang.append((o.desc,e))
    return groups,dang
def q_tol(q,o): return TOL
import sys
for path,tag in ((B,'BEFORE'),(A,'AFTER')):
    b=board(path)
    for net in ('N$LD0G','N$LD0B','VCC3V3','GND','PWR_FB1'):
        g,dang=analyse(b,net)
        sizes=sorted((len(v) for v in g.values()),reverse=True)
        print(tag,net,'objects',sum(sizes),'islands',len(g),'sizes',sizes[:6],'dangling ends',len(dang))
        for x in dang[:5]: print('    dangling',x)
        if len(g)>1:
            for v in sorted(g.values(),key=len)[:-1][:4]: print('    small island:',[o.desc for o in v][:4])
