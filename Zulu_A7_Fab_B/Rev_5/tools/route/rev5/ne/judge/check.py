"""check.py -- adversarial judge, own code only (readpcb.py + plain geometry; nothing from the harness).
usage: check.py <Rev 4 PcbDoc copy> <sister PcbDoc copy> <spec.json> <plan.json>      (copies: $NE_SCRATCH/harness/rev4.PcbDoc, sister_rev3.PcbDoc)
NE study version (2026-12-16): the two TCK tracks are added to the native copper, X5 sits where the spec says, parts may turn by 90.
Base objects come from the native PcbDoc; J1 / R26 / R93 / R94 / X5 / R137 / R138 / C169 pads are placed here from native pads."""
import sys,json,math,collections,os
sys.dont_write_bytecode=True
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
BASE=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'base.json')
SITES={'NE_E_0.40':(65.80,21.60,90),'NE_E_0.30':(65.90,21.60,90),'NE_N_0.40':(64.78,22.62,180)}
TCK=[(9.600,20.875,9.005,20.875),(9.005,20.875,8.880,21.000)]
from readpcb import load
W,HH=68.58,25.40
LN={1:'Top Layer',2:'L3-SIG',3:'L4-SIG',4:'L2-GND',5:'L5-VCC3V3',32:'Bottom Layer',74:'all'}
ST=['Top Layer','L2-GND','L3-SIG','L4-SIG','L5-VCC3V3','Bottom Layer']
def span(a,b): i,j=sorted((ST.index(a),ST.index(b))); return frozenset(ST[i:j+1])
def pd(x,y,t):
    dx,dy=t[2]-t[0],t[3]-t[1];n=dx*dx+dy*dy
    u=0 if n<1e-18 else max(0,min(1,((x-t[0])*dx+(y-t[1])*dy)/n))
    return math.hypot(x-t[0]-u*dx,y-t[1]-u*dy)
def cr(a,b,c): return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def sd(p,q):
    a,b,c,d=p[:2],p[2:],q[:2],q[2:]
    if cr(a,b,c)*cr(a,b,d)<0 and cr(c,d,a)*cr(c,d,b)<0: return 0.
    return min(pd(*a,q),pd(*b,q),pd(*c,p),pd(*d,p))
class O:
    """kind p/t/v; polygon pts or segment swept by r"""
    def __init__(s,k,net,lay,pts,r,hole=0,ref='',pad='',new=0,xy=None,info=''):
        s.k,s.net,s.lay,s.pts,s.r,s.hole,s.ref,s.pad,s.new,s.xy,s.info=k,net,frozenset(lay),pts,r,hole,ref,pad,new,xy,info
        xs=[p[0] for p in pts];ys=[p[1] for p in pts];s.bb=(min(xs)-r,min(ys)-r,max(xs)+r,max(ys)+r)
        s.seg=[(*pts[0],*pts[1])] if len(pts)==2 else [(*pts[i],*pts[(i+1)%len(pts)]) for i in range(len(pts))]
    def inside(s,x,y):
        if len(s.pts)<3: return False
        g=[cr(s.pts[i],s.pts[(i+1)%len(s.pts)],(x,y)) for i in range(len(s.pts))]
        return all(q>=-1e-9 for q in g) or all(q<=1e-9 for q in g)
    def __str__(s): return '%s %s%s [%s] %s'%({'p':'pad','t':'trk','v':'via'}[s.k],s.net,(' '+s.ref+'-'+s.pad) if s.ref else '','/'.join(sorted(s.lay)) if s.k!='p' else '',s.info)
def dist(a,b):
    if a.inside(*b.pts[0]) or b.inside(*a.pts[0]): return -1.
    return min(sd(p,q) for p in a.seg for q in b.seg)-a.r-b.r
