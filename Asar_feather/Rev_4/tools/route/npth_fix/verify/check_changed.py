from geom import *
import collections
b=board(A)
print('U1/U3 pad shapes (top):',collections.Counter((p['ref'],p['sizes'][1][2]) for p in b['pads'] if p['ref'] in ('U1','U3')))
def is_changed(o):
    if o.kind=='pad' and o.ref in ('R80','C168'): return True
    if o.kind=='track' and o.net=='N$LD0G' and o.layer==1 and o.desc in NEWT: return True
    if o.kind=='via' and abs(o.a[0]-48.05)<1e-4 and abs(o.a[1]-4.69)<1e-4: return True
    return False
NEWT=set()
for x1,y1,x2,y2 in [(46.85,4.025,47.75,4.025),(47.75,4.025,47.835,4.11),(47.835,4.11,48.45,4.11),(48.45,4.11,48.525,4.185),(48.525,4.185,48.525,4.75)]:
    pass
ch=[]
for o in b['objs']:
    if o.kind=='track' and o.net=='N$LD0G' and o.layer==1:
        for x1,y1,x2,y2 in [(46.85,4.025,47.75,4.025),(47.75,4.025,47.835,4.11),(47.835,4.11,48.45,4.11),(48.45,4.11,48.525,4.185),(48.525,4.185,48.525,4.75)]:
            if {(round(o.a[0],4),round(o.a[1],4)),(round(o.b[0],4),round(o.b[1],4))}=={(x1,y1),(x2,y2)}: ch.append(o)
    elif o.kind=='pad' and o.ref in ('R80','C168'): ch.append(o)
    elif o.kind=='via' and abs(o.a[0]-48.05)<1e-4 and abs(o.a[1]-4.69)<1e-4: ch.append(o)
print('changed objects:',len(ch))
worst=[]
for c in ch:
    rows=[]
    for o in b['objs']:
        if o is c or o.layer!=c.layer or o.net==c.net: continue
        if o.kind!='pour' and (o.bb[2]<c.bb[0]-1 or o.bb[0]>c.bb[2]+1 or o.bb[3]<c.bb[1]-1 or o.bb[1]>c.bb[3]+1): continue
        rows.append((dist(c,o,R=1.0),o.desc))
    rows.sort()
    m=rows[0] if rows else (9,'-')
    print('  %-62s min %.4f  vs %s %s'%(c.desc,m[0],m[1],'OK' if m[0]>=0.0762-1e-6 else 'FAIL'))
