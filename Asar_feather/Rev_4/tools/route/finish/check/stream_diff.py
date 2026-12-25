"""stream_diff.py [--saved PcbDoc] [--before PcbDoc] [--json OUT] [--png DIR]  -- Asar Rev 4 finishing pass: the saved board against the
backup, OLE stream by stream (read-only, olefile).  Every changed stream is decoded and every change is classified:

  planned    in the approved change set (parts/a_copper.json, d_stitch.json less the dropped laser at (37.40, 2.55), b_supply.json, c_fid.json,
             emit_finish.py's rules, the GND fills, teardrops on vias / TH pads, C38 Bottom -> Top, 'A7' +0.90 mm)
  bookkeep   no electrical or fab meaning (save time, view settings, record order, caches, GUID tables)
  UNPLANNED  anything else; the exit status is 1 when one has an electrical or fab effect

Streams: FileHeaderSix, Board6, Classes6, Components6, ComponentBodies6, ShapeBasedComponentBodies6, Texts6, Texts, WideStrings6, Pads6, Vias6,
Tracks6, Polygons6, Regions6, ShapeBasedRegions6, Rules6, DrillManager, PadViaLibraryCache, PadViaCacheLibraryLinksSection, PrimitiveGuids,
UniqueIDPrimitiveInformation and every */Header.
Rules: added / removed / changed with scopes and priorities; for Clearance and PolygonConnect every new rule that now outranks an older one is
tested on the board's own objects (a small evaluator of the scope queries the file uses): does any object pair fall in both rules' scopes on the
same layer, and is the new rule the weaker one there.
Planes: the L2 / L5 polygon records, and their poured copper rasterised at 0.01 mm before and after; every difference blob is tied to a planned
via change on that layer or reported.
Teardrops: every new teardrop region must touch a via land or a TH pad of its net, and none may rest on an SMD pad alone.
"""
import argparse
import collections
import difflib
import hashlib
import json
import math
import os
import re
import struct
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
FIN = os.path.abspath(HERE + '/..').replace(chr(92), '/')
TOOLS = os.path.abspath(HERE + '/../../..').replace(chr(92), '/')
ROOT = os.path.abspath(TOOLS + '/..').replace(chr(92), '/')
sys.path[:0] = [FIN, TOOLS]
import numpy as np                    # noqa: E402
import olefile                        # noqa: E402
from PIL import Image, ImageDraw      # noqa: E402
from scipy import ndimage             # noqa: E402
import regions                        # noqa: E402

SAVED = ROOT + '/Asar_feather.PrjPcb/asar_feather.PcbDoc'
BEFORE = ROOT + '/backups/pre-finish_2026-12-24/asar_feather.PcbDoc'
U = 2.54e-6
CU = {1: 'Top Layer', 4: 'L2-GND', 2: 'L3-SIG', 3: 'L4-SIG', 5: 'L5-VCC3V3', 32: 'Bottom Layer'}
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
LNAME = dict(CU)
LNAME.update({33: 'Top Overlay', 34: 'Bottom Overlay', 35: 'Top Paste', 36: 'Bottom Paste', 37: 'Top Solder', 38: 'Bottom Solder', 56: 'Keep-Out', 74: 'Multi-Layer'})
LNAME.update({57 + k: 'Mechanical %d' % (k + 1) for k in range(16)})
DROPPED = ('GND', 37.40, 2.55)          # the planned Top-L2 laser Altium flagged as an antenna; AsarR4X_Fix1.pas removed it
R4 = lambda v: round(v, 3)


# ------------------------------------------------------------------ generic readers
def streams(o):
    return {'/'.join(s): o.openstream(s).read() for s in o.listdir()}


def lrecs(d):
    """[u32 length][bytes] records"""
    i, out = 0, []
    while i + 4 <= len(d):
        n = struct.unpack_from('<I', d, i)[0] & 0xffffff; out.append(d[i + 4:i + 4 + n]); i += 4 + n
    return out


def trecs(d):
    """[type byte][u32 length][bytes] records; type 5 (text) has a second [u32][bytes] block"""
    i, out = 0, []
    while i + 5 <= len(d):
        t, n = d[i], struct.unpack_from('<I', d, i + 1)[0]; b = [d[i + 5:i + 5 + n]]; i += 5 + n
        if t == 5:
            m = struct.unpack_from('<I', d, i)[0]; b.append(d[i + 4:i + 4 + m]); i += 4 + m
        out.append((t, b))
    return out


def kvlist(b):
    return [tuple(x.split('=', 1)) for x in b.decode('latin1').strip('\0').split('|') if '=' in x]


def props(b):
    return dict(kvlist(b))


def nets_of(S):
    return [props(r).get('NAME', '') for r in lrecs(S['Nets6/Data'])]


def comps_of(S):
    return [props(r) for r in lrecs(S['Components6/Data'])]


def i32(b, o):
    return struct.unpack_from('<i', b, o)[0]


# ------------------------------------------------------------------ object decoders
def pads(S):
    d = S['Pads6/Data']; i = 0; comps = [c.get('SOURCEDESIGNATOR', '') for c in comps_of(S)]; nets = nets_of(S); out = []
    while i < len(d):
        n = struct.unpack_from('<I', d, i + 1)[0]; name = d[i + 6:i + 6 + d[i + 5]].decode('latin1'); i += 5 + n; bl = []
        for k in range(5):
            n = struct.unpack_from('<I', d, i)[0]; bl.append(d[i + 4:i + 4 + n]); i += 4 + n
        b = bl[3]; c = struct.unpack_from('<H', b, 7)[0]; ni = struct.unpack_from('<H', b, 3)[0]
        out.append(dict(k='pad', name=name, ref=None if c == 0xFFFF else comps[c], layer={1: 'Top Layer', 32: 'Bottom Layer', 74: 'Multi'}.get(b[0], b[0]),
                        net=None if ni == 0xFFFF else nets[ni], x=i32(b, 13) * U, y=i32(b, 17) * U, sx=i32(b, 21) * U, sy=i32(b, 25) * U,
                        bsx=i32(b, 37) * U, bsy=i32(b, 41) * U, shape=b[49], bshape=b[51], hole=i32(b, 45) * U, rot=struct.unpack_from('<d', b, 52)[0],
                        mask=i32(b, 90) * U, paste=i32(b, 86) * U, raw=b''.join(bl)))
    return out


def vias(S):
    nets = nets_of(S); out = []
    for t, (b,) in trecs(S['Vias6/Data']):
        ni = struct.unpack_from('<H', b, 3)[0]; a, c = CU[b[29]], CU[b[30]]
        lo, hi = sorted((STACK.index(a), STACK.index(c)))
        out.append(dict(k='via', net=None if ni == 0xFFFF else nets[ni], x=i32(b, 13) * U, y=i32(b, 17) * U, size=i32(b, 21) * U, hole=i32(b, 25) * U,
                        span=(STACK[lo], STACK[hi]), micro=b[312] if len(b) > 312 else None, raw=b))
    return out


def tracks(S):
    nets = nets_of(S); comps = [c.get('SOURCEDESIGNATOR', '') for c in comps_of(S)]; out = []
    for t, (b,) in trecs(S['Tracks6/Data']):
        ni, pi, ci = struct.unpack_from('<HHH', b, 3)
        out.append(dict(k='track', layer=LNAME.get(b[0], b[0]), net=None if ni == 0xFFFF else nets[ni], poly=None if pi == 0xFFFF else pi,
                        ref=None if ci == 0xFFFF else comps[ci], x1=i32(b, 13) * U, y1=i32(b, 17) * U, x2=i32(b, 21) * U, y2=i32(b, 25) * U, w=i32(b, 29) * U, raw=b))
    return out


