"""study_native.py -- inventory of the native PcbDoc records an east-edge cut (2.75 -> 2.70 in) and a J1 move touch
(Fab B Rev 4, 2026-12-11).  Read-only: give it a SCRATCH COPY of the PcbDoc.

    python -B tools/route/rev4/j1/study_native.py <PcbDoc copy> <out_dir> [--east-from 55.0]

Reads (olefile): Board6 (outline vertices, origin, mechanical layer names / enables), BoardRegions (layer-stack region),
Polygons6 (pour outlines and settings), Rules6 (every rule; the edge / outline / keep-out / component ones flagged),
Tracks6 / Arcs6 / Fills6 / Texts6 / Regions6 / ShapeBasedRegions6 / ComponentBodies6 / Dimensions6 on EVERY layer, with
the owning component.  Writes <out_dir>/native_inventory.json and native_inventory.txt: every FREE (not component-owned)
non-copper primitive whose extent reaches x >= east_from, every primitive owned by J1, every primitive of any kind that
touches the old east edge line x = 69.85, the polygon pullback per edge, and the rule list.
"""
import json
import os
import re
import struct
import sys
from collections import Counter, defaultdict

import olefile

sys.dont_write_bytecode = True
U = 2.54e-6                      # 1 internal unit = 1e-4 mil = 2.54e-6 mm
OLD_E, H = 69.85, 25.40
LAYER_NAMES = {1: 'Top Layer', 2: 'L3-SIG', 3: 'L4-SIG', 4: 'L2-GND', 5: 'L5-VCC3V3', 32: 'Bottom Layer',
               33: 'Top Overlay', 34: 'Bottom Overlay', 35: 'Top Paste', 36: 'Bottom Paste', 37: 'Top Solder',
               38: 'Bottom Solder', 55: 'Drill Guide', 56: 'Keep-Out Layer', 73: 'Drill Drawing', 74: 'Multi-Layer'}
for k in range(16):
    LAYER_NAMES[57 + k] = 'Mechanical %d' % (k + 1)
COPPER = (1, 2, 3, 4, 5, 32)
SUBRECS = {1: 1, 2: 6, 3: 1, 4: 1, 5: 2, 6: 1, 11: 1, 12: 1}


def i32(b, o):
    return struct.unpack('<i', b[o:o + 4])[0]


def dbl(b, o):
    return struct.unpack('<d', b[o:o + 8])[0]


def records(data):
    i = 0
    while i + 5 <= len(data):
        t = data[i]
        n = SUBRECS.get(t, 1)
        i += 1
        subs = []
        for _ in range(n):
            ln = struct.unpack('<I', data[i:i + 4])[0]
            subs.append(data[i + 4:i + 4 + ln])
            i += 4 + ln
        yield t, subs


def props(s):
    return dict(x.split('=', 1) for x in s.strip('|').split('|') if '=' in x)


def kvs(f, stream, key):
    d = f.openstream(stream).read().decode('latin-1', 'replace')
    return [props(r) for r in d.split(chr(0)) if key in r]


def mil(v):
    v = (v or '0mil').strip()
    if v.endswith('mil'):
        return float(v[:-3]) * 0.0254
    if v.endswith('mm'):
        return float(v[:-2])
    return float(v) * 0.0254


def verts(p):
    out, k = [], 0
    while 'VX%d' % k in p:
        out.append((int(p.get('KIND%d' % k, '0')), round(mil(p['VX%d' % k]), 4), round(mil(p['VY%d' % k]), 4)))
        k += 1
    return out


def region_props(b):
    """Regions6 / ShapeBasedRegions6 record (KiCad ARegion): layer, flags, net, polygon, component, holecount, then a
    property string and the vertices (plain: doubles; shape-based: extended vertices)"""
    layer, keep = b[0], b[2] == 2
    net, poly, comp = struct.unpack('<h', b[3:5])[0], struct.unpack('<H', b[5:7])[0], struct.unpack('<H', b[7:9])[0]
    holes = struct.unpack('<H', b[14:16])[0]
    ln = struct.unpack('<I', b[18:22])[0]
    pr = props(b[22:22 + ln].decode('latin-1', 'replace').rstrip(chr(0)))
    return layer, keep, net, poly, comp, holes, pr, 22 + ln


def region_pts(b, o, extended):
    n = struct.unpack('<I', b[o:o + 4])[0]
    o += 4
    pts = []
    if extended:
        for _ in range(n + 1):
            # isRound u8, radius u32, startangle d, endangle d, x i32, y i32, cx i32, cy i32
            x, y = i32(b, o + 1 + 4 + 16), i32(b, o + 1 + 4 + 16 + 4)
            pts.append((round(x * U, 4), round(y * U, 4)))
            o += 1 + 4 + 16 + 16
    else:
        for _ in range(n):
            pts.append((round(dbl(b, o) * U, 4), round(dbl(b, o + 8) * U, 4)))
            o += 16
    return pts