def far(a,b,m): return a.bb[0]-b.bb[2]>m or b.bb[0]-a.bb[2]>m or a.bb[1]-b.bb[3]>m or b.bb[1]-a.bb[3]>m
def padobj(ref,name,net,lay,x,y,sx,sy,hole,rot,new=0,octo=False):
    c,s=math.cos(math.radians(rot)),math.sin(math.radians(rot))
    a,b=sx/2,sy/2
    pts=[(-a,-b),(a,-b),(a,b),(-a,b)]
    if octo:
        k=min(sx,sy)/4;pts=[(-a+k,-b),(a-k,-b),(a,-b+k),(a,b-k),(a-k,b),(-a+k,b),(-a,b-k),(-a,-b+k)]
    pts=[(x+c*p-s*q,y+s*p+c*q) for p,q in pts]
    return O('p',net,ST if lay==74 else [LN[lay]],pts,0,hole,ref,name,new,(x,y),'(%.3f,%.3f)'%(x,y))
def trk(net,lay,x1,y1,x2,y2,w,new=0): return O('t',net,[lay],[(x1,y1),(x2,y2)],w/2,new=new,info='%s w%.3f (%.3f,%.3f)-(%.3f,%.3f)'%(lay,w,x1,y1,x2,y2))
def via(net,x,y,d,h,a,b,new=0): return O('v',net,span(a,b),[(x,y),(x,y)],d/2,h,new=new,xy=(x,y),info='(%.3f,%.3f) %.2f/%.2f'%(x,y,d,h))
def board(path):
    R=load(path);b=R['board'];org=(float(b.get('ORIGINX','0mil')[:-3])*.0254,float(b.get('ORIGINY','0mil')[:-3])*.0254)
    refs=[c.get('SOURCEDESIGNATOR') for c in R['comps']]
    R['org']=org;R['refs']=refs;return R
