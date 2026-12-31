"""sk.py -- overlay of the saved board (read-only) + silk part file -> printed shapes; pads, mask openings, bodies, vias; gaps"""
import olefile, struct, re, json, os, sys, math, glob
sys.dont_write_bytecode = True
S = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
R = os.path.abspath(S + '/../../../..').replace(chr(92), '/'); PCB = R + '/Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc'
sys.path[:0] = [R + '/tools', R + '/tools/route/expert']
import xp, body_check as BC
gl = xp.gl; W, H = 68.58, 25.40; U = 2.54e-6
LAY = {33: 'Top Overlay', 34: 'Bottom Overlay'}


def recs(o, s):
    d, i, out = o.openstream(s + '/Data').read(), 0, []
    while i < len(d):
        t, n = d[i], struct.unpack('<I', d[i + 1:i + 5])[0]; b = [d[i + 5:i + 5 + n]]; i += 5 + n
        if t == 5: m = struct.unpack('<I', d[i:i + 4])[0]; b.append(d[i + 4:i + 4 + m]); i += 4 + m
        out.append(b)
    return out


def overlay(path=PCB):
    """every printed object of the two overlays: texts (free, or a shown designator), tracks, arcs, fills"""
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
                 ref=c and c['SOURCEDESIGNATOR'], rec=k, font=struct.unpack('<H', b[25:27])[0], tt=b[43] if len(b) > 43 else None, raw=b[40:46].hex())
        q['shown'] = c is None or (c.get('NAMEON') != 'FALSE' and t == c['SOURCEDESIGNATOR']) or (c.get('COMMENTON') == 'TRUE' and t != c['SOURCEDESIGNATOR']); T.append(q)
    for k, r in enumerate(recs(o, 'Tracks6')):
        b = r[0]
        if b[0] in LAY:
            q = struct.unpack('<5i', b[13:33]); c = own(b); L.append(dict(kind='line', layer=LAY[b[0]], x1=q[0] * U - ox, y1=q[1] * U - oy, x2=q[2] * U - ox, y2=q[3] * U - oy, w=q[4] * U, ref=c and c['SOURCEDESIGNATOR'], rec=k))
    for k, r in enumerate(recs(o, 'Arcs6')):
        b = r[0]
        if b[0] in LAY:
            x, y, rad = struct.unpack('<3i', b[13:25]); c = own(b); L.append(dict(kind='dot', layer=LAY[b[0]], x=x * U - ox, y=y * U - oy, r=(rad + struct.unpack('<i', b[41:45])[0] / 2) * U, ref=c and c['SOURCEDESIGNATOR'], rec=k))
    for s in ('Fills6', 'Regions6', 'ShapeBasedRegions6'):
        assert not [1 for r in recs(o, s) if r[0][0] in LAY], s
    return T, L


def adv(c, h): return (5 / 6 if c in '1I' else 1) * h
def inkw(t, h): return sum(adv(c, h) for c in t[:-1]) + (1 / 3 if t[-1] in '1I' else 2 / 3) * h


def box(t):
    x, y, h, e = t['x'], t['y'], t['h'], t['w'] / 2; w = inkw(t['text'], h)
    if t['mirror']: assert t['rot'] == 0; return (x - w - e, y - e, x + e, y + h + e)
    return {0: (x - e, y - e, x + w + e, y + h + e), 90: (x - h - e, y - e, x + e, y + w + e)}[t['rot']]


def rect(b, lab, src=None): return gl.O('s', '', [(b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3])], 0.0, src, -1, lab)


def shape(q):
    if q['kind'] == 'text': return rect(box(q), "text '%s'" % q['text'], q)
    if q['kind'] == 'line':
        a, b = (q['x1'], q['y1']), (q['x2'], q['y2']); return gl.O('s', '', [a, b], q['w'] / 2, q, -1, 'line %s (%.2f,%.2f)-(%.2f,%.2f)' % (q['ref'] or q.get('owner') or 'free', *a, *b))
    return gl.O('s', '', [(q['x'], q['y'])], q['r'], q, -1, 'dot %s' % q['ref'])


