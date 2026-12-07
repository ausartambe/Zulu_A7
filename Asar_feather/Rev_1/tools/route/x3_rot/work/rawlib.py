"""olefile decoder of the Rev 1 PcbDoc (read-only), record offsets as mount_fix/work/raw_check.py:
Tracks6 layer @0, net @3, component @7, ends @13..@28, width @29; Vias6 net @3, centre @13, size @21, hole @25,
start / end layer @29 / @30; Pads6 subrecord 5: layer @0, net @3, component @7, centre @13; Components6 ASCII."""
import os
import struct

import olefile

HERE = os.path.dirname(os.path.abspath(__file__))
X3R = os.path.dirname(HERE)
PCB = os.path.normpath(os.path.join(X3R, '..', '..', '..', 'Asar_feather.PrjPcb', 'asar_feather.PcbDoc'))
U = 2.54e-6
LID = {1: 'Top Layer', 2: 'L3-SIG', 3: 'L4-SIG', 4: 'L2-GND', 5: 'L5-VCC3V3', 32: 'Bottom Layer'}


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


def kv(r):
    d = {}
    for p in r.decode('latin1').strip('\x00').split('|'):
        if '=' in p:
            a, b = p.split('=', 1)
            d[a] = b
    return d


def load(path=PCB):
    o = olefile.OleFileIO(path)
    D = {'/'.join(e): o.openstream(e).read() for e in o.listdir(streams=True, storages=False)}
    o.close()
    B6 = kv(D['Board6/Data'])
    assert B6.get('ORIGINX', '0mil') in ('0mil', '0') and B6.get('ORIGINY', '0mil') in ('0mil', '0'), 'origin not 0,0'
    NETS = [kv(r).get('NAME') for r in split_ascii(D['Nets6/Data'])]
    CR = [kv(r) for r in split_ascii(D['Components6/Data'])]
    COMPS = [c.get('SOURCEDESIGNATOR') for c in CR]

    def net(i):
        return '' if i == 0xFFFF else NETS[i]
    T = []
    for _, (s,) in split_bin(D['Tracks6/Data'], 1):
        if s[0] in LID:
            x1, y1, x2, y2 = struct.unpack_from('<4i', s, 13)
            c = struct.unpack_from('<H', s, 7)[0]
            T.append({'net': net(struct.unpack_from('<H', s, 3)[0]), 'layer': LID[s[0]],
                      'w': struct.unpack_from('<i', s, 29)[0] * U, 'x1': x1 * U, 'y1': y1 * U, 'x2': x2 * U,
                      'y2': y2 * U, 'comp': None if c == 0xFFFF else COMPS[c]})
    V = []
    for _, (s,) in split_bin(D['Vias6/Data'], 1):
        x, y = struct.unpack_from('<2i', s, 13)
        V.append({'net': net(struct.unpack_from('<H', s, 3)[0]), 'x': x * U, 'y': y * U,
                  'size': struct.unpack_from('<i', s, 21)[0] * U, 'hole': struct.unpack_from('<i', s, 25)[0] * U,
                  'from': LID[s[29]], 'to': LID[s[30]]})
    P = []
    for _, subs in split_bin(D['Pads6/Data'], 6):
        s = subs[4]
        x, y = struct.unpack_from('<2i', s, 13)
        c = struct.unpack_from('<H', s, 7)[0]
        P.append({'name': subs[0][1:].decode('latin1') if subs[0] else '', 'layer': s[0],
                  'ref': None if c == 0xFFFF else COMPS[c], 'x': x * U, 'y': y * U,
                  'net': net(struct.unpack_from('<H', s, 3)[0])})
    return {'D': D, 'nets': NETS, 'comps': CR, 'refs': COMPS, 'tracks': T, 'vias': V, 'pads': P}


def mil(s):
    s = s.strip()
    assert s.endswith('mil'), s
    return float(s[:-3]) * 0.0254
