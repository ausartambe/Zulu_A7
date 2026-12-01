import olefile
f=olefile.OleFileIO('board_copy.PcbDoc')
d=f.openstream('Rules6/Data').read()
i=0
while i < len(d):
    n=int.from_bytes(d[i+2:i+6],'little'); s=d[i+6:i+6+n].decode('latin-1').rstrip('\0'); i+=6+n
    kv=dict(x.split('=',1) for x in s.strip('|').split('|') if '=' in x)
    if kv.get('RULEKIND') in ('SolderMaskExpansion','MinimumSolderMaskSliver','PasteMaskExpansion','SilkToSolderMaskClearance'):
        print({k:v for k,v in kv.items() if k in ('NAME','RULEKIND','ENABLED','PRIORITY','SCOPE1EXPRESSION','EXPANSION','EXPANSIONBOTTOM','MINSOLDERMASKWIDTH','ISTENTINGTOP','ISTENTINGBOTTOM','USETOPEXPANSION','GAP','USEPASTE','MODE')})
