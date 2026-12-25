import math, struct
from regions import *
STACK=[1,4,2,3,5,32]; LNAME={1:'Top',4:'L2-GND',2:'L3-SIG',3:'L4-SIG',5:'L5-VCC3V3',32:'Bottom'}
def ps(px,py,x1,y1,x2,y2):
    vx,vy=x2-x1,y2-y1; L=vx*vx+vy*vy
    t=0 if L==0 else max(0,min(1,((px-x1)*vx+(py-y1)*vy)/L))
    return math.hypot(px-x1-t*vx,py-y1-t*vy)
def _ccw(a,b,c): return (c[1]-a[1])*(b[0]-a[0])-(b[1]-a[1])*(c[0]-a[0])
def segx(a,b,c,d):
    d1=_ccw(c,d,a); d2=_ccw(c,d,b); d3=_ccw(a,b,c); d4=_ccw(a,b,d)
    return ((d1>0)!=(d2>0)) and ((d3>0)!=(d4>0)) and d1*d2<0 and d3*d4<0
def ss(a,b,c,d):
    if segx(a,b,c,d): return 0.0
    return min(ps(*a,*c,*d),ps(*b,*c,*d),ps(*c,*a,*b),ps(*d,*a,*b))
def pip(pt,rings):
    x,y=pt; ins=False
    for ring in rings:
        n=len(ring)
        for i in range(n):
            x1,y1=ring[i]; x2,y2=ring[(i+1)%n]
            if (y1>y)!=(y2>y) and x < x1+(y-y1)*(x2-x1)/(y2-y1): ins=not ins
    return ins
class Cap:
    def __init__(s,x1,y1,x2,y2,r,**kw):
        s.a=(x1,y1); s.b=(x2,y2); s.r=r; s.__dict__.update(kw)
        s.bb=(min(x1,x2)-r,min(y1,y2)-r,max(x1,x2)+r,max(y1,y2)+r)
    def edges(s): return [(s.a,s.b)]
    def pts(s): return [s.a,s.b]
class Poly:
    def __init__(s,rings,r=0.0,**kw):
        s.rings=rings; s.r=r; s.__dict__.update(kw)
        xs=[p[0] for g in rings for p in g]; ys=[p[1] for g in rings for p in g]
        s.bb=(min(xs)-r,min(ys)-r,max(xs)+r,max(ys)+r)
        s._e=[(g[i],g[(i+1)%len(g)]) for g in rings for i in range(len(g))]
        s.grid=None
    def edges(s,bb=None):
        if bb is None or s.grid is None: return s._e
        G=s.grid; c=s.cell; out=set()
        for i in range(int(math.floor(bb[0]/c)),int(math.floor(bb[2]/c))+1):
            for j in range(int(math.floor(bb[1]/c)),int(math.floor(bb[3]/c))+1):
                out.update(G.get((i,j),()))
        return [s._e[k] for k in out]
    def index(s,cell=0.5):
        s.cell=cell; G={}
        for k,(p,q) in enumerate(s._e):
            for i in range(int(math.floor(min(p[0],q[0])/cell)),int(math.floor(max(p[0],q[0])/cell))+1):
                for j in range(int(math.floor(min(p[1],q[1])/cell)),int(math.floor(max(p[1],q[1])/cell))+1):
                    G.setdefault((i,j),[]).append(k)
        s.grid=G; return s
    def pts(s): return s.rings[0]
def dist(A,B,R=3.0):
    """copper-to-copper distance (negative/0 = touching or overlapping); capped at R when far."""
    if isinstance(A,Poly) and not isinstance(B,Poly): A,B=B,A
    if isinstance(A,Cap) and isinstance(B,Cap):
        return ss(A.a,A.b,B.a,B.b)-A.r-B.r
    if isinstance(A,Cap):
        if pip(A.a,B.rings): return -1.0
        bb=(A.bb[0]-R,A.bb[1]-R,A.bb[2]+R,A.bb[3]+R)
        E=B.edges(bb)
        if not E: return R
        return min(ss(A.a,A.b,p,q) for p,q in E)-A.r-B.r
    for p in A.pts():
        if pip(p,B.rings): return -1.0
    for p in B.pts():
        if pip(p,A.rings): return -1.0
    bb=(A.bb[0]-R,A.bb[1]-R,A.bb[2]+R,A.bb[3]+R)
    E=B.edges(bb)
    if not E: return R
    return min(ss(p,q,c,d) for p,q in A.edges() for c,d in E)-A.r-B.r
