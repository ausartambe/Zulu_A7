"""Check the SAVED PcbLib after AsarLibMolex_MX1.pas (read-only, raw decode), before the ECO uses it.

    python -B check_lib_mx.py PLANDIR [LIB.PcbLib]        exit 0 = PASS (default: Rev_3 Asar_feather.PrjPcb/asar_feather.PcbLib)
    python -B check_lib_mx.py PLANDIR --self-test         exit 0 = the checker passes a good footprint and fails seven bad ones

Why: AsarX4Footprint4.pas once reported a drawn footprint and saved an EMPTY one. So the file is what counts:
  * MOLEX-503398-1892 holds exactly the 14 pads (name, centre, size, rectangular, Top, no hole), the tracks and the arcs
    emit_lib.spec() asks for, and the height 1.28;
  * every footprint of the Rev_2 library (the base of Rev_3, md5 9cc2ac8e) is still there with the same primitives.
"""
import collections
import os
import struct
import sys

import common_mx as C
import emit_lib

U = C.U
LIB = os.path.join(C.REV, 'Asar_feather.PrjPcb', 'asar_feather.PcbLib')
BASE = os.path.normpath(os.path.join(C.REV, '..', 'Rev_2', 'Asar_feather.PrjPcb', 'asar_feather.PcbLib'))
LAY = {1: 'eTopLayer', 33: 'eTopOverlay', 34: 'eBottomOverlay', 32: 'eBottomLayer', 74: 'eMultiLayer', 59: 'eMechanical3', 63: 'eMechanical7',
       69: 'eMechanical13'}
NSUB = {1: 1, 2: 6, 3: 1, 4: 1, 5: 2, 6: 1, 11: 1, 12: 1}


def records(s):
    n = struct.unpack_from('<I', s, 0)[0]
    i, out = 4 + n, []
    while i < len(s) and s[i]:
        t, subs = s[i], []
        i += 1
        for _ in range(NSUB[t]):
            m = struct.unpack_from('<I', s, i)[0]
            subs.append(s[i + 4:i + 4 + m])
            i += 4 + m
        out.append((t, subs))
    return out


def footprint(recs):
    """{'pads': {name: (layer, cx, cy, dx, dy, hole, shape)}, 'tracks': [...], 'arcs': [...], 'bodies': [...], 'other': Counter}"""
    f = {'bodies': [], 'pads': collections.OrderedDict(), 'npads': 0, 'tracks': [], 'arcs': [], 'other': collections.Counter()}
    for t, s in recs:
        b = s[0]
        if t == 2:
            g = s[4]
            x, y, dx, dy = struct.unpack_from('<4i', g, 13)
            f['npads'] += 1
            f['pads'][b[1:].decode('latin1')] = (LAY.get(g[0], g[0]), x * U, y * U, dx * U, dy * U, struct.unpack_from('<i', g, 45)[0] * U, g[49])
        elif t == 4:
            x1, y1, x2, y2, w = struct.unpack_from('<5i', b, 13)
            f['tracks'].append((LAY.get(b[0], b[0]), w * U, x1 * U, y1 * U, x2 * U, y2 * U))
        elif t == 1:
            x, y, r = struct.unpack_from('<3i', b, 13)
            f['arcs'].append((LAY.get(b[0], b[0]), r * U, struct.unpack_from('<i', b, 41)[0] * U, x * U, y * U))
        elif t == 12:
            f['bodies'].append(body(b))
            f['other'][t] += 1
        else:
            f['other'][t] += 1
    return f


def body(b):
    """(layer, x0, y0, x1, y1, standoff, height) of an extruded 3D body, mm: the text block, then count and x, y doubles"""
    i = b.index(b'V7_LAYER=')
    n = struct.unpack_from('<I', b, i - 4)[0]
    t = dict(x.split('=', 1) for x in b[i:i + n].rstrip(b'\0').decode('latin1').split('|') if '=' in x)
    m = struct.unpack_from('<I', b, i + n)[0]
    q = [struct.unpack_from('<2d', b, i + n + 4 + 16 * k) for k in range(m)]
    xs, ys = [p[0] * U for p in q], [p[1] * U for p in q]
    mm = lambda k: float(t[k][:-3]) * 0.0254  # noqa: E731
    return (t['V7_LAYER'], min(xs), min(ys), max(xs), max(ys), mm('STANDOFFHEIGHT'), mm('OVERALLHEIGHT'))


