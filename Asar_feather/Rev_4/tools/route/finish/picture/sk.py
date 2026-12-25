"""sk.py (Asar Rev 4 copy of the reader part of Fab B Rev 7 tools/route/expert/silk/sk.py) -- printed objects of a saved board, read-only.
Only what picture.py needs: overlay() (texts, tracks, arcs of Top Overlay / Bottom Overlay), the stroke-font advance adv(), the board size W x H.
Differences to Fab B: no part-file / body-check machinery (Fab B's xp and body_check are not imported); an overlay arc that is not a full
filled dot comes back as kind 'arc' with its sweep, instead of being taken for a pin-1 dot.
    python -B sk.py [PcbDoc]      lists the printed objects"""
import math
import os
import re
import struct
import sys

import olefile

sys.dont_write_bytecode = True
S = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
PCB = os.path.abspath(S + '/../../../../Asar_feather.PrjPcb/asar_feather.PcbDoc').replace(chr(92), '/')
W, H = 50.80, 22.86; U = 2.54e-6
LAY = {33: 'Top Overlay', 34: 'Bottom Overlay'}


def recs(o, s):
    d, i, out = o.openstream(s + '/Data').read(), 0, []
    while i < len(d):
        t, n = d[i], struct.unpack('<I', d[i + 1:i + 5])[0]; b = [d[i + 5:i + 5 + n]]; i += 5 + n
        if t == 5: m = struct.unpack('<I', d[i:i + 4])[0]; b.append(d[i + 4:i + 4 + m]); i += 4 + m
        out.append(b)
    return out


def overlay(path=PCB):
    """every printed object of the two overlays: texts (free, or a shown designator / comment), tracks, arcs; fills and regions must not exist there"""
    o = olefile.OleFileIO(path); b6 = o.openstream('Board6/Data').read().decode('latin1')
    ox, oy = [float(re.search(r'\|ORIGIN%s=([\d.-]+)mil' % c, b6).group(1)) * .0254 for c in 'XY']
    c6 = o.openstream('Components6/Data').read(); comps = []; i = 0
    while i < len(c6):
        n = struct.unpack('<I', c6[i:i + 4])[0] & 0xffffff; comps.append(dict(x.split('=', 1) for x in c6[i + 4:i + 4 + n].decode('latin1').strip('\0|').split('|') if '=' in x)); i += 4 + n
    own = lambda b: (lambda k: None if k == 0xffff else comps[k])(struct.unpack('<H', b[7:9])[0])
    T, L = [], []
    for k, r in enumerate(recs(o, 'Texts6')):
        b = r[0]
        if b[0] not in LAY: continue
        t = r[1][1:].decode('latin1'); c = own(b); x, y, h = struct.unpack('<3i', b[13:25])
        q = dict(kind='text', layer=LAY[b[0]], text=t, x=x * U - ox, y=y * U - oy, h=h * U, rot=round(struct.unpack('<d', b[27:35])[0]) % 360, mirror=bool(b[35]), w=struct.unpack('<i', b[36:40])[0] * U,
                 ref=c and c['SOURCEDESIGNATOR'], rec=k, font=struct.unpack('<H', b[25:27])[0], tt=b[43] if len(b) > 43 else None)
        q['shown'] = c is None or (c.get('NAMEON') != 'FALSE' and t == c['SOURCEDESIGNATOR']) or (c.get('COMMENTON') == 'TRUE' and t != c['SOURCEDESIGNATOR']); T.append(q)
    for k, r in enumerate(recs(o, 'Tracks6')):
        b = r[0]
        if b[0] in LAY:
            q = struct.unpack('<5i', b[13:33]); c = own(b); L.append(dict(kind='line', layer=LAY[b[0]], x1=q[0] * U - ox, y1=q[1] * U - oy, x2=q[2] * U - ox, y2=q[3] * U - oy, w=q[4] * U, ref=c and c['SOURCEDESIGNATOR'], rec=k))
    for k, r in enumerate(recs(o, 'Arcs6')):
        b = r[0]
        if b[0] in LAY:
            x, y, rad = struct.unpack('<3i', b[13:25]); a0, a1 = struct.unpack('<2d', b[25:41]); w = struct.unpack('<i', b[41:45])[0] * U; c = own(b)
            q = dict(layer=LAY[b[0]], x=x * U - ox, y=y * U - oy, ref=c and c['SOURCEDESIGNATOR'], rec=k)
            if abs((a1 - a0) % 360) < 1e-6 and rad * U <= w / 2 + 1e-6: L.append(dict(q, kind='dot', r=rad * U + w / 2))      # a filled dot (pin-1 marks)
            else: L.append(dict(q, kind='arc', r=rad * U, a0=a0, a1=a1, w=w))
    for s in ('Fills6', 'Regions6', 'ShapeBasedRegions6'):
        assert not [1 for r in recs(o, s) if r[0][0] in LAY], s
    return T, L


def adv(c, h): return (5 / 6 if c in '1I' else 1) * h


if __name__ == '__main__':
    T, L = overlay(sys.argv[1] if len(sys.argv) > 1 else PCB)
    for t in T:
        if t['shown']: print(t['layer'], repr(t['text']), t['ref'] or 'free', round(t['x'], 3), round(t['y'], 3), 'h %.3f w %.3f rot %d mirror %s tt %s' % (t['h'], t['w'], t['rot'], t['mirror'], t['tt']))
    for q in L: print(q['layer'], q['kind'], q['ref'] or 'free', {k: round(v, 3) for k, v in q.items() if isinstance(v, float)})
