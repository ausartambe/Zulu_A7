"""Read-only facts from the Rev 3 PcbDoc that the router model (route_model.py) does not carry.

    python -B tools/route/rev3/prep/scripts/pcbread.py            -> prep/board_read.json

Reads 'Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc' with olefile (never writes it) and refuses unless its md5 is
e7c1957dae58028baa9ffde699cb468b (the Rev 2 released board, byte-copied into Rev_3).
Writes
  components   ref -> {x, y, rot, layer, pattern, nameon} (Components6; board origin checked to be 0,0)
  overlay      Top / Bottom Overlay tracks, arcs, fills and texts with their owner (None = free primitive),
               boxes in board mm (texts: the stroke-font ink box of tools/route/led_labels/find_spots.ink)
  origin       Board6 ORIGINX / ORIGINY
Record layouts are the ones tools/route/led_labels/find_spots.py and the investigation parser used.
"""
import hashlib
import json
import os
import struct
import sys

import olefile

HERE = os.path.dirname(os.path.abspath(__file__))
PREP = os.path.dirname(HERE)
TOOLS = os.path.abspath(os.path.join(PREP, '..', '..', '..'))
ROOT = os.path.dirname(TOOLS)
PCB = os.path.join(ROOT, 'Imported zulu_a7.PrjPcb', 'zulu_a7_fab_b.PcbDoc')
MD5 = 'e7c1957dae58028baa9ffde699cb468b'
U = 2.54e-6                      # Altium internal unit (1/10000 mil) in mm
OVERLAY = {33: 'Top Overlay', 34: 'Bottom Overlay'}


def mil(s):
    return float(s.replace('mil', '')) * 0.0254


def ink(text, x, y, rot, h, stroke):
    """Altium stroke-font ink box (find_spots.ink): rot 0 / 90 / 180 / 270 about the anchor."""
    e = stroke / 2
    w = sum((5 / 6 if c in '1I' else 1) for c in text[:-1]) * h + (1 / 3 if text[-1] in '1I' else 2 / 3) * h
    r = round(rot) % 360
    if r in (0, 90):
        return {0: (x - e, y - e, x + w + e, y + h + e), 90: (x - h - e, y - e, x + e, y + w + e)}[r]
    b = ink(text, x, y, (r - 180) % 360, h, stroke)
    return (2 * x - b[2], 2 * y - b[3], 2 * x - b[0], 2 * y - b[1])


def kv(raw):
    d = {}
    for p in raw.decode('latin-1', 'replace').strip('\x00').split('|'):
        if '=' in p:
            k, v = p.split('=', 1)
            d[k] = v
    return d


def split_ascii(s):
    i, out = 0, []
    while i + 4 <= len(s):
        n = struct.unpack_from('<I', s, i)[0]
        i += 4
        out.append(s[i:i + n])
        i += n
    return out


def records(data, nsub):
    i, out = 0, []
    while i + 5 <= len(data):
        i += 1
        subs = []
        for _ in range(nsub):
            n = struct.unpack('<I', data[i:i + 4])[0]
            subs.append(data[i + 4:i + 4 + n])
            i += 4 + n
        out.append(subs)
    return out


