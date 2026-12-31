"""board_r6.py -- synthetic PcbDoc contents for testing the Rev 6 scripts and the comparison without Altium.  Imported by prove_rev6.py.

    eco_streams(pl)         the Rev 5 board as the ECO is expected to leave it: X3's primitives are those of the library footprint at the
                            3M's place, X3 / JP3 / JP4 texts as tools/x3_molex_sch.py writes them, X3-B still without a net
    save(doc, board)        the streams after the scripts ran in the simulator (sim_r6): what a script made new looks like a first save of
                            Altium (no cached rule values, no microvia mark), a pad is saved on its net only if the net was told
                            (Net.AddPCBObject)
    mark(streams)           tools/mark_microvias.py's effect: byte 312 = 1 on every 0.30/0.15 laser
    write(path, streams)    the same as a file, for the command line of compare_rev6.py; needs pywin32

These are my model of Altium's saves, calibrated on the real saves listed in compare_rev6.calibrate; they are not Altium output and must
never be put into a project folder.
"""
import re
import struct

import compare_rev6 as C
import pcbdoc_r6 as D
import plan_r6 as R

OLD_COMMENT = R.OLD_MPN


def pack(recs):
    return b''.join(struct.pack('<I', len(r)) + r for r in recs)


def unpack(b):
    i, out = 0, []
    while i < len(b):
        n = struct.unpack_from('<I', b, i)[0]
        out.append(b[i + 4:i + 4 + n])
        i += 4 + n
    return out


def setkey(rec, **kw):
    """change |KEY=value fields of a text record; every key must be there exactly once"""
    for k, v in kw.items():
        rec, n = re.subn((r'(?<=\|)%s=[^|\x00]*' % re.escape(k)).encode(), ('%s=%s' % (k, v)).encode('latin1').replace(chr(92).encode(), chr(92).encode() * 2), rec)
        assert n == 1, (k, n)
    return rec


def patch(b, *at):
    """at = (offset, bytes) ..."""
    b = bytearray(b)
    for o, v in at:
        b[o:o + len(v)] = v
    return bytes(b)


i4 = lambda *v: struct.pack('<%di' % len(v), *v)                         # noqa: E731
u2 = lambda v: struct.pack('<H', v)                                      # noqa: E731
mils = lambda v: '%.4f' % (v / 10000.0)                                  # noqa: E731
milstr = lambda v: (mils(v).rstrip('0').rstrip('.') or '0') + 'mil'        # noqa: E731


def body_record(b, pts, shape, net, comp, proj=None):
    """region / body record b (classic, from the library) with new vertices, as the shape based or the classic stream keeps it"""
    m = struct.unpack_from('<I', b, 18)[0]
    out = patch(b[:22 + m], (3, u2(net)), (7, u2(comp)))
    if shape:
        v = b''.join(b'\0' + i4(int(round(x)), int(round(y))) + bytes(28) for x, y in list(pts) + [pts[0]])
    else:
        v = b''.join(struct.pack('<2d', x, y) for x, y in pts)
    return out + struct.pack('<I', len(pts)) + v


def eco_streams(pl, comment=True):
    S, B = dict(pl.B.S), pl.B
    k = B.refs.index('X3')
    org, rot = [D.mil(B.comp['X3'][c]) for c in 'XY'], R.ROT_ECO

    def go(x, y):
        a, b = D.turn(x, y, rot)
        return int(round(org[0] + a)), int(round(org[1] + b))
    old = next(o for o in B.of('pad', 'X3')).raw[4]
    new = {'arc': [], 'pad': [], 'track': [], 'body': [], 'cbody': []}
    ci = u2(k)
    for t, s in pl.prims:
        if t == 2:
            n = s[0][1:].decode('latin1')
            b = s[4]
            net = '' if n == 'B' else pl.net[n]
            b = patch(b, (3, u2(B.nets.index(net) if net else 0xFFFF)), (7, ci), (13, i4(*go(D.I4(b, 13), D.I4(b, 17)))), (52, struct.pack('<d', (D.F8(b, 52) + rot) % 360)),
                      (86, old[86:94]), (101, old[101:103]))
            new['pad'].append((2, [s[0], s[1], s[2], s[3], b, s[5]]))
        elif t == 4:
            b = s[0]
            new['track'].append((4, [patch(b, (7, ci), (13, i4(*(go(D.I4(b, 13), D.I4(b, 17)) + go(D.I4(b, 21), D.I4(b, 25))))))]))
        elif t == 1:
            b = s[0]
            new['arc'].append((1, [patch(b, (7, ci), (13, i4(*go(D.I4(b, 13), D.I4(b, 17)))))]))
        elif t == 12:
            q = [go(x, y) for x, y in D.outline(s[0], False)[0]]
            new['body'].append((12, [body_record(s[0], q, True, 0xFFFF, k)]))
            new['cbody'].append((12, [body_record(s[0], q, False, 0xFFFF, k)]))
    for kind in ('arc', 'pad', 'track', 'body', 'cbody'):
        st = D.STREAM[kind] + '/Data'
        S[st] = D.join([r for r, o in zip(D.records(S[st]), B.o[kind]) if o.ref != 'X3'] + new[kind])
    S[D.STREAM['cbody'] + '/Data'] = S[D.STREAM['cbody'] + '/Data']
    desc, par, cmt, jd, jn = C.sch_texts()
    # texts: the hidden comment; WideStrings6 holds the text by index, the record a copy
    rec = []
    for r, o in zip(D.records(S['Texts6/Data']), B.o['text']):
        if comment and o.ref == 'X3' and o.name == OLD_COMMENT:
            w = D.I4(o.raw[0], 115)
            r = (5, [r[1][0], bytes([len(cmt)]) + cmt.encode('latin1')])
            S['WideStrings6/Data'] = wide(S['WideStrings6/Data'], w, cmt)
        rec.append(r)
    S['Texts6/Data'] = D.join(rec)
    # component records
    c = unpack(S['Components6/Data'])
    c[k] = setkey(c[k], PATTERN=R.PATTERN, HEIGHT=C.LIB_FIELDS['HEIGHT'], FOOTPRINTDESCRIPTION=C.LIB_FIELDS['DESCRIPTION'], SOURCEDESCRIPTION=desc[1])
    for r in ('JP3', 'JP4'):
        i = B.refs.index(r)
        c[i] = setkey(c[i], SOURCEDESCRIPTION=B.comp[r]['SOURCEDESCRIPTION'].replace(jd[0], jd[1]))
    S['Components6/Data'] = pack(c)
    S['PrimitiveParameters/Data'] = params(S['PrimitiveParameters/Data'], {k: par, **{B.refs.index(r): {'NOTE': B.params()[r][('', 'NOTE')].replace(jn[0], jn[1])} for r in ('JP3', 'JP4')}})
    return S