# The Molex footprint's 3D body, added by hand in Altium on 2026-12-16 after the review of the saved board (Tools >
# Manage 3D Bodies for Current Component, polygon of Mechanical 3): housing 13.10 x 14.05, 1.40 high (1.28 +0.12).
BODY = ('MECHANICAL13', -6.55, -7.025, 6.55, 7.025, 0.0, 1.40)


def body_faults(bodies):
    if len(bodies) != 1:
        return ['%d 3D bodies, expected 1' % len(bodies)]
    g = bodies[0]
    return [] if g[0] == BODY[0] and all(abs(u - v) <= 0.005 for u, v in zip(g[1:], BODY[1:])) else ['3D body %s, expected %s' % (g, BODY)]


def read_lib(path):
    import olefile
    o = olefile.OleFileIO(path)
    names = sorted({e[0] for e in o.listdir() if len(e) == 2 and e[1] == 'Data' and e[0] not in (
        'Library', 'FileVersionInfo', 'FileHeader', 'ModelsNoEmbed', 'Models', 'Textures', 'LayerKindMapping', 'PadViaLibrary')})
    out, par = {}, {}
    for n in names:
        s = o.openstream(n + '/Data').read()
        if len(s) < 5:
            continue
        m = struct.unpack_from('<I', s, 0)[0]
        name = s[5:4 + m].decode('latin1')
        out[name] = footprint(records(s))
        if o.exists(n + '/Parameters'):
            par[name] = o.openstream(n + '/Parameters').read()[4:].decode('latin1')
    o.close()
    return out, par


def near(a, b, e=0.001):
    return all(abs(x - y) <= e for x, y in zip(a, b))


