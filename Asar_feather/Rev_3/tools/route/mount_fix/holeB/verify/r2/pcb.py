"""Own PcbDoc decoder (read-only): copper fills / regions, overlay primitives, pads with mask data, component records.
Coordinates: raw units are 1e-4 mil -> mm (this board's origin is 0,0, so these are board-relative mm)."""
import struct

import olefile

U = 2.54e-6
LAY = {1: 'Top Layer', 2: 'L3-SIG', 3: 'L4-SIG', 4: 'L2-GND', 5: 'L5-VCC3V3', 32: 'Bottom Layer', 33: 'Top Overlay',
       34: 'Bottom Overlay', 37: 'Top Solder', 38: 'Bottom Solder', 35: 'Top Paste', 36: 'Bottom Paste'}
CU = (1, 2, 3, 4, 5, 32)


def load(path):
    o = olefile.OleFileIO(path)
    d = {}
    for e in o.listdir(streams=True, storages=False):
        d['/'.join(e)] = o.openstream(e).read()
    o.close()
    return d


def split_bin(s, nsub):
    i, out = 0, []
    while i < len(s):
        t = s[i]
        i += 1
        subs = []
        for _ in range(nsub):
            n = struct.unpack_from('<I', s, i)[0]
            i += 4
            subs.append(s[i:i + n])
            i += n
        out.append((t, subs))
    assert i == len(s)
    return out


def split_ascii(s):
    i, out = 0, []
    while i < len(s):
        n = struct.unpack_from('<I', s, i)[0]
        i += 4
        out.append(s[i:i + n])
        i += n
    assert i == len(s)
    return out


def kv(b):
    t = b.decode('latin1').strip('\x00')
    return dict(p.split('=', 1) for p in t.split('|') if '=' in p)


def comps(d):
    return [kv(r) for r in split_ascii(d['Components6/Data'])]


def nets(d):
    return [kv(r).get('NAME') for r in split_ascii(d['Nets6/Data'])]


def owner(C, c):
    return C[c]['SOURCEDESIGNATOR'] if c != 0xFFFF and c < len(C) else None


def tracks(d, C, N):
    out = []
    for _, (s,) in split_bin(d['Tracks6/Data'], 1):
        L = s[0]
        net, poly, comp = struct.unpack_from('<HHH', s, 3)
        x1, y1, x2, y2, w = [v * U for v in struct.unpack_from('<5i', s, 13)]
        out.append(dict(L=L, layer=LAY.get(L, L), net=N[net] if net < len(N) else None, poly=poly, owner=owner(C, comp),
                        x1=x1, y1=y1, x2=x2, y2=y2, w=w))
    return out


def arcs(d, C, N):
    out = []
    for _, (s,) in split_bin(d['Arcs6/Data'], 1):
        L = s[0]
        net, poly, comp = struct.unpack_from('<HHH', s, 3)
        x, y, r = [v * U for v in struct.unpack_from('<3i', s, 13)]
        a0, a1 = struct.unpack_from('<dd', s, 25)
        w = struct.unpack_from('<i', s, 41)[0] * U
        out.append(dict(L=L, layer=LAY.get(L, L), net=N[net] if net < len(N) else None, owner=owner(C, comp), x=x, y=y, r=r,
                        a0=a0, a1=a1, w=w))
    return out


def fills(d, C, N):
    out = []
    for _, (s,) in split_bin(d['Fills6/Data'], 1):
        L = s[0]
        net, poly, comp = struct.unpack_from('<HHH', s, 3)
        x1, y1, x2, y2 = [v * U for v in struct.unpack_from('<4i', s, 13)]
        rot = struct.unpack_from('<d', s, 29)[0]
        out.append(dict(L=L, layer=LAY.get(L, L), net=N[net] if net < len(N) else None, owner=owner(C, comp), x1=x1, y1=y1,
                        x2=x2, y2=y2, rot=rot))
    return out


def texts(d, C):
    out = []
    for _, (b, s) in split_bin(d['Texts6/Data'], 2):
        L = b[0]
        comp = struct.unpack_from('<H', b, 7)[0]
        x, y, h = [v * U for v in struct.unpack_from('<3i', b, 13)]
        rot = struct.unpack_from('<d', b, 27)[0]
        stroke = struct.unpack_from('<i', b, 36)[0] * U
        txt = s[1:1 + s[0]].decode('latin-1', 'replace') if s else ''
        isdes = b[41]
        shown = True
        if comp != 0xFFFF:
            c = C[comp]
            shown = c.get('NAMEON' if isdes == 1 else 'COMMENTON') == 'TRUE'
        out.append(dict(L=L, layer=LAY.get(L, L), owner=owner(C, comp), x=x, y=y, h=h, rot=rot, stroke=stroke, text=txt,
                        isdes=isdes, shown=shown))
    return out


def regions(d, C, N, key='Regions6/Data'):
    out = []
    for _, (s,) in split_bin(d[key], 1):
        L = s[0]
        net, poly, comp = struct.unpack_from('<HHH', s, 3)
        holes = struct.unpack_from('<H', s, 14)[0]
        i = 18
        n = struct.unpack_from('<I', s, i)[0]
        i += 4
        props = kv(s[i:i + n])
        i += n
        nv = struct.unpack_from('<I', s, i)[0]
        i += 4
        pts = []
        if key.startswith('ShapeBased'):
            for _ in range(nv + 1):
                x, y = struct.unpack_from('<2i', s, i + 1)
                i += 37
                pts.append((x * U, y * U))
        else:
            for _ in range(nv):
                x, y = struct.unpack_from('<dd', s, i)
                i += 16
                pts.append((x * U, y * U))
        out.append(dict(L=L, layer=LAY.get(L, L), net=N[net] if net < len(N) else None, poly=poly, owner=owner(C, comp),
                        props=props, pts=pts, nholes=holes))
    return out


def pads(d, C, N):
    out = []
    for _, subs in split_bin(d['Pads6/Data'], 6):
        name = subs[0][1:].decode('latin1')
        s = subs[4]
        L0 = s[0]
        net, _, comp = struct.unpack_from('<HHH', s, 3)
        x, y, tx, ty, mx, my, bx, by, h = [v * U for v in struct.unpack_from('<9i', s, 13)]
        rot = struct.unpack_from('<d', s, 52)[0]
        plated = s[60]
        paste, mask = struct.unpack_from('<ii', s, 86)
        out.append(dict(ref=owner(C, comp), pad=name, net=N[net] if net < len(N) else None, x=x, y=y, top=(tx, ty, s[49]),
                        mid=(mx, my, s[50]), bot=(bx, by, s[51]), hole=h, rot=rot, plated=plated, L=L0, paste=paste * U,
                        mask=mask * U, raw=s))
    return out
