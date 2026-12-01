"""Printing Top Overlay silk boxes (layer 33) read from the saved PcbDoc, the find_spots.py way. -> silk.json"""
import json, math, os, struct, sys
import olefile
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(TOOLS, 'route', 'led_labels'))
import find_spots as F  # noqa
U = 2.54e-6
f = olefile.OleFileIO(F.PCB)
comps = [dict(x.split('=', 1) for x in r.strip('|').split('|') if '=' in x)
         for r in f.openstream('Components6/Data').read().decode('latin-1', 'replace').split(chr(0)) if 'PATTERN=' in r]
def records(stream, nsub):
    d, i, out = f.openstream(stream).read(), 0, []
    while i + 5 <= len(d):
        i += 1
        subs = []
        for _ in range(nsub):
            n = struct.unpack('<I', d[i:i + 4])[0]
            subs.append(d[i + 4:i + 4 + n]); i += 4 + n
        out.append(subs)
    return out
silk = []
for b, s in records('Texts6/Data', 2):
    if b[0] != 33: continue
    comp = struct.unpack('<H', b[7:9])[0]
    if comp != 0xFFFF and not (b[41] == 1 and comp < len(comps) and comps[comp].get('NAMEON') == 'TRUE'): continue
    txt = s[1:1 + s[0]].decode('latin-1') if s else ''
    if not txt.strip(): continue
    x, y, h = [struct.unpack('<i', b[13 + 4 * k:17 + 4 * k])[0] * U for k in range(3)]
    rot = round(struct.unpack('<d', b[27:35])[0]) % 360
    st = struct.unpack('<i', b[36:40])[0] * U
    if rot in (0, 90): bx = F.ink(txt, x, y, rot, h, st)
    else:
        q = F.ink(txt, x, y, (rot - 180) % 360, h, st); bx = (2 * x - q[2], 2 * y - q[3], 2 * x - q[0], 2 * y - q[1])
    silk.append(['text ' + txt] + list(bx))
for (b,) in records('Tracks6/Data', 1):
    if b[0] == 33:
        x1, y1, x2, y2, w = [struct.unpack('<i', b[13 + 4 * k:17 + 4 * k])[0] * U for k in range(5)]
        silk.append(['track', min(x1, x2) - w / 2, min(y1, y2) - w / 2, max(x1, x2) + w / 2, max(y1, y2) + w / 2])
for (b,) in records('Arcs6/Data', 1):
    if b[0] == 33:
        x, y, r = [struct.unpack('<i', b[13 + 4 * k:17 + 4 * k])[0] * U for k in range(3)]
        w = struct.unpack('<i', b[41:45])[0] * U
        silk.append(['arc', x - r - w / 2, y - r - w / 2, x + r + w / 2, y + r + w / 2])
for (b,) in records('Fills6/Data', 1):
    if b[0] == 33:
        x1, y1, x2, y2 = [struct.unpack('<i', b[13 + 4 * k:17 + 4 * k])[0] * U for k in range(4)]
        silk.append(['fill', min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)])
json.dump(silk, open(os.path.join(HERE, 'silk.json'), 'w'), indent=0)
print(len(silk), 'silk boxes; md5 of board read:')
import hashlib; print(hashlib.md5(open(F.PCB, 'rb').read()).hexdigest())
for s in silk:
    if s[3] > 26 and s[1] < 40 and s[4] > 3 and s[2] < 13: print(s[0], [round(v, 3) for v in s[1:]])
