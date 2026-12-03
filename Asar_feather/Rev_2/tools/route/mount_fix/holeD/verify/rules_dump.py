"""Own Rules6 dump of the Rev 2 board (read-only)."""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
import olefile, struct, sys
P = _ASAR + 'Rev_2/Asar_feather.PrjPcb/asar_feather.PcbDoc'
o = olefile.OleFileIO(P)
s = o.openstream('Rules6/Data').read()
i = 0
while i < len(s):
    pre = struct.unpack_from('<H', s, i)[0]; i += 2
    n = struct.unpack_from('<I', s, i)[0]; i += 4
    t = s[i:i+n].decode('latin1').strip('\x00'); i += n
    d = dict(p.split('=', 1) for p in t.split('|') if '=' in p)
    if d.get('ENABLED') == 'FALSE':
        tag = '(disabled) '
    else:
        tag = ''
    keys = {k: v for k, v in d.items() if k not in ('UNIQUEID', 'SELECTION', 'LAYER', 'LOCKED', 'POLYGONCONNECTSTYLE', 'DEFINEDBYLOGICALDOCUMENT', 'COMMENT')}
    print(tag + ' | '.join('%s=%s' % kv for kv in keys.items()))
    print()