def apply(T, L, P):
    """-> printed objects after the part file, the list of what is new or moved, errors"""
    err = []; T = [dict(t) for t in T]; L = [dict(l) for l in L]; new = []
    for m in P['texts']['move']:
        h = [t for t in T if t['ref'] is None and t['shown'] and t['text'] == m['text'] and t['layer'] == m['layer'] and abs(t['x'] - m['from'][0]) < .002 and abs(t['y'] - m['from'][1]) < .002 and t['rot'] == m['from'][2] % 360]
        if len(h) != 1: err.append('move %s: %d records' % (m['text'], len(h))); continue
        h[0].update(x=m['to'][0], y=m['to'][1], rot=m['to'][2]); h[0]['new'] = 'moved'; new.append(h[0])
    for a in P['texts']['add']:
        t = dict(kind='text', layer=a['layer'], text=a['text'], x=a['x'], y=a['y'], h=a['h'], w=a['w'], rot=a['rot'], mirror=a['mirror'], ref=None, shown=True, new='added'); T.append(t); new.append(t)
    for z in P['texts']['hide']:
        h = [t for t in T if t['ref'] == z['ref'] and t['text'] == z['ref'] and t['shown']]
        if len(h) != 1: err.append('hide %s: %d' % (z['ref'], len(h))); continue
        h[0]['shown'] = False
    for z in P['tracks']['remove']:
        h = [l for l in L if l['kind'] == 'line' and l['layer'] == z['layer'] and (l['ref'] or 'free') == z['owner'] and abs(l['w'] - z['w']) < .002 and
             any(all(abs(p - q) < .002 for p, q in zip((l['x1'], l['y1'], l['x2'], l['y2']), k)) for k in ((z['x1'], z['y1'], z['x2'], z['y2']), (z['x2'], z['y2'], z['x1'], z['y1'])))]
        if len(h) != 1: err.append('remove line: %d' % len(h)); continue
        L.remove(h[0])
    for a in P['tracks']['add']:
        l = dict(a, kind='line', ref=None, new='added'); L.append(l); new.append(l)
    return [t for t in T if t['shown']] + L, new, err


def world(parts=()):
    """pads (with mask openings), bodies and via lands per side of the base board + other part files"""
    M = xp.base(); e = xp.apply(M, [json.load(open(p)) for p in parts]); assert not e, e
    ex = lambda r: {'X3': .04, 'U2': 1.378 * .0254, 'U1': 0.0}.get(r, .05); obs, _ = gl.build(M, True); PADS, OPEN = {}, {}
    for s in ('Top', 'Bottom'):
        PADS[s] = [o for o in obs[s + ' Layer'] if o.k == 'p']; OPEN[s] = []
        for o in PADS[s]:
            g = ex(o.src['ref'])
            if o.n < 3: OPEN[s].append(gl.O('p', o.net, o.pts, o.r + g, o.src, o.uid, o.lab))
            else:
                cx, cy = o.src['x'], o.src['y']; sg = lambda v: (v > 1e-9) - (v < -1e-9)
                OPEN[s].append(gl.O('p', o.net, [(x + g * sg(x - cx), y + g * sg(y - cy)) for x, y in o.pts], o.r, o.src, o.uid, o.lab))
    D = json.load(open(BC.COMPS)); B = BC.build({'pads': M['pads']}, D)
    BOD = {s: [rect(b, r) for r, v in B[s].items() for b in v['body']] for s in PADS}
    VIA = {s: [v for v in M['vias'] if s + ' Layer' in v['span']] for s in PADS}
    return M, PADS, OPEN, BOD, VIA


def under(b, vias):
    """(vias whose land touches the box, centres inside, through ones among the first)"""
    q = [v for v in vias if math.hypot(max(b[0] - v['x'], 0, v['x'] - b[2]), max(b[1] - v['y'], 0, v['y'] - b[3])) < v['size'] / 2]
    return len(q), sum(b[0] < v['x'] < b[2] and b[1] < v['y'] < b[3] for v in q), sum(len(v['span']) == 6 for v in q)
