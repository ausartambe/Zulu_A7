import olefile, sys
p='C:/Users/tambe/Documents/Electronics/Zulu_A7/Asar_feather/Rev_2/Asar_feather.PrjPcb/asar_feather.PcbDoc'
f=olefile.OleFileIO(p)
d=f.openstream('Rules6/Data').read()
# records: 2-byte kind + 4-byte len + text
i=0; out=[]
while i < len(d):
    k=int.from_bytes(d[i:i+2],'little'); n=int.from_bytes(d[i+2:i+6],'little')
    s=d[i+6:i+6+n].decode('latin-1').rstrip('\0'); i+=6+n
    kv=dict(x.split('=',1) for x in s.strip('|').split('|') if '=' in x)
    out.append(kv)
for kv in out:
    print(kv.get('NAME'), kv.get('RULEKIND'), 'EN='+kv.get('ENABLED',''), 'PRI='+kv.get('PRIORITY',''), 'S1='+kv.get('SCOPE1EXPRESSION',''), 'S2='+kv.get('SCOPE2EXPRESSION',''))
