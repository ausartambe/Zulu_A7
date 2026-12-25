"""Proofs on the SAVED Rev 3 board after the MX1 scripts (read-only; one child python at a time).

    python -B post_apply_mx.py PLANDIR SAVED_MODEL.json SAVED_COMPS.json SAVED.PcbDoc          exit 0 = all PASS
    python -B post_apply_mx.py PLANDIR --self-test       the plan's own models as the "saved" board, then bad copies of them,
                                                         then the unchanged base board: exit 0 = good passes, bad fails

SAVED_MODEL  ASAR_MODEL=<out.json> <KiCad python> tools/route_model.py            (saved, microvia-marked, closed board)
SAVED_COMPS  <KiCad python> tools/comps_from_board.py <out.json> PLANDIR/body_mech_x3.json
  1  compare_saved.py: pads, tracks and vias of the saved board = model_placed.json  -> MATCH
  2  X3 is MOLEX-503398-1892 / Bottom / 270 and its 14 pads span body_mech_x3.json's pad_ext (0.002); pad sizes = pattern.py;
     every moved part has the side, rotation and footprint of comps_after.json; no other part changed
  3  gates_mx.py on the saved board (holes, no-copper areas, bodies, edge, ANALOG, ties, stubs, SD lengths, laser count)
  4  relgate_plan.py: the release body gate's verdict -> BODY_GATE PASS
  5  raw decode of the PcbDoc, for what the extracts do not carry: the keep-out fills (the Molex set, the Hirose pair gone),
     one 3D body per placed part on its box (X3: 1.40 high, its maximum, Mechanical 13, Bottom), the silk of X3 on the Bottom Overlay,
     REV3 instead of REV2, hidden names, X3's stored origin, and every laser marked as a microvia
"""
import collections
import copy
import json
import os
import struct
import subprocess
import sys
import tempfile

import common_mx as C
import emit_keepout
import emit_lib
import emit_place
import pattern as P

LASER_HOLES = {(0.30, 0.15), (0.25, 0.10)}


def run(title, args, cwd):
    r = subprocess.run([sys.executable, '-B'] + args, cwd=cwd, capture_output=True, text=True)
    out = (r.stdout + r.stderr).replace(C.BS, '/').replace(C.REV.replace(C.BS, '/'), '<rev>').strip().splitlines()
    return r.returncode, out


def ext(pads):
    return [min(p['x'] - p['w'] / 2 for p in pads), min(p['y'] - p['h'] / 2 for p in pads),
            max(p['x'] + p['w'] / 2 for p in pads), max(p['y'] + p['h'] / 2 for p in pads)]


