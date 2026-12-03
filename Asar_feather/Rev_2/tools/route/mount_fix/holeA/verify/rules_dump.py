"""Dump every Rules6 record of the Rev 2 PcbDoc (read-only), one line per rule, key fields."""
import olefile, struct, sys
P = sys.argv[1]
o = olefile.OleFileIO(P)
s = o.openstream('Rules6/Data').read()
i = 0
while i < len(s):
    pre = struct.unpack_from('<H', s, i)[0]; i += 2
    n = struct.unpack_from('<I', s, i)[0]; i += 4
    t = s[i:i + n].decode('latin1').strip('\x00'); i += n
    d = {}
    for p in t.split('|'):
        if '=' in p:
            k, v = p.split('=', 1); d[k] = v
    keep = {k: v for k, v in d.items() if k not in ('UNIQUEID', 'SELECTION', 'LAYER', 'LOCKED', 'POLYGONINDEX',
            'USERROUTED', 'UNIONINDEX', 'DEFINEDBYLOGICALDOCUMENT', 'COMMENT', 'COMMENTFONT')}
    print(keep.get('RULEKIND'), '|', keep.get('NAME'), '|', keep.get('ENABLED'), '|', keep.get('PRIORITY'), '|', keep.get('SCOPE1EXPRESSION'), '|', keep.get('SCOPE2EXPRESSION'), '|',
          {k: v for k, v in keep.items() if k not in ('RULEKIND', 'NAME', 'ENABLED', 'PRIORITY', 'SCOPE1EXPRESSION', 'SCOPE2EXPRESSION', 'SCOPECOUNT', 'NETSCOPE', 'LAYERKIND')})
