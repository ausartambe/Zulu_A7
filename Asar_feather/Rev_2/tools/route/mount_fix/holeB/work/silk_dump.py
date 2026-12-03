"""Decode overlay (silk) primitives near hole B from the saved PcbDoc (read-only)."""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
import olefile, struct, sys, json, os
PCB = os.environ.get('SILK_PCB', _ASAR + 'Rev_2/Asar_feather.PrjPcb/asar_feather.PcbDoc')
U = 2.54e-6
f = olefile.OleFileIO(PCB)
def stream(n): return f.openstream(n).read()
comps = []
for r in stream('Components6/Data').decode('latin-1', 'replace').split(chr(0)):
    if 'PATTERN=' in r:
        comps.append(dict(x.split('=', 1) for x in r.strip('|').split('|') if '=' in x))
def split_bin(s, nsub):
    i = 0; out = []
    while i < len(s):
        t = s[i]; i += 1; subs = []
        for k in range(nsub):
            n = struct.unpack_from('<I', s, i)[0]; i += 4; subs.append(s[i:i + n]); i += n
        out.append((t, subs))
    return out
X0, X1, Y0, Y1 = [float(a) for a in sys.argv[1:5]] if len(sys.argv) > 4 else (0, 11, 12, 23)
def inb(x, y): return X0 <= x <= X1 and Y0 <= y <= Y1
def owner(c):
    return comps[c]['SOURCEDESIGNATOR'] if c != 0xFFFF and c < len(comps) else '-'
out = []
for t, (s,) in split_bin(stream('Tracks6/Data'), 1):
    L = s[0]
    if L not in (33, 34): continue
    comp = struct.unpack_from('<H', s, 7)[0]
    x1, y1, x2, y2, w = [v * U for v in struct.unpack_from('<iiiii', s, 13)]
    if inb(x1, y1) or inb(x2, y2):
        out.append(dict(kind='track', layer=L, owner=owner(comp), x1=round(x1, 4), y1=round(y1, 4), x2=round(x2, 4), y2=round(y2, 4), w=round(w, 4)))
for t, (s,) in split_bin(stream('Arcs6/Data'), 1):
    L = s[0]
    if L not in (33, 34): continue
    comp = struct.unpack_from('<H', s, 7)[0]
    x, y, r = [v * U for v in struct.unpack_from('<iii', s, 13)]
    a0, a1 = struct.unpack_from('<dd', s, 25)
    w = struct.unpack_from('<i', s, 41)[0] * U
    if inb(x, y):
        out.append(dict(kind='arc', layer=L, owner=owner(comp), x=round(x, 4), y=round(y, 4), r=round(r, 4), a0=a0, a1=a1, w=round(w, 4)))
for t, (b, s) in split_bin(stream('Texts6/Data'), 2):
    L = b[0]
    if L not in (33, 34): continue
    comp = struct.unpack_from('<H', b, 7)[0]
    x, y, h = [v * U for v in struct.unpack_from('<iii', b, 13)]
    rot = struct.unpack_from('<d', b, 27)[0]
    txt = s[1:1 + s[0]].decode('latin-1', 'replace') if s else ''
    isdes = b[41]
    shown = True
    if comp != 0xFFFF:
        c = comps[comp]
        shown = c.get('NAMEON' if isdes == 1 else 'COMMENTON') == 'TRUE'
    if inb(x, y):
        out.append(dict(kind='text', layer=L, owner=owner(comp), x=round(x, 4), y=round(y, 4), h=round(h, 4), rot=rot, text=txt, isdes=isdes, shown=shown, stroke=round(struct.unpack_from('<i', b, 36)[0] * U, 4)))
for t, (s,) in split_bin(stream('Fills6/Data'), 1) if 'Fills6/Data' in ['/'.join(e) for e in f.listdir()] else []:
    L = s[0]
    if L not in (33, 34): continue
    comp = struct.unpack_from('<H', s, 7)[0]
    x1, y1, x2, y2 = [v * U for v in struct.unpack_from('<iiii', s, 13)]
    if inb(x1, y1) or inb(x2, y2):
        out.append(dict(kind='fill', layer=L, owner=owner(comp), x1=x1, y1=y1, x2=x2, y2=y2))
for o in out: print(o)
for c in comps:
    if c['SOURCEDESIGNATOR'] in ('U10', 'C168', 'C161', 'C164', 'C148', 'X1', 'X4', 'R103', 'L9'):
        print(c['SOURCEDESIGNATOR'], {k: c.get(k) for k in ('X', 'Y', 'ROTATION', 'LAYER', 'NAMEON', 'COMMENTON', 'PATTERN', 'NAMEAUTOPOSITION', 'COMMENTAUTOPOSITION')})
if len(sys.argv) > 5: json.dump(out, open(sys.argv[5], 'w'), indent=0)
