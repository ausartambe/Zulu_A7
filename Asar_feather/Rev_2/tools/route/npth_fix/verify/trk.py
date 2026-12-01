from recs import *
b=load(B); a=load(A)
U=2.54e-6*1e-0  # 1 unit = 1e-4 mil = 2.54e-6 mm
def nets(d):
    return [r for r in split_ascii(d['Nets6/Data'])]
import re
def netnames(d):
    out=[]
    for r in split_ascii(d['Nets6/Data']):
        m=re.search(rb'\|NAME=([^|]*)',r); out.append(m.group(1).decode('latin1'))
    return out
NB=netnames(b); NA=netnames(a); print('nets same', NB==NA, len(NA))
def trk(r,N):
    s=r[1][0]
    L=s[0]; f1=s[1]; f2=s[2]; net,poly,comp=struct.unpack_from('<HHH',s,3)
    x1,y1,x2,y2,w=struct.unpack_from('<iiiii',s,13); sp=struct.unpack_from('<H',s,33)[0]
    return 'L%d f%02x/%02x net=%s poly=%d comp=%d (%.4f,%.4f)-(%.4f,%.4f) w=%.4f sub=%d len=%d'%(L,f1,f2,N[net] if net<len(N) else net,poly,comp,x1*U,y1*U,x2*U,y2*U,w*U,sp,len(s))
rb=records(b,'Tracks6/Data'); ra=records(a,'Tracks6/Data')
cb=collections.Counter(rb); ca=collections.Counter(ra)
print('REMOVED'); [print(' ',trk(r,NB)) for r in (cb-ca)]
print('ADDED'); [print(' ',trk(r,NA)) for r in (ca-cb)]
# index positions
pass
