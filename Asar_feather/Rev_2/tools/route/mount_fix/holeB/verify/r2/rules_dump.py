"""Dump the board's Rules6 (own decoder) -- verifier round 2."""
import sys, struct, olefile
P = sys.argv[1]
o = olefile.OleFileIO(P)
s = o.openstream('Rules6/Data').read()
i = 0
while i < len(s):
    pre = struct.unpack_from('<H', s, i)[0]; i += 2
    n = struct.unpack_from('<I', s, i)[0]; i += 4
    t = s[i:i+n].decode('latin1').strip('\x00'); i += n
    d = dict(p.split('=', 1) for p in t.split('|') if '=' in p)
    keep = {k: v for k, v in d.items() if k not in ('UNIQUEID', 'COMMENT', 'DEFINEDBYLOGICALDOCUMENT', 'SELECTION', 'LAYER', 'LOCKED', 'POLYGONINDEX', 'USERROUTED', 'UNIONINDEX')}
    print(keep.get('RULEKIND'), '|', keep.get('NAME'), '|', keep.get('ENABLED'), '|', keep.get('PRIORITY'), '|', {k: v for k, v in keep.items() if k not in ('RULEKIND', 'NAME', 'ENABLED', 'PRIORITY')})