def rect(cx,cy,w,h,rot,grow=0.0):
    w=w/2+grow; h=h/2+grow; c=math.cos(math.radians(rot)); s=math.sin(math.radians(rot))
    return [(cx+x*c-y*s, cy+x*s+y*c) for x,y in ((-w,-h),(w,-h),(w,h),(-w,h))]
def pad_shape(cx,cy,w,h,shape,rot,grow=0.0,**kw):
    if shape==1:  # round / obround
        r=min(w,h)/2; L=(max(w,h)-min(w,h))/2
        ang=rot if w>=h else rot+90
        dx=L*math.cos(math.radians(ang)); dy=L*math.sin(math.radians(ang))
        return Cap(cx-dx,cy-dy,cx+dx,cy+dy,r+grow,**kw)
    return Poly([rect(cx,cy,w,h,rot,grow)],**kw)

def board(path):
    d=load(path); N=netnames(d); C=comps(d)
    objs=[]  # (layer, shape) with attrs net, kind, desc
    for r in records(d,'Tracks6/Data'):
        s=r[1][0]; L=s[0]
        if L not in STACK: continue
        net=struct.unpack_from('<H',s,3)[0]; poly=struct.unpack_from('<H',s,5)[0]; comp=struct.unpack_from('<H',s,7)[0]
        x1,y1,x2,y2,w=[v*U for v in struct.unpack_from('<5i',s,13)]
        objs.append(Cap(x1,y1,x2,y2,w/2,layer=L,net=N[net] if net<len(N) else '-',kind='track',poly=poly,comp=comp,desc='track %s (%.4f,%.4f)-(%.4f,%.4f) w%.4f'%(LNAME[L],x1,y1,x2,y2,w)))
    for r in records(d,'Arcs6/Data'):
        assert r[1][0][0] not in STACK
    for r in records(d,'Vias6/Data'):
        s=r[1][0]; net=struct.unpack_from('<H',s,3)[0]; x,y,dia,hole=[v*U for v in struct.unpack_from('<4i',s,13)]
        i0,i1=sorted((STACK.index(s[29]),STACK.index(s[30])))
        for L in STACK[i0:i1+1]:
            objs.append(Cap(x,y,x,y,dia/2,layer=L,net=N[net],kind='via',span=(STACK[i0],STACK[i1]),desc='via %s (%.4f,%.4f) d%.3f %s-%s'%(N[net],x,y,dia,LNAME[STACK[i0]],LNAME[STACK[i1]])))
    holes=[]; pads=[]
    for r in records(d,'Pads6/Data'):
        s=r[1][4]; name=r[1][0][1:].decode('latin1'); L0=s[0]
        net,_,comp=struct.unpack_from('<HHH',s,3)
        x,y,tx,ty,mx,my,bx,by,h=[v*U for v in struct.unpack_from('<9i',s,13)]
        rot=struct.unpack_from('<d',s,52)[0]; plated=s[60]
        ref=C[comp]['SOURCEDESIGNATOR'] if comp<len(C) else '?'
        mask=struct.unpack_from('<i',s,90)[0]*U
        info=dict(ref=ref,pad=name,net=N[net] if net<len(N) else '-',x=x,y=y,rot=rot,hole=h,plated=plated,L0=L0,mask=mask,
                  sizes={1:(tx,ty,s[49]),32:(bx,by,s[51]),'mid':(mx,my,s[50])})
        pads.append(info)
        if h>0 and not plated:
            holes.append((x,y,h/2,ref)); continue
        layers=STACK if L0==74 else [L0]
        for L in layers:
            w_,h_,sh=info['sizes'][L] if L in (1,32) else info['sizes']['mid']
            o=pad_shape(x,y,w_,h_,sh,rot,layer=L,net=info['net'],kind='pad',ref=ref,pad=name,desc='pad %s-%s %s %s'%(ref,name,info['net'],LNAME[L]))
            objs.append(o)
    pours=[]
    for r in records(d,'Regions6/Data'):
        s=r[1][0]; g=region(s,False)
        if g['layer'] in STACK:
            polys=split_ascii(d['Polygons6/Data']); P=kv(polys[g['poly']]); net=N[int(P['NET'])]
            o=Poly([g['outline']]+g['holes'],layer=g['layer'],net=net,kind='pour',desc='pour %s %s'%(LNAME[g['layer']],net)).index()
            pours.append(o); objs.append(o)
    return dict(objs=objs,holes=holes,pads=pads,pours=pours,d=d,N=N,C=C)