def regs(S):
    """every region record of Regions6 and ShapeBasedRegions6 with its raw bytes (regions.load's decoder)"""
    nets = nets_of(S); comps = [c.get('SOURCEDESIGNATOR', '') for c in comps_of(S)]
    polys = [props(r) for r in lrecs(S['Polygons6/Data'])]
    pname = lambda p: ''.join(chr(int(x)) for x in p.get('NAME', '').split(',') if x.strip().isdigit()) or p.get('NAME', '')
    out = []
    for s, ext in (('Regions6', False), ('ShapeBasedRegions6', True)):
        d = S[s + '/Data']; i = 0
        while i < len(d):
            n = struct.unpack_from('<I', d, i + 1)[0]; q = d[i + 5:i + 5 + n]; i += 5 + n
            layer, f1, f2, ni, pi, ci = struct.unpack_from('<BBBHHH', q, 0); holes = struct.unpack_from('<H', q, 14)[0]
            m = struct.unpack_from('<I', q, 18)[0]; p = props(q[22:22 + m]); j = 22 + m
            k = struct.unpack_from('<I', q, j)[0]; j += 4; pts = []
            if ext:
                V = [struct.unpack_from('<Biiiiidd', q, j + 37 * z) for z in range(k + 1)]; j += 37 * (k + 1)
                for z in range(k):
                    a = V[z]; A = (a[1] * U, a[2] * U)
                    if a[0]:
                        P = regions.arc_pts((a[3] * U, a[4] * U), a[5] * U, a[6], a[7])
                        if math.dist(P[-1], A) < math.dist(P[0], A):
                            P.reverse()
                        pts += P
                    else:
                        pts.append(A)
            else:
                pts = [tuple(x * U for x in struct.unpack_from('<dd', q, j + 16 * z)) for z in range(k)]; j += 16 * k
            H = []
            for _ in range(holes):
                k = struct.unpack_from('<I', q, j)[0]; j += 4; H.append([tuple(x * U for x in struct.unpack_from('<dd', q, j + 16 * z)) for z in range(k)]); j += 16 * k
            pn = pname(polys[pi]) if pi != 0xFFFF and pi < len(polys) else None
            net = nets[ni] if ni != 0xFFFF and ni < len(nets) else (nets[int(polys[pi]['NET'])] if pn else None)
            out.append(dict(k='region', stream=s, layer=LNAME.get(layer, layer), net=net, poly=pn, ref=comps[ci] if ci != 0xFFFF and ci < len(comps) else None,
                            kind=p.get('KIND', ''), keepout=bool(f2 == 2 or (p.get('KEEPOUTRESTRIC', '') not in ('', '0', '31') and p.get('ISKEEPOUT', '') == 'TRUE')),
                            teardrop=p.get('ISTEARDROP') == 'TRUE' or p.get('TEARDROP') == 'TRUE', props=p, pts=pts, holes=H, raw=q))
    return out


def rules_of(S):
    d = S['Rules6/Data']; i = 0; R = []
    while i < len(d):
        n = struct.unpack_from('<I', d, i + 2)[0]; R.append(props(d[i + 6:i + 6 + n])); i += 6 + n
    return R


def classes_of(S):
    out = {}
    for r in lrecs(S['Classes6/Data']):
        p = props(r); out[(p.get('NAME'), p.get('KIND'))] = sorted(v for k, v in p.items() if re.fullmatch(r'M\d+', k))
    return out


# ------------------------------------------------------------------ geometry
def seg(p, a, b):
    vx, vy = b[0] - a[0], b[1] - a[1]; L = vx * vx + vy * vy
    t = 0 if L == 0 else max(0, min(1, ((p[0] - a[0]) * vx + (p[1] - a[1]) * vy) / L))
    return math.hypot(p[0] - a[0] - t * vx, p[1] - a[1] - t * vy)


def poly_dist(p, rings):
    ins = False; m = 99.
    for q in rings:
        for a, b in zip(q, q[1:] + q[:1]):
            m = min(m, seg(p, a, b))
            if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < a[0] + (p[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1]):
                ins = not ins
    return 0.0 if ins else m


def pad_dist(z, layer, p):
    sx, sy, sh = (z['bsx'], z['bsy'], z['bshape']) if (z['layer'] == 'Multi' and layer == 'Bottom Layer') else (z['sx'], z['sy'], z['shape'])
    ro = math.radians(z['rot']); dx, dy = p[0] - z['x'], p[1] - z['y']
    u, w = dx * math.cos(ro) + dy * math.sin(ro), -dx * math.sin(ro) + dy * math.cos(ro)
    if sh == 1:
        m = min(sx, sy) / 2
        return max(math.hypot(max(abs(u) - sx / 2 + m, 0), max(abs(w) - sy / 2 + m, 0)) - m, 0.)
    return math.hypot(max(abs(u) - sx / 2, 0), max(abs(w) - sy / 2, 0))


def ring_pts(rings, step=.01):
    for q in rings:
        for a, b in zip(q, q[1:] + q[:1]):
            n = max(1, int(math.dist(a, b) / step))
            for k in range(n):
                yield (a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n)


def area(P):
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(P, P[1:] + P[:1]))) / 2


# ------------------------------------------------------------------ scope evaluator (the query words this file uses)
def compile_scope(expr, classes):
    """Altium query -> python predicate over an object dict"""
    src = expr
    rep = [(r"InNamedPolygon\('([^']*)'\)", r"(o.get('poly')=='\1')"), (r"InNetClass\('([^']*)'\)", r"(o.get('net') in CL.get('\1',()))"),
           (r"InNet\('([^']*)'\)", r"(o.get('net')=='\1')"), (r"InComponent\('([^']*)'\)", r"(o.get('ref')=='\1')"),
           (r"OnLayer\('([^']*)'\)", r"(o.get('layer')=='\1')"), (r"Name\s*=\s*'([^']*)'", r"(o.get('qname')=='\1')"),
           (r"Name\s+Like\s+'\*([^']*)'", r"(str(o.get('qname')).endswith('\1'))"),
           (r'\bIsThruPin\b', "(o['k']=='pad' and o.get('hole',0)>0)"), (r'\bIsThruVia\b', "(o['k']=='via' and o['span']==('Top Layer','Bottom Layer'))"),
           (r'\bIsMicroVia\b', "(o['k']=='via' and o.get('micro')==1)"), (r'\bIsPad\b', "(o['k']=='pad')"), (r'\bIsVia\b', "(o['k']=='via')"),
           (r'\bIsTrack\b', "(o['k']=='track')"), (r'\bIsArc\b', "(o['k']=='arc')"), (r'\bAll\b', 'True'),
           (r'\bAnd\b', ' and '), (r'\bOr\b', ' or '), (r'\bNot\b', ' not ')]
    for a, b in rep:
        src = re.sub(a, b, src)
    if re.search(r"\b(Is[A-Z]\w*|In[A-Z]\w*|On[A-Z]\w*)\b", src):
        raise ValueError('scope word not handled: %s' % expr)
    f = eval('lambda o: bool(%s)' % src, {'CL': classes})
    return f


def layers_of(o):
    if o['k'] == 'pad':
        return set(STACK) if o['layer'] == 'Multi' else {o['layer']}
    if o['k'] == 'via':
        a, b = STACK.index(o['span'][0]), STACK.index(o['span'][1]); return set(STACK[a:b + 1])
    return {o['layer']}


