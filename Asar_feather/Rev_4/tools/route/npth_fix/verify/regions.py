from common import *
def region(s, shape):
    L=s[0]; net,poly,comp=struct.unpack_from('<HHH',s,3)
    holes=struct.unpack_from('<H',s,14)[0]
    i=18; n=struct.unpack_from('<I',s,i)[0]; i+=4; props=kv(s[i:i+n]); i+=n
    nv=struct.unpack_from('<I',s,i)[0]; i+=4
    outline=[]
    if shape:
        for k in range(nv+1):
            isr=s[i]; x,y,cx,cy,r=struct.unpack_from('<5i',s,i+1); sa,ea=struct.unpack_from('<dd',s,i+21); i+=37
            outline.append((x*U,y*U))
        hl=[]
        for h in range(holes):
            m=struct.unpack_from('<I',s,i)[0]; i+=4
            pts=[struct.unpack_from('<dd',s,i+16*k) for k in range(m)]; i+=16*m
            hl.append([(x*U,y*U) for x,y in pts])
    else:
        pts=[struct.unpack_from('<dd',s,i+16*k) for k in range(nv)]; i+=16*nv
        outline=[(x*U,y*U) for x,y in pts]
        hl=[]
        for h in range(holes):
            m=struct.unpack_from('<I',s,i)[0]; i+=4
            pts=[struct.unpack_from('<dd',s,i+16*k) for k in range(m)]; i+=16*m
            hl.append([(x*U,y*U) for x,y in pts])
    return dict(layer=L,net=net,poly=poly,comp=comp,props=props,outline=outline,holes=hl,end=i,len=len(s),f1=s[1],f2=s[2])
