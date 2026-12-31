"""pcbdoc_r6.py -- read a PcbDoc (read-only) into comparable objects, for the Rev 6 X3 job.  Runs nothing itself.

Every primitive keeps its whole record.  An object is split into
    kind, ref (owning part), net (by name), poly (polygon index), layer, name (pad name / text string)
    pts    its points in Altium units (1 unit = 1e-4 mil = 2.54e-6 mm)
    nums   its other measures (width, radius, angles ...)
    style  every remaining byte, with only the bytes masked that Altium rewrites by itself (VOLATILE below)
so that two boards are equal exactly when nothing but those masked bytes differs.  The masks were found by comparing consecutive
saves of this board (Rev 5 backups) and of the Asar Feather Rev 3 (the same X3 change); compare_rev6.py --calibrate runs that again.

VOLATILE  text: the bytes after the end of a font name, the WideStrings index, the second copy of the anchor point
          body: MODELID, MODEL.CHECKSUM, MODEL.2D.X / Y / ROTATION, TEXTUREROTATION, TEXTURECENTERX / Y (the outline is compared)
          via: bytes 259-274 (id of the via template); byte 312 (microvia mark) is kept apart in `mark`
CACHED    a via carries the plane clearance and mask expansion Altium worked out from the rules (bytes 46-49, 54-57, 242-245) and flags
          that they are valid (61-67); a via made by a script has none until Altium recalculates.  soft() blanks them.
          pad: bytes 126-157 (two ids)
"""
import collections
import hashlib
import math
import os
import re
import struct
import sys

sys.dont_write_bytecode = True
U = 2.54e-6
NSUB = {1: 1, 2: 6, 3: 1, 4: 1, 5: 2, 6: 1, 11: 1, 12: 1}
STREAM = {'arc': 'Arcs6', 'pad': 'Pads6', 'via': 'Vias6', 'track': 'Tracks6', 'text': 'Texts6', 'fill': 'Fills6', 'region': 'Regions6',
          'sregion': 'ShapeBasedRegions6', 'body': 'ShapeBasedComponentBodies6', 'cbody': 'ComponentBodies6'}
NAME_OF = {'sregion': 'region (shape based)', 'body': '3D body', 'cbody': '3D body (classic copy)'}
LAYER = {1: 'Top Layer', 2: 'L3-SIG', 3: 'L4-SIG', 4: 'L2-GND', 5: 'L5-VCC3V3', 32: 'Bottom Layer', 33: 'Top Overlay', 34: 'Bottom Overlay',
         35: 'Top Paste', 36: 'Bottom Paste', 37: 'Top Solder', 38: 'Bottom Solder', 56: 'Keep-Out', 57: 'Mechanical 1', 59: 'Mechanical 3',
         63: 'Mechanical 7', 69: 'Mechanical 13', 74: 'Multi-Layer'}
CODE = {'Top Layer': 1, 'L2-GND': 4, 'L3-SIG': 2, 'L4-SIG': 3, 'L5-VCC3V3': 5, 'Bottom Layer': 32}
SHORT = {1: 'T', 4: '2', 2: '3', 3: '4', 5: '5', 32: 'B'}                # the letters of the Altium copper scripts
LASER_SPANS = {(1, 4), (4, 2), (3, 5), (5, 32)}
MARK_AT = 312
CACHED = ((46, 50), (54, 58), (61, 68), (242, 246))
BODY_MASK = re.compile(r'\|(MODELID|MODEL\.CHECKSUM|MODEL\.2D\.X|MODEL\.2D\.Y|MODEL\.2D\.ROTATION|TEXTUREROTATION|TEXTURECENTERX|TEXTURECENTERY)=[^|]*')
H = lambda b, o: struct.unpack_from('<H', b, o)[0]                         # noqa: E731
I4 = lambda b, o: struct.unpack_from('<i', b, o)[0]                        # noqa: E731
F8 = lambda b, o: struct.unpack_from('<d', b, o)[0]                        # noqa: E731
Obj = collections.namedtuple('Obj', 'kind ref net poly layer name pts nums style mark raw')


def md5(path):
    with open(path, 'rb') as f:
        return hashlib.md5(f.read()).hexdigest()


def streams(path):
    import olefile
    f = olefile.OleFileIO(path)
    S = {'/'.join(x): f.openstream(x).read() for x in f.listdir()}
    f.close()
    return S


def kv(s):
    out = {}
    for item in s.rstrip(b'\0').decode('latin1').split('|'):
        k, e, v = item.partition('=')
        if e:
            out[k.upper()] = v
    return out