def models(pl, model, comps, say, only=None):
    """checks 1-4; returns the failures"""
    bad = []
    if only is None or 1 in only:
        rc, out = run('1', [os.path.join(C.ROUTE, 'npth_fix', 'compare_saved.py'), model, os.path.join(pl.dir, 'model_placed.json')], pl.dir)
        say('1 compare_saved: ' + ' | '.join(out[-9:]))
        if not out or out[-1] != 'MATCH':
            bad.append('1 compare_saved is not MATCH')
    M, D = json.load(open(model)), json.load(open(comps))
    want = C.load(pl.dir, 'comps_after.json')
    mech = C.load(pl.dir, 'body_mech_x3.json')['X3']
    if only is None or 2 in only:
        x = [p for p in M['pads'] if p['ref'] == 'X3']
        e = max(abs(a - b) for a, b in zip(ext(x), mech['pad_ext'])) if x else 99
        size = [p['pad'] for p in x if p['pad'] not in P.PADS or abs(p['w'] - (P.PADS[p['pad']][3] - P.PADS[p['pad']][1])) > 0.001 or
                abs(p['h'] - (P.PADS[p['pad']][2] - P.PADS[p['pad']][0])) > 0.001 or p['layers'] != ['Bottom Layer'] or p['net'] != P.NETS[p['pad']]]
        k = lambda c: (c['layer'], round(float(c['rot']) % 360, 2), c['pattern'])
        a, b = {c['ref']: k(c) for c in D['comps']}, {c['ref']: k(c) for c in want['comps']}
        diff = {r: (a.get(r), b.get(r)) for r in set(a) | set(b) if a.get(r) != b.get(r)}
        say('2 X3 pad extent max diff %.4f, wrong pads %s; parts %d, differing %s' % (e, size or 'none', len(a), diff or 'none'))
        if len(x) != 14 or e > 0.002 or size:
            bad.append('2 X3 pads')
        if diff or a.get('X3') != ('BOTTOM', 270.0, C.PATTERN):
            bad.append('2 parts differ from comps_after.json: %s' % sorted(diff))
        if D['mech'].get('X3') != mech:
            bad.append('2 SAVED_COMPS was not built with PLANDIR/body_mech_x3.json')
    if only is None or 3 in only:
        rc, out = run('3', [os.path.join(C.MX, 'gates_mx.py'), pl.dir, model, comps], pl.dir)
        fl = [l.strip() for l in out if 'FAIL' in l]
        say('3 gates_mx: exit %d; %s' % (rc, out[-1] if out else ''))
        for l in fl[:6]:
            say('    ' + l[:170])
        if rc:
            bad.append('3 gates_mx exit %d' % rc)
    if only is None or 4 in only:
        rc, out = run('4', [os.path.join(C.ROUTE, 'mount_fix', 'holeC', 'relgate_plan.py'), model, comps], pl.dir)
        say('4 ' + ' | '.join(out[-2:]))
        if rc or 'BODY_GATE PASS' not in out:
            bad.append('4 release body gate')
            for l in [l for l in out if 'FAIL' in l][:4]:
                say('    ' + l[:170])
    return bad


def near(a, b, e):
    return all(abs(x - y) <= e for x, y in zip(a, b))


def decode(path):
    import silk_decode as SD
    d = SD.load(path)
    comps = [SD.kv(r) for r in SD.split_ascii(d['Components6/Data'])]
    U = C.U
    own = lambda s: None if struct.unpack_from('<H', s, 7)[0] == 0xFFFF else comps[struct.unpack_from('<H', s, 7)[0]]['SOURCEDESIGNATOR']
    o = {'comps': {c['SOURCEDESIGNATOR']: c for c in comps}, 'fills': [], 'vias': collections.Counter(), 'silk': SD.decode(path)}
    for _, (s,) in SD.split_bin(d['Fills6/Data'], 1):
        o['fills'].append((s[0], s[2], own(s), tuple(v * U for v in struct.unpack_from('<4i', s, 13)), s[46] if len(s) > 46 else 0))
    for _, (s,) in SD.split_bin(d['Vias6/Data'], 1):
        size, hole = (round(v * U, 3) for v in struct.unpack_from('<2i', s, 21))
        lo, hi = s[29], s[30]
        if (size, hole) in LASER_HOLES and (lo, hi) in ((1, 4), (4, 2), (3, 5), (5, 32)):
            o['vias'][s[312] if len(s) > 312 else None] += 1
    o['bodies'] = collections.defaultdict(list)
    for ref, lay, box, h, proj in C.board_bodies(path):
        o['bodies'][ref].append((lay, box, h, proj))
    o['mil'] = SD.mil
    return o


