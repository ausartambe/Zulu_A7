# Read-only: dump Rules6 text records of a PcbDoc (own parser, length-prefixed records)
import sys, struct, olefile
sys.dont_write_bytecode = True
f = olefile.OleFileIO(sys.argv[1])
d = f.openstream('Rules6/Data').read()
f.close()
i = 0
recs = []
while i + 6 <= len(d):
    # Rules6: uint16 type? then uint32 len then text
    t = struct.unpack('<H', d[i:i+2])[0]
    ln = struct.unpack('<I', d[i+2:i+6])[0]
    txt = d[i+6:i+6+ln].decode('latin-1').rstrip('\x00')
    i += 6 + ln
    kv = {}
    for it in txt.strip('|').split('|'):
        if '=' in it:
            k, v = it.split('=', 1); kv[k] = v
    recs.append(kv)
print('records', len(recs), 'bytes left', len(d) - i)
want = sys.argv[2:] or None
for kv in recs:
    if want and kv.get('RULEKIND') not in want:
        continue
    keys = ['NAME','RULEKIND','ENABLED','PRIORITY','SCOPE1EXPRESSION','SCOPE2EXPRESSION','NETSCOPE','LAYERKIND','GAP','GENERICCLEARANCE','OBJECTCLEARANCES','HOLEWIDTH','WIDTH','MINHOLEWIDTH','MAXHOLEWIDTH','MINWIDTH','MAXWIDTH','EXPANSION','ALLOWSTACKEDMICROVIAS','CONNECTSTYLE','ALLOWVIAS','MINIMUM','MAXIMUM','VIASTYLE']
    print({k: kv[k] for k in keys if k in kv})
