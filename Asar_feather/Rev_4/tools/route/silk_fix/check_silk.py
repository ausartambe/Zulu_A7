"""check_silk.py -- proves the saved Asar Rev 4 board and its fresh CAM files carry exactly the 2026-12-25 silkscreen
fixes of plan.json and nothing else.  Read-only.  Exit status 1 on any unexplained difference.

  python -B check_silk.py [--before PcbDoc] [--saved PcbDoc] [--zip released_fab.zip] [--out CAM_DIR]

Board, stream by stream against the board before the edit (default backups/pre-silk_2026-12-25/, the PcbDoc of commit
ee0f716, md5 97dc5fc4):
  Texts6        the free Top Overlay texts differ exactly by the plan's relabels (old string at x0 out, new at x1 in);
                every other text record is byte-identical
  WideStrings6  the same strings changed, nothing else
  Tracks6       exactly one record less: X5's Top Overlay piece; Tracks6 and PrimitiveGuids headers one lower
  Arcs6         exactly the LD1 / LD2 dot records changed, and only in radius and line width
  Components6   only U1's NAMEON TRUE -> FALSE
  Regions6, ShapeBasedRegions6   the same records (order may differ): no copper changed
  bookkeeping   FileHeaderSix (file GUID), Board6 (VP.HX / VP.HY view and TIME), Nets6 (cached ROUTEDLENGTH /
                DELAYTOTAL dropped), Design Rule Checker Options6 (REPORTFILENAME), ComponentBodies6 /
                ShapeBasedComponentBodies6 (MODELID / MODEL.CHECKSUM of regenerated extruded bodies only),
                PrimitiveGuids (the removed track's GUID), Texts (uncleared font-name padding of the three legacy
                warning texts)
  every other stream byte-identical.
CAM: every Gerber and drill file in CAM_DIR (Project Outputs) against the released fabrication zip: same image except
GTO; the GTO difference is exactly the old strokes out / new strokes in (glyph model, 2 um) plus the U1 designator,
the two dots and the X5 line."""
import argparse
import json
import math
import os
import re
import struct
import sys
import zipfile
from collections import Counter

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
REV4 = os.path.abspath(HERE + '/../../..').replace(chr(92), '/')
sys.path.insert(0, HERE)
sys.path.insert(0, REV4 + '/tools/route/finish/picture')
import olefile        # noqa: E402
import plan_silk      # noqa: E402
import sk             # noqa: E402

PLAN = json.load(open(HERE + '/plan.json'))
BAD = []


def bad(s):
    BAD.append(s)
    print('  UNEXPLAINED: ' + s)


def txt_recs(d):
    out, i = [], 0
    while i < len(d):
        n = struct.unpack('<I', d[i:i + 4])[0] & 0xffffff
        out.append(dict(x.split('=', 1) for x in d[i + 4:i + 4 + n].decode('latin1').strip('\0').split('|') if '=' in x))
        i += 4 + n
    return out


def kv_diff(p, q):
    return {k: (p.get(k), q.get(k)) for k in set(p) | set(q) if p.get(k) != q.get(k)}