def compare(fp, par, sp):
    bad = []
    if fp['npads'] != len(sp['pads']) or set(fp['pads']) != set(sp['pads']):
        bad.append('pads %d %s, expected %d' % (fp['npads'], sorted(fp['pads']), len(sp['pads'])))
    for n, (x0, y0, x1, y1) in sp['pads'].items():
        g = fp['pads'].get(n)
        if g and (g[0] != 'eTopLayer' or not near(g[1:6], ((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, 0)) or g[6] != 2):
            bad.append('pad %s is %s' % (n, g))
    for what, key, k in (('tracks', 'tracks', 2), ('arcs', 'arcs', 3)):
        left = list(fp[key])
        for w in sp[key]:
            hit = [g for g in left if g[0] == w[0] and (near(g[1:], w[1:]) or (key == 'tracks' and near(g[1:], (w[1],) + w[4:6] + w[2:4])))]
            if hit:
                left.remove(hit[0])
            else:
                bad.append('%s: missing %s' % (what, w))
        if left:
            bad.append('%s: not in the spec: %s' % (what, left[:3]))
    bad += body_faults(fp['bodies'])
    if set(fp['other']) - {12}:
        bad.append('other primitives (kind: count) %s' % dict(fp['other']))
    if par is not None:
        h = [p for p in par.split('|') if p.upper().startswith('HEIGHT=')]
        if not h or abs(float(h[0].split('=')[1].strip('\x00').replace('mil', '')) * 0.0254 - sp['height']) > 0.001:
            bad.append('height %s, expected %.2f mm' % (h or 'missing', sp['height']))
    return bad


def same(a, b):
    r = lambda f: (sorted((n,) + tuple(round(v, 3) if isinstance(v, float) else v for v in p) for n, p in f['pads'].items()), f['npads'],
                   sorted(str([round(v, 3) if isinstance(v, float) else v for v in t]) for t in f['tracks']),
                   sorted(str([round(v, 3) if isinstance(v, float) else v for v in t]) for t in f['arcs']), sorted(f['other'].items()))
    return r(a) == r(b)


def self_test(sp):
    import copy
    good = {'pads': collections.OrderedDict((n, ('eTopLayer', (b[0] + b[2]) / 2, (b[1] + b[3]) / 2, b[2] - b[0], b[3] - b[1], 0.0, 2))
                                            for n, b in sp['pads'].items()),
            'npads': 14, 'tracks': list(sp['tracks']), 'arcs': list(sp['arcs']), 'bodies': [BODY], 'other': collections.Counter({12: 1})}
    par = 'PATTERN=%s|HEIGHT=%.4fmil|' % (C.PATTERN, sp['height'] / 0.0254)
    ok = not compare(good, par, sp)
    print('  good footprint: %s' % ('PASS' if ok else compare(good, par, sp)))

    def bad(what, fn):
        f = copy.deepcopy(good)
        p = fn(f) or par
        r = compare(f, p, sp)
        print('  %-28s %s' % (what, 'caught: ' + r[0][:110] if r else 'MISSED'))
        return bool(r)
    empty = lambda f: f.update(pads=collections.OrderedDict(), npads=0, tracks=[], arcs=[])
    n = [bad('empty footprint', empty), bad('pad B missing', lambda f: (f['pads'].pop('B'), f.update(npads=13))[1]),
         bad('pad G2 0.01 off', lambda f: f['pads'].update(G2=('eTopLayer', -6.39) + f['pads']['G2'][2:])),
         bad('round pad 4', lambda f: f['pads'].update({'4': f['pads']['4'][:6] + (1,)})), bad('arc lost', lambda f: f['arcs'].pop() and None),
         bad('silk line lost', lambda f: f['tracks'].pop() and None), bad('height 1.40', lambda f: 'HEIGHT=55.1181mil|')]
    lib, par0 = read_lib(BASE)                                           # the decoder itself, on real footprints
    hx = {p['pad']: p for p in C.load(C.MX, 'model_base.json')['pads'] if p['ref'] == 'X3'}
    dm = lib['DM3D-SF']
    far = max(max(abs(C.ECO_ORG[0] - p[2] - hx[q]['x']), abs(C.ECO_ORG[1] - p[1] - hx[q]['y']), abs(p[3] - hx[q]['h']), abs(p[4] - hx[q]['w']))
              for q, p in dm['pads'].items())
    tabs = {p[6] for p in dm['pads'].values()}
    print('  decoder: %d footprints in the Rev_2 library; DM3D-SF pads mapped to the board match model_base.json within %.4f mm; shape codes %s' % (len(lib), far, tabs))
    ok = ok and all(n) and len(hx) == 14 == dm['npads'] and far < 0.002
    print('CHECK_LIB_MX SELF-TEST: %s' % ('PASS' if ok else 'FAIL'))
    return ok


def main():
    sp = emit_lib.spec(C.Plan(sys.argv[1]))
    if '--self-test' in sys.argv:
        sys.exit(0 if self_test(sp) else 1)
    path = sys.argv[2] if len(sys.argv) > 2 else LIB
    lib, par = read_lib(path)
    base, _ = read_lib(BASE)
    bad = []
    if C.PATTERN not in lib:
        bad.append('%s is not in the library' % C.PATTERN)
    else:
        f = lib[C.PATTERN]
        bad += compare(f, par.get(C.PATTERN, ''), sp)
        print('  %s: %d pads, %d tracks, %d arcs' % (C.PATTERN, f['npads'], len(f['tracks']), len(f['arcs'])))
    diff = [n for n in base if n not in lib or not same(base[n], lib[n])]
    extra = [n for n in lib if n not in base and n != C.PATTERN]
    print('  the other footprints: %d in the Rev_2 library, %d changed or missing %s, new besides the Molex: %s' % (len(base), len(diff), diff, extra or 'none'))
    bad += ['footprint changed or missing: ' + n for n in diff]
    for b in bad:
        print('  FAIL ' + b)
    print('CHECK_LIB_MX: %s' % ('PASS' if not bad else 'FAIL'))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
