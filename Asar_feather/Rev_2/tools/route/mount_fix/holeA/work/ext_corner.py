"""Read-only extraction of the hole-A corner (x<16, y<13) from a PcbDoc: copper on all layers, pours, 3D bodies,
Top/Bottom overlay, mask openings. Uses the project's verify decoders (imported, nothing written into the project)."""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
import sys, json, math, struct, hashlib
sys.dont_write_bytecode = True
sys.path.insert(0, _ASAR + 'Rev_2/tools/route/npth_fix/verify')
from geom import *
P = sys.argv[1]; OUT = sys.argv[2]
XM, YM = 16.0, 13.0
B = board(P)
d = B['d']; N = B['N']; C = B['C']
def inreg(bb): return bb[0] < XM and bb[1] < YM
cu = []
for o in B['objs']:
    if not inreg(o.bb): continue
    if isinstance(o, Cap):
        cu.append(dict(t='cap', layer=LNAME[o.layer], net=o.net, kind=o.kind, a=o.a, b=o.b, r=o.r, desc=o.desc,
                       ref=getattr(o, 'ref', None), pad=getattr(o, 'pad', None), span=[LNAME[x] for x in getattr(o, 'span', ())] or None))
    else:
        if o.kind == 'pour':
            # keep only rings touching the region, clipped list
            cu.append(dict(t='poly', layer=LNAME[o.layer], net=o.net, kind='pour', rings=[[(round(x, 4), round(y, 4)) for x, y in g] for g in o.rings
                         if min(p[0] for p in g) < XM and min(p[1] for p in g) < YM], desc=o.desc))
        else:
            cu.append(dict(t='poly', layer=LNAME[o.layer], net=o.net, kind=o.kind, rings=o.rings, desc=o.desc,
                           ref=getattr(o, 'ref', None), pad=getattr(o, 'pad', None)))
pads = []
for p in B['pads']:
    if p['x'] < XM + 2 and p['y'] < YM + 2:
        q = dict(p); q['sizes'] = {str(k): v for k, v in p['sizes'].items()}
        pads.append(q)
# pad extra: mask mode, tent flags
rawpads = records(d, 'Pads6/Data')
extra = []
for r in rawpads:
    s = r[1][4]; f1 = s[1]
    x, y = [v * U for v in struct.unpack_from('<2i', s, 13)]
    if x < XM + 2 and y < YM + 2:
        extra.append(dict(x=x, y=y, name=r[1][0][1:].decode('latin1'), tentT=bool(f1 & 0x20), tentB=bool(f1 & 0x40),
                          maskmode=s[102] if len(s) > 102 else None, maskman=struct.unpack_from('<i', s, 90)[0] * U))
bodies = []
for r in records(d, 'ComponentBodies6/Data'):
    s = r[1][0]; g = region(s, False); p = g['props']
    comp = struct.unpack_from('<H', s, 7)[0]
    ref = C[comp]['SOURCEDESIGNATOR'] if comp < len(C) else '-'
    ring = g['outline']
    if not ring: continue
    bb = (min(q[0] for q in ring), min(q[1] for q in ring), max(q[0] for q in ring), max(q[1] for q in ring))
    if inreg(bb):
        mil = lambda v: float(v.replace('mil', '')) * 0.0254
        bodies.append(dict(ref=ref, side='Bottom' if p.get('BODYPROJECTION') == '1' else 'Top', layer=p.get('V7_LAYER'),
                           h=mil(p.get('OVERALLHEIGHT', '0mil')), so=mil(p.get('STANDOFFHEIGHT', '0mil')), bb=bb, ring=ring))
# overlay
silk = []
for t, subs in records(d, 'Texts6/Data'):
    b = subs[0]
    if b[0] not in (33, 34): continue
    comp = struct.unpack_from('<H', b, 7)[0]
    s2 = subs[1]
    txt = s2[1:1 + s2[0]].decode('latin-1') if s2 else ''
    x, y, h = [struct.unpack('<i', b[13 + 4 * k:17 + 4 * k])[0] * U for k in range(3)]
    rot = struct.unpack('<d', b[27:35])[0]
    st = struct.unpack('<i', b[36:40])[0] * U
    ref = C[comp]['SOURCEDESIGNATOR'] if comp < len(C) else None
    shown = comp == 0xFFFF or (b[41] == 1 and C[comp].get('NAMEON') == 'TRUE') if comp < len(C) or comp == 0xFFFF else False
    if x < XM and y < YM:
        silk.append(dict(k='text', side='Top' if b[0] == 33 else 'Bottom', txt=txt, x=x, y=y, h=h, rot=rot, st=st, owner=ref, flag41=b[41], shown=shown))
for t, subs in records(d, 'Tracks6/Data'):
    b = subs[0]
    if b[0] not in (33, 34): continue
    x1, y1, x2, y2, w = [struct.unpack('<i', b[13 + 4 * k:17 + 4 * k])[0] * U for k in range(5)]
    comp = struct.unpack_from('<H', b, 7)[0]
    if min(x1, x2) < XM and min(y1, y2) < YM:
        silk.append(dict(k='track', side='Top' if b[0] == 33 else 'Bottom', a=(x1, y1), b=(x2, y2), w=w, owner=C[comp]['SOURCEDESIGNATOR'] if comp < len(C) else None))
for t, subs in records(d, 'Arcs6/Data'):
    b = subs[0]
    if b[0] not in (33, 34): continue
    x, y, r = [struct.unpack('<i', b[13 + 4 * k:17 + 4 * k])[0] * U for k in range(3)]
    sa, ea = struct.unpack_from('<dd', b, 25)
    w = struct.unpack('<i', b[41:45])[0] * U
    comp = struct.unpack_from('<H', b, 7)[0]
    if x < XM and y < YM:
        silk.append(dict(k='arc', side='Top' if b[0] == 33 else 'Bottom', x=x, y=y, r=r, sa=sa, ea=ea, w=w, owner=C[comp]['SOURCEDESIGNATOR'] if comp < len(C) else None))
for t, subs in records(d, 'Fills6/Data'):
    b = subs[0]
    if b[0] not in (33, 34): continue
    x1, y1, x2, y2 = [struct.unpack('<i', b[13 + 4 * k:17 + 4 * k])[0] * U for k in range(4)]
    comp = struct.unpack_from('<H', b, 7)[0]
    if min(x1, x2) < XM and min(y1, y2) < YM:
        silk.append(dict(k='fill', side='Top' if b[0] == 33 else 'Bottom', bb=(x1, y1, x2, y2), owner=C[comp]['SOURCEDESIGNATOR'] if comp < len(C) else None))
comps = []
for c in C:
    try:
        x = float(c['X'].replace('mil', '')) * 0.0254; y = float(c['Y'].replace('mil', '')) * 0.0254
    except Exception:
        continue
    if x < XM + 2 and y < YM + 2:
        comps.append(dict(ref=c.get('SOURCEDESIGNATOR'), x=x, y=y, rot=c.get('ROTATION'), layer=c.get('LAYER'), pattern=c.get('PATTERN'),
                          nameon=c.get('NAMEON'), commenton=c.get('COMMENTON')))
out = dict(md5=hashlib.md5(open(P, 'rb').read()).hexdigest(), holes=B['holes'], cu=cu, pads=pads, padextra=extra, bodies=bodies, silk=silk, comps=comps)
json.dump(out, open(OUT, 'w'))
print(out['md5'], 'cu', len(cu), 'pads', len(pads), 'bodies', len(bodies), 'silk', len(silk), 'comps', len(comps))