def main():
    pcb, out = sys.argv[1], sys.argv[2]
    east = float(sys.argv[sys.argv.index('--east-from') + 1]) if '--east-from' in sys.argv else 55.0
    os.makedirs(out, exist_ok=True)
    f = olefile.OleFileIO(pcb)
    comps = kvs(f, 'Components6/Data', 'PATTERN=')
    refs = [c.get('SOURCEDESIGNATOR') for c in comps]
    nets = [kv.get('NAME') for kv in kvs(f, 'Nets6/Data', 'NAME=')]

    def owner(ci):
        return None if ci == 0xFFFF or ci >= len(refs) else refs[ci]
    rep = {'pcb': pcb}
    b6 = f.openstream('Board6/Data').read().decode('latin-1')
    bp = {}
    for rec in b6.split(chr(0)):
        if '=' in rec:
            for k, v in props(rec).items():
                bp.setdefault(k, v)
    rep['board_origin'] = (bp.get('ORIGINX'), bp.get('ORIGINY'))
    rep['board_outline'] = verts(bp)
    rep['mech_layers'] = {LAYER_NAMES.get(57 + k): {'name': bp.get('LAYER%dNAME' % (57 + k)),
                                                  'enabled': bp.get('LAYER%dMECHENABLED' % (57 + k))} for k in range(16)}
    # board regions (layer-stack region)
    br = f.openstream('BoardRegions/Data').read()
    regs = []
    for t, (b,) in records(br):
        layer, keep, net, poly, comp, holes, pr, o = region_props(b)
        regs.append({'name': pr.get('NAME'), 'layer': pr.get('LAYER'), 'cutout': pr.get('ISBOARDCUTOUT'),
                     'kind': pr.get('OBJECTKIND'), 'points_mm': region_pts(b, o, False)})
    rep['board_regions'] = regs
    # polygons
    pols = []
    for p in kvs(f, 'Polygons6/Data', 'POLYGONTYPE='):
        v = verts(p)
        xs, ys = [q[1] for q in v], [q[2] for q in v]
        name = ''.join(chr(int(c)) for c in p.get('NAME', '').split(',') if c.strip().isdigit())
        pols.append({'name': name, 'layer': p.get('LAYER'), 'net': nets[int(p['NET'])] if p.get('NET', '-1').lstrip('-').isdigit()
                     and int(p['NET']) >= 0 else None, 'vertices_mm': v,
                     'pullback_mm': {'W': round(min(xs), 4), 'S': round(min(ys), 4), 'E': round(OLD_E - max(xs), 4),
                                     'N': round(H - max(ys), 4)},
                     'settings': {k: p.get(k) for k in ('POURINDEX', 'POUROVER', 'REMOVEDEAD', 'HATCHSTYLE', 'GRIDSIZE',
                                                       'TRACKWIDTH', 'MINPRIMLENGTH', 'REMOVENECKS', 'POUROVERSTYLE',
                                                       'IGNOREVIOLATIONS', 'KEEPOUT', 'POLYGONTYPE')}})
    rep['polygons'] = pols
    # rules
    rules = kvs(f, 'Rules6/Data', 'RULEKIND=')
    rrows = []
    for r in rules:
        row = {k: r.get(k) for k in ('NAME', 'RULEKIND', 'ENABLED', 'PRIORITY', 'SCOPE1EXPRESSION', 'SCOPE2EXPRESSION')}
        vals = {k: v for k, v in r.items() if k not in row and k not in ('SELECTION', 'LAYER', 'LOCKED', 'POLYGONOUTLINE',
                                                                        'USERROUTED', 'KEEPOUT', 'UNIONINDEX', 'UNIQUEID',
                                                                        'COMMENT', 'DEFINEDBYLOGICALDOCUMENT', 'NETSCOPE',
                                                                        'LAYERKIND', 'PRIMITIVELOCK')}
        row['values'] = vals
        s = json.dumps(r).lower()
        row['edge_related'] = any(w in s for w in ('outline', 'edge', 'keepout', 'keep-out', 'cutout', 'board'))
        rrows.append(row)
    rep['rules'] = rrows
    # primitives
    prims = []
    for t, (b,) in records(f.openstream('Tracks6/Data').read()):
        ci = struct.unpack('<H', b[7:9])[0]
        x1, y1, x2, y2, w = (i32(b, o) * U for o in (13, 17, 21, 25, 29))
        prims.append({'kind': 'track', 'layer': b[0], 'ref': owner(ci), 'keepout': b[2] == 2,
                      'net': nets[struct.unpack('<h', b[3:5])[0]] if struct.unpack('<h', b[3:5])[0] >= 0 else None,
                      'poly': struct.unpack('<H', b[5:7])[0], 'geom': [round(v, 4) for v in (x1, y1, x2, y2, w)],
                      'box': [min(x1, x2) - w / 2, min(y1, y2) - w / 2, max(x1, x2) + w / 2, max(y1, y2) + w / 2]})
    for t, (b,) in records(f.openstream('Arcs6/Data').read()):
        ci = struct.unpack('<H', b[7:9])[0]
        cx, cy, r, w = i32(b, 13) * U, i32(b, 17) * U, i32(b, 21) * U, i32(b, 41) * U
        prims.append({'kind': 'arc', 'layer': b[0], 'ref': owner(ci), 'keepout': b[2] == 2,
                      'net': nets[struct.unpack('<h', b[3:5])[0]] if struct.unpack('<h', b[3:5])[0] >= 0 else None,
                      'poly': struct.unpack('<H', b[5:7])[0],
                      'geom': [round(cx, 4), round(cy, 4), round(r, 4), round(dbl(b, 25), 3), round(dbl(b, 33), 3), round(w, 4)],
                      'box': [cx - r - w / 2, cy - r - w / 2, cx + r + w / 2, cy + r + w / 2]})
    for t, (b,) in records(f.openstream('Fills6/Data').read()):
        ci = struct.unpack('<H', b[7:9])[0]
        x1, y1, x2, y2 = (i32(b, o) * U for o in (13, 17, 21, 25))
        prims.append({'kind': 'fill', 'layer': b[0], 'ref': owner(ci), 'keepout': b[2] == 2,
                      'net': nets[struct.unpack('<h', b[3:5])[0]] if struct.unpack('<h', b[3:5])[0] >= 0 else None,
                      'geom': [round(v, 4) for v in (x1, y1, x2, y2)] + [round(dbl(b, 29), 3)],
                      'box': [min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)]})
    for k, (t, (b, s)) in enumerate(records(f.openstream('Texts6/Data').read())):
        ci = struct.unpack('<H', b[7:9])[0]
        x, y, h = i32(b, 13) * U, i32(b, 17) * U, i32(b, 21) * U
        txt = s[1:1 + s[0]].decode('latin-1', 'replace') if s else ''
        rot = round(dbl(b, 27), 3) % 360
        n = len(txt)
        wd = max(n - 1, 0) * h + 0.667 * h
        box = [x, y, x + wd, y + h] if rot == 0 else [x - wd, y - h, x + wd, y + h]
        prims.append({'kind': 'text', 'idx': k, 'layer': b[0], 'ref': owner(ci), 'text': txt, 'is_designator': b[41] == 1,
                      'geom': [round(x, 4), round(y, 4), round(h, 4), rot, b[35], round(i32(b, 36) * U, 4)], 'box': box})
    for stream, ext in (('Regions6/Data', False), ('ShapeBasedRegions6/Data', True)):
        for t, (b,) in records(f.openstream(stream).read()):
            try:
                layer, keep, net, poly, comp, holes, pr, o = region_props(b)
                pts = region_pts(b, o, ext)
            except Exception as e:          # noqa: BLE001
                prims.append({'kind': 'region?', 'stream': stream, 'error': str(e)})
                continue
            if not pts:
                continue
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            prims.append({'kind': 'region' if not ext else 'sbregion', 'layer': layer, 'ref': owner(comp), 'keepout': keep,
                          'net': nets[net] if 0 <= net < len(nets) else None, 'poly': poly, 'holes': holes,
                          'kindprop': pr.get('KIND'), 'npts': len(pts),
                          'box': [min(xs), min(ys), max(xs), max(ys)]})
    for t, (b,) in records(f.openstream('ComponentBodies6/Data').read()):
        try:
            layer = b[0]
            comp = struct.unpack('<H', b[7:9])[0]
            ln = struct.unpack('<I', b[18:22])[0]
            pr = props(b[22:22 + ln].decode('latin-1', 'replace').rstrip(chr(0)))
            pts = region_pts(b, 22 + ln, False)
        except Exception as e:          # noqa: BLE001
            prims.append({'kind': 'body?', 'error': str(e)})
            continue
        xs, ys = [p[0] for p in pts] or [0], [p[1] for p in pts] or [0]
        prims.append({'kind': 'body', 'layer': layer, 'ref': owner(comp), 'npts': len(pts),
                      'box': [min(xs), min(ys), max(xs), max(ys)],
                      'props': {k: pr.get(k) for k in ('MODELID', 'MODEL.NAME', 'BODYPROJECTION', 'OVERALLHEIGHT',
                                                       'STANDOFFHEIGHT', 'MODEL.2D.X', 'MODEL.2D.Y', 'MODEL.2D.ROTATION',
                                                       'MODEL.3D.DZ', 'IDENTIFIER', 'MODEL.MODELTYPE', 'BODYCOLOR3D')},
                      'raw_keys': sorted(pr)[:60]})
    f.close()
    for p in prims:
        if 'box' in p:
            p['box'] = [round(v, 4) for v in p['box']]
        p['layer_name'] = LAYER_NAMES.get(p.get('layer'), str(p.get('layer')))
    rep['counts'] = {k: dict(Counter(p['layer_name'] for p in prims if p['kind'] == k)) for k in sorted({p['kind'] for p in prims})}

    def reaches_east(p):
        return 'box' in p and p['box'][2] >= east
    copper_ids = set(COPPER)
    free_east = [p for p in prims if reaches_east(p) and p.get('ref') is None and p.get('layer') not in copper_ids
                 and not (p['kind'] in ('region', 'sbregion') and p.get('poly', 0xFFFF) != 0xFFFF)]
    j1 = [p for p in prims if p.get('ref') == 'J1']
    on_edge = [p for p in prims if 'box' in p and p['box'][2] >= OLD_E - 0.3]
    poured = [p for p in prims if p['kind'] in ('region', 'sbregion', 'track', 'arc') and p.get('poly', 0xFFFF) != 0xFFFF]
    rep['free_noncopper_east'] = free_east
    rep['j1_owned'] = j1
    rep['reaching_old_edge_minus_0.3'] = [p for p in on_edge if p.get('poly', 0xFFFF) == 0xFFFF]
    rep['poured_primitives'] = {'count': len(poured), 'by_layer': dict(Counter(p['layer_name'] for p in poured)),
                                'east_max_x': max((p['box'][2] for p in poured if 'box' in p), default=None)}
    rep['east_from'] = east
    json.dump(rep, open(os.path.join(out, 'native_inventory.json'), 'w', newline='\n'), indent=1, default=str)
    L = ['native inventory of %s' % pcb, 'board origin %s; outline %s' % (rep['board_origin'], rep['board_outline']),
         'board regions: %s' % regs]
    for p in pols:
        L.append('polygon %s layer %s net %s pullback %s vertices %s settings %s' % (p['name'], p['layer'], p['net'], p['pullback_mm'],
                                                                                   p['vertices_mm'], p['settings']))
    L.append('mechanical layers enabled: %s' % {k: v['name'] for k, v in rep['mech_layers'].items() if v['enabled'] == 'TRUE'})
    L.append('primitive counts by kind / layer: %s' % rep['counts'])
    L.append('poured (polygon-owned) primitives: %s' % rep['poured_primitives'])
    L.append('FREE non-copper primitives reaching x >= %.2f: %d' % (east, len(free_east)))
    for p in free_east:
        L.append('   %-7s %-16s %s %s' % (p['kind'], p['layer_name'], p.get('geom') or p.get('npts'), p.get('text', '')))
    L.append('J1-owned primitives: %d' % len(j1))
    for p in j1:
        L.append('   %-7s %-16s %s box %s %s' % (p['kind'], p['layer_name'], p.get('geom') or p.get('npts'), p['box'],
                                                p.get('props', '') or p.get('text', '')))
    L.append('non-poured primitives (any layer, any owner) reaching x >= %.2f: %d' % (OLD_E - 0.3, len(rep['reaching_old_edge_minus_0.3'])))
    for p in rep['reaching_old_edge_minus_0.3']:
        L.append('   %-7s %-16s ref %s %s box %s' % (p['kind'], p['layer_name'], p.get('ref'), p.get('geom') or p.get('npts'), p['box']))
    L.append('rules (%d):' % len(rrows))
    for r in rrows:
        L.append('   %s%-34s %-28s en %-5s pri %-3s %s | %s %s' % ('*' if r['edge_related'] else ' ', r['NAME'], r['RULEKIND'],
                                                                r['ENABLED'], r['PRIORITY'], r['SCOPE1EXPRESSION'],
                                                                r['SCOPE2EXPRESSION'], json.dumps(r['values'])[:260]))
    open(os.path.join(out, 'native_inventory.txt'), 'w', newline='\n').write('\n'.join(L) + '\n')
    print('\n'.join(L[:12]))
    print('... %d lines -> %s' % (len(L), os.path.join(out, 'native_inventory.txt')))


if __name__ == '__main__':
    main()
