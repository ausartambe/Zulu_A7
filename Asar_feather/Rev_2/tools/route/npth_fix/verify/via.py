from recs import *
from trk import netnames, U
b=load(B); a=load(A); NB=netnames(b); NA=netnames(a)
def via(r,N):
    s=r[1][0]
    net=struct.unpack_from('<H',s,3)[0]; x,y,dia,hole=struct.unpack_from('<iiii',s,13); sl,el=s[29],s[30]
    return 'f%02x/%02x net=%s (%.4f,%.4f) dia=%.4f hole=%.4f L%d-L%d len=%d'%(s[1],s[2],N[net],x*U,y*U,dia*U,hole*U,sl,el,len(s))
rb=records(b,'Vias6/Data'); ra=records(a,'Vias6/Data')
cb=collections.Counter(rb); ca=collections.Counter(ra)
R=list(cb-ca); Ad=list(ca-cb)
print('REMOVED'); [print(' ',via(r,NB)) for r in R]
print('ADDED'); [print(' ',via(r,NA)) for r in Ad]
# byte-level compare removed vs added (pair by layers)
for r in R:
    s=r[1][0]
    for q in Ad:
        t=q[1][0]
        if t[29:31]==s[29:31]:
            print('L%d-L%d diff bytes'%(s[29],s[30]),[(j,s[j],t[j]) for j in range(len(s)) if s[j]!=t[j] and not 13<=j<21])