def texts(b, pre=0):
    """length-prefixed |KEY=VALUE| records (Rules6: a 2-byte kind before the length)"""
    i, out = 0, []
    while i + 4 + pre <= len(b):
        n = struct.unpack_from('<I', b, i + pre)[0]
        out.append(kv(b[i + pre + 4:i + pre + 4 + n]))
        i += 4 + pre + n
    if i != len(b):
        raise ValueError('text stream: %d trailing bytes' % (len(b) - i))
    return out


def records(d):
    i, out = 0, []
    while i < len(d):
        t = d[i]
        i += 1
        s = []
        for _ in range(NSUB[t]):
            n = struct.unpack_from('<I', d, i)[0]
            if i + 4 + n > len(d):
                raise ValueError('record runs over the end of the stream')
            s.append(d[i + 4:i + 4 + n])
            i += 4 + n
        out.append((t, s))
    return out


def join(recs):
    return b''.join(bytes([t]) + b''.join(struct.pack('<I', len(s)) + s for s in subs) for t, subs in recs)


def mil(s):
    """'350.3937mil' -> Altium units"""
    return int(round(float(str(s).replace('mil', '')) * 10000))


def blank(b, *ranges):
    b = bytearray(b)
    for a, z in ranges:
        if z <= len(b):
            b[a:z] = bytes(z - a)
    return bytes(b)


def font(b, at):
    """(at, 64-byte UTF-16 name): the range after its end"""
    for i in range(at, at + 64, 2):
        if b[i:i + 2] == b'\0\0':
            return (i, at + 64)
    return (at + 64, at + 64)


def outline(b, shape):
    """vertices of a region / body record: ([(x, y)], [radius], properties)"""
    m = struct.unpack_from('<I', b, 18)[0]
    prop, j = b[22:22 + m].rstrip(b'\0').decode('latin1'), 22 + m
    pts, rad = [], []

    def ring(j, curve):
        n = struct.unpack_from('<I', b, j)[0]
        j += 4
        for _ in range(n + 1 if curve else n):
            if curve:
                r, x, y = b[j], I4(b, j + 1), I4(b, j + 5)
                rad.append(I4(b, j + 17) if r else 0)
                j += 37
            else:
                x, y = struct.unpack_from('<2d', b, j)
                j += 16
            pts.append((x, y))
        return j
    j = ring(j, shape)
    if len(pts) > 3 and pts[-1] == pts[0]:               # some records repeat the first vertex at the end
        pts.pop()
    holes = 0
    while j + 4 <= len(b):
        j = ring(j, False)
        holes += 1
    return pts, rad, prop, holes, len(b) - j


def decode(kind, s, nets, refs, wide=None):
    b = s[4] if kind == 'pad' else s[0]
    net, poly, cp = H(b, 3), H(b, 5), H(b, 7)
    hd = dict(kind=kind, net=nets[net] if net != 0xFFFF else '', poly=None if poly == 0xFFFF else poly, layer=b[0],
              ref=refs[cp] if cp != 0xFFFF else '', name='', mark=None, raw=s)
    z, rest = blank(b, (3, 5), (7, 9)), ()
    if kind == 'track':
        pts, nums = [(I4(b, 13), I4(b, 17)), (I4(b, 21), I4(b, 25))], (I4(b, 29),)
        z = blank(z, (5, 7), (13, 33))
    elif kind == 'arc':
        a1, a2 = F8(b, 25), F8(b, 33)
        full = abs(abs(a2 - a1) - 360) < 1e-6
        pts, nums = [(I4(b, 13), I4(b, 17))], (I4(b, 21), I4(b, 41), 'full' if full else a1 % 360, 'full' if full else a2 % 360)
        z = blank(z, (5, 7), (13, 45))
    elif kind == 'via':
        pts, nums = [(I4(b, 13), I4(b, 17))], (I4(b, 21), I4(b, 25), b[29], b[30])
        hd['mark'] = b[MARK_AT]
        z = blank(z, (5, 7), (13, 31), (259, 275), (MARK_AT, MARK_AT + 1))
    elif kind == 'fill':
        x, y = sorted((I4(b, 13), I4(b, 21))), sorted((I4(b, 17), I4(b, 25)))
        pts, nums = [(x[0], y[0]), (x[1], y[1])], (round(F8(b, 29), 6),)
        z = blank(z, (5, 7), (13, 37))
    elif kind == 'pad':
        hd['name'] = s[0][1:].decode('latin1')
        pts, nums = [(I4(b, 13), I4(b, 17))], (round(F8(b, 52) % 360, 6),)
        z = blank(z, (5, 7), (13, 21), (52, 60), (126, 158))
        rest = (s[1], s[2], s[3], s[5])
    elif kind == 'text':
        w = I4(b, 115)
        pas = s[1][1:].decode('latin1') if s[1] else ''
        hd['name'] = (wide or {}).get(w, pas)
        if len(pas) < 255 and hd['name'] != pas:
            raise ValueError('text %r: WideStrings6 says %r' % (pas, hd['name']))
        pts, nums = [(I4(b, 13), I4(b, 17))], (I4(b, 21), I4(b, 36), round(F8(b, 27) % 360, 6), b[35], b[40], b[41])
        n = len(b)                                        # height, stroke, rotation, mirror, is comment, is designator
        z = blank(z, (5, 7), (13, 25), (27, 42), font(b, 46), (115, 119), (124, 132), font(b, 161), (n - 8, n))
    else:
        pts, rad, prop, holes, tail = outline(b, kind in ('sregion', 'body'))
        assert tail == 0, (kind, tail)
        if kind in ('body', 'cbody'):
            prop = BODY_MASK.sub('', prop)
        nums = (holes,) + tuple(sorted(rad))
        z = blank(b[:18], (3, 5), (5, 7), (7, 9)) + prop.encode('latin1')
    return Obj(pts=tuple(pts), nums=nums, style=(z,) + tuple(rest), **hd)