def read(path=PCB, check_md5=True):
    raw = open(path, 'rb').read()
    md5 = hashlib.md5(raw).hexdigest()
    if check_md5 and md5 != MD5:
        sys.exit('REFUSED: %s md5 %s, expected %s' % (path, md5, MD5))
    f = olefile.OleFileIO(path)
    comps_raw = [kv(r) for r in split_ascii(f.openstream('Components6/Data').read())]
    b6 = kv(f.openstream('Board6/Data').read())
    ox, oy = mil(b6.get('ORIGINX', '0mil')), mil(b6.get('ORIGINY', '0mil'))
    comps = {}
    for c in comps_raw:
        ref = c.get('SOURCEDESIGNATOR')
        if not ref:
            continue
        comps[ref] = {'x': round(mil(c.get('X', '0mil')) - ox, 4), 'y': round(mil(c.get('Y', '0mil')) - oy, 4),
                      'rot': round(float(c.get('ROTATION', '0').strip()), 3), 'layer': c.get('LAYER'),
                      'pattern': c.get('PATTERN'), 'nameon': c.get('NAMEON')}
    idx = [c.get('SOURCEDESIGNATOR') for c in comps_raw]

    def owner(b):
        k = struct.unpack('<H', b[7:9])[0]
        return None if k == 0xFFFF else (idx[k] if k < len(idx) else '?%d' % k)
    ov = []
    for (b,) in records(f.openstream('Tracks6/Data').read(), 1):
        if b[0] in OVERLAY:
            x1, y1, x2, y2, w = [struct.unpack('<i', b[13 + 4 * k:17 + 4 * k])[0] * U for k in range(5)]
            x1, x2, y1, y2 = x1 - ox, x2 - ox, y1 - oy, y2 - oy
            ov.append({'kind': 'track', 'layer': OVERLAY[b[0]], 'owner': owner(b), 'x1': round(x1, 4), 'y1': round(y1, 4),
                       'x2': round(x2, 4), 'y2': round(y2, 4), 'w': round(w, 4),
                       'box': [round(min(x1, x2) - w / 2, 4), round(min(y1, y2) - w / 2, 4),
                               round(max(x1, x2) + w / 2, 4), round(max(y1, y2) + w / 2, 4)]})
    for (b,) in records(f.openstream('Arcs6/Data').read(), 1):
        if b[0] in OVERLAY:
            x, y, r = [struct.unpack('<i', b[13 + 4 * k:17 + 4 * k])[0] * U for k in range(3)]
            x, y = x - ox, y - oy
            w = struct.unpack('<i', b[41:45])[0] * U
            ov.append({'kind': 'arc', 'layer': OVERLAY[b[0]], 'owner': owner(b), 'x': round(x, 4), 'y': round(y, 4),
                       'r': round(r, 4), 'w': round(w, 4),
                       'box': [round(x - r - w / 2, 4), round(y - r - w / 2, 4), round(x + r + w / 2, 4), round(y + r + w / 2, 4)]})
    for (b,) in records(f.openstream('Fills6/Data').read(), 1):
        if b[0] in OVERLAY:
            x1, y1, x2, y2 = [struct.unpack('<i', b[13 + 4 * k:17 + 4 * k])[0] * U for k in range(4)]
            x1, x2, y1, y2 = x1 - ox, x2 - ox, y1 - oy, y2 - oy
            ov.append({'kind': 'fill', 'layer': OVERLAY[b[0]], 'owner': owner(b),
                       'box': [round(min(x1, x2), 4), round(min(y1, y2), 4), round(max(x1, x2), 4), round(max(y1, y2), 4)]})
    for b, s in records(f.openstream('Texts6/Data').read(), 2):
        if b[0] not in OVERLAY:
            continue
        txt = s[1:1 + s[0]].decode('latin-1') if s else ''
        if not txt.strip():
            continue
        x, y, h = [struct.unpack('<i', b[13 + 4 * k:17 + 4 * k])[0] * U for k in range(3)]
        x, y = x - ox, y - oy
        rot = round(struct.unpack('<d', b[27:35])[0], 3)
        st = struct.unpack('<i', b[36:40])[0] * U
        o = owner(b)
        isdes = b[41] if len(b) > 41 else None
        prints = o is None or (isdes == 1 and comps.get(o, {}).get('nameon') == 'TRUE')
        ov.append({'kind': 'text', 'layer': OVERLAY[b[0]], 'owner': o, 'text': txt, 'x': round(x, 4), 'y': round(y, 4),
                   'rot': rot, 'h': round(h, 4), 'stroke': round(st, 4), 'is_designator': isdes, 'prints': prints,
                   'box': [round(v, 4) for v in ink(txt, x, y, rot, h, st)]})
    f.close()
    return {'pcb': os.path.relpath(path, ROOT).replace('\\', '/'), 'md5': md5, 'origin': [ox, oy],
            'components': comps, 'overlay': ov}


def main():
    out = read()
    json.dump(out, open(os.path.join(PREP, 'board_read.json'), 'w', newline='\n'), indent=1)
    print('md5 %s origin %s: %d components, %d overlay primitives' % (out['md5'], out['origin'], len(out['components']),
                                                                       len(out['overlay'])))
    for r in ('X1', 'X4', 'LD6', 'R136', 'R84', 'R86', 'U2'):
        print('  %-5s %s' % (r, out['components'][r]))
    for o in out['overlay']:
        if o['owner'] in ('LD6', 'R136', 'R84', 'R86', 'X1', 'X4'):
            print('  overlay owned by %s: %s %s %s' % (o['owner'], o['kind'], o['layer'], o['box']))


if __name__ == '__main__':
    main()
