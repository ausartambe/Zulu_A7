"""Independent read-only PcbDoc reader (review2_board, 2026-11-30). olefile only; layouts from KiCad's
altium_parser_pcb.cpp. Coordinates in Altium absolute mm (1 unit = 2.54e-6 mm), y up."""
import math
import struct

import olefile

U = 2.54e-6
MIL = 0.0254
LAYER = {1: 'Top Layer', 2: 'L3-SIG', 3: 'L4-SIG', 4: 'L2-GND', 5: 'L5-VCC3V3', 32: 'Bottom Layer',
         33: 'TopOverlay', 34: 'BottomOverlay', 35: 'TopPaste', 36: 'BottomPaste', 37: 'TopSolder',
         38: 'BottomSolder', 74: 'Multi', 56: 'KeepOut', 73: 'DrillDrawing', 72: 'DrillGuide'}
for _k in range(16):
    LAYER[57 + _k] = 'Mech%d' % (_k + 1)
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
SUBRECS = {1: 1, 2: 6, 3: 1, 4: 1, 5: 2, 6: 1, 11: 1, 12: 1}


def i32(b, o):
    return struct.unpack_from('<i', b, o)[0]


def u16(b, o):
    return struct.unpack_from('<H', b, o)[0]


def dbl(b, o):
    return struct.unpack_from('<d', b, o)[0]


def kvparse(s):
    kv = {}
    for item in s.strip('|').split('|'):
        if '=' in item:
            k, v = item.split('=', 1)
            kv[k] = v
    return kv


def mil(v):
    v = (v or '').strip()
    if v.endswith('mil'):
        return float(v[:-3]) * MIL
    if v.endswith('mm'):
        return float(v[:-2])
    return float(v) * MIL


def textrecs(data):
    """u32-length-prefixed key=value records."""
    out, i = [], 0
    while i + 4 <= len(data):
        n = struct.unpack_from('<I', data, i)[0]
        out.append(data[i + 4:i + 4 + n].decode('latin-1').rstrip(chr(0)))
        i += 4 + n
    return out


def binrecs(data):
    i = 0
    while i + 5 <= len(data):
        t = data[i]
        n = SUBRECS[t]
        i += 1
        subs = []
        for _ in range(n):
            ln = struct.unpack_from('<I', data, i)[0]
            subs.append(data[i + 4:i + 4 + ln])
            i += 4 + ln
        yield t, subs
    assert i == len(data), 'trailing bytes'


def rules_stream(data):
    out, i = [], 0
    while i < len(data):
        n = struct.unpack_from('<I', data, i + 2)[0]
        out.append(data[i + 6:i + 6 + n].decode('latin-1').rstrip(chr(0)))
        i += 6 + n
    return out