def board(pl, B, say):
    """check 5 on the decoded PcbDoc"""
    bad = []
    want, _, _ = emit_keepout.fills(pl, quiet=True)
    left = [f for f in B['fills']]
    for n, r in want:
        h = [f for f in left if f[0] == 32 and f[2] is None and near(f[3], r, 0.002) and f[1] & 2 and f[4] & 7 == 7]
        if len(h) != 1:
            bad.append('5 keep-out fill %s is there %d times' % (n, len(h)))
        for f in h:
            left.remove(f)
    if left:
        bad.append('5 fills that should not be there: %s' % [(f[0], tuple(round(v, 3) for v in f[3])) for f in left])
    say('5 fills %d (want %d), left over %d' % (len(B['fills']), len(want), len(left)))
    boxes = {'X3': tuple(pl.B['body'])}
    boxes.update({m['ref']: m['box1'] for m in pl.moves})
    for ref, box in sorted(boxes.items()):
        b = B['bodies'].get(ref, [])
        ok = len(b) == 1 and b[0][0] == 69 and near(b[0][1], box, 0.005) and (ref != 'X3' or (abs(b[0][2] - P.HEIGHT_MAX) < 0.002 and b[0][3] == '1'))
        if not ok:
            bad.append('5 3D body of %s: %s' % (ref, [(x[0], tuple(round(v, 3) for v in x[1]), round(x[2], 3), x[3]) for x in b]))
    nb = sum(map(len, B['bodies'].values()))
    n0 = len(C.board_bodies())
    say('5 3D bodies %d (base %d)' % (nb, n0))
    if nb != n0:
        bad.append('5 the board holds %d 3D bodies, the base %d' % (nb, n0))
    t, txt = emit_place.REV_TXT, [x for x in B['silk']['texts'] if x['owner'] is None and x['text'] in ('REV2', 'REV3')]
    if len(txt) != 1 or txt[0]['text'] != 'REV3' or txt[0]['layer'] != 'Top Overlay' or not near(
            (txt[0]['x'], txt[0]['y'], txt[0]['h'], txt[0]['stroke']), (t['x'], t['y'], t['h'], t['w']), 0.002):
        bad.append('5 revision text: %s' % txt)
    c = B['comps'].get('X3', {})
    at = (B['mil'](c.get('X', '0mil')), B['mil'](c.get('Y', '0mil')))
    if c.get('PATTERN') != C.PATTERN or not near(at, pl.org, 0.002) or c.get('LAYER') != 'BOTTOM':
        bad.append('5 X3 record: %s at %s %s' % (c.get('PATTERN'), C.txy(at), c.get('LAYER')))
    vis = [r for r in boxes if B['comps'].get(r, {}).get('NAMEON') == 'TRUE' or B['comps'].get(r, {}).get('COMMENTON') == 'TRUE']
    if vis:
        bad.append('5 visible names: %s' % vis)
    sp = emit_lib.spec(pl)
    wl = [C.to_board(pl.org, *l[2:4]) + C.to_board(pl.org, *l[4:6]) for l in sp['tracks'] if l[0] == 'eTopOverlay']
    wd = [C.to_board(pl.org, *a[3:5]) for a in sp['arcs'] if a[0] == 'eTopOverlay']
    gl = [(s['x1'], s['y1'], s['x2'], s['y2']) for s in B['silk']['tracks'] if s['owner'] == 'X3' and s['layer'] == 'Bottom Overlay']
    gd = [(s['x'], s['y']) for s in B['silk']['arcs'] if s['owner'] == 'X3' and s['layer'] == 'Bottom Overlay']
    for w in wl:
        if not any(near(g, w, 0.002) or near(g, w[2:] + w[:2], 0.002) for g in gl):
            bad.append('5 silk line %s is missing' % (tuple(round(v, 3) for v in w),))
    if len(gl) != len(wl) or len(gd) != 1 or not near(gd[0], wd[0], 0.002):
        bad.append('5 X3 Bottom silk: %d lines (want %d), dots %s (want %s)' % (len(gl), len(wl), gd, wd))
    say('5 X3 silk on the Bottom Overlay: %d lines, %d dot(s); text %s; lasers marked %d, unmarked %d' % (
        len(gl), len(gd), [x['text'] for x in txt], B['vias'].get(1, 0), B['vias'].get(0, 0)))
    if B['vias'].get(0, 0) or set(B['vias']) - {0, 1}:
        bad.append('5 unmarked lasers: %s (run tools/mark_microvias.py)' % dict(B['vias']))
    return bad


