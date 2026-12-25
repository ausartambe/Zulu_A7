from common import *
b=load(B); a=load(A); NB=netnames(b); CB=comps(b); CA=comps(a)
def pad(r,N,C):
    subs=r[1]; name=subs[0][1:].decode('latin1'); s=subs[4]
    L=s[0]; net,_,comp=struct.unpack_from('<HHH',s,3)
    x,y,tx,ty,mx,my,bx,by,h=struct.unpack_from('<9i',s,13)
    return '%s-%s L%d net=%s (%.4f,%.4f) top %.3fx%.3f hole %.3f shape %d plated %d'%(C[comp]['SOURCEDESIGNATOR'] if comp<len(C) else comp,name,L,N[net] if net<len(N) else net,x*U,y*U,tx*U,ty*U,h*U,s[49],s[60])
rb=records(b,'Pads6/Data'); ra=records(a,'Pads6/Data')
cb=collections.Counter(rb); ca=collections.Counter(ra)
R=list(cb-ca); Ad=list(ca-cb)
print('REMOVED'); [print(' ',pad(r,NB,CB)) for r in R]
print('ADDED'); [print(' ',pad(r,NB,CA)) for r in Ad]
for r in R:
    for q in Ad:
        if r[1][0]==q[1][0] and r[1][4][3:9]==q[1][4][3:9]:
            print('pair', [ (k,len(r[1][k])) for k in range(6) if r[1][k]!=q[1][k]], 'sub4 diff bytes', [j for j in range(len(r[1][4])) if r[1][4][j]!=q[1][4][j]])
# NPTH list
print('NPTH pads:')
for r in ra:
    s=r[1][4]; x,y=struct.unpack_from('<ii',s,13); h=struct.unpack_from('<i',s,45)[0]
    if h>0 and s[60]==0: print('  ',pad(r,NB,CA))
