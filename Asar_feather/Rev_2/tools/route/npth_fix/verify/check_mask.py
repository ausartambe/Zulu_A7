from geom import *
from rules import split_rules
RULEMASK={'R130':0.035,'R133':0.035,'C3':0.02,'U2':0.035,'U1':0.0,'X3':0.04}
def side_pads(b,side):
    out=[]
    for p in b['pads']:
        if p['hole']>0 and not p['plated']: continue
        if p['L0']==side or p['L0']==74:
            w,h,sh=p['sizes'][side]; out.append((p,w,h,sh))
    return out
def silk(d,layer):
    o=[]
    for r in records(d,'Tracks6/Data'):
        s=r[1][0]
        if s[0]!=layer: continue
        x1,y1,x2,y2,w=[v*U for v in struct.unpack_from('<5i',s,13)]
        o.append(Cap(x1,y1,x2,y2,w/2,desc='silk track (%.3f,%.3f)-(%.3f,%.3f)'%(x1,y1,x2,y2)))
    for r in records(d,'Arcs6/Data'):
        s=r[1][0]
        if s[0]!=layer: continue
        cx,cy,rad=[v*U for v in struct.unpack_from('<3i',s,13)]; sa,ea=struct.unpack_from('<dd',s,25); w=struct.unpack_from('<i',s,41)[0]*U
        if ea<sa: ea+=360
        n=max(2,int((ea-sa)/3)+1); pts=[(cx+rad*math.cos(math.radians(sa+(ea-sa)*i/(n-1))),cy+rad*math.sin(math.radians(sa+(ea-sa)*i/(n-1)))) for i in range(n)]
        for i in range(n-1): o.append(Cap(*pts[i],*pts[i+1],w/2,desc='silk arc c(%.3f,%.3f) r%.3f'%(cx,cy,rad)))
    return o
for path,tag in ((B,'BEFORE'),(A,'AFTER')):
    b=board(path); d=b['d']
    print('==',tag)
    for side,refs in ((1,('R80','R81')),(32,('C168',))):
        P=side_pads(b,side); S=silk(d,33 if side==1 else 34)
        def shp(p,w,h,sh,g): return pad_shape(p['x'],p['y'],w,h,sh,p['rot'],g)
        for p,w,h,sh in P:
            if p['ref'] not in refs: continue
            e=p['mask']; er=RULEMASK.get(p['ref'],0.05)
            cu=shp(p,w,h,sh,0); mo=shp(p,w,h,sh,e)
            best=[]
            for q,w2,h2,sh2 in P:
                if q is p: continue
                if math.hypot(q['x']-p['x'],q['y']-p['y'])>2.5: continue
                cu2=shp(q,w2,h2,sh2,0); mo2=shp(q,w2,h2,sh2,q['mask'])
                eq=RULEMASK.get(q['ref'],0.05)
                best.append((dist(mo,mo2),dist(cu,cu2),'%s-%s(%s, mask %.4f rule %.3f)'%(q['ref'],q['pad'],q['net'],q['mask'],eq)))
            best.sort()
            sl=sorted((dist(cu,s),dist(mo,s),s.desc) for s in S if abs(s.a[0]-p['x'])<4 and abs(s.a[1]-p['y'])<4)
            print(' %s-%s %s mask %.4f (rule %.3f) at (%.3f,%.3f)'%(p['ref'],p['pad'],p['net'],e,er,p['x'],p['y']))
            for m,c,n in best[:3]: print('     web %.4f  cu-gap %.4f  %s %s'%(m,c,n,'' if m>=0.1-1e-6 else '<0.10!'))
            for c,m,n in sl[:2]: print('     silk: pad-copper %.4f  mask-opening %.4f  %s'%(c,m,n))
