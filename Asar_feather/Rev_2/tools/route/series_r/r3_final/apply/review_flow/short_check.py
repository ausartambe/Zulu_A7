import json, math
F = json.load(open('../model_placed.json'))
pads = [p for p in F['pads'] if (p['ref']=='U3' and p['net'].startswith('SDRAM-D')) or p['ref'] in ['R%d'%n for n in range(119,135)] or p['ref']=='R83']
def inpad(p, x, y, m=0.0):
    return abs(x-p['x'])<=p['w']/2+m and abs(y-p['y'])<=p['h']/2+m
bad=[]
for p in pads:
    for t in F['tracks']:
        if t['layer']!='Top Layer': continue
        for (x,y) in ((t['x1'],t['y1']),(t['x2'],t['y2'])):
            if inpad(p,x,y) and t['net']!=p['net']: bad.append(('track',p['ref'],p['pad'],p['net'],t['net'],x,y))
    for v in F['vias']:
        if v['span'][0]=='Top Layer' and inpad(p,v['x'],v['y']) and v['net']!=p['net']: bad.append(('via',p['ref'],p['pad'],p['net'],v['net']))
print(len(bad)); print(bad[:10])
sd = [t for t in F['tracks'] if t['net'].startswith('SDRAM-D')]
print(len(sd), set((t['layer'],t['w']) for t in sd), sum(1 for v in F['vias'] if v['net'].startswith('SDRAM-D')))
# connectivity: each SDRAM-Dn net connects U3 ball to R pad 1 via tracks
import collections
for n in range(16):
    net='SDRAM-D%d'%n
    ps=[p for p in F['pads'] if p['net']==net]
    ts=[t for t in F['tracks'] if t['net']==net]
    # union find over endpoints
    nodes=[(p['x'],p['y']) for p in ps]
    par=list(range(len(ps)+2*len(ts)))
    def f(a):
        while par[a]!=a: par[a]=par[par[a]]; a=par[a]
        return a
    def u(a,b): par[f(a)]=f(b)
    pts=nodes+[(t['x1'],t['y1']) for t in ts]+[(t['x2'],t['y2']) for t in ts]
    for i,t in enumerate(ts): u(len(ps)+i, len(ps)+len(ts)+i)
    for i in range(len(pts)):
        for j in range(i+1,len(pts)):
            a,b=pts[i],pts[j]
            if i<len(ps) and j>=len(ps):
                if inpad(ps[i],b[0],b[1]): u(i,j)
            elif abs(a[0]-b[0])<1e-3 and abs(a[1]-b[1])<1e-3: u(i,j)
    print(net, [ (p['ref'],p['pad']) for p in ps], 'connected' if len(set(f(i) for i in range(len(ps))))==1 else 'OPEN')