def as_planned(pl, B):
    """the base board's decode edited to the state the scripts must leave: the positive case of check 5"""
    F = {k: copy.deepcopy(v) for k, v in B.items() if k != 'mil'}
    F['mil'] = B['mil']
    F['fills'] = [(32, 2, None, tuple(r), 0x1F) for _, r in emit_keepout.fills(pl, quiet=True)[0]]
    F['bodies']['X3'] = [(69, tuple(pl.B['body']), P.HEIGHT_MAX, '1')]
    for m in pl.moves:
        F['bodies'][m['ref']] = [(F['bodies'][m['ref']][0][0], tuple(m['box1'])) + F['bodies'][m['ref']][0][2:]]
    for t in F['silk']['texts']:
        if t['owner'] is None and t['text'] == 'REV2':
            t['text'] = 'REV3'
    F['comps']['X3'].update(PATTERN=C.PATTERN, X='%.4fmil' % (pl.org[0] / 0.0254), Y='%.4fmil' % (pl.org[1] / 0.0254))
    sp = emit_lib.spec(pl)
    s = F['silk']
    s['tracks'] = [t for t in s['tracks'] if t['owner'] != 'X3']
    s['arcs'] = [t for t in s['arcs'] if t['owner'] != 'X3']
    for l in sp['tracks']:
        if l[0] == 'eTopOverlay':
            a, b = C.to_board(pl.org, *l[2:4]), C.to_board(pl.org, *l[4:6])
            s['tracks'].append({'layer': 'Bottom Overlay', 'owner': 'X3', 'x1': a[0], 'y1': a[1], 'x2': b[0], 'y2': b[1], 'w': l[1]})
    for l in sp['arcs']:
        if l[0] == 'eTopOverlay':
            a = C.to_board(pl.org, *l[3:5])
            s['arcs'].append({'layer': 'Bottom Overlay', 'owner': 'X3', 'x': a[0], 'y': a[1], 'r': l[1], 'w': l[2], 'sa': 0.0, 'ea': 360.0})
    return F


