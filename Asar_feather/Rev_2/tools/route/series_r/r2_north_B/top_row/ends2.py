"""judge ends.py (round-1 scratchpad judge) adapted to take paths:  python ends2.py model_placed.json plan.json
classifies every END of every plan track: on a centreline / via / pad (exact), inside other copper, edge-overlap only, or TRUE DANGLING"""
import json,sys,math,collections
sys.path.insert(0,'C:/Users/tambe/Documents/Electronics/Zulu_A7/Asar_feather/Rev_2/tools')
import route_conn as C
STACK=['Top Layer','L2-GND','L3-SIG','L4-SIG','L5-VCC3V3','Bottom Layer']
c=sys.argv[1]; M=json.load(open(sys.argv[1]))
P=json.load(open(sys.argv[2]))
newk={(t['net'],t['layer'],round(t['x1'],3),round(t['y1'],3),round(t['x2'],3),round(t['y2'],3)) for t in P['tracks']}
cat=collections.Counter(); ex=[]
for i,t in enumerate(M['tracks']):
    if (t['net'],t['layer'],round(t['x1'],3),round(t['y1'],3),round(t['x2'],3),round(t['y2'],3)) not in newk: continue
    for x,y in ((t['x1'],t['y1']),(t['x2'],t['y2'])):
        best=9; exact=False
        for j,u in enumerate(M['tracks']):
            if j==i or u['net']!=t['net'] or u['layer']!=t['layer']: continue
            d=C.seg_dist(u['x1'],u['y1'],u['x2'],u['y2'],x,y)
            if min(math.hypot(u['x1']-x,u['y1']-y),math.hypot(u['x2']-x,u['y2']-y))<1e-3 or d<1e-3: exact=True
            best=min(best,d-(u['w'])/2)
        for v in M['vias']:
            if v['net']==t['net'] and t['layer'] in v['span'] and math.hypot(v['x']-x,v['y']-y)<=v['size']/2+1e-3: exact=True
        for p in M['pads']:
            if p['net']==t['net'] and (t['layer'] in p['layers'] or p['drill']) and C.pad_point(p,x,y)<=1e-3: exact=True
        if exact: cat['on-centreline/via/pad']+=1
        elif best<=0: cat['inside other copper (offset joint)']+=1; ex.append((round(best,3),t['net'],t['layer'],x,y))
        elif best< t['w']/2: cat['overlap by edge only']+=1; ex.append((round(best,3),t['net'],t['layer'],x,y))
        else: cat['TRUE DANGLING']+=1; ex.append(('DANGLE',round(best,3),t['net'],t['layer'],x,y))
print(c,dict(cat))
for e in ex[:15]: print(' ',e)
# neck chord: end disc radius r=w/2 at distance d beyond the other copper edge
necks=[]
for e in ex:
    if e[0]=='DANGLE': print('DANGLE',e); continue
    b,net,lay,x,y=e
    t=[t for t in M['tracks'] if t['net']==net and t['layer']==lay and ((abs(t['x1']-x)<1e-6 and abs(t['y1']-y)<1e-6) or (abs(t['x2']-x)<1e-6 and abs(t['y2']-y)<1e-6))][0]
    r=t['w']/2
    if b>0: necks.append((round(2*math.sqrt(max(r*r-b*b,0)),3),net,lay,x,y,t['w']))
necks.sort(); print('narrowest necks',necks[:8])