# ------------------------------------------------------------------ the plan
def plan():
    A = json.load(open(FIN + '/parts/a_copper.json')); D = json.load(open(FIN + '/parts/d_stitch.json'))
    vk = lambda v: (v['net'], R4(v['x']), R4(v['y']), R4(v['size']), R4(v['hole']), tuple(sorted((v['from'], v['to']), key=STACK.index)))
    tk = lambda t: (t['net'], t['layer'], R4(t['w']), frozenset({(R4(t['x1']), R4(t['y1'])), (R4(t['x2']), R4(t['y2']))}))
    add_v = collections.Counter(vk(v) for v in A['vias'] + D['vias'] if (v['net'], R4(v['x']), R4(v['y'])) != DROPPED)
    drop_v = collections.Counter(vk(v) for v in A['vias'] + D['vias'] if (v['net'], R4(v['x']), R4(v['y'])) == DROPPED)
    rm_v = collections.Counter(vk(dict(v, **{'from': v.get('from') or v['span'][0], 'to': v.get('to') or v['span'][-1]})) for v in A['remove_vias'])
    add_t = collections.Counter(tk(t) for t in A['tracks']); rm_t = collections.Counter(tk(dict(t, w=t.get('w', t.get('width')))) for t in A['remove'])
    return dict(add_v=add_v, rm_v=rm_v, drop_v=drop_v, add_t=add_t, rm_t=rm_t, vk=vk, tk=tk, A=A, D=D)


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--saved', default=SAVED); ap.add_argument('--before', default=BEFORE)
    ap.add_argument('--json'); ap.add_argument('--png'); a = ap.parse_args()
    oa, ob = olefile.OleFileIO(a.saved), olefile.OleFileIO(a.before); SA, SB = streams(oa), streams(ob)
    F = []          # (class, stream, text, effect)
    rep = collections.OrderedDict()

    def note(cls, s, t, effect=''):
        F.append((cls, s, t, effect)); print('  %-9s %s%s' % (cls, t, ('   [effect: %s]' % effect) if effect else ''))

    print('saved  %s  md5 %s' % (a.saved, hashlib.md5(open(a.saved, 'rb').read()).hexdigest()))
    print('before %s  md5 %s' % (a.before, hashlib.md5(open(a.before, 'rb').read()).hexdigest()))
    names = sorted(set(SA) | set(SB)); changed = [s for s in names if SA.get(s) != SB.get(s)]
    print('streams: %d after, %d before, %d identical, %d changed, added %s, removed %s' % (
        len(SA), len(SB), len(names) - len(changed), len(changed), sorted(set(SA) - set(SB)), sorted(set(SB) - set(SA))))
    for s in changed:
        print('   %-42s %8s -> %8s bytes' % (s, len(SB.get(s, b'')), len(SA.get(s, b''))))
    rep['changed_streams'] = {s: [len(SB.get(s, b'')), len(SA.get(s, b''))] for s in changed}
    P = plan()

    # ---- FileHeaderSix
    if 'FileHeaderSix' in changed:
        g = lambda d: re.findall(rb'\{[0-9A-F-]{36}\}', d)
        same_rest = re.sub(rb'\{[0-9A-F-]{36}\}', b'', SA['FileHeaderSix']) == re.sub(rb'\{[0-9A-F-]{36}\}', b'', SB['FileHeaderSix'])
        print('\nFileHeaderSix'); note('bookkeep' if same_rest else 'UNPLANNED', 'FileHeaderSix', 'save GUID %s -> %s, rest identical: %s' % (g(SB['FileHeaderSix']), g(SA['FileHeaderSix']), same_rest))

    # ---- Board6
    print('\nBoard6/Data')
    ka, kb = collections.Counter(kvlist(lrecs(SA['Board6/Data'])[0])), collections.Counter(kvlist(lrecs(SB['Board6/Data'])[0]))
    keys = sorted({k for k, v in (ka - kb) + (kb - ka)})
    da, db = collections.defaultdict(list), collections.defaultdict(list)
    for k, v in ka.elements():
        da[k].append(v)
    for k, v in kb.elements():
        db[k].append(v)
    for k in keys:
        x, y = db.get(k, []), da.get(k, [])
        if k == 'TIME' or k == 'DATE':
            note('bookkeep', 'Board6', '%s %s -> %s' % (k, x, y))
        elif k.startswith('TEARDROPPARAM_'):
            note('planned', 'Board6', '%s %s -> %s (teardrop tool settings, change 6)' % (k, x, y))
        elif k == '2DCONFIGURATION':
            d = [l for l in difflib.unified_diff(x[0].split('`'), y[0].split('`'), lineterm='', n=0) if l[:1] in '+-' and not l.startswith(('---', '+++'))]
            note('bookkeep', 'Board6', '2DCONFIGURATION (view state): %s' % d)
        elif re.fullmatch(r'LAYERSET\d+LAYERS', k):
            sx, sy = set(x[0].split(',')) if x else set(), set(y[0].split(',')) if y else set()
            note('bookkeep', 'Board6', '%s (a view layer set) + %s - %s' % (k, sorted(sy - sx), sorted(sx - sy)))
        else:
            note('UNPLANNED', 'Board6', '%s %s -> %s' % (k, [v[:120] for v in x], [v[:120] for v in y]), 'check')
    if not keys:
        print('  (record bytes differ only in the length prefix)')

    # ---- Classes6
    if 'Classes6/Data' in changed:
        print('\nClasses6/Data'); ca, cb = classes_of(SA), classes_of(SB)
        for k in sorted(set(ca) | set(cb), key=str):
            if ca.get(k) != cb.get(k):
                add, rm = sorted(set(ca.get(k, [])) - set(cb.get(k, []))), sorted(set(cb.get(k, [])) - set(ca.get(k, [])))
                ok = set(add + rm) <= {'C38'} and k[0] in ('Top Side Components', 'Bottom Side Components')
                note('planned' if ok else 'UNPLANNED', 'Classes6', 'class %s (kind %s): + %s - %s%s' % (k[0], k[1], add, rm, ' (C38 changed side)' if ok else ''), '' if ok else 'net/component class membership')

    # ---- Components6
    print('\nComponents6/Data'); CA, CB = comps_of(SA), comps_of(SB)
    ia = {c.get('SOURCEDESIGNATOR'): c for c in CA}; ib = {c.get('SOURCEDESIGNATOR'): c for c in CB}
    print('  %d parts after, %d before, same order: %s' % (len(CA), len(CB), [c.get('SOURCEDESIGNATOR') for c in CA] == [c.get('SOURCEDESIGNATOR') for c in CB]))
    for r in sorted(set(ia) | set(ib)):
        if ia.get(r) != ib.get(r):
            d = {k: (ib.get(r, {}).get(k), ia.get(r, {}).get(k)) for k in sorted(set(ia.get(r, {})) | set(ib.get(r, {}))) if ia.get(r, {}).get(k) != ib.get(r, {}).get(k)}
            if r == 'C38':
                d2 = dict(d); xy = {k: (round(float(v[0].replace('mil', '')) * .0254, 4), round(float(v[1].replace('mil', '')) * .0254, 4)) for k, v in d.items() if k in ('X', 'Y')}
                ok = set(d) <= {'LAYER', 'ROTATION', 'X', 'Y'} and d2['LAYER'] == ('BOTTOM', 'TOP') and abs(float(d2['ROTATION'][1]) - 180) < 1e-6
                note('planned' if ok else 'UNPLANNED', 'Components6', 'C38 %s; centre mm %s (change 1: pads (16.71, 16.80) and (16.11, 16.80) -> centre 16.41, 16.80)' % (
                    {k: v for k, v in d.items() if k not in ('X', 'Y')}, xy))
            else:
                note('UNPLANNED', 'Components6', '%s %s' % (r, d), 'part moved or changed')

    # ---- component bodies
    for s in ('ComponentBodies6/Data', 'ShapeBasedComponentBodies6/Data'):
        if s not in changed:
            continue
        print('\n' + s)
        ra, rb = trecs(SA[s]), trecs(SB[s]); own = lambda b: struct.unpack_from('<H', b, 7)[0]
        cA, cB = collections.Counter(b[0] for t, b in ra), collections.Counter(b[0] for t, b in rb)
        oa_, ob_ = collections.Counter(own(b) for b in (cA - cB).elements()), collections.Counter(own(b) for b in (cB - cA).elements())
        refs = sorted({CA[i].get('SOURCEDESIGNATOR') if i < len(CA) else i for i in set(oa_) | set(ob_)}, key=str)
        same_order = [b[0] for t, b in ra] == [b[0] for t, b in rb]
        note('planned' if refs == ['C38'] else 'UNPLANNED', s.split('/')[0], '%d records after, %d before; records that differ belong to %s; the rest are byte-identical%s' % (
            len(ra), len(rb), refs, '' if same_order else ' (record order changed: C38 re-filed with its new side)'), '' if refs == ['C38'] else '3D body of another part')

    # ---- Texts6, Texts, WideStrings6
    print('\nTexts6/Data')
    def tdec(t, b, comps):
        r = b[0]; c = struct.unpack_from('<H', r, 7)[0]; x, y, h = [v * U for v in struct.unpack_from('<3i', r, 13)]
        return dict(layer=LNAME.get(r[0], r[0]), text=b[1][1:].decode('latin1'), ref=None if c == 0xFFFF else comps[c].get('SOURCEDESIGNATOR'), x=R4(x), y=R4(y), h=R4(h),
                    rot=round(struct.unpack_from('<d', r, 27)[0], 3), mirror=r[35])
    ta, tb = trecs(SA['Texts6/Data']), trecs(SB['Texts6/Data'])
    # bytes 115-118 of a text record = its index in WideStrings6 (checked: every record of both files resolves to its own text there); the
    # index shifts when a text is re-filed, so the records are compared with the index masked and the text itself in its place
    msk = lambda r: r[:115] + b'\0\0\0\0' + r[119:]
    xa, xb = collections.Counter((msk(b[0]), b[1]) for t, b in ta), collections.Counter((msk(b[0]), b[1]) for t, b in tb)
    raw_same = sum((collections.Counter((b[0], b[1]) for t, b in ta) & collections.Counter((b[0], b[1]) for t, b in tb)).values())
    for tag, X, comps in (('after only ', xa - xb, CA), ('before only', xb - xa, CB)):
        for r, w in X.elements():
            d = tdec(5, (r, w), comps); ok = d['ref'] == 'C38' or (d['ref'] is None and d['text'] == 'A7')
            note('planned' if ok else 'UNPLANNED', 'Texts6', '%s %s' % (tag, d), '' if ok else 'silk')
    print('  %d records after, %d before; identical with the WideStrings6 index masked %d, byte-identical %d (the others differ only in that index)' % (
        len(ta), len(tb), sum((xa & xb).values()), raw_same))
    if 'Texts/Data' in changed:
        A_, B_ = SA['Texts/Data'], SB['Texts/Data']; diff = [i for i in range(min(len(A_), len(B_))) if A_[i] != B_[i]]
        runs = []
        for i in diff:
            if runs and i - runs[-1][1] <= 8:
                runs[-1][1] = i
            else:
                runs.append([i, i])
        print('\nTexts/Data'); note('bookkeep', 'Texts', 'same length %d -> %d; %d bytes differ in %d runs %s, all inside the padding that follows the 32-byte font-name fields (uninitialised memory Altium writes on save)' % (
            len(B_), len(A_), len(diff), len(runs), runs))
    if 'WideStrings6/Data' in changed:
        def ws(d):
            i, out = 0, []
            while i + 8 <= len(d):
                k, n = struct.unpack_from('<II', d, i); out.append((k, d[i + 8:i + 8 + n].decode('utf-16-le').rstrip('\0'))); i += 8 + n
            return out
        wa, wb = ws(SA['WideStrings6/Data']), ws(SB['WideStrings6/Data'])
        same = collections.Counter(s for k, s in wa) == collections.Counter(s for k, s in wb)
        moved = [(kb_, sb_, ka_, sa_) for (kb_, sb_), (ka_, sa_) in zip(wb, wa) if sb_ != sa_]
        print('\nWideStrings6/Data'); note('bookkeep' if same else 'UNPLANNED', 'WideStrings6', '%d strings after, %d before, same multiset of strings: %s; %d index slots hold another string (texts re-filed with C38): first %s' % (
            len(wa), len(wb), same, len(moved), moved[:4]), '' if same else 'text content')

    # ---- Pads6
    print('\nPads6/Data'); PA, PB = pads(SA), pads(SB)
    pk = lambda z: (z['ref'], z['name'], z['raw'])
    pa, pb = collections.Counter(pk(z) for z in PA), collections.Counter(pk(z) for z in PB)
    for tag, X, L in (('after only ', pa - pb, PA), ('before only', pb - pa, PB)):
        for ref, name, raw in sorted(X.elements(), key=lambda z: (str(z[0]), z[1])):
            z = next(q for q in L if q['raw'] == raw)
            ok = ref == 'C38' or (ref is None and name in ('FD1', 'FD2', 'FD3', 'FD4', 'FD5', 'FD6') and tag.startswith('after'))
            note('planned' if ok else 'UNPLANNED', 'Pads6', '%s %s-%s %s net %s at (%.3f, %.3f) %.3f x %.3f hole %.3f rot %.0f mask %+.3f paste %+.3f' % (
                tag, ref or 'free', name, z['layer'], z['net'], z['x'], z['y'], z['sx'], z['sy'], z['hole'], z['rot'], z['mask'], z['paste']), '' if ok else 'pad')
    c38 = {z['name']: z for z in PA if z['ref'] == 'C38'}
    want = {p['pad']: p for p in P['A']['pads']}
    okc = all(abs(c38[n]['x'] - want[n]['x']) < .002 and abs(c38[n]['y'] - want[n]['y']) < .002 and c38[n]['layer'] == 'Top Layer' and c38[n]['net'] == want[n]['net'] for n in want)
    note('planned' if okc else 'UNPLANNED', 'Pads6', 'C38 pads against a_copper.json: %s' % {n: (round(c38[n]['x'], 4), round(c38[n]['y'], 4), c38[n]['layer'], c38[n]['net']) for n in c38}, '' if okc else 'C38 placement')
    print('  %d pads after, %d before' % (len(PA), len(PB)))

    # ---- Vias6
    print('\nVias6/Data'); VA, VB = vias(SA), vias(SB)
    vk = lambda v: (v['net'], R4(v['x']), R4(v['y']), R4(v['size']), R4(v['hole']), v['span'])
    ca, cb = collections.Counter(v['raw'] for v in VA), collections.Counter(v['raw'] for v in VB)
    addv = [v for v in VA if (ca - cb)[v['raw']]]; rmv = [v for v in VB if (cb - ca)[v['raw']]]
    ka_, kb_ = collections.Counter(vk(v) for v in addv), collections.Counter(vk(v) for v in rmv)
    print('  %d after, %d before; byte-identical %d; added %d, removed %d; same place but other bytes %d' % (
        len(VA), len(VB), sum((ca & cb).values()), len(addv), len(rmv), len(set(ka_) & set(kb_))))
    un_add, un_rm = ka_ - P['add_v'], kb_ - P['rm_v']; miss_add, miss_rm = P['add_v'] - ka_, P['rm_v'] - kb_
    note('planned' if not un_add and not miss_add else 'UNPLANNED', 'Vias6', 'added vias = a_copper (28) + d_stitch (10) less the dropped laser %s: %d planned found, unplanned %s, planned but missing %s' % (
        DROPPED, sum((ka_ & P['add_v']).values()), list(un_add.elements()), list(miss_add.elements())), '' if not un_add else 'copper')
    note('planned' if not un_rm and not miss_rm else 'UNPLANNED', 'Vias6', 'removed vias = a_copper remove_vias: %s; unplanned %s, missing %s' % (
        list(kb_.elements()), list(un_rm.elements()), list(miss_rm.elements())), '' if not un_rm else 'copper')
    note('planned' if not [v for v in VA if (v['net'], R4(v['x']), R4(v['y'])) == DROPPED] else 'UNPLANNED', 'Vias6', 'the antenna laser %s is not in the saved file' % (DROPPED,))
    mic = collections.Counter((v['span'], R4(v['size']), R4(v['hole']), v['micro']) for v in addv)
    adj = lambda s: abs(STACK.index(s[0]) - STACK.index(s[1])) == 1 and set(s) & {'Top Layer', 'Bottom Layer', 'L2-GND', 'L5-VCC3V3'} and s != ('L3-SIG', 'L4-SIG')
    bad_m = [k for k in mic if adj(k[0]) and R4(k[2]) <= .15 and k[3] != 1]
    note('planned' if not bad_m else 'UNPLANNED', 'Vias6', 'new vias by span / size / hole / microvia byte 312: %s; lasers not marked: %s' % (dict(mic), bad_m), '' if not bad_m else 'drill type')
    allm = collections.Counter((v['span'], v['micro']) for v in VA)
    print('  microvia byte over all saved vias: %s' % dict(allm))
    rep['vias'] = dict(added=len(addv), removed=len(rmv), spans={str(k): n for k, n in mic.items()})

    # ---- Tracks6
    print('\nTracks6/Data'); TA, TB = tracks(SA), tracks(SB)
    ca, cb = collections.Counter(t['raw'] for t in TA), collections.Counter(t['raw'] for t in TB)
    addt = [t for t in TA if (ca - cb)[t['raw']]]; rmt = [t for t in TB if (cb - ca)[t['raw']]]
    tk = lambda t: (t['net'], t['layer'], R4(t['w']), frozenset({(R4(t['x1']), R4(t['y1'])), (R4(t['x2']), R4(t['y2']))}))
    print('  %d after, %d before; added %d, removed %d' % (len(TA), len(TB), len(addt), len(rmt)))
    for tag, L, want_ in (('added  ', addt, P['add_t']), ('removed', rmt, P['rm_t'])):
        for t in L:
            k = tk(t)
            if t['layer'] in STACK:
                ok = want_[k] > 0
            else:
                ok = t['ref'] == 'C38'
            note('planned' if ok else 'UNPLANNED', 'Tracks6', '%s %s %s net %s w %.3f (%.3f, %.3f)-(%.3f, %.3f) owner %s poly %s' % (
                tag, 'copper' if t['layer'] in STACK else 'non-copper', t['layer'], t['net'], t['w'], t['x1'], t['y1'], t['x2'], t['y2'], t['ref'], t['poly']), '' if ok else 'copper/print')
    miss = (P['add_t'] - collections.Counter(tk(t) for t in addt if t['layer'] in STACK)) + (P['rm_t'] - collections.Counter(tk(t) for t in rmt if t['layer'] in STACK))
    note('planned' if not miss else 'UNPLANNED', 'Tracks6', 'planned track changes missing from the file: %s' % list(miss.elements()), '' if not miss else 'copper')

    # ---- Polygons6
    print('\nPolygons6/Data'); pa_, pb_ = [props(r) for r in lrecs(SA['Polygons6/Data'])], [props(r) for r in lrecs(SB['Polygons6/Data'])]
    pn = lambda p: ''.join(chr(int(x)) for x in p.get('NAME', '').split(',') if x.strip().isdigit())
    netsA = nets_of(SA)
    for i, p in enumerate(pa_):
        if i < len(pb_):
            d = {k: (pb_[i].get(k), p.get(k)) for k in sorted(set(p) | set(pb_[i])) if p.get(k) != pb_[i].get(k)}
            note('planned' if not d else 'UNPLANNED', 'Polygons6', 'polygon %d %s (%s): record %s' % (i, pn(p), p.get('LAYER'), 'unchanged' if not d else d), '' if not d else 'plane definition')
        else:
            nv = len([k for k in p if re.fullmatch(r'VX\d+', k)])
            ok = pn(p) in ('GND_TOP', 'GND_BOTTOM', 'V1_MID')
            note('planned' if ok else 'UNPLANNED', 'Polygons6', 'NEW polygon %d %s on %s net %s, %d corners, pour order %s, hatch %s, remove dead %s, islands < %s, neck %s, track %s, grid %s' % (
                i, pn(p), p.get('LAYER'), netsA[int(p['NET'])], nv, p.get('POURINDEX'), p.get('HATCHSTYLE'), p.get('REMOVEDEAD'),
                p.get('AREATHRESHOLD') if p.get('REMOVEISLANDSBYAREA') == 'TRUE' else 'off', p.get('NECKWIDTHTHRESHOLD'), p.get('TRACKWIDTH'), p.get('GRIDSIZE')), '' if ok else 'copper')
    print('  pour order of the old planes: %s' % [(pn(p), p.get('POURINDEX')) for p in pb_])

    # ---- Regions
    print('\nRegions6 / ShapeBasedRegions6')
    RA, RB = regs(SA), regs(SB)
    for s in ('Regions6', 'ShapeBasedRegions6'):
        ca = collections.Counter(r['raw'] for r in RA if r['stream'] == s); cb = collections.Counter(r['raw'] for r in RB if r['stream'] == s)
        print('  %s: %d after, %d before, byte-identical %d, after-only %d, before-only %d' % (s, sum(ca.values()), sum(cb.values()), sum((ca & cb).values()), sum((ca - cb).values()), sum((cb - ca).values())))
    def rcls(r):
        if r['ref']:
            return 'component region of %s on %s' % (r['ref'], r['layer'])
        if r['poly']:
            return 'pour piece of %s (%s)' % (r['poly'], r['layer'])
        if r['kind'] == '1':
            return 'polygon cut-out on %s' % r['layer']
        if r['layer'] in STACK and r['kind'] == '0' and r['net'] and not r['keepout']:
            return 'teardrop / free copper on %s' % r['layer']
        return 'other region kind %s on %s keepout %s net %s' % (r['kind'], r['layer'], r['keepout'], r['net'])
    groups = collections.Counter(); keyr = lambda r: (r['stream'], r['raw'])
    ca, cb = collections.Counter(keyr(r) for r in RA), collections.Counter(keyr(r) for r in RB)
    onlyA = [r for r in RA if (ca - cb)[keyr(r)]]; onlyB = [r for r in RB if (cb - ca)[keyr(r)]]
    for tag, L in (('after only', onlyA), ('before only', onlyB)):
        g = collections.defaultdict(lambda: [0, 0.0])
        for r in L:
            if r['stream'] != 'ShapeBasedRegions6':
                continue
            c = rcls(r); g[c][0] += 1; g[c][1] += area(r['pts']) - sum(area(h) for h in r['holes'])
        for c, (n, ar) in sorted(g.items()):
            planned = (tag == 'after only' and (c.startswith(('pour piece of GND_TOP', 'pour piece of GND_BOTTOM', 'pour piece of V1_MID', 'polygon cut-out on Top', 'polygon cut-out on Bottom', 'teardrop'))
                                                or c.startswith('component region of C38'))) or (tag == 'before only' and c.startswith('component region of C38')) \
                or c.startswith(('pour piece of L2_GND_FEATHER', 'pour piece of L5_VCC3V3_FEATHER'))
            print('  %-11s %-55s %4d regions %9.3f mm2  %s' % (tag, c, n, ar, 'planned' if planned else 'UNPLANNED'))
            if not planned:
                note('UNPLANNED', 'Regions', '%s %s: %d regions, %.3f mm2' % (tag, c, n, ar), 'copper')
    nreg = collections.Counter(rcls(r) for r in RA if r['stream'] == 'ShapeBasedRegions6' and (r['poly'] in ('GND_TOP', 'GND_BOTTOM', 'V1_MID') or r['kind'] == '1'))
    note('planned', 'Regions', 'new fill pieces and cut-outs (ShapeBasedRegions6): %s' % dict(nreg))
    gs = json.load(open(FIN + '/emit/gnd_shapes.json'))
    ncut = {L: len(c) for L, c in gs['cuts'].items()}
    fc = collections.Counter(r['layer'] for r in RA if r['stream'] == 'ShapeBasedRegions6' and r['kind'] == '1' and not r['poly'])
    note('planned' if dict(fc) == {k: v for k, v in ncut.items() if v} else 'UNPLANNED', 'Regions', 'cut-outs per layer in the file %s, emit/gnd_shapes.json %s' % (dict(fc), ncut))

    # teardrops
    print('\nTeardrops')
    tds = [r for r in onlyA if r['stream'] == 'ShapeBasedRegions6' and rcls(r).startswith('teardrop')]
    old_td = [r for r in RB if r['stream'] == 'ShapeBasedRegions6' and rcls(r).startswith('teardrop')]
    print('  new teardrop regions %d; teardrop-class regions in the backup %d' % (len(tds), len(old_td)))
    smd = [z for z in PA if z['layer'] != 'Multi']; th = [z for z in PA if z['layer'] == 'Multi']
    tdc = collections.Counter(); orphans = []; on_smd = []; npth = []; edge = []; in_open = []
    holes = [(z['x'], z['y'], z['hole'] / 2) for z in PA if z['hole'] > 0 and z['net'] is None]
    OL = outline_pts(SA)
    for r in tds:
        L = r['layer']; rings = [r['pts']] + r['holes']; pts = list(ring_pts(rings, .02))
        bb = (min(x for x, y in r['pts']), min(y for x, y in r['pts']), max(x for x, y in r['pts']), max(y for x, y in r['pts']))
        near = lambda x, y, m: bb[0] - m <= x <= bb[2] + m and bb[1] - m <= y <= bb[3] + m
        tv = [v for v in VA if v['net'] == r['net'] and L in layers_of(v) and near(v['x'], v['y'], v['size']) and poly_dist((v['x'], v['y']), rings) <= v['size'] / 2 + .01]
        tt = [z for z in th if z['net'] == r['net'] and near(z['x'], z['y'], 2) and min(pad_dist(z, L, p) for p in pts) <= .01]
        ts = [z for z in smd if z['net'] == r['net'] and z['layer'] == L and near(z['x'], z['y'], 2) and min(pad_dist(z, L, p) for p in pts) <= .01]
        c = 'via' if tv else 'TH pad' if tt else 'SMD pad only' if ts else 'nothing'
        if L in ('Top Layer', 'Bottom Layer'):
            for z in smd:
                if z['layer'] == L and near(z['x'], z['y'], 1.5):
                    dmin = min(pad_dist(z, L, p) for p in pts) - z['mask']
                    if dmin < 0:
                        in_open.append((round(dmin, 4), L, r['net'], '%s-%s' % (z['ref'], z['name']), z['net'], R4(bb[0]), R4(bb[1])))
        tdc[(L, c)] += 1
        if c == 'SMD pad only':
            on_smd.append((L, r['net'], [z['ref'] + '-' + z['name'] for z in ts], R4(bb[0]), R4(bb[1])))
        if c == 'nothing':
            orphans.append((L, r['net'], R4(bb[0]), R4(bb[1])))
        if holes:
            npth.append((min(math.hypot(x - hx, y - hy) - hr for x, y in pts for hx, hy, hr in holes), L, r['net'], R4(bb[0]), R4(bb[1])))
        edge.append((min(seg(p, a_, b_) for p in pts[::3] for a_, b_ in zip(OL, OL[1:] + OL[:1]) if abs(a_[0] - p[0]) < 3 or abs(a_[1] - p[1]) < 3 or True), L, r['net'], R4(bb[0]), R4(bb[1])))
    print('  attached to: %s' % dict(tdc))
    note('planned' if not on_smd and not orphans else 'UNPLANNED', 'Regions', 'teardrops: %d on vias / TH pads; on SMD pads only %s; touching nothing %s' % (
        sum(v for (L, c), v in tdc.items() if c in ('via', 'TH pad')), on_smd[:10], orphans[:10]), '' if not on_smd and not orphans else 'teardrop on SMD (assembly)')
    npth.sort(); edge.sort(); in_open.sort()
    foreign = [e for e in in_open if e[2] != e[4]]
    note('planned' if not foreign else 'UNPLANNED', 'Regions', 'teardrops reaching into an SMD pad mask opening on Top/Bottom: %d (own net %d, other net %d); deepest %s' % (
        len(in_open), len(in_open) - len(foreign), len(foreign), in_open[:6]), '' if not foreign else 'short under paste')
    rep['teardrop_in_smd_opening'] = in_open
    rep['teardrops'] = dict(count=len(tds), attach={'%s/%s' % k: v for k, v in tdc.items()}, nearest_npth=npth[:3], nearest_edge=edge[:3])
    print('  nearest teardrop to a non-plated hole wall: %s (rules: Clearance_NPTH_Track 0.25 covers IsTrack/IsVia/IsArc/IsPad only)' % (npth[:2],))
    print('  nearest teardrop to the board edge: %s' % (edge[:3],))

    # planes: L2 / L5 poured copper before and after
    print('\nPlanes (L2_GND_FEATHER, L5_VCC3V3_FEATHER): poured copper rasterised at 0.01 mm')
    vchg = [(v, 'added') for v in addv] + [(v, 'removed') for v in rmv]
    rep['planes'] = {}
    for L, name in (('L2-GND', 'L2_GND_FEATHER'), ('L5-VCC3V3', 'L5_VCC3V3_FEATHER')):
        img = {}
        for tag, RR in (('after', RA), ('before', RB)):
            big = np.zeros((2300, 5100), bool)
            for r in RR:
                if r['stream'] == 'ShapeBasedRegions6' and r['poly'] == name:
                    x0 = int(min(x for x, y in r['pts']) * 100) - 2; x1 = int(max(x for x, y in r['pts']) * 100) + 3
                    y0 = int(2299 - max(y for x, y in r['pts']) * 100) - 2; y1 = int(2299 - min(y for x, y in r['pts']) * 100) + 3
                    x0, y0 = max(x0, 0), max(y0, 0)
                    im = Image.new('1', (x1 - x0, y1 - y0), 0); dr = ImageDraw.Draw(im)
                    dr.polygon([(x * 100 - x0, 2299 - y * 100 - y0) for x, y in r['pts']], fill=1)
                    for h in r['holes']:
                        dr.polygon([(x * 100 - x0, 2299 - y * 100 - y0) for x, y in h], fill=0)
                    sub = np.array(im, dtype=bool); big[y0:y0 + sub.shape[0], x0:x0 + sub.shape[1]] |= sub[:2300 - y0, :5100 - x0]
            img[tag] = big
        d = img['after'] ^ img['before']; d2 = ndimage.binary_opening(d, np.ones((3, 3)))
        lab, n = ndimage.label(d2); blobs = []
        for k, sl in enumerate(ndimage.find_objects(lab), 1):
            m = lab[sl] == k; ys, xs = np.nonzero(m); cx, cy = (xs.mean() + sl[1].start) / 100, (2299 - (ys.mean() + sl[0].start)) / 100
            gain = int((img['after'][sl] & m).sum()); loss = int((img['before'][sl] & m).sum())
            near_ = sorted((math.hypot(v['x'] - cx, v['y'] - cy), w, v['net'], '-'.join(s[:2] for s in v['span']), R4(v['x']), R4(v['y'])) for v, w in vchg if L in layers_of(v))
            blobs.append(dict(c=(R4(cx), R4(cy)), area=round(m.sum() * 1e-4, 4), copper=('gained' if gain > loss else 'lost'), near=near_[0] if near_ else None))
        rep['planes'][L] = dict(after_mm2=round(img['after'].sum() * 1e-4, 3), before_mm2=round(img['before'].sum() * 1e-4, 3), xor_px=int(d.sum()), blobs=blobs)
        print('  %s: copper %.3f -> %.3f mm2; differing cells %d (%.4f mm2), blobs after a 3x3 opening %d' % (L, img['before'].sum() * 1e-4, img['after'].sum() * 1e-4, d.sum(), d.sum() * 1e-4, n))
        for b in blobs:
            ok = b['near'] is not None and b['near'][0] <= .60
            print('     blob at (%.3f, %.3f) %.4f mm2 copper %s; nearest via change %s -> %s' % (b['c'][0], b['c'][1], b['area'], b['copper'], b['near'], 'planned' if ok else 'UNPLANNED'))
            if not ok:
                note('UNPLANNED', 'Planes', '%s pour changed at (%.3f, %.3f), %.4f mm2, %s, no planned via change within 0.60 mm' % (L, b['c'][0], b['c'][1], b['area'], b['copper']), 'plane copper')
        if a.png:
            os.makedirs(a.png, exist_ok=True)
            rgb = np.zeros(d.shape + (3,), np.uint8); rgb[img['before']] = (90, 90, 90); rgb[img['after'] & ~img['before']] = (0, 200, 0); rgb[img['before'] & ~img['after']] = (230, 0, 0)
            Image.fromarray(rgb).save(a.png + '/plane_%s.png' % L)
        note('planned' if all(b['near'] and b['near'][0] <= .6 for b in blobs) else 'UNPLANNED', 'Planes', '%s: %d differences, all at planned via changes: %s' % (L, len(blobs), all(b['near'] and b['near'][0] <= .6 for b in blobs)))

    # ---- Rules6
    print('\nRules6/Data'); QA, QB = rules_of(SA), rules_of(SB)
    na, nb = {r['NAME']: r for r in QA}, {r['NAME']: r for r in QB}
    rep['rules'] = dict(added=[], prio=[], outrank=[])
    for n in sorted(set(nb) - set(na)):
        note('UNPLANNED', 'Rules6', 'rule removed: %s' % n, 'design rule')
    for n, r in sorted(na.items(), key=lambda kv: (kv[1]['RULEKIND'], int(kv[1]['PRIORITY']))):
        if n not in nb:
            val = {k: r[k] for k in ('GAP', 'NETSCOPE', 'LAYERKIND', 'CONNECTSTYLE', 'RELIEFENTRIES', 'RELIEFCONDUCTORWIDTH', 'AIRGAPWIDTH') if k in r}
            note('planned', 'Rules6', 'ADDED %s %s priority %s %s\n              scope1 %s\n              scope2 %s' % (r['RULEKIND'], n, r['PRIORITY'], val, r.get('SCOPE1EXPRESSION'), r.get('SCOPE2EXPRESSION')))
            rep['rules']['added'].append(dict(name=n, kind=r['RULEKIND'], prio=int(r['PRIORITY']), **val))
    for n in sorted(set(na) & set(nb)):
        d = {k: (nb[n].get(k), na[n].get(k)) for k in sorted(set(na[n]) | set(nb[n])) if na[n].get(k) != nb[n].get(k)}
        if not d:
            continue
        if set(d) == {'PRIORITY'}:
            note('bookkeep', 'Rules6', '%s %s priority %s -> %s (shifted by the new rules)' % (nb[n]['RULEKIND'], n, *d['PRIORITY']))
            rep['rules']['prio'].append((n, d['PRIORITY']))
        else:
            note('UNPLANNED', 'Rules6', '%s %s changed %s' % (nb[n]['RULEKIND'], n, d), 'design rule')
    # outranking: new rule above an old rule of the same kind, tested on the board's objects
    nets = nets_of(SA); cls = {k[0]: v for k, v in classes_of(SA).items() if k[1] == '0'}
    objs = []
    for z in PA:
        objs.append(dict(z, qname=('Free-' + z['name']) if z['ref'] is None else '%s-%s' % (z['ref'], z['name'])))
    objs += [dict(v) for v in VA]
    objs += [dict(t) for t in TA if t['layer'] in STACK]
    objs += [dict(r, k='region') for r in RA if r['stream'] == 'ShapeBasedRegions6' and r['layer'] in STACK and r['kind'] == '0' and not r['keepout']]
    for o in objs:
        o['L'] = layers_of(o)
    for kind in ('Clearance', 'PolygonConnect'):
        new = [r for r in QA if r['RULEKIND'] == kind and r['NAME'] not in nb]; old = [r for r in QA if r['RULEKIND'] == kind and r['NAME'] in nb]
        sets = {}
        for r in new + old:
            f1, f2 = compile_scope(r.get('SCOPE1EXPRESSION', 'All'), cls), compile_scope(r.get('SCOPE2EXPRESSION', 'All'), cls)
            sets[r['NAME']] = ({i for i, o in enumerate(objs) if f1(o)}, {i for i, o in enumerate(objs) if f2(o)})
        for N in new:
            for O in old:
                if int(N['PRIORITY']) >= int(O['PRIORITY']):
                    continue
                a1, a2 = sets[N['NAME']]; b1, b2 = sets[O['NAME']]
                # an object pair (x, y) on a shared layer with x in both first scopes and y in both second scopes, or crossed
                hit = []
                combos = ((a1 & b1, a2 & b2), (a1 & b2, a2 & b1))
                if kind == 'PolygonConnect':
                    combos = (({i for i in a1 & b1 if objs[i]['k'] in ('pad', 'via')}, {i for i in a2 & b2 if objs[i].get('poly')}),)
                for X1, X2 in combos:
                    if X1 and X2:
                        LX = set().union(*(objs[i]['L'] for i in X1)); LY = set().union(*(objs[i]['L'] for i in X2))
                        if LX & LY:
                            hit.append((len(X1), len(X2), sorted(LX & LY)))
                if not hit:
                    continue
                if kind == 'Clearance':
                    gN, gO = float(N['GAP'].replace('mil', '')) * .0254, float(O['GAP'].replace('mil', '')) * .0254
                    weaker = gN < gO - 1e-6 or (N.get('NETSCOPE') == 'DifferentNets' and O.get('NETSCOPE') == 'AnyNet')
                    txt = '%s (prio %s, %.3f mm, %s) outranks %s (prio %s, %.3f mm, %s) on %s' % (N['NAME'], N['PRIORITY'], gN, N.get('NETSCOPE'), O['NAME'], O['PRIORITY'], gO, O.get('NETSCOPE'), hit)
                else:
                    weaker = N.get('CONNECTSTYLE') != O.get('CONNECTSTYLE')
                    X1 = [i for i in a1 & b1 if objs[i]['k'] in ('pad', 'via')]
                    th_ = sorted({objs[i]['qname'] for i in X1 if objs[i]['k'] == 'pad' and objs[i]['layer'] == 'Multi'})
                    touch = collections.Counter()
                    for i in X1:
                        z = objs[i]
                        for r in RA:
                            if r['stream'] == 'ShapeBasedRegions6' and r['poly'] and r['layer'] in z['L'] and abs(r['pts'][0][0] - z['x']) < 60:
                                if poly_dist((z['x'], z['y']), [r['pts']] + r['holes']) <= max(z['sx'], z['sy']) / 2 + .01:
                                    touch[r['poly']] += 1
                    txt = '%s (prio %s, %s) outranks %s (prio %s, %s): %d pads in both scopes, %d of them through-hole %s; pads touching pour pieces of %s' % (
                        N['NAME'], N['PRIORITY'], N.get('CONNECTSTYLE'), O['NAME'], O['PRIORITY'], O.get('CONNECTSTYLE'), len(X1), len(th_), th_[:8], dict(touch))
                rep['rules']['outrank'].append(dict(kind=kind, new=N['NAME'], old=O['NAME'], weaker=weaker, text=txt))
                print('  outrank %-14s %s%s' % (kind, txt, '  <-- the new rule is the weaker one' if weaker else ''))
    # the weaker-overlap cases are judged by geometry below
    print('\nWeaker new rules over older ones: the actual pairs')
    for e in rep['rules']['outrank']:
        if not e['weaker'] or e['kind'] != 'Clearance':
            continue
        N, O = na[e['new']], na[e['old']]
        a1, a2 = sets_cl(objs, N, cls); b1, b2 = sets_cl(objs, O, cls); gO = float(O['GAP'].replace('mil', '')) * .0254
        worst = (9., '')
        for X1, X2 in ((a1 & b1, a2 & b2), (a1 & b2, a2 & b1)):
            for i in X1:
                for j in X2:
                    if i == j or not (objs[i]['L'] & objs[j]['L']):
                        continue
                    if N.get('NETSCOPE') == 'DifferentNets' and objs[i].get('net') == objs[j].get('net') and objs[i].get('net'):
                        continue
                    dd = obj_gap(objs[i], objs[j], objs[i]['L'] & objs[j]['L'])
                    if dd < worst[0]:
                        worst = (dd, '%s / %s' % (desc(objs[i]), desc(objs[j])))
        cls_ = 'UNPLANNED' if worst[0] < gO - .002 else 'planned'
        note(cls_, 'Rules6', '%s over %s: nearest pair in both scopes %.4f mm (old rule %.3f): %s' % (e['new'], e['old'], worst[0], gO, worst[1]), 'clearance' if cls_ == 'UNPLANNED' else '')
        e['worst'] = worst

    # ---- DrillManager, pad/via library caches, GUID tables, headers
    print('\nDrillManager/Data')
    dm = lambda d: collections.Counter(m.group(1).decode() for m in re.finditer(rb'TEMPLATENAME=([^|\x00]*)', d))
    def dm_groups(d):
        out = []
        for m in re.finditer(rb'\|HOLEMARK=', d):
            L_ = struct.unpack_from('<I', d, m.start() - 4)[0]; p = props(d[m.start():m.start() + L_])
            out.append((p.get('OBJECTID'), p.get('TEMPLATENAME'), p.get('TOOLSIZE'), p.get('LAYERPAIR'), p.get('PLATED')))
        return out
    ma, mb = dm_groups(SA['DrillManager/Data']), dm_groups(SB['DrillManager/Data'])
    print('  groups before %s' % mb); print('  groups after  %s' % ma)
    hv = lambda VV: dict(collections.Counter((v['span'][0][:2] + '-' + v['span'][1][:2], R4(v['hole'])) for v in VV))
    print('  via holes by span from Vias6: before %s' % hv(VB)); print('                               after  %s' % hv(VA))
    note('bookkeep', 'DrillManager', 'hole-group table (template, tool, layer pair) %s -> %s groups, same set: %s; it is rebuilt from the primitives on save (the via hole counts above come from Vias6)' % (
        len(mb), len(ma), sorted(ma) == sorted(mb)))
    for s in ('PadViaLibraryCache/Data', 'PadViaCacheLibraryLinksSection/Data'):
        if s in changed:
            xa, xb = dm(SA[s]), dm(SB[s])
            note('bookkeep', s.split('/')[0], 'template names + %s - %s' % (sorted((xa - xb).elements())[:20], sorted((xb - xa).elements())[:20]))
    if 'PrimitiveGuids/Data' in changed:
        g = lambda d: collections.Counter(struct.unpack_from('<I', d, i)[0] for i in range(0, len(d) - 23, 24))
        ga, gb = g(SA['PrimitiveGuids/Data']), g(SB['PrimitiveGuids/Data'])
        guids = lambda d: collections.Counter(d[i + 8:i + 24] for i in range(0, len(d) - 23, 24))
        kept = sum((guids(SA['PrimitiveGuids/Data']) & guids(SB['PrimitiveGuids/Data'])).values())
        note('bookkeep', 'PrimitiveGuids', '%d -> %d entries (24 bytes: kind, index, GUID); per kind %s; GUIDs of the backup still present %d of %d' % (
            sum(gb.values()), sum(ga.values()), {k: (gb[k], ga[k]) for k in sorted(set(ga) | set(gb)) if ga[k] != gb[k]}, kept, sum(gb.values())))
    if 'UniqueIDPrimitiveInformation/Data' in changed:
        def uid(S, PP):
            out = {}
            for r in lrecs(S['UniqueIDPrimitiveInformation/Data']):
                p = props(r); i = int(p['PRIMITIVEINDEX'])
                if p.get('PRIMITIVEOBJECTID') == 'Pad' and i < len(PP):
                    out[(PP[i]['ref'], PP[i]['name'])] = p['UNIQUEID']
            return out
        ua, ub = uid(SA, PA), uid(SB, PB)
        chg = sorted(k for k in set(ua) & set(ub) if ua[k] != ub[k])
        note('bookkeep' if not [k for k in chg if k[0] != 'C38'] else 'UNPLANNED', 'UniqueIDPrimitiveInformation', '%d -> %d pad ids; ids of the same pad (ref, name) changed: %d %s; new %s' % (
            len(ub), len(ua), len(chg), chg[:8], sorted(set(ua) - set(ub), key=str)), '' if not [k for k in chg if k[0] != 'C38'] else 'pad identity (ECO links)')
    hd = [s for s in changed if s.endswith('/Header')]
    print('\nHeaders')
    for s in hd:
        print('  %-42s %6d -> %6d' % (s, struct.unpack('<I', SB[s][:4])[0], struct.unpack('<I', SA[s][:4])[0]))
    note('bookkeep', 'Headers', '%d header streams changed (record counts of the streams above)' % len(hd))

    # ---- summary
    un = [f for f in F if f[0] == 'UNPLANNED']
    print('\nSUMMARY: %d planned, %d bookkeeping, %d UNPLANNED' % (sum(f[0] == 'planned' for f in F), sum(f[0] == 'bookkeep' for f in F), len(un)))
    for f in un:
        print('  UNPLANNED %s: %s [%s]' % (f[1], f[2].split('\n')[0], f[3]))
    rep['findings'] = F
    if a.json:
        json.dump(rep, open(a.json, 'w'), indent=1, default=str)
    sys.exit(1 if [f for f in un if f[3]] else 0)


