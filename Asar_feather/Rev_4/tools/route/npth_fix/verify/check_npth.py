from geom import *
import sys
for path,tag in ((B,'BEFORE'),(A,'AFTER')):
    b=board(path)
    rows=[]
    for hx,hy,hr,ref in b['holes']:
        H=Cap(hx,hy,hx,hy,hr)
        for o in b['objs']:
            if o.bb[2]<hx-hr-3 or o.bb[0]>hx+hr+3 or o.bb[3]<hy-hr-3 or o.bb[1]>hy+hr+3:
                if o.kind!='pour': continue
            dd=dist(H,o,R=3.0)
            rows.append((dd,o.kind,(hx,hy),o.desc))
    print('==',tag)
    for kind,lim in (('track',0.25),('via',0.25),('pad',0.25),('pour',0.40)):
        rr=sorted(r for r in rows if r[1]==kind)
        bad=[r for r in rr if r[0]<lim-1e-6]
        print('  %-5s min %.4f (limit %.2f) under=%d  closest: %s @hole %s'%(kind,rr[0][0],lim,len(bad),rr[0][3],rr[0][2]))
        for r in bad[:8]: print('      UNDER %.4f %s hole %s'%(r[0],r[3],r[2]))
    if tag=='AFTER':
        for hx,hy,hr,ref in b['holes']:
            for p in b['pours']:
                H=Cap(hx,hy,hx,hy,hr)
                print('   hole (%.2f,%.2f) %s: centre in copper=%s, edge clearance %.4f'%(hx,hy,p.desc,pip((hx,hy),p.rings),dist(H,p)))
