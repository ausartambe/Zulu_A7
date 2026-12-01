import json, math, collections
import numpy as np
CL=0.0762; NECK=0.0762
def objs(M):
    o=[]
    for v in M['vias']:
        if 'L2-GND' in v['span'] and v['net']!='GND':
            thru=v['span'][0]=='Top Layer' and v['span'][-1]=='Bottom Layer'
            o.append((v['x'],v['y'],v['size']/2+(0.175 if thru else CL),v['net']))
    for p in M['pads']:
        if p['drill']>0 and p['net']!='GND': o.append((p['x'],p['y'],max(p['w'],p['h'])/2+0.175,p['net']))
    for t in M['tracks']:
        if t['layer']=='L2-GND' and t['net']!='GND':
            o.append(((t['x1']+t['x2'])/2,(t['y1']+t['y2'])/2,math.hypot(t['x2']-t['x1'],t['y2']-t['y1'])/2+t['w']/2+CL,t['net']))
    return o
def clusters(o):
    n=len(o); par=list(range(n))
    def f(i):
        while par[i]!=i: par[i]=par[par[i]]; i=par[i]
        return i
    A=np.array([[x,y,r] for x,y,r,_ in o])
    for i in range(n):
        d=np.hypot(A[:,0]-A[i,0],A[:,1]-A[i,1])-A[:,2]-A[i,2]
        for j in np.where(d<NECK)[0]:
            if j>i: par[f(i)]=f(j)
    cl=collections.defaultdict(list)
    for i in range(n): cl[f(i)].append(i)
    out=[]
    for k,idx in cl.items():
        xs=A[idx,0]; ys=A[idx,1]; rs=A[idx,2]
        ext=max((xs+rs).max()-(xs-rs).min(),(ys+rs).max()-(ys-rs).min())
        out.append((ext,len(idx),[o[i] for i in idx]))
    return sorted(out,key=lambda x:-x[0])
for f in ('../out/model_saved_6169774b.json','model_now.json'):
    M=json.load(open(f)); c=clusters(objs(M))
    print(f,'clusters >1.5 mm:',sum(1 for x in c if x[0]>1.5),' >2.5 mm:',sum(1 for x in c if x[0]>2.5))
    for ext,n,mem in c[:0]: pass
    # clusters in U3 region
    for ext,n,mem in c:
        xs=[m[0] for m in mem]; ys=[m[1] for m in mem]
        if ext>1.2 and 28<np.mean(xs)<40 and 4<np.mean(ys)<19:
            print('  U3-area cluster ext %.2f mm, %d objs, x %.2f-%.2f y %.2f-%.2f nets %s'%(ext,n,min(xs),max(xs),min(ys),max(ys),sorted(set(m[3] for m in mem))[:12]))
