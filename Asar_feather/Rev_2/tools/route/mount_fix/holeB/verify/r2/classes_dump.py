import sys, struct, olefile
o = olefile.OleFileIO(sys.argv[1])
s = o.openstream('Classes6/Data').read()
i = 0
while i < len(s):
    n = struct.unpack_from('<I', s, i)[0]; i += 4
    t = s[i:i+n].decode('latin1').strip('\x00'); i += n
    d = dict(p.split('=', 1) for p in t.split('|') if '=' in p)
    if d.get('KIND') == '0' and d.get('SUPERCLASS') != 'TRUE':
        mem = [v for k, v in d.items() if k.startswith('M') and k[1:].isdigit()]
        print(d.get('NAME'), len(mem), sorted(mem)[:80])
