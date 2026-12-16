from geom import *
for path,tag in ((B,'BEFORE'),(A,'AFTER')):
    b=board(path)
    for P in b['pours']:
        rows=[]
        for o in b['objs']:
            if o is P or o.layer!=P.layer or o.net==P.net: continue
            rows.append((dist(o,P,R=1.0),o.desc))
        rows.sort()
        near=[r for r in rows if r[0]<1.0 and (8.5<float('nan') or True)]
        print(tag,P.desc,'other-net objs',len(rows),'min',['%.4f %s'%r for r in rows[:3]])
        loc=[r for r in rows if '(9.' in r[1] and r[0]<0.5]
        for r in loc[:4]: print('     near (9.x):','%.4f %s'%r)
