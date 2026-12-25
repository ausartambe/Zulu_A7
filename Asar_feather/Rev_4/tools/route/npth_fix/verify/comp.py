from common import *
b=load(B); a=load(A)
def kvdiff(x,y):
    X=kv(x); Y=kv(y)
    return {k:(X.get(k),Y.get(k)) for k in sorted(set(X)|set(Y)) if X.get(k)!=Y.get(k)}
rb=split_ascii(b['Components6/Data']); ra=split_ascii(a['Components6/Data'])
for i,(x,y) in enumerate(zip(rb,ra)):
    if x!=y: print('comp',i,kv(y).get('SOURCEDESIGNATOR'),kvdiff(x,y))
print('Board6', kvdiff(split_ascii(b['Board6/Data'])[0],split_ascii(a['Board6/Data'])[0]))
for st in ('ComponentBodies6/Data','ShapeBasedComponentBodies6/Data'):
    rb=records(b,st); ra=records(a,st)
    for i,(x,y) in enumerate(zip(rb,ra)):
        if x!=y:
            s=x[1][0]; t=y[1][0]
            comp=struct.unpack_from('<H',s,7)[0]
            dif=[j for j in range(min(len(s),len(t))) if s[j]!=t[j]]
            print(st,i,'comp',comp,'len',len(s),len(t),'diffbytes',len(dif),dif[:10])
            # find text portion diff
            ts=s.decode('latin1'); tt=t.decode('latin1')
            import difflib
            for op in difflib.SequenceMatcher(None,ts,tt,autojunk=False).get_opcodes():
                if op[0]!='equal': print('    ',op[0],repr(ts[op[1]-10:op[2]+5]),'->',repr(tt[op[3]-10:op[4]+5]))