def board(before, saved):
    A, B = olefile.OleFileIO(before), olefile.OleFileIO(saved)
    sa, sb = {'/'.join(p) for p in A.listdir()}, {'/'.join(p) for p in B.listdir()}
    if sa != sb:
        bad('stream sets differ: %s / %s' % (sorted(sa - sb), sorted(sb - sa)))
    rd = lambda o, s: o.openstream(s).read()  # noqa: E731
    changed = sorted(s for s in sa & sb if rd(A, s) != rd(B, s))
    handled = set()
    print('changed streams: %s' % ', '.join(changed))
    # --- Texts6: decode every text, compare the free overlay texts against the plan
    TA, _ = sk.overlay(before)
    TB, LB = sk.overlay(saved)
    key = lambda t: (t['layer'], t['text'], round(t['x'], 3), round(t['y'], 3), round(t['h'], 3), round(t['w'], 3), t['rot'], t['mirror'], t['ref'])  # noqa: E731
    ca, cb = Counter(map(key, TA)), Counter(map(key, TB))
    gone, new = sorted((ca - cb).elements()), sorted((cb - ca).elements())
    want_gone = sorted(('Top Overlay', t['old'], round(t['x0'], 3), round(t['y0'], 3), round(t['h'], 3), round(t['w'], 3), 0, False, None) for t in PLAN['texts'])
    want_new = sorted(('Top Overlay', t['new'], round(t['x1'], 3), round(t['y1'], 3), round(t['h'], 3), round(t['w'], 3), 0, False, None) for t in PLAN['texts'])
    if gone != want_gone or new != want_new:
        bad('overlay texts: gone %s new %s; plan gone %s new %s' % (gone, new, want_gone, want_new))
    else:
        print('Texts6: %d texts out, %d in, exactly the plan' % (len(gone), len(new)))
    ra, rb = sk.recs(A, 'Texts6'), sk.recs(B, 'Texts6')
    if len(ra) != len(rb):
        bad('Texts6 record count %d -> %d' % (len(ra), len(rb)))
    # only the planned texts' records may differ, and in them only the string and the position: the overlay fields
    # (layer, height, stroke, rotation, mirror, owner, font, TrueType flag) must be the old record's (fix check BC-1)
    old_by = {(t['text'], round(t['x'], 3), round(t['y'], 3)): t for t in TA}
    new_by = {(t['text'], round(t['x'], 3), round(t['y'], 3)): t for t in TB}
    fields = ('layer', 'h', 'w', 'rot', 'mirror', 'ref', 'font', 'tt', 'shown')
    for t in PLAN['texts']:
        a = old_by.get((t['old'], round(t['x0'], 3), round(t['y0'], 3)))
        b = new_by.get((t['new'], round(t['x1'], 3), round(t['y1'], 3)))
        if a is None or b is None or any(a[f] != b[f] for f in fields):
            bad('relabelled text %s -> %s changed beyond string and position: %s'
                % (t['old'], t['new'], a and b and {f: (a[f], b[f]) for f in fields if a[f] != b[f]}))
    planned_old = {t['old'] for t in PLAN['texts']}
    nd = 0
    for p, q in zip(ra, rb):
        if p != q:
            txt = p[1][1:].decode('latin1')
            if txt not in planned_old:
                bad('Texts6 record of %r changed' % txt)
            nd += 1
    if nd != len(PLAN['texts']):
        bad('Texts6: %d records differ, the plan has %d' % (nd, len(PLAN['texts'])))
    print('Texts6: %d records differ (the relabelled ones), overlay fields unchanged' % nd)
    handled.add('Texts6/Data')
    # --- WideStrings6: the same strings
    def wide(d):
        """WideStrings6/Data: (uint32 index, uint32 byte length, UTF-16LE string with NUL) records"""
        out, i = Counter(), 0
        while i < len(d):
            n = struct.unpack('<I', d[i + 4:i + 8])[0]
            out[d[i + 8:i + 8 + n].decode('utf-16-le').rstrip('\0')] += 1
            i += 8 + n
        return out
    wa, wb = rd(A, 'WideStrings6/Data'), rd(B, 'WideStrings6/Data')
    ga, gb = wide(wa), wide(wb)
    if sorted((ga - gb).elements()) != sorted(t['old'] for t in PLAN['texts'] if t['old'] != t['new']) or \
            sorted((gb - ga).elements()) != sorted(t['new'] for t in PLAN['texts'] if t['old'] != t['new']):
        bad('WideStrings6: out %s in %s' % (sorted((ga - gb).elements()), sorted((gb - ga).elements())))
    else:
        print('WideStrings6: %d strings renamed, as planned' % sum((ga - gb).values()))
    handled.add('WideStrings6/Data')
    # --- Tracks6: one record less, the X5 piece
    ta, tb = Counter(tuple(r) for r in sk.recs(A, 'Tracks6')), Counter(tuple(r) for r in sk.recs(B, 'Tracks6'))
    out_, in_ = list((ta - tb).elements()), list((tb - ta).elements())
    q = PLAN['drop_lines'][0]
    ok = len(out_) == 1 and not in_
    if ok:
        r = out_[0][0]
        ox, oy = [float(re.search(r'\|ORIGIN%s=([\d.-]+)mil' % c, rd(A, 'Board6/Data').decode('latin1')).group(1)) * .0254 for c in 'XY']
        v = struct.unpack('<5i', r[13:33])
        got = (v[0] * sk.U - ox, v[1] * sk.U - oy, v[2] * sk.U - ox, v[3] * sk.U - oy)
        ok = r[0] == 33 and max(abs(a - b) for a, b in zip(got, (q['x1'], q['y1'], q['x2'], q['y2']))) < 0.002
    if not ok:
        bad('Tracks6: out %d in %d records, not just the X5 piece' % (len(out_), len(in_)))
    else:
        print('Tracks6: only X5\'s Top Overlay piece (45.37, 7.10-7.50) removed')
    for s, d in (('Tracks6/Header', -1), ('PrimitiveGuids/Header', -1)):
        na, nb = struct.unpack('<I', rd(A, s))[0], struct.unpack('<I', rd(B, s))[0]
        if nb - na != d:
            bad('%s %d -> %d' % (s, na, nb))
    pa, pb = rd(A, 'PrimitiveGuids/Data'), rd(B, 'PrimitiveGuids/Data')
    if len(pa) - len(pb) != 24:
        bad('PrimitiveGuids/Data %d -> %d bytes (one 24-byte entry expected)' % (len(pa), len(pb)))
    handled |= {'Tracks6/Data', 'Tracks6/Header', 'PrimitiveGuids/Header', 'PrimitiveGuids/Data'}
    # --- Arcs6: the two dots, radius and width only
    aa, ab = sk.recs(A, 'Arcs6'), sk.recs(B, 'Arcs6')
    nd = 0
    for p, q2 in zip(aa, ab):
        if p != q2:
            nd += 1
            u, v = p[0], q2[0]
            same = u[:21] == v[:21] and u[25:41] == v[25:41] and u[45:] == v[45:]
            r0, w0 = struct.unpack('<i', u[21:25])[0] * sk.U, struct.unpack('<i', u[41:45])[0] * sk.U
            r1, w1 = struct.unpack('<i', v[21:25])[0] * sk.U, struct.unpack('<i', v[41:45])[0] * sk.U
            if not same or abs(r0 - 0.0625) > 1e-3 or abs(w0 - 0.125) > 1e-3 or abs(r1 - 0.05) > 1e-3 or abs(w1 - 0.15) > 1e-3:
                bad('Arcs6 record changed beyond radius/width (%.4f/%.4f -> %.4f/%.4f)' % (r0, w0, r1, w1))
    dots = sorted((round(q2['x'], 3), round(q2['y'], 3), q2['ref']) for q2 in LB if q2['kind'] == 'dot' and q2['ref'] in ('LD1', 'LD2'))
    if nd != 2 or len(aa) != len(ab) or dots != [(30.55, 3.825, 'LD1'), (33.75, 3.825, 'LD2')]:
        bad('Arcs6: %d records changed, dots now %s' % (nd, dots))
    else:
        print('Arcs6: LD1 / LD2 dots r 0.0625 w 0.125 -> r 0.05 w 0.15, nothing else')
    handled.add('Arcs6/Data')
    # --- Components6
    ca6, cb6 = txt_recs(rd(A, 'Components6/Data')), txt_recs(rd(B, 'Components6/Data'))
    diffs = [(p.get('SOURCEDESIGNATOR'), kv_diff(p, q2)) for p, q2 in zip(ca6, cb6) if p != q2]
    if diffs != [('U1', {'NAMEON': ('TRUE', 'FALSE')})]:
        bad('Components6: %s' % diffs)
    else:
        print('Components6: only U1 NAMEON TRUE -> FALSE')
    handled.add('Components6/Data')
    # --- regions: same records
    for s in ('Regions6', 'ShapeBasedRegions6'):
        if Counter(tuple(r) for r in sk.recs(A, s)) != Counter(tuple(r) for r in sk.recs(B, s)):
            bad('%s records differ' % s)
        else:
            print('%s: the same %d records (order only)' % (s, len(sk.recs(B, s))))
        handled.add(s + '/Data')
    # --- bookkeeping
    allowed = {'Board6/Data': {'VP.HX', 'VP.HY', 'TIME'}, 'Design Rule Checker Options6/Data': {'REPORTFILENAME'}}
    for s, keys in allowed.items():
        if s in changed:
            ks = set()
            for p, q2 in zip(txt_recs(rd(A, s)), txt_recs(rd(B, s))):
                ks |= set(kv_diff(p, q2))
            if not ks <= keys:
                bad('%s: keys %s changed' % (s, sorted(ks - keys)))
            handled.add(s)
    na6, nb6 = txt_recs(rd(A, 'Nets6/Data')), txt_recs(rd(B, 'Nets6/Data'))
    for p, q2 in zip(na6, nb6):
        d = kv_diff(p, q2)
        if d and not (set(d) <= {'ROUTEDLENGTH', 'DELAYTOTAL'} and all(v[1] is None for v in d.values())):
            bad('Nets6 %s: %s' % (p.get('NAME'), d))
    if len(na6) != len(nb6):
        bad('Nets6 record count')
    handled.add('Nets6/Data')
    fa, fb = rd(A, 'FileHeaderSix'), rd(B, 'FileHeaderSix')
    if fa[:-38] != fb[:-38]:
        bad('FileHeaderSix differs beyond its GUID')
    handled.add('FileHeaderSix')
    U1_INDEX = [i for i, r in enumerate(ca6) if r.get('SOURCEDESIGNATOR') == 'U1'][0]
    u1_moves, u1_shape = set(), set()
    for s in ('ComponentBodies6', 'ShapeBasedComponentBodies6'):
        ba, bb = sk.recs(A, s), sk.recs(B, s)
        if len(ba) != len(bb):
            bad('%s record count' % s)
        for p, q2 in zip(ba, bb):
            if p == q2:
                continue
            u, v = p[0], q2[0]
            ku, kv = u.find(b'V7_LAYER'), v.find(b'V7_LAYER')
            nu, nv = struct.unpack('<I', u[ku - 4:ku])[0], struct.unpack('<I', v[kv - 4:kv])[0]
            pu = dict(x.split('=', 1) for x in u[ku:ku + nu].decode('latin1').strip('\0').split('|') if '=' in x)
            pv = dict(x.split('=', 1) for x in v[kv:kv + nv].decode('latin1').strip('\0').split('|') if '=' in x)
            d = kv_diff(pu, pv)
            comp = struct.unpack('<H', u[7:9])[0]
            ok_keys = {'MODELID', 'MODEL.CHECKSUM'} | ({'MODEL.2D.X', 'MODEL.2D.Y', 'MODEL.2D.ROTATION'} if comp == U1_INDEX else set())
            if u[:ku - 4] != v[:kv - 4] or u[ku + nu:] != v[kv + nv:] or not set(d) <= ok_keys:
                bad('%s body record of component %d changed: %s' % (s, comp, sorted(d)))
            elif comp == U1_INDEX and 'MODEL.2D.X' in d and s == 'ComponentBodies6':
                g = v[kv + nv:]
                pts = [struct.unpack('<2d', g[4 + 16 * j:20 + 16 * j]) for j in range(struct.unpack('<I', g[:4])[0])]
                xs, ys = [q[0] / 1e4 for q in pts], [q[1] / 1e4 for q in pts]
                u1_moves.add((s, d['MODEL.2D.X'][1], d['MODEL.2D.Y'][1], (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2))
            elif comp == U1_INDEX and 'MODEL.2D.X' in d:
                u1_shape.add((d['MODEL.2D.X'][1], d['MODEL.2D.Y'][1]))
        handled.add(s + '/Data')
    # U1's body: only its 2D reference point is rewritten (stale 1314.96 / 95.67 mil -> the centre of the body's own
    # outline); the outline vertices and heights are byte-identical (checked above)
    for s, x, y, cx, cy in u1_moves:
        if abs(float(x[:-3]) - cx) > 0.01 or abs(float(y[:-3]) - cy) > 0.01:
            bad('%s: U1 body reference point %s %s is not its outline centre %.4f %.4f mil' % (s, x, y, cx, cy))
    if {(m[1], m[2]) for m in u1_moves} != u1_shape or len(u1_moves) != 1:
        bad('U1 body reference points differ between the two body streams: %s %s' % (u1_moves, u1_shape))
    print('bodies: every extruded body has a new MODELID / MODEL.CHECKSUM only; U1\'s 2D reference point -> its outline centre')
    xa, xb = rd(A, 'Texts/Data'), rd(B, 'Texts/Data')
    if len(xa) != len(xb):
        bad('Texts/Data length')
    else:
        # three legacy 252-byte warning records; their two font-name fields (UTF-16, 64 bytes at 46 and 161 of the
        # block) hold "Arial" and then uncleared memory
        i, off = 0, []
        while i < len(xa):
            n = struct.unpack('<I', xa[i + 1:i + 5])[0]
            blk = i + 5
            off += [(blk + 46 + 12, blk + 46 + 64), (blk + 161 + 12, blk + 161 + 64)]
            i = blk + n
            m = struct.unpack('<I', xa[i:i + 4])[0]
            if xa[i:i + 4 + m] != xb[i:i + 4 + m]:
                bad('Texts/Data warning string changed')
            i += 4 + m
        stray = [j for j in range(len(xa)) if xa[j] != xb[j] and not any(a <= j < b for a, b in off)]
        if stray:
            bad('Texts/Data: %d bytes changed outside the font-name padding' % len(stray))
    handled.add('Texts/Data')
    for s in changed:
        if s not in handled:
            bad('stream %s changed' % s)


def cam(zpath, outdir):
    G = plan_silk
    sys.path.insert(0, REV4 + '/tools')
    import package_fabrication_release as R
    with zipfile.ZipFile(zpath) as z:
        names = z.namelist()
        for n in names:
            base = os.path.basename(n)
            p = os.path.join(outdir, base)
            ext = base.split('.', 1)[1] if base.startswith('asar_feather.') else base[len('asar_feather-'):]
            if base.startswith('Asar_Feather_Rev4_'):
                continue                       # the notes and via-in-pad CSV are written by the release script
            if not os.path.isfile(p):
                bad('%s is not in %s' % (base, outdir)); continue
            old, new = z.read(n), R.packaged_bytes(p)
            if ext in R.GERBER_EXTENSIONS:
                if ext != 'GTO' and old != new and R.gerber_image(old) != R.gerber_image(new):
                    bad('%s image changed' % base)
            elif ext == 'LDP':
                if old != new:
                    bad('LDP changed')
            elif ext == 'DRR':
                strip = lambda b: re.sub(rb'NCDrill File Report For:[^\r\n]*', b'', b)  # noqa: E731
                if strip(old) != strip(new):
                    bad('DRR changed beyond its date line')
            else:
                kind = R.FILE_TYPE.get(ext, 'PLATED')
                (ta, ha), (tb, hb) = R.excellon_bytes(old, kind), R.excellon_bytes(new, kind)
                hits = [Counter((round(t[k], 4), hit) for k in h for hit in h[k]) for t, h in ((ta, ha), (tb, hb))]
                if hits[0] != hits[1]:
                    bad('%s drill hits changed' % base)
        print('CAM: every Gerber but GTO has the released image; drills, LDP and DRR (but its date) unchanged')
        # GTO: stroke multiset difference
        gto_old = [n for n in names if n.upper().endswith('.GTO')][0]
        tmp = os.path.join(os.environ.get('TEMP', '.'), 'silk_check_old.GTO')
        open(tmp, 'wb').write(z.read(gto_old))
    def strokes_of(path):
        out = Counter()
        txt = open(path).read().replace('\r', '').replace('\n', '')
        ap, cur, x, y, mode = {}, None, 0.0, 0.0, 'G01'
        for m in re.finditer(r'%([^%]*)%|([^*%]+)\*', txt):
            if m.group(1) is not None:
                a = re.match(r'ADD(\d+)C,([\d.]+)', m.group(1))
                if a:
                    ap[int(a.group(1))] = float(a.group(2))
                continue
            w = m.group(2).strip()
            if w.startswith('G04') or w in ('G71', 'G75', 'M02', ''):
                continue
            if w in ('G01', 'G02', 'G03'):
                mode = w; continue
            d = re.fullmatch(r'D(\d+)', w)
            if d and int(d.group(1)) >= 10:
                cur = ap[int(d.group(1))]; continue
            c = re.fullmatch(r'(?:X(-?\d+))?(?:Y(-?\d+))?(?:I(-?\d+))?(?:J(-?\d+))?D0([123])', w)
            nx = int(c.group(1)) / 1e4 if c.group(1) else x
            ny = int(c.group(2)) / 1e4 if c.group(2) else y
            if c.group(5) == '1':
                seg = tuple(sorted([(round(x, 3), round(y, 3)), (round(nx, 3), round(ny, 3))]))
                out[(cur, mode) + seg + ((round(int(c.group(3) or 0) / 1e4, 3), round(int(c.group(4) or 0) / 1e4, 3)) if mode != 'G01' else ())] += 1
            elif c.group(5) == '3':
                out[(cur, 'F', round(nx, 3), round(ny, 3))] += 1
            x, y = nx, ny
        return out
    so, sn = strokes_of(tmp), strokes_of(os.path.join(outdir, 'asar_feather.GTO'))
    gone, came = so - sn, sn - so
    # expected: old label strokes and U1's designator out, new label strokes in (glyph model), dots and X5 line
    def label_strokes(text, x, y, h, w):
        return Counter((round(w, 4), 'G01') + tuple(sorted([(round(s[0], 3), round(s[1], 3)), (round(s[2], 3), round(s[3], 3))]))
                       for s in G.strokes(text, x, y, h, w))
    def near(a, b, tol=0.0025):
        """multiset a covered by b with coordinate tolerance; returns the unmatched rest of a"""
        rest, pool = [], list(b.elements())
        for k in a.elements():
            hit = None
            for i, q in enumerate(pool):
                if q[:2] == k[:2] and len(q) == len(k) and all(abs(u[0] - v[0]) <= tol and abs(u[1] - v[1]) <= tol for u, v in zip(q[2:4], k[2:4])):
                    hit = i; break
            if hit is None:
                rest.append(k)
            else:
                pool.pop(hit)
        return rest, pool
    exp_gone, exp_came = Counter(), Counter()
    for t in PLAN['texts']:
        exp_gone += label_strokes(t['old'], t['x0'], t['y0'], t['h'], t['w'])
        exp_came += label_strokes(t['new'], t['x1'], t['y1'], t['h'], t['w'])
    TA, _ = sk.overlay(REV4 + '/backups/pre-silk_2026-12-25/asar_feather.PcbDoc')
    u1 = [t for t in TA if t['ref'] == 'U1' and t['text'] == 'U1'][0]
    exp_gone += label_strokes('U1', u1['x'], u1['y'], u1['h'], u1['w'])
    exp_gone[(0.15, 'G01', (45.37, 7.1), (45.37, 7.5))] += 1
    r1, left1 = near(exp_gone, gone)
    r2, left2 = near(exp_came, came)
    # the two dots: an arc of the 0.125 aperture out, an arc of the 0.15 aperture in, at each dot
    dots_out = [k for k in left1 if k[0] == 0.125]
    dots_in = [k for k in left2 if k[0] == 0.15 and k[1] in ('G02', 'G03')]
    left1 = [k for k in left1 if k not in dots_out]
    left2 = [k for k in left2 if k not in dots_in]
    print('GTO: %d strokes out, %d in; predicted out %d in %d; dots out %d in %d' % (sum(gone.values()), sum(came.values()),
          sum(exp_gone.values()), sum(exp_came.values()), len(dots_out), len(dots_in)))
    if r1 or r2 or left1 or left2 or len(dots_out) != 2 or len(dots_in) != 2:
        bad('GTO difference not explained: predicted-but-missing out %s in %s; unexplained out %s in %s; dots %s %s'
            % (r1[:5], r2[:5], left1[:5], left2[:5], dots_out, dots_in))
    else:
        print('GTO: the difference is exactly the plan (labels, U1 designator, X5 piece, two dots)')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--before', default=REV4 + '/backups/pre-silk_2026-12-25/asar_feather.PcbDoc')
    ap.add_argument('--saved', default=REV4 + '/Asar_feather.PrjPcb/asar_feather.PcbDoc')
    ap.add_argument('--zip', default=REV4 + '/backups/release_2026-12-25_pre-silk/Asar_Feather_Rev4_PCBWay_Fabrication_2026-12-25_PROVISIONAL.zip')
    ap.add_argument('--out', default=REV4 + '/Asar_feather.PrjPcb/Project Outputs for asar_feather')
    a = ap.parse_args()
    board(a.before, a.saved)
    if os.path.isfile(a.zip):
        cam(a.zip, a.out)
    else:
        bad('released fabrication zip %s not found' % a.zip)
    print('FAIL: %d unexplained' % len(BAD) if BAD else 'PASS: only the planned silkscreen changes')
    sys.exit(1 if BAD else 0)


if __name__ == '__main__':
    main()