def cached(o):
    """a via whose rule values Altium has worked out"""
    return o.raw[0][61] == 1


def soft(o):
    return (blank(o.style[0], *CACHED),) + o.style[1:]


class Doc(object):
    """one board; src = path or {stream name: bytes}"""

    def __init__(self, src):
        S = self.S = src if isinstance(src, dict) else streams(src)
        g = lambda n: S.get(n + '/Data', b'')             # noqa: E731
        self.nets = [n['NAME'] for n in texts(g('Nets6'))]
        self.netrecs = texts(g('Nets6'))
        self.comps = texts(g('Components6'))
        self.refs = [c.get('SOURCEDESIGNATOR', '#%d' % i) for i, c in enumerate(self.comps)]
        self.comp = dict(zip(self.refs, self.comps))
        if len(self.comp) != len(self.comps):
            raise ValueError('a designator is used twice')
        self.wide, i, w = {}, 0, g('WideStrings6')
        while i + 8 <= len(w):
            k, n = struct.unpack_from('<2i', w, i)
            self.wide[k] = w[i + 8:i + 8 + n].decode('utf-16-le').rstrip('\0')
            i += 8 + n
        self.o = {k: [decode(k, s, self.nets, self.refs, self.wide) for _, s in records(g(st))] for k, st in STREAM.items()}
        b = self.board = texts(g('Board6'))[0]
        self.origin = (mil(b.get('ORIGINX', '0mil')), mil(b.get('ORIGINY', '0mil')))
        c, i = g('Connections6'), 0
        self.rats = []
        while i + 4 <= len(c):
            n = struct.unpack_from('<I', c, i)[0]
            k = H(c, i + 4 + 3)
            self.rats.append(self.nets[k] if k < len(self.nets) else '')
            i += 4 + n

    def of(self, kind, ref):
        return [o for o in self.o[kind] if o.ref == ref]

    def routed(self):
        """routed copper tracks: the six copper layers, not part of a component, not a polygon's and not a keep-out"""
        return [o for o in self.o['track'] if o.layer in SHORT and o.ref == '' and o.poly is None and o.style[0][2] != 2]

    def params(self):
        """{ref: {(group, name): value}} of PrimitiveParameters"""
        R, out, i = texts(self.S.get('PrimitiveParameters/Data', b'')), {r: {} for r in self.refs}, 0
        while i < len(R):
            h = R[i]
            k = int(re.fullmatch(r'Component#(\d+)', h['ID']).group(1))
            if self.comps[k].get('UNIQUEID') != h['PRIMITIVEID']:
                raise ValueError('PrimitiveParameters: %s is not component %d' % (h['PRIMITIVEID'], k))
            for p in R[i + 1:i + 1 + int(h['COUNT'])]:
                out[self.refs[k]][(h.get('APPURTENANCE', ''), p['NAME'])] = p.get('VALUE', '').replace('{}', '=')
            i += 1 + int(h['COUNT'])
        return out