def wide(b, idx, text):
    i, out, hit = 0, b'', 0
    while i + 8 <= len(b):
        k, n = struct.unpack_from('<2i', b, i)
        v = b[i + 8:i + 8 + n]
        if k == idx:
            v, hit = (text + '\0').encode('utf-16-le'), hit + 1
        out += struct.pack('<2i', k, len(v)) + v
        i += 8 + n
    assert hit == 1
    return out + b[i:]


def params(b, change):
    """PrimitiveParameters: change = {component index: {name: value}} in the group without an APPURTENANCE"""
    L, i, done = unpack(b), 0, 0
    while i < len(L):
        h = D.kv(L[i])
        n, w = int(h['COUNT']), change.get(int(h['ID'].split('#')[1]), {})
        for j in range(i + 1, i + 1 + n):
            p = D.kv(L[j])
            if p['NAME'] in w and not h.get('APPURTENANCE'):
                L[j] = setkey(L[j], VALUE=w[p['NAME']].replace('=', '{}'))
                done += 1
        i += 1 + n
    assert done == sum(map(len, change.values())), 'parameters found %d' % done
    return pack(L)


def save(doc, B):
    """streams of the simulated board B (made by sim_r6.make_board from doc)"""
    S = dict(doc.S)
    prims = B.objs + [p for c in B.comps.values() for p in c.prims]
    here = {id(p.src): p for p in prims if hasattr(p, 'src')}
    fresh = [p for p in B.objs if getattr(p, 'fresh', False)]
    ni = {n: i for i, n in enumerate(doc.nets)}
    ci = {r: i for i, r in enumerate(doc.refs)}

    def net(p):
        n = p.net
        if n is None or (p.kind == 'pad' and id(p) not in n.members):
            return u2(0xFFFF)
        return u2(ni[n.name])
    trk = {o.layer: o.raw[0] for o in doc.routed()}                  # the tail of a track record names the layer a second time
    via = {o.nums[2:]: o.raw[0] for o in doc.o['via']}
    fil = next(o for o in doc.o['fill'] if o.style[0][2] == 2).raw[0]
    for kind in ('track', 'via', 'arc', 'pad', 'text', 'fill', 'sregion', 'region', 'body', 'cbody'):
        rec = []
        twin = {'region': 'sregion', 'cbody': 'body'}.get(kind)
        for r, o in zip(D.records(S[D.STREAM[kind] + '/Data']), doc.o[kind]):
            src = doc.o[twin][doc.o[kind].index(o)] if twin and o.ref else o          # the classic copy follows its shape based twin
            if twin and not o.ref:
                rec.append(r)
                continue
            p = here.get(id(src))
            if p is None:
                continue
            b = o.raw[0]
            if kind == 'track':
                b = patch(b, (0, bytes([p.layer])), (3, net(p)), (13, i4(p.x1, p.y1, p.x2, p.y2, p.width)))
            elif kind == 'via':
                b = patch(b, (3, net(p)), (13, i4(p.x, p.y, p.size, p.holesize)), (29, bytes([p.lowlayer, p.highlayer])))
            elif kind == 'arc':
                b = patch(b, (13, i4(p.xcenter, p.ycenter, p.radius)))
            elif kind == 'pad':
                q = patch(o.raw[4], (3, net(p)), (13, i4(p.x, p.y)), (52, struct.pack('<d', p.rotation % 360)))
                rec.append((2, list(o.raw[:4]) + [q, o.raw[5]]))
                continue
            elif kind == 'fill':
                b = patch(b, (13, i4(p.x1location, p.y1location, p.x2location, p.y2location)))
            elif kind == 'text':
                b = patch(b, (13, i4(p.xlocation, p.ylocation)), (len(b) - 8, i4(p.xlocation, p.ylocation)))
                if p.text != o.name:
                    S['WideStrings6/Data'] = wide(S['WideStrings6/Data'], D.I4(b, 115), p.text)
                    rec.append((5, [b, bytes([len(p.text)]) + p.text.encode('latin1')]))
                else:
                    rec.append((5, [b, o.raw[1]]))
                continue
            elif o.ref:                                              # region or body of a part: outline turned with the part
                c, d = doc.comp[o.ref], B.comps[o.ref]
                x0, y0, t = D.mil(c['X']), D.mil(c['Y']), d.rotation - float(c['ROTATION'])
                if (x0, y0, t) != (d.x, d.y, 0):
                    q = [D.turn(x - x0, y - y0, t) for x, y in o.pts]
                    q = [(x + d.x, y + d.y) for x, y in q]
                    n = struct.unpack_from('<I', b, 18)[0]
                    m = struct.unpack_from('<I', b, 22 + n)[0]
                    shape = kind in ('body', 'sregion')
                    raw = bytearray(b)
                    j = 26 + n
                    for i in range(m + 1 if shape else m):
                        x, y = q[i % len(q)]
                        raw[j:j + (9 if shape else 16)] = b[j:j + 1] + i4(int(round(x)), int(round(y))) if shape else struct.pack('<2d', x, y)
                        j += 37 if shape else 16
                    b = bytes(raw)
            rec.append((r[0], [b]))
        for p in fresh:
            if kind == p.kind == 'track':
                rec.append((4, [patch(trk[p.layer], (3, net(p)), (13, i4(p.x1, p.y1, p.x2, p.y2, p.width)), (42, u2(0xFFFF)))]))
            if kind == p.kind == 'via':
                b = patch(via[(p.lowlayer, p.highlayer)], (3, net(p)), (13, i4(p.x, p.y, p.size, p.holesize)), (46, i4(200000)), (61, bytes(4)), (67, b'\0'), (D.MARK_AT, b'\0'))
                rec.append((3, [b]))
            if kind == p.kind == 'fill':
                rec.append((6, [patch(fil, (0, bytes([p.layer, fil[1], 2 if p.iskeepout else 0])), (13, i4(p.x1location, p.y1location, p.x2location, p.y2location)), (42, u2(0xFFFF)))]))
        S[D.STREAM[kind] + '/Data'] = D.join(rec)
    c = unpack(S['Components6/Data'])
    for r, i in ci.items():
        d, e = B.comps[r], doc.comp[r]
        new = {}
        if (d.x, d.y) != (D.mil(e['X']), D.mil(e['Y'])):
            new.update(X=milstr(d.x), Y=milstr(d.y))
        if d.rotation != float(e['ROTATION']) % 360:
            new['ROTATION'] = ' %.14E' % d.rotation
        if new:
            c[i] = setkey(c[i], **new)
    S['Components6/Data'] = pack(c)
    S['Connections6/Data'] = pack([b'\x38\0\0' + u2(ni[x.net.name]) + bytes(40) for x in B.conns])
    return S