def build(pcb,sis,spec,plan):
    R=board(pcb);P=[];loc={}
    ox=min(t[2] for t in R['tracks']) ;M=json.load(open(BASE))
    # native -> board frame offset from pad U1-A1
    nat={(R['refs'][p[3]],p[0]):p for p in R['pads'] if p[3]!=65535}
    q=next(p for p in M['pads'] if p['ref']=='R136' and p['pad']=='2');n=nat[('R136','2')];dx,dy=n[4]-q['x'],n[5]-q['y']
    drop=set(spec.get('drop_nets',[]));pm=dict(spec.get('pin_map',{}))
    cm={c.get('SOURCEDESIGNATOR'):c for c in R['comps']}
    cxy=lambda c:(float(c['X'][:-3])*.0254-dx,float(c['Y'][:-3])*.0254-dy,float(c['ROTATION']))
    pat={r:c['PATTERN'] for r,c in cm.items()}
    out=[]
    for p in R['pads']:
        ref=R['refs'][p[3]] if p[3]!=65535 else '';x,y,net,new=p[4]-dx,p[5]-dy,p[1],0;rot=p[9]
        if net in drop: net=''
        if ref=='U1' and p[0] in pm: net=pm[p[0]]
        if ref=='J1': y+=spec.get('j1_d',0);new=1
        if ref in spec.get('parts',{}):
            s=spec['parts'][ref];cx,cy,cr0=cxy(cm[ref]);k=((s.get('rot',cr0)-cr0)%360)/90;assert abs(k-round(k))<1e-6,(ref,cr0)
            ux,uy=x-cx,y-cy
            for _ in range(int(round(k))%4): ux,uy=-uy,ux
            x,y=s.get('x',cx)+ux,s.get('y',cy)+uy;rot=(rot+90*round(k))%360;new=1
        out.append(padobj(ref,p[0],net,p[2],x,y,p[6],p[7],p[8],rot,new,octo=(ref=='J1' and p[0]!='1')))
    sx=board(sis);sc={c.get('SOURCEDESIGNATOR'):c for c in sx['comps']}['X5']
    sxx,syy,srot=float(sc['X'][:-3])*.0254,float(sc['Y'][:-3])*.0254,float(sc['ROTATION'])
    xn={'1':'GND','2':'VCC3V3','3':'I2C-SDA','4':'I2C-SCL','MP1':'GND','MP2':'GND'};xn.update(spec.get('x5_nets',{}))
    assert srot==90
    if spec.get('x5'):
        X=spec['x5'];X=SITES[X] if isinstance(X,str) else (X['x'],X['y'],X.get('rot',90));k=int(round(((X[2]-90)%360)/90))
        for p in sx['pads']:
            if p[3]!=65535 and sx['refs'][p[3]]=='X5':
                ux,uy=p[4]-sxx,p[5]-syy
                for _ in range(k): ux,uy=-uy,ux
                print('   sister X5-%-3s net %-10s -> here %-10s at (%.3f,%.3f)'%(p[0],p[1],xn[p[0]],X[0]+ux,X[1]+uy))
                out.append(padobj('X5',p[0],xn[p[0]],1,X[0]+ux,X[1]+uy,p[6],p[7],0,(p[9]+90*k)%360,1))
    for q in spec.get('new_parts',[]):
        src=next(r for r in sorted(pat) if r[0]==q['ref'][0] and pat[r]==q['pattern'] and cm[r]['LAYER']==q.get('layer','BOTTOM').upper() and float(cm[r]['ROTATION'])%180==q['rot']%180)
        fl=1 if abs((float(cm[src]['ROTATION'])-q['rot'])%360)<1e-6 else -1
        cx,cy,_=cxy(cm[src])
        for p in R['pads']:
            if p[3]!=65535 and R['refs'][p[3]]==src:
                out.append(padobj(q['ref'],p[0],q['nets'][p[0]],p[2],q['x']+fl*(p[4]-dx-cx),q['y']+fl*(p[5]-dy-cy),p[6],p[7],0,p[9],1))
    sp=lambda v:v.get('span') and (v['span'][0],v['span'][-1]) or (v['from'],v['to'])
    rt=[[t['net'],t['layer'],(t['x1'],t['y1'],t['x2'],t['y2']),0] for t in plan['remove']]
    rv=[[v['net'],span(*sp(v)),(v['x'],v['y']),0] for v in plan['remove_vias']]
    near=lambda p,q:all(abs(i-j)<.0015 for i,j in zip(p,q))
    for t in R['tracks']:
        if t[1] not in LN or not t[0]: continue
        a=(t[2]-dx,t[3]-dy);b=(t[4]-dx,t[5]-dy)
        m=[r for r in rt if not r[3] and r[0]==t[0] and r[1]==LN[t[1]] and (near(r[2],a+b) or near(r[2],b+a))]
        if m: m[0][3]=1;continue
        out.append(trk(t[0],LN[t[1]],*a,*b,t[6]))
    for a in TCK:
        m=[r for r in rt if not r[3] and r[0]=='TCK' and r[1]=='L3-SIG' and (near(r[2],a) or near(r[2],a[2:]+a[:2]))]
        if m: m[0][3]=1
        else: out.append(trk('TCK','L3-SIG',*a,.0762))
    for v in R['vias']:
        x,y=v[1]-dx,v[2]-dy;s0=span(LN[v[5]],LN[v[6]])
        m=[r for r in rv if not r[3] and r[0]==v[0] and r[1]==s0 and near(r[2],(x,y))]
        if m: m[0][3]=1;continue
        out.append(via(v[0],x,y,v[3],v[4],LN[v[5]],LN[v[6]]))
    print('   unmatched removals:',[r for r in rt+rv if not r[3]])
    for t in plan['tracks']: out.append(trk(t['net'],t['layer'],t['x1'],t['y1'],t['x2'],t['y2'],t['w'],1))
    for v in plan['vias']: out.append(via(v['net'],v['x'],v['y'],v['size'],v['hole'],*sp(v),1))
    return out
