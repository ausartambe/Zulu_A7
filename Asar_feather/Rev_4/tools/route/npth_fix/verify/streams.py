import olefile, hashlib, sys
B='C:/Users/tambe/Documents/Electronics/Zulu_A7/Asar_feather/Rev_2/backups/asar_feather.PcbDoc.pre-npth-fix'
A='C:/Users/tambe/Documents/Electronics/Zulu_A7/Asar_feather/Rev_2/Asar_feather.PrjPcb/asar_feather.PcbDoc'
def load(p):
    o=olefile.OleFileIO(p); d={}
    for e in o.listdir(streams=True, storages=False):
        d['/'.join(e)]=o.openstream(e).read()
    return d
b=load(B); a=load(A)
for k in sorted(set(a)|set(b)):
    if k not in a: print('REMOVED',k,len(b[k])); continue
    if k not in b: print('ADDED',k,len(a[k])); continue
    if a[k]!=b[k]: print('CHANGED',k,len(b[k]),'->',len(a[k]))
print('streams before',len(b),'after',len(a))
