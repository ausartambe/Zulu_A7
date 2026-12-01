import olefile
p='C:/Users/tambe/Documents/Electronics/Zulu_A7/Asar_feather/Rev_2/Asar_feather.PrjPcb/asar_feather.PcbDoc'
f=olefile.OleFileIO(p)
d=f.openstream('Rules6/Data').read()
i=0
while i < len(d):
    n=int.from_bytes(d[i+2:i+6],'little'); s=d[i+6:i+6+n].decode('latin-1').rstrip('\0'); i+=6+n
    kv=dict(x.split('=',1) for x in s.strip('|').split('|') if '=' in x)
    if kv.get('NAME') in ('Width_SDRAM','Clearance_SDRAM_INNER','Clearance','Width'):
        print(kv.get('NAME'))
        for k,v in kv.items():
            if any(s in k for s in ('MIN','MAX','PREF','GAP','LAYER','CLEARANCE','WIDTH','GENERIC','OBJECT','SCOPE','PRIORITY','ENABLED')) and 'UNIQUE' not in k:
                print('   ',k,'=',v)
d2=f.openstream('Board6/Data').read().decode('latin-1')
import re
for m in re.finditer(r'LAYER(V7_)?(\d+)NAME=([^|]*)', d2):
    if m.group(3) in ('Top Layer','L2-GND','L3-SIG','L4-SIG','L5-VCC3V3','Bottom Layer'): print(m.group(0))