def um(v):
    """Altium units -> 0.1 um, as the scripts' Round(CoordToMMs(v) * 10000); a tie (v = 2500 mod 5000) must be excluded by the caller"""
    return (254 * v + 5000) // 10000


def tie(v):
    return v % 5000 == 2500


def mm(v):
    return v * U


def units(v):
    """mm -> Altium units, as MMsToCoord"""
    return int(round(v / U))


def tkey(o):
    (a, b), (c, d) = [(um(x), um(y)) for x, y in o.pts]
    if (a, b) > (c, d):
        a, b, c, d = c, d, a, b
    return '%s|%s|%d|%d|%d|%d|%d' % (o.net, SHORT[o.layer], um(o.nums[0]), a, b, c, d)


def vkey(o):
    return '%s|%d|%d|%d|%d|%s|%s' % (o.net, um(o.pts[0][0]), um(o.pts[0][1]), um(o.nums[1]), um(o.nums[0]), SHORT[o.nums[2]], SHORT[o.nums[3]])


def turn(x, y, rot):
    """quarter turns counter-clockwise; rot a multiple of 90"""
    k = int(round(rot / 90.0)) % 4
    assert abs(rot - 90.0 * round(rot / 90.0)) < 1e-6, rot
    return [(x, y), (-y, x), (-x, -y), (y, -x)][k]


def near(a, b, tol):
    return math.hypot(a[0] - b[0], a[1] - b[1]) <= tol


def shape_near(p, q, tol):
    """two point lists describe the same points (any start, any direction)"""
    if len(p) != len(q):
        return False
    q = list(q)
    for a in p:
        k = [i for i, b in enumerate(q) if max(abs(a[0] - b[0]), abs(a[1] - b[1])) <= tol]
        if not k:
            return False
        q.pop(k[0])
    return True


def show(o):
    """one line for a message"""
    t = {'': ''}.get(o.net, ' net ' + o.net)
    if o.kind == 'track':
        (a, b), (c, d) = o.pts
        return 'track %s%s %.4f wide (%.4f, %.4f)-(%.4f, %.4f)%s' % (LAYER.get(o.layer, o.layer), t, mm(o.nums[0]), mm(a), mm(b), mm(c), mm(d), o.ref and ' of ' + o.ref)
    x, y = o.pts[0]
    if o.kind == 'via':
        return 'via%s (%.4f, %.4f) %.2f/%.2f %s-%s' % (t, mm(x), mm(y), mm(o.nums[0]), mm(o.nums[1]), LAYER[o.nums[2]], LAYER[o.nums[3]])
    if o.kind == 'fill':
        return 'fill %s%s [%.4f, %.4f, %.4f, %.4f]%s' % (LAYER.get(o.layer, o.layer), t, mm(x), mm(y), mm(o.pts[1][0]), mm(o.pts[1][1]), ' keep-out' if o.style[0][2] == 2 else '')
    if o.kind == 'pad':
        b = o.raw[4]
        return 'pad %s-%s%s (%.4f, %.4f) %.4f x %.4f rot %g' % (o.ref, o.name, t, mm(x), mm(y), mm(I4(b, 21)), mm(I4(b, 25)), o.nums[0])
    if o.kind == 'text':
        return 'text %r %s (%.4f, %.4f)%s' % (o.name, LAYER.get(o.layer, o.layer), mm(x), mm(y), o.ref and ' of ' + o.ref)
    if o.kind == 'arc':
        return 'arc %s (%.4f, %.4f) r %.3f%s' % (LAYER.get(o.layer, o.layer), mm(x), mm(y), mm(o.nums[0]), o.ref and ' of ' + o.ref)
    xs, ys = [p[0] for p in o.pts], [p[1] for p in o.pts]
    return '%s %s%s [%.4f, %.4f, %.4f, %.4f]%s' % (NAME_OF.get(o.kind, o.kind), LAYER.get(o.layer, o.layer), t, mm(min(xs)), mm(min(ys)), mm(max(xs)), mm(max(ys)), o.ref and ' of ' + o.ref)


def footprint(lib, name):
    """primitives of one library footprint as (type, sub-records)"""
    d = (lib if isinstance(lib, dict) else streams(lib))[name + '/Data']
    i = 4 + struct.unpack_from('<I', d, 0)[0]
    if d[5:i].decode('latin1') != name:
        raise ValueError('%s: the stream is named %r' % (name, d[5:i]))
    return records(d[i:])


def exists(*parts):
    p = os.path.join(*parts)
    return p if os.path.isfile(p) else None