def main():
    spec,plan=json.load(open(sys.argv[3])),json.load(open(sys.argv[4]))
    A=build(sys.argv[1],sys.argv[2],spec,plan)
    N=[o for o in A if o.new]
    print('objects',len(A),'new/moved',len(N))
    # 1 clearance, through-in-pad, holes
    rows=[];hol=[];vip=[]
    for i,a in enumerate(N):
        for b in A:
            if a is b or (b.new and id(b)<id(a)) or far(a,b,.5): continue
            if a.k=='p'==b.k and a.ref==b.ref: continue
            com=a.lay&b.lay
            if com and (a.net!=b.net or not a.net):
                d=dist(a,b)
                if d<.1005: rows.append((round(d,4),str(a),str(b)))
            if a.hole and b.hole and a.xy!=b.xy and com:
                hol.append((round(math.dist(a.xy,b.xy)-a.hole/2-b.hole/2,4),a.info,a.net,b.info,b.net))
            for v,p in ((a,b),(b,a)):
                if v.k=='v' and p.k=='p' and not p.hole and com and dist(v,p)<-1e-6: vip.append((str(v),p.ref+'-'+p.pad))
    rows.sort();hol.sort();print('CLEAR <0.1005:',len(rows),'min',rows[0] if rows else None)
    for r in rows: print('   ',r) if r[0]<.0965 else None
    print('HOLES min',hol[:2]);print('VIA IN PAD',vip)
    e=sorted((round(min(o.bb[0],o.bb[1],W-o.bb[2],HH-o.bb[3]),4),str(o)) for o in N);print('EDGE',e[:3])
    print('widths',collections.Counter(round(2*o.r,4) for o in N if o.k=='t'))
    # 2 connectivity of every net with changed copper, islands by contact
    nets={o.net for o in N if o.net}|{t['net'] for t in plan['remove']}
    for net in sorted(nets):
        I=[o for o in A if o.net==net];par=list(range(len(I)))
        def f(x):
            while par[x]!=x: par[x]=par[par[x]];x=par[x]
            return x
        pl={'GND':'L2-GND','VCC3V3':'L5-VCC3V3'}.get(net)
        adj=collections.defaultdict(list)
        for i,a in enumerate(I):
            for j in range(i+1,len(I)):
                b=I[j];com=a.lay&b.lay
                if not com: continue
                if (pl and pl in com) or (not far(a,b,0) and dist(a,b)<1e-6):
                    par[f(i)]=f(j);adj[i].append(j);adj[j].append(i)
        isl=collections.defaultdict(set)
        for i,o in enumerate(I): isl[f(i)].add(o.ref+'-'+o.pad if o.k=='p' else '')
        isl=[sorted(x-{''}) for x in isl.values()]
        # stubs: track end whose centre is not on another same-net object; via with one-layer contact
        st=[]
        for i,o in enumerate(I):
            if not o.new and net in('GND','VCC3V3'): continue
            if o.k=='t':
                for pt in o.pts:
                    if not any((I[j].inside(*pt) if I[j].k=='p' else pd(*pt,I[j].seg[0])<=max(I[j].r,.01)) for j in adj[i]): st.append(('END',o.info,pt))
            if o.k=='v':
                ls={l for j in adj[i] for l in (I[j].lay&o.lay)}
                if pl and pl in o.lay: ls.add(pl)
                touched=[l for l in ls if any(I[j].k!='v' and l in I[j].lay for j in adj[i]) or any(I[j].k=='v' and I[j].xy and math.dist(I[j].xy,o.xy)<.15 and I[j].lay!=o.lay for j in adj[i]) or l==pl]
                if len(touched)<2: st.append(('VIA',o.info,sorted(ls)))
        big=[x if len(x)<14 else '%d pads'%len(x) for x in isl]
        print('  NET %-13s islands %d %s%s'%(net,len(isl),big,' STUBS %s'%st if st else ''))
    # 3 J1 + X5
    for o in A:
        if o.ref in('X5','R137','R138','C169','R26','R93','R94') or (o.ref=='U1' and o.net in('I2C-SDA','I2C-SCL','BTN')): print('   %s-%s %s %s'%(o.ref,o.pad,o.net,o.info))
    print('   J1',[(o.pad,o.net,round(o.xy[0],2),round(o.xy[1],2)) for o in A if o.ref=='J1'])
    j=[o for o in A if o.ref=='J1']
    for L in('Bottom Layer','Top Layer'):
        g=sorted((round(dist(a,b),3),a.pad,b.ref+'-'+b.pad) for a in j for b in A if b.k=='p' and not b.hole and L in b.lay and not far(a,b,3));print('   hand gap',L,g[:3])
        g=sorted((round(dist(a,b),3),a.pad,str(b)) for a in j for b in A if b.k!='p' and L in b.lay and b.net!=a.net and not far(a,b,1));print('   copper to J1 land',L,g[:2])
if __name__=="__main__": main()
