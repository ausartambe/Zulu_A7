import json, math, collections
B=json.load(open('../out/model_saved_6169774b.json')); N=json.load(open('model_now.json'))
AN={'AIN15_N','AIN15_P','AIN16_N','AIN16_P','ANALOG-IO0','ANALOG-IO1','NODE_P0','NODE_P1','VCCADC','GNDADC'}
def segd(a,b,c,d):
    # min distance between segments ab, cd (sampled)
    best=1e9
    for i in range(21):
        u=i/20; px=a[0]+(b[0]-a[0])*u; py=a[1]+(b[1]-a[1])*u
        x1,y1=c; x2,y2=d; L2=(x2-x1)**2+(y2-y1)**2
        t=0 if L2==0 else max(0,min(1,((px-x1)*(x2-x1)+(py-y1)*(y2-y1))/L2))
        best=min(best,math.hypot(px-(x1+t*(x2-x1)),py-(y1+t*(y2-y1))))
    return best
def coupled(M, aggr_nets):
    out=collections.defaultdict(float); gmin={}
    T=M['tracks']
    vt=[t for t in T if t['net'] in AN]
    at=[t for t in T if t['net'] in aggr_nets]
    for v in vt:
        L=math.hypot(v['x2']-v['x1'],v['y2']-v['y1'])
        if L==0: continue
        n=max(2,int(L/0.02))
        for i in range(n):
            u=(i+0.5)/n; px=v['x1']+(v['x2']-v['x1'])*u; py=v['y1']+(v['y2']-v['y1'])*u
            best=None
            for a in at:
                if a['layer']!=v['layer']: continue
                x1,y1,x2,y2=a['x1'],a['y1'],a['x2'],a['y2']; L2=(x2-x1)**2+(y2-y1)**2
                t=0 if L2==0 else max(0,min(1,((px-x1)*(x2-x1)+(py-y1)*(y2-y1))/L2))
                g=math.hypot(px-(x1+t*(x2-x1)),py-(y1+t*(y2-y1)))-a['w']/2-v['w']/2
                if g<=0.25 and (best is None or g<best[0]): best=(g,a['net'])
            if best:
                k=(best[1],v['net'],v['layer']); out[k]+=L/n; gmin[k]=min(gmin.get(k,9),best[0])
    return out,gmin
touched=set(json.load(open('../../plan.json')).get('nets',[])) if False else None
# aggressors: every non-analog, non-plane net
nets=set(t['net'] for t in N['tracks'])-AN-{'GND','VCC3V3','VCC1V0','VCC1V8'}
ob,gb=coupled(B,nets); on,gn=coupled(N,nets)
keys=set(ob)|set(on)
rows=[]
for k in keys:
    if abs(ob.get(k,0)-on.get(k,0))>0.05: rows.append((on.get(k,0)-ob.get(k,0),k,ob.get(k,0),on.get(k,0),gb.get(k),gn.get(k)))
for r in sorted(rows,reverse=True): print('%-12s -> %-10s %-7s base %.2f mm (min %s) now %.2f mm (min %s)'%(r[1][0],r[1][1],r[1][2][:6],r[2],r[4] and round(r[4],3),r[3],r[5] and round(r[5],3)))
