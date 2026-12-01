import json, math, collections
M=json.load(open('model_now.json'))
B=json.load(open('../out/model_saved_6169774b.json'))
def kv(v): return (v['net'],round(v['x'],3),round(v['y'],3),tuple(v['span']))
base=collections.Counter(map(kv,B['vias']))
now=collections.Counter(map(kv,M['vias']))
new=set((now-base).elements()); gone=(base-now)
print('new vias',sum((now-base).values()),'removed',sum(gone.values()))
spans=collections.Counter(tuple(v['span']) for v in M['vias'] if kv(v) in new)
for s,c in spans.items(): print(' new span',s[0],'->',s[-1],c)
sizes=collections.Counter((v['size'],v['hole']) for v in M['vias'] if kv(v) in new); print(' sizes',sizes)
smd=[p for p in M['pads'] if p['drill']==0]
def hit(v,p):
    r=v['size']/2
    dx=max(abs(v['x']-p['x'])-p['w']/2,0); dy=max(abs(v['y']-p['y'])-p['h']/2,0)
    d=math.hypot(dx,dy)
    centre_in = abs(v['x']-p['x'])<=p['w']/2 and abs(v['y']-p['y'])<=p['h']/2
    return d<r-1e-6, centre_in, d
rows=[]
for v in M['vias']:
    outer=[l for l in (v['span'][0],v['span'][-1]) if l in ('Top Layer','Bottom Layer')]
    for p in smd:
        if p['layers'][0] not in outer: continue
        h,c,d=hit(v,p)
        if h: rows.append((kv(v) in new, v, p, c))
allc=collections.Counter((r[0]) for r in rows)
print('vias touching SMD pads (new?):',allc)
for isnew,v,p,c in rows:
    if isnew: print('NEW  %-10s via (%.3f,%.3f) %s-%s d%.2f  pad %s-%s %s %.2fx%.2f centre_in_pad=%s net_match=%s'%(v['net'],v['x'],v['y'],v['span'][0],v['span'][-1],v['size'],p['ref'],p['pad'],p['net'],p['w'],p['h'],c,v['net']==p['net']))
print('--- pre-existing vias in pads by ref prefix')
print(collections.Counter(p['ref'] for isn,v,p,c in rows if not isn))
