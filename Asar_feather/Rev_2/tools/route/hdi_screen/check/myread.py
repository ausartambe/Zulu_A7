# Independent minimal reader for Altium PcbDoc binary streams (read-only). Does not import fab_facts.
import struct, olefile, math
U = 2.54e-6  # mm per count (1/10000 mil)
LID = {1: 'Top', 4: 'L2', 2: 'L3', 3: 'L4', 5: 'L5', 32: 'Bot', 74: 'Multi', 56: 'KeepOut'}
ORDER = ['Top', 'L2', 'L3', 'L4', 'L5', 'Bot']

def textrecs(data):
    i, out = 0, []
    while i + 4 <= len(data):
        ln = struct.unpack('<I', data[i:i+4])[0]
        txt = data[i+4:i+4+ln].decode('latin-1').rstrip('\x00')
        i += 4 + ln
        kv = {}
        for it in txt.strip('|').split('|'):
            if '=' in it:
                k, v = it.split('=', 1); kv[k] = v
        out.append(kv)
    return out, len(data) - i

def binrecs(data):
    i = 0
    while i + 5 <= len(data):
        t = data[i]; ln = struct.unpack('<I', data[i+1:i+5])[0]
        yield t, data[i+5:i+5+ln]
        i += 5 + ln

def i32(b, o): return struct.unpack_from('<i', b, o)[0]
def i16(b, o): return struct.unpack_from('<h', b, o)[0]

def load(path):
    f = olefile.OleFileIO(path)
    S = lambda n: f.openstream(n).read()
    nets, rest = textrecs(S('Nets6/Data'))
    netname = [kv.get('NAME') for kv in nets]
    comps, _ = textrecs(S('Components6/Data'))
    compname = [kv.get('SOURCEDESIGNATOR') for kv in comps]
    vias = []
    for t, b in binrecs(S('Vias6/Data')):
        if t != 3: raise SystemExit('via rec type %d' % t)
        n = i16(b, 3)
        a, c = ORDER.index(LID[b[29]]), ORDER.index(LID[b[30]])
        lo, hi = min(a, c), max(a, c)
        vias.append(dict(net=netname[n] if n >= 0 else None, x=i32(b, 13)*U, y=i32(b, 17)*U, d=i32(b, 21)*U,
                         h=i32(b, 25)*U, lo=lo, hi=hi, mode=b[74] if len(b) > 74 else None, ix=i32(b,13), iy=i32(b,17)))
    tracks = []
    for t, b in binrecs(S('Tracks6/Data')):
        n = i16(b, 3)
        tracks.append(dict(layer=LID.get(b[0], b[0]), kflag=b[2], net=netname[n] if n >= 0 else None, poly=i16(b, 5),
                           x1=i32(b,13)*U, y1=i32(b,17)*U, x2=i32(b,21)*U, y2=i32(b,25)*U, w=i32(b,29)*U))
    # pads: type 2, then 6 length-prefixed subrecords
    d = S('Pads6/Data'); i = 0; pads = []
    while i < len(d):
        assert d[i] == 2, d[i]
        i += 1
        subs = []
        for _ in range(6):
            ln = struct.unpack('<I', d[i:i+4])[0]; subs.append(d[i+4:i+4+ln]); i += 4 + ln
        name = subs[0][1:1+subs[0][0]].decode('latin-1')
        b = subs[4]; s6 = subs[5]
        n = i16(b, 3); cpi = i16(b, 7)
        p = dict(name=name, ref=compname[cpi] if cpi >= 0 else None, layer=LID.get(b[0], b[0]), net=netname[n] if n >= 0 else None,
                 x=i32(b,13)*U, y=i32(b,17)*U, top=(i32(b,21)*U, i32(b,25)*U, b[49]), mid=(i32(b,29)*U, i32(b,33)*U, b[50]),
                 bot=(i32(b,37)*U, i32(b,41)*U, b[51]), hole=i32(b,45)*U, rot=struct.unpack_from('<d', b, 52)[0],
                 plated=b[60], mode=b[62], s6len=len(s6), smexp=i32(b,90)*U, smmode=b[102])
        if len(s6) >= 596:
            o = 232 + 29 + 1
            p['holeshape'] = s6[o]; p['slot'] = i32(s6, o+1)*U; p['slotrot'] = struct.unpack_from('<d', s6, o+5)[0]
            o2 = o + 1 + 4 + 8 + 256 + 1
            p['alt'] = list(s6[o2:o2+32]); p['cr'] = list(s6[o2+32:o2+64])
        pads.append(p)
    rules, _ = textrecs2(S('Rules6/Data'))
    classes, _ = textrecs(S('Classes6/Data'))
    board = S('Board6/Data').decode('latin-1')
    fills = []
    for t, b in binrecs(S('Fills6/Data')):
        n = i16(b, 3)
        fills.append(dict(layer=LID.get(b[0], b[0]), kflag=b[2], net=netname[n] if n >= 0 else None,
                          box=(i32(b,13)*U, i32(b,17)*U, i32(b,21)*U, i32(b,25)*U), rot=struct.unpack_from('<d', b, 29)[0]))
    arcs = []
    for t, b in binrecs(S('Arcs6/Data')):
        arcs.append(dict(layer=LID.get(b[0], b[0]), kflag=b[2], net=i16(b,3), poly=i16(b,5)))
    regions = []
    for st in ('Regions6/Data', 'ShapeBasedRegions6/Data'):
        for t, b in binrecs(S(st)):
            pl = struct.unpack_from('<I', b, 18)[0]
            props = b[22:22+pl].decode('latin-1')
            kv = dict(x.split('=', 1) for x in props.strip('|\x00').split('|') if '=' in x)
            regions.append(dict(stream=st, layer=LID.get(b[0], b[0]), kflag=b[2], net=i16(b,3), poly=i16(b,5), comp=i16(b,7), kind=kv.get('KIND'), iskeepout=kv.get('ISKEEPOUT'), props=kv))
    texts = []
    for t, b in binrecs(S('Texts6/Data')) if f.exists('Texts6/Data') else []:
        texts.append(dict(layer=LID.get(b[0], b[0])))
    f.close()
    return dict(nets=netname, comps=compname, vias=vias, tracks=tracks, pads=pads, rules=rules, classes=classes, board=board,
                fills=fills, arcs=arcs, regions=regions, texts=texts)

def textrecs2(data):
    i, out = 0, []
    while i + 6 <= len(data):
        ln = struct.unpack('<I', data[i+2:i+6])[0]
        txt = data[i+6:i+6+ln].decode('latin-1').rstrip('\x00')
        i += 6 + ln
        kv = {}
        for it in txt.strip('|').split('|'):
            if '=' in it:
                k, v = it.split('=', 1); kv[k] = v
        out.append(kv)
    return out, len(data) - i
