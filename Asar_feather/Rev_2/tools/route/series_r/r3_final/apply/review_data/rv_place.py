import json, re, os
R='C:/Users/tambe/Documents/Electronics/Zulu_A7/Asar_feather/Rev_2/tools/'
F=R+'route/series_r/r3_final/'
parts=json.load(open(F+'parts.json'))
aa=json.load(open(F+'altium_apply.json'))
mp=json.load(open(F+'model_placed.json'))
mpa=json.load(open(F+'model_parts.json'))
cf=json.load(open(F+'comps_final.json'))
pas=open(R+'AsarSeriesRPlace.pas').read()
rows=re.findall(r"Rf\[(\d+)\] := '(\w+)'; Ro\[\d+\] := (\d+); AX\[\d+\] := ([\d.]+); AY\[\d+\] := ([\d.]+); BX\[\d+\] := ([\d.]+); BY\[\d+\] := ([\d.]+); N1\[\d+\] := '([\w-]+)'; N2\[\d+\] := '(\w+)'; Ball\[\d+\] := '(\w+)';",pas)
print('pas rows',len(rows))
P={p['ref']:p for p in parts}
A={p['ref']:p for p in aa['parts']}
pads={}
for p in mp['pads']: pads[(p['ref'],p['pad'])]=p
# eco ball rows
eco={}
for r in aa['eco_rows']:
    m=re.match(r'Change U3-(\w+) net (\w+) -> ([\w-]+)',r['row'])
    if m: eco[m.group(3)]=(m.group(1),m.group(2))
bad=0
for i,rf,ro,ax,ay,bx,by,n1,n2,ball in rows:
    ro,ax,ay,bx,by=float(ro),float(ax),float(ay),float(bx),float(by)
    p=P[rf]; a=A[rf]
    chk=[ro==p['rot']==a['rotation'], (ax,ay)==tuple(p['pad1'])==tuple(a['pad1']), (bx,by)==tuple(p['pad2'])==tuple(a['pad2']),
         n1==p['net1']==a['net_pad1'], n2==p['net2']==a['net_pad2']]
    q1=pads[(rf,'1')]; q2=pads[(rf,'2')]
    chk+= [abs(q1['x']-ax)<1e-6 and abs(q1['y']-ay)<1e-6 and q1['net']==n1, abs(q2['x']-bx)<1e-6 and abs(q2['y']-by)<1e-6 and q2['net']==n2]
    # rotation sense: pad1 at -x at rot0 -> rotate
    import math
    c=(p['cx'],p['cy']); th=math.radians(ro)
    p1=(c[0]-0.3*math.cos(th), c[1]-0.3*math.sin(th))
    chk.append(abs(p1[0]-ax)<1e-6 and abs(p1[1]-ay)<1e-6)
    # U3 ball in model_placed on SDRAM-Dn, and in model_parts (start) on Dn
    b=pads[('U3',ball)]; b0=[x for x in mpa['pads'] if x['ref']=='U3' and x['pad']==ball][0]
    chk+= [b['net']==n1, b0['net']==n2, eco.get(n1)==(ball,n2)]
    # comps_final
    c2=[x for x in cf['comps'] if x.get('ref',x.get('designator'))==rf]
    if not all(chk): bad+=1; print('BAD',rf,chk)
print('place bad',bad)
print('comps_final sample', [x for x in cf['comps'] if str(x).find("'R119'")>=0][:1])
# existing R0201s on start board: pad1 offset by rotation
from collections import defaultdict
pp=defaultdict(dict)
for x in mpa['pads']: pp[x['ref']][x['pad']]=(x['x'],x['y'])
comps0={x.get('ref'):x for x in cf['comps']}
for ref in ['R135','R136','R6','R84','R83']:
    print(ref, comps0.get(ref), pp.get(ref))