def read(path):
    f = olefile.OleFileIO(path)
    S = lambda n: f.openstream(n).read() if f.exists(n) else b''  # noqa: E731
    nets = [kvparse(r).get('NAME') for r in textrecs(S('Nets6/Data'))]
    nn = lambda k: None if k == 0xFFFF else nets[k]  # noqa: E731
    comps = [kvparse(r) for r in textrecs(S('Components6/Data'))]
    cr = lambda k: None if k == 0xFFFF else comps[k].get('SOURCEDESIGNATOR')  # noqa: E731
    polys = [kvparse(r) for r in textrecs(S('Polygons6/Data'))]
    pads = []
    for t, s in binrecs(S('Pads6/Data')):
        name = s[0][1:1 + s[0][0]].decode('latin-1')
        b = s[4]
        p = dict(ref=cr(u16(b, 7)), pad=name, layer=LAYER.get(b[0], b[0]), net=nn(u16(b, 3)),
                 x=i32(b, 13) * U, y=i32(b, 17) * U,
                 top=(i32(b, 21) * U, i32(b, 25) * U), mid=(i32(b, 29) * U, i32(b, 33) * U),
                 bot=(i32(b, 37) * U, i32(b, 41) * U), hole=i32(b, 45) * U, shapes=(b[49], b[50], b[51]),
                 rot=dbl(b, 52) % 360.0, plated=b[60], padmode=b[62],
                 paste_man=i32(b, 86) * U, mask_man=i32(b, 90) * U, paste_mode=b[101], mask_mode=b[102],
                 raw5=bytes(b), raw6=bytes(s[5]))
        if len(b) >= 120:
            p['tolayer'], p['fromlayer'] = b[114], b[117]
        if len(s[5]) >= 596:
            b6 = s[5]
            o = 29 * 4 * 2 + 29 + 1 + 1 + 4 + 8 + 32 * 4 * 2 + 1
            p['alt_shape'] = list(b6[o:o + 32])
            p['corner'] = list(b6[o + 32:o + 64])
        pads.append(p)
    tracks = []
    for t, s in binrecs(S('Tracks6/Data')):
        b = s[0]
        tracks.append(dict(layer=LAYER.get(b[0], b[0]), net=nn(u16(b, 3)), poly=u16(b, 5), comp=cr(u16(b, 7)),
                           x1=i32(b, 13) * U, y1=i32(b, 17) * U, x2=i32(b, 21) * U, y2=i32(b, 25) * U,
                           w=i32(b, 29) * U, flags=(b[1], b[2]), raw=bytes(b)))
    arcs = []
    for t, s in binrecs(S('Arcs6/Data')):
        b = s[0]
        arcs.append(dict(layer=LAYER.get(b[0], b[0]), net=nn(u16(b, 3)), poly=u16(b, 5), comp=cr(u16(b, 7)),
                         x=i32(b, 13) * U, y=i32(b, 17) * U, r=i32(b, 21) * U, a1=dbl(b, 25), a2=dbl(b, 33),
                         w=i32(b, 41) * U, raw=bytes(b)))
    vias = []
    for t, s in binrecs(S('Vias6/Data')):
        b = s[0]
        a, z = LAYER[b[29]], LAYER[b[30]]
        ia, iz = STACK.index(a), STACK.index(z)
        vias.append(dict(net=nn(u16(b, 3)), x=i32(b, 13) * U, y=i32(b, 17) * U, size=i32(b, 21) * U,
                         hole=i32(b, 25) * U, span=STACK[min(ia, iz):max(ia, iz) + 1], micro=b[312], raw=bytes(b)))
    fills = []
    for t, s in binrecs(S('Fills6/Data')):
        b = s[0]
        fills.append(dict(layer=LAYER.get(b[0], b[0]), net=nn(u16(b, 3)), comp=cr(u16(b, 7)),
                          x1=i32(b, 13) * U, y1=i32(b, 17) * U, x2=i32(b, 21) * U, y2=i32(b, 25) * U,
                          rot=dbl(b, 29)))
    texts = []
    for t, s in binrecs(S('Texts6/Data')):
        b = s[0]
        texts.append(dict(layer=LAYER.get(b[0], b[0]), comp=cr(u16(b, 7)), x=i32(b, 13) * U, y=i32(b, 17) * U,
                          h=i32(b, 21) * U, rot=dbl(b, 27), text=s[1][1:1 + s[1][0]].decode('latin-1') if s[1] else '',
                          raw=bytes(b)))
    regions = {}
    for stream, ext in (('Regions6/Data', False), ('ShapeBasedRegions6/Data', True)):
        out = []
        for t, s in binrecs(S(stream)):
            b = s[0]
            holes = u16(b, 14)
            pl = struct.unpack_from('<I', b, 18)[0]
            props = kvparse(b[22:22 + pl].decode('latin-1').rstrip(chr(0)))
            o = 22 + pl
            n = struct.unpack_from('<I', b, o)[0]
            o += 4
            outline = []
            if ext:
                for _ in range(n + 1):
                    rnd = b[o]
                    x, y = i32(b, o + 1) * U, i32(b, o + 5) * U
                    cx, cy, r = i32(b, o + 9) * U, i32(b, o + 13) * U, i32(b, o + 17) * U
                    a1, a2 = dbl(b, o + 21), dbl(b, o + 29)
                    outline.append((x, y, rnd, cx, cy, r, a1, a2))
                    o += 37
            else:
                for _ in range(n):
                    outline.append((dbl(b, o) * U, dbl(b, o + 8) * U))
                    o += 16
            hl = []
            for _ in range(holes):
                m = struct.unpack_from('<I', b, o)[0]
                o += 4
                h = []
                for _ in range(m):
                    h.append((dbl(b, o) * U, dbl(b, o + 8) * U))
                    o += 16
                hl.append(h)
            out.append(dict(layer=LAYER.get(b[0], b[0]), net=nn(u16(b, 3)), poly=u16(b, 5), comp=cr(u16(b, 7)),
                            props=props, outline=outline, holes=hl, kind=props.get('KIND'), raw=bytes(b),
                            tail=len(b) - o))
        regions[stream.split('/')[0]] = out
    bodies = []
    for t, s in binrecs(S('ComponentBodies6/Data')):
        b = s[0]
        pl = struct.unpack_from('<I', b, 18)[0]
        bodies.append(dict(layer=LAYER.get(b[0], b[0]), comp=cr(u16(b, 7)),
                           props=kvparse(b[22:22 + pl].decode('latin-1').rstrip(chr(0))), raw=bytes(b)))
    rules = [kvparse(r) for r in rules_stream(S('Rules6/Data'))]
    classes = [kvparse(r) for r in textrecs(S('Classes6/Data'))]
    board = kvparse(S('Board6/Data')[4:].decode('latin-1').replace(chr(0), '|'))
    streams = {'/'.join(x): f.openstream('/'.join(x)).read() for x in f.listdir()}
    f.close()
    return dict(nets=nets, comps=comps, polys=polys, pads=pads, tracks=tracks, arcs=arcs, vias=vias, fills=fills,
                texts=texts, regions=regions, bodies=bodies, rules=rules, classes=classes, board=board,
                streams=streams)


def members(c):
    out, k = [], 0
    while 'M%d' % k in c:
        out.append(c['M%d' % k])
        k += 1
    return out