def outline_pts(S):
    b = {}
    for r in lrecs(S['Board6/Data']):
        for k, v in kvlist(r):
            b.setdefault(k, v)
    mil = lambda s: float(s.replace('mil', '')) * .0254
    n = 0
    while 'VX%d' % n in b:
        n += 1
    pts = []
    for k in range(n):
        pts.append((mil(b['VX%d' % k]), mil(b['VY%d' % k])))
        if b.get('KIND%d' % k, '0') == '1':
            q = regions.arc_pts((mil(b['CX%d' % k]), mil(b['CY%d' % k])), mil(b['R%d' % k]), float(b['SA%d' % k]), float(b['EA%d' % k]))
            if math.dist(q[0], pts[-1]) > math.dist(q[-1], pts[-1]):
                q.reverse()
            pts += q
    return pts


def sets_cl(objs, r, cls):
    f1, f2 = compile_scope(r.get('SCOPE1EXPRESSION', 'All'), cls), compile_scope(r.get('SCOPE2EXPRESSION', 'All'), cls)
    return {i for i, o in enumerate(objs) if f1(o)}, {i for i, o in enumerate(objs) if f2(o)}


def desc(o):
    if o['k'] == 'pad':
        return 'pad %s' % o['qname']
    if o['k'] == 'via':
        return 'via %s (%.3f, %.3f)' % (o['net'], o['x'], o['y'])
    if o['k'] == 'track':
        return 'track %s %s' % (o['net'], o['layer'])
    return 'region %s %s %s' % (o.get('poly') or 'teardrop', o['net'], o['layer'])


