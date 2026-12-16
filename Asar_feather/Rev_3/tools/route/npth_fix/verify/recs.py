import olefile, struct, collections
B='C:/Users/tambe/Documents/Electronics/Zulu_A7/Asar_feather/Rev_2/backups/asar_feather.PcbDoc.pre-npth-fix'
A='C:/Users/tambe/Documents/Electronics/Zulu_A7/Asar_feather/Rev_2/Asar_feather.PrjPcb/asar_feather.PcbDoc'
def load(p):
    o=olefile.OleFileIO(p); d={}
    for e in o.listdir(streams=True, storages=False):
        d['/'.join(e)]=o.openstream(e).read()
    return d
NSUB={'Pads6':6,'Texts6':2}
BIN={'Tracks6','Vias6','Arcs6','Fills6','Texts6','Regions6','ShapeBasedRegions6','ComponentBodies6','ShapeBasedComponentBodies6','Pads6'}
def split_bin(s, nsub):
    i=0; out=[]
    while i<len(s):
        t=s[i]; i+=1; subs=[]
        for k in range(nsub):
            n=struct.unpack_from('<I',s,i)[0]; i+=4; subs.append(s[i:i+n]); i+=n
        out.append((t,tuple(subs)))
    assert i==len(s)
    return out
def split_ascii(s):
    i=0; out=[]
    while i<len(s):
        n=struct.unpack_from('<I',s,i)[0]; i+=4
        out.append(s[i:i+n]); i+=n
    assert i==len(s)
    return out
def records(d,k):
    top=k.split('/')[0]
    if top in BIN: return split_bin(d[k],NSUB.get(top,1))
    return split_ascii(d[k])
if __name__=='__main__':
    b=load(B); a=load(A)
    for k in sorted(set(a)):
        if a[k]==b.get(k): continue
        try:
            rb=records(b,k); ra=records(a,k)
        except Exception as e:
            print(k,'unparsed',e); continue
        cb=collections.Counter(rb); ca=collections.Counter(ra)
        print('%-40s recs %d->%d  removed %d added %d'%(k,len(rb),len(ra),sum((cb-ca).values()),sum((ca-cb).values())))
