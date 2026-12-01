import json, math
M=json.load(open('model_now.json'))
EXP={'R130':0.025,'R133':0.025,'U1':0.0,'C3':0.02,'U2':0.035,'X3':0.04}
top=[p for p in M['pads'] if p['drill']==0 and p['layers']==['Top Layer']]
def gap(a,b):
    # rect-rect gap (bbox; R0201 pads are rect)
    dx=max(abs(a['x']-b['x'])-(a['w']+b['w'])/2,0); dy=max(abs(a['y']-b['y'])-(a['h']+b['h'])/2,0)
    return math.hypot(dx,dy),dx,dy
new=['R%d'%i for i in range(119,135)]
rows=[]
for a in top:
    if a['ref'] not in new: continue
    for b in top:
        if b is a or (b['ref']==a['ref'] and b['pad']==a['pad']): continue
        if b['ref'] in new and (b['ref'],b['pad'])<(a['ref'],a['pad']): continue
        g,dx,dy=gap(a,b)
        if g<0.3:
            ea=EXP.get(a['ref'],0.05); eb=EXP.get(b['ref'],0.05)
            # rounded corner openings: web = gap - ea - eb (approx for diagonal: opening corners square in Altium for rect pads)
            w=math.hypot(max(dx-ea-eb,0),max(dy-ea-eb,0)); w5=math.hypot(max(dx-0.1,0),max(dy-0.1,0)); rows.append((w,g,a['ref']+'-'+a['pad'],a['net'],b['ref']+'-'+b['pad'],b['net'],dx,dy,w5))
rows.sort()
for r in rows[:14]: print('web now %.3f  copper gap %.3f (dx %.3f dy %.3f)  %s[%s] vs %s[%s]   web if both 0.05: %.3f'%(r[0],r[1],r[6],r[7],r[2],r[3],r[4],r[5],r[8]))