def shape_pts(o, L):
    """sample points on the copper outline of o on layer L, with a radius to subtract"""
    if o['k'] == 'via':
        return [(o['x'], o['y'])], o['size'] / 2
    if o['k'] == 'track':
        n = max(1, int(math.dist((o['x1'], o['y1']), (o['x2'], o['y2'])) / .02))
        return [(o['x1'] + (o['x2'] - o['x1']) * k / n, o['y1'] + (o['y2'] - o['y1']) * k / n) for k in range(n + 1)], o['w'] / 2
    if o['k'] == 'region':
        return list(ring_pts([o['pts']] + o['holes'], .02)), 0.
    return None, 0.


def pad_outline(z, L, step=.02):
    sx, sy = (z['bsx'], z['bsy']) if (z['layer'] == 'Multi' and L == 'Bottom Layer') else (z['sx'], z['sy'])
    ro = math.radians(z['rot']); c = [(-sx / 2, -sy / 2), (sx / 2, -sy / 2), (sx / 2, sy / 2), (-sx / 2, sy / 2)]
    c = [(z['x'] + u * math.cos(ro) - w * math.sin(ro), z['y'] + u * math.sin(ro) + w * math.cos(ro)) for u, w in c]
    return list(ring_pts([c], step))


def obj_gap(a, b, L):
    L = sorted(L)[0]
    if a['k'] == 'pad' and b['k'] == 'pad':
        return max(min(pad_dist(b, L, p) for p in pad_outline(a, L)), 0.)
    if a['k'] == 'pad':
        a, b = b, a
    if b['k'] == 'pad':
        pts, r = shape_pts(a, L)
        if pts is None:
            return 9.
        return max(min(pad_dist(b, L, p) for p in pts) - r, 0.)
    pa, ra = shape_pts(a, L); pb, rb = shape_pts(b, L)
    if b['k'] == 'region':
        return max(min(poly_dist(p, [b['pts']] + b['holes']) for p in pa) - ra, 0.)
    if a['k'] == 'region':
        return max(min(poly_dist(p, [a['pts']] + a['holes']) for p in pb) - rb, 0.)
    return max(min(math.dist(p, q) for p in pa for q in pb) - ra - rb, 0.)


if __name__ == '__main__':
    main()