def mark(S, laser=('0.30', '0.15')):
    """microvia mark on every laser of the size, as tools/mark_microvias.py"""
    out = []
    for t, s in D.records(S['Vias6/Data']):
        b = s[0]
        if (b[29], b[30]) in D.LASER_SPANS and abs(D.mm(D.I4(b, 21)) - float(laser[0])) < 1e-4 and abs(D.mm(D.I4(b, 25)) - float(laser[1])) < 1e-4:
            b = patch(b, (D.MARK_AT, b'\1'))
        out.append((t, [b]))
    return dict(S, **{'Vias6/Data': D.join(out)})


def write(path, S):
    import pythoncom
    from win32com import storagecon as K
    m = K.STGM_CREATE | K.STGM_READWRITE | K.STGM_SHARE_EXCLUSIVE
    root = pythoncom.StgCreateDocfile(path, m, 0)
    dirs = {'': root}
    for n in sorted(S):
        p, _, leaf = n.rpartition('/')
        if p not in dirs:
            assert '/' not in p, n
            dirs[p] = root.CreateStorage(p, m, 0, 0)
        st = dirs[p].CreateStream(leaf, m, 0, 0)
        st.Write(S[n])
        st = None
    for k in [k for k in dirs if k]:
        dirs[k].Commit(0)
        dirs[k] = None
    root.Commit(0)
    root = None
    dirs.clear()