def self_test(pl):
    say = lambda s: print('    ' + s)
    a = os.path.join(pl.dir, 'model_placed.json'), os.path.join(pl.dir, 'comps_after.json')
    print('  good: the plan as its own saved board (checks 1-4)')
    g = models(pl, a[0], a[1], say)
    print('  -> %s' % (g or 'PASS'))
    want3 = 'gates_mx' in ' '.join(g)
    rc, out = run('h', [os.path.join(C.MX, 'gates_mx.py'), pl.dir], pl.dir)
    if (rc != 0) != want3:
        g.append('gates_mx gives another verdict without the saved arguments')
    M, D = json.load(open(a[0])), json.load(open(a[1]))
    allc = True
    with tempfile.TemporaryDirectory(dir=C.HERE) as tmp:
        def trial(what, only, fm=None, fd=None):
            m, d = copy.deepcopy(M), copy.deepcopy(D)
            if fm:
                fm(m)
            if fd:
                fd(d)
            p = os.path.join(tmp, 'm.json'), os.path.join(tmp, 'd.json')
            json.dump(m, open(p[0], 'w'))
            json.dump(d, open(p[1], 'w'))
            b = models(pl, p[0], p[1], lambda s: None, only)
            print('  bad:  %-44s %s' % (what, 'caught: ' + b[0] if b else 'MISSED'))
            return bool(b)
        x = lambda m, n: [p for p in m['pads'] if p['ref'] == 'X3' and p['pad'] == n][0]
        ko = pl.B['ko'][0]
        cx, cy = (ko[0] + ko[2]) / 2, (ko[1] + ko[3]) / 2
        allc &= trial('one new track lost', {1}, lambda m: m['tracks'].pop())
        allc &= trial('X3-B without its net', {1}, lambda m: x(m, 'B').update(net=''))
        allc &= trial('X3 still at the ECO place', {2}, lambda m: [p.update(x=p['x'] + 0.10) for p in m['pads'] if p['ref'] == 'X3'])
        allc &= trial('X3 pad G2 with the wrong size', {2}, lambda m: x(m, 'G2').update(h=0.76))
        allc &= trial('X3 still the DM3D-SF', {2}, None, lambda d: [c.update(pattern='DM3D-SF') for c in d['comps'] if c['ref'] == 'X3'])
        allc &= trial('a Bottom track in a no-copper area', {3}, lambda m: m['tracks'].append(
            {'net': 'GND', 'layer': 'Bottom Layer', 'w': 0.1, 'x1': cx, 'y1': cy, 'x2': cx + 0.3, 'y2': cy}))
        allc &= trial('R80 not moved off the X3 body', {4}, lambda m: [p.update(y=p['y'] + 2.0) for p in m['pads'] if p['ref'] == 'R80'])
    print('  bad:  the unchanged base board as the saved PcbDoc (check 5)')
    B = decode(C.BASE_PCB)
    b = board(pl, B, say)
    for l in b:
        print('        caught: ' + l[:170])
    need = ('keep-out fill', 'should not be there', '3D body of X3', 'revision text', 'X3 record', 'silk')
    miss = [n for n in need if not any(n in l for l in b)]
    fake = lambda: as_planned(pl, B)
    r = board(pl, fake(), lambda s: None)
    print('  good: the base decode edited to what the scripts must leave (check 5): %s' % (r or 'PASS'))
    allc &= not r

    def five(what, fn):
        F = fake()
        fn(F)
        r = board(pl, F, lambda s: None)
        print('  bad:  %-44s %s' % (what, 'caught: ' + r[0][:120] if r else 'MISSED'))
        return bool(r)
    allc &= five('an old Hirose fill kept', lambda F: F['fills'].append(B['fills'][0]))
    allc &= five('a fill that allows tracks', lambda F: F['fills'].__setitem__(0, F['fills'][0][:4] + (0x1D,)))
    allc &= five('a second body on X3', lambda F: (F['bodies']['X3'].append(F['bodies']['X3'][0]), F['bodies'].pop('C1', None)))
    allc &= five('X3 body 1.55 high', lambda F: F['bodies'].update(X3=[F['bodies']['X3'][0][:2] + (1.55, '1')]))
    allc &= five('three lasers not marked', lambda F: F['vias'].update({0: 3}))
    allc &= five('X3 name shown', lambda F: F['comps']['X3'].update(NAMEON='TRUE'))
    allc &= five('pin-1 dot lost', lambda F: F['silk'].update(arcs=[a for a in F['silk']['arcs'] if a['owner'] != 'X3']))
    gates_only = [l for l in g if not l.startswith('3 ') and not l.startswith('4 ')]
    ok = allc and not miss and not gates_only
    print('POST_APPLY_MX SELF-TEST: %s%s' % ('PASS' if ok and not g else 'machinery PASS, but the plan itself fails ' + '; '.join(g) if ok else 'FAIL',
                                            ' (not caught: %s)' % miss if miss else ''))
    return ok


def main():
    if len(sys.argv) not in (3, 5):
        raise SystemExit(__doc__)
    pl = C.Plan(sys.argv[1])
    if sys.argv[2] == '--self-test':
        sys.exit(0 if self_test(pl) else 1)
    model, comps, pcb = (os.path.abspath(p) for p in sys.argv[2:5])
    say = lambda s: print('  ' + s)
    bad = models(pl, model, comps, say) + board(pl, decode(pcb), say)
    for b in bad:
        print('  FAIL ' + b)
    print('plan %s: %s' % (pl.name, C.stamp(pl)))
    print('POST_APPLY_MX: %s' % ('PASS' if not bad else 'FAIL (%d)' % len(bad)))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
