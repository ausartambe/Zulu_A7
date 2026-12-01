"""Saved board == planned series-R board? (Asar Feather Rev 2, r3_final, 2026-11-30). READ-ONLY on the PcbDoc.

    python post_apply.py [PcbDoc] [--expect final|start]

Run after the apply (ECO, AsarSeriesRPlace, AsarSeriesRClass, FeatherCopper_SeriesR3, AsarSeriesRSilk,
AsarSeriesRBodies, Repour All, AsarSeriesRConn, save, close, mark_microvias.py --expect 1357 (+ --verify), reopen, DRC).
Default PcbDoc: Asar_feather/Rev_2/Asar_feather.PrjPcb/asar_feather.PcbDoc. --expect (default final) only sets the exit
status: 0 when the board is exactly that state. On the untouched board, --expect start proves the reader and the plan's
start state.

Copper: the board is read with tools/route_model.py through KiCad's python (ASAR_PCB / ASAR_MODEL, output in apply/out/),
then pads (ref, pad, net, x, y, w, h, layers, drill), tracks (net, layer, w, ends either way) and vias (net, x, y, size,
hole, span) are compared as multisets with r3_final/model_placed.json (the FINAL board) at 0.001 mm, leftovers paired
within 0.002 mm (logic of tools/route/led_port/compare_saved.py). The START state is model_placed.json with the plan
undone (plan_emit.json tracks/vias out, remove/remove_vias in, R119-R134 pads gone, R83 pads back at their 'was' spots,
the 16 U3 balls back on Dn); every difference from FINAL is put in the plan bucket it belongs to.
Records read straight from the OLE streams (olefile; layouts as Zulu_A7_Fab_B/Rev_2/tools/sync_altium_read.py):
  Components6        count (185 -> 201), R119-R134 X/Y/rotation/layer/pattern/NAMEON/COMMENTON, R83 X/Y/rotation
  Classes6           SDRAM_DATA members (D0..D15 + SDRAM-D0..SDRAM-D15)
  Tracks6            U3-owned Top Overlay tracks vs apply/silk_final.json (5, north segment gone, no tick)
  ComponentBodies6   one Mechanical 13 Top body per R119-R134 (outline == AddBody box, height 0.26), R83's body moved
  Connections6       size (0 after AsarSeriesRConn on a fully routed board)
"""
import collections
import hashlib
import json
import os
import struct
import subprocess
import sys

import olefile

HERE = os.path.dirname(os.path.abspath(__file__))
R3 = os.path.normpath(os.path.join(HERE, '..'))
TOOLS = os.path.normpath(os.path.join(R3, '..', '..', '..'))
REV2 = os.path.normpath(os.path.join(TOOLS, '..'))
DEFAULT_PCB = os.path.join(REV2, 'Asar_feather.PrjPcb', 'asar_feather.PcbDoc')
KICAD_PY = 'C:/Program Files/KiCad/10.0/bin/python.exe'
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
U = 2.54e-6
MIL = 0.0254
NEWREFS = ['R%d' % n for n in range(119, 135)]
TOL = 0.002


def ld(p):
    return json.load(open(p))


# ---------------------------------------------------------------- copper (route_model.py + compare_saved.py logic)
def model_of(pcb):
    md5 = hashlib.md5(open(pcb, 'rb').read()).hexdigest()
    os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
    dst = os.path.join(HERE, 'out', 'model_saved_%s.json' % md5[:8])
    env = dict(os.environ, ASAR_PCB=os.path.abspath(pcb), ASAR_MODEL=dst)
    r = subprocess.run([KICAD_PY, os.path.join(TOOLS, 'route_model.py')], env=env, capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(dst):
        raise SystemExit('route_model.py failed (exit %d):\n%s' % (r.returncode, (r.stdout + r.stderr)[-2000:]))
    return md5, ld(dst), dst


def r3(v):
    return round(v + 0.0, 3)


def vspan(v):
    s = v.get('span') or STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]
    return (s[0], s[-1])


def pk(p):
    return ('pad', p['ref'], p['pad'], p['net'], tuple(p['layers']), r3(p['drill'])), (p['x'], p['y'], p['w'], p['h'])


def tk(t):
    a, b = sorted([(t['x1'], t['y1']), (t['x2'], t['y2'])], key=lambda q: (r3(q[0]), r3(q[1])))
    return ('track', t['net'], t['layer']), (t['w'],) + a + b


def vk(v):
    return ('via', v['net']) + vspan(v), (v['x'], v['y'], v['size'], v['hole'])


def ms(items, f):
    return collections.Counter(f(x)[0] + tuple(r3(n) for n in f(x)[1]) for x in items)


def diff(exp, got, f):
    """multiset difference at 0.001, leftovers paired within TOL; returns (missing, extra) as lists of keys"""
    e, g = ms(exp, f), ms(got, f)
    miss, extra = list((e - g).elements()), list((g - e).elements())
    left = []
    for m in miss:
        hit = None
        for i, x in enumerate(extra):
            if len(x) == len(m) and all((a == b) if not isinstance(a, float) else abs(a - b) <= TOL for a, b in zip(m, x)):
                hit = i
                break
        if hit is None:
            left.append(m)
        else:
            extra.pop(hit)
    return left, extra


def start_model(F, plan, mv):
    """FINAL model with the plan undone = the board as it is before the apply"""
    S = {'pads': [], 'tracks': [], 'vias': []}
    was = mv['was']
    for p in F['pads']:
        if p['ref'] in NEWREFS:
            continue
        q = dict(p)
        if p['ref'] == 'R83':
            q['x'], q['y'] = was['pad%s' % p['pad']]
        if p['ref'] == 'U3' and p['net'].startswith('SDRAM-D'):
            q['net'] = p['net'][len('SDRAM-'):]
        S['pads'].append(q)
    add_t = ms(plan['tracks'], tk)
    tr = []
    for t in F['tracks']:
        k = tk(t)[0] + tuple(r3(n) for n in tk(t)[1])
        if add_t[k] > 0:
            add_t[k] -= 1
        else:
            tr.append(t)
    S['tracks'] = tr + plan['remove']
    add_v = ms(plan['vias'], vk)
    vs = []
    for v in F['vias']:
        k = vk(v)[0] + tuple(r3(n) for n in vk(v)[1])
        if add_v[k] > 0:
            add_v[k] -= 1
        else:
            vs.append(v)
    S['vias'] = vs + plan['remove_vias']
    return S


def bucket(key, plan_keys):
    kind = key[0]
    if kind == 'pad':
        ref, net = key[1], key[3]
        if ref in NEWREFS:
            return 'new R119-R134 pad'
        if ref == 'R83':
            return 'R83 pad (moved)'
        if ref == 'U3' and (net.startswith('SDRAM-D') or net.startswith('D')):
            return 'U3 ball re-net'
        return 'OTHER pad'
    for name, ks in plan_keys.items():
        if key in ks:
            return name
    return 'OTHER ' + kind


def copper(S, F, plan):
    pk_add_t = set(ms(plan['tracks'], tk))
    pk_rem_t = set(ms(plan['remove'], tk))
    pk_add_v = set(ms(plan['vias'], vk))
    pk_rem_v = set(ms(plan['remove_vias'], vk))
    out = {}
    for lab, f in (('pads', pk), ('tracks', tk), ('vias', vk)):
        miss, extra = diff(F[lab], S[lab], f)
        out[lab] = (miss, extra)
        print('  %-6s FINAL %4d  saved %4d  missing %3d  extra %3d' % (lab, len(F[lab]), len(S[lab]), len(miss), len(extra)))
        for nm, L, keys in (('missing', miss, {'planned add track': pk_add_t, 'planned add via': pk_add_v}),
                            ('extra', extra, {'planned removal track': pk_rem_t, 'planned removal via': pk_rem_v})):
            if L:
                c = collections.Counter(bucket(k, keys) for k in L)
                print('     %-7s by plan bucket: %s' % (nm, dict(c)))
                oth = [k for k in L if bucket(k, keys).startswith('OTHER')]
                for k in oth[:8]:
                    print('       UNEXPLAINED', k)
    return out


# ---------------------------------------------------------------- OLE records
SUBRECS = {1: 1, 2: 6, 3: 1, 4: 1, 5: 2, 6: 1, 11: 1, 12: 1}


def records(data):
    i = 0
    while i + 5 <= len(data):
        t = data[i]
        n = SUBRECS[t]
        i += 1
        subs = []
        for _ in range(n):
            ln = struct.unpack('<I', data[i:i + 4])[0]
            subs.append(data[i + 4:i + 4 + ln])
            i += 4 + ln
        yield t, subs


def kvs(f, stream, key):
    d = f.openstream(stream).read().decode('latin-1', 'replace')
    out = []
    for r in d.split(chr(0)):
        if key in r:
            kv = {}
            for it in r.strip('|').split('|'):
                if '=' in it:
                    k, v = it.split('=', 1)
                    kv[k] = v
            out.append(kv)
    return out


def mil(v):
    v = v.strip()
    return float(v[:-3]) * MIL if v.endswith('mil') else float(v[:-2]) if v.endswith('mm') else float(v) * MIL


def ole(pcb):
    with olefile.OleFileIO(pcb) as f:
        org = kvs(f, 'Board6/Data', 'ORIGINX=')[0]
        ox, oy = mil(org.get('ORIGINX', '0mil')), mil(org.get('ORIGINY', '0mil'))
        comps = kvs(f, 'Components6/Data', 'SOURCEDESIGNATOR=')
        classes = kvs(f, 'Classes6/Data', 'NAME=')
        tracks = []
        for t, subs in records(f.openstream('Tracks6/Data').read()):
            b = subs[0]
            tracks.append(dict(layer=b[0], comp=struct.unpack('<H', b[7:9])[0],
                               seg=[struct.unpack('<i', b[o:o + 4])[0] * U for o in (13, 17, 21, 25)],
                               w=struct.unpack('<i', b[29:33])[0] * U))
        bodies = []
        if f.exists('ComponentBodies6/Data'):
            for t, subs in records(f.openstream('ComponentBodies6/Data').read()):
                b = subs[0]
                pl = struct.unpack('<I', b[18:22])[0]
                props = dict(x.split('=', 1) for x in b[22:22 + pl].decode('latin-1').rstrip(chr(0)).strip('|').split('|') if '=' in x)
                o = 22 + pl
                n = struct.unpack('<I', b[o:o + 4])[0]
                pts = [(struct.unpack('<d', b[o + 4 + 16 * k:o + 12 + 16 * k])[0] * U - ox,
                        struct.unpack('<d', b[o + 12 + 16 * k:o + 20 + 16 * k])[0] * U - oy) for k in range(n)]
                bodies.append(dict(comp=struct.unpack('<H', b[7:9])[0], props=props, pts=pts))
        conn = len(f.openstream('Connections6/Data').read()) if f.exists('Connections6/Data') else -1
    for t in tracks:
        t['seg'] = [t['seg'][0] - ox, t['seg'][1] - oy, t['seg'][2] - ox, t['seg'][3] - oy]
    return dict(ox=ox, oy=oy, comps=comps, classes=classes, tracks=tracks, bodies=bodies, conn=conn)


def same_seg(a, b, tol=TOL):
    return (all(abs(x - y) <= tol for x, y in zip(a, b)) or
            all(abs(x - y) <= tol for x, y in zip([a[2], a[3], a[0], a[1]], b)))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    expect = 'start' if '--expect' in sys.argv and sys.argv[sys.argv.index('--expect') + 1] == 'start' else 'final'
    args = [a for a in args if a not in ('start', 'final')]
    pcb = args[0] if args else DEFAULT_PCB
    F = ld(os.path.join(R3, 'model_placed.json'))
    plan = ld(os.path.join(R3, 'plan_emit.json'))
    parts = ld(os.path.join(R3, 'parts.json'))
    mv = ld(os.path.join(R3, 'moves.json'))[0]
    A = ld(os.path.join(R3, 'altium_apply.json'))
    silk = ld(os.path.join(HERE, 'silk_final.json'))
    md5, Sv, dst = model_of(pcb)
    print('post_apply: %s  md5 %s  (expect %s)' % (pcb, md5, expect))
    print('  model read by tools/route_model.py -> %s' % os.path.relpath(dst, REV2).replace(os.sep, '/'))
    verdict = {}

    print('\n[copper] saved board vs FINAL (r3_final/model_placed.json):')
    out = copper(Sv, F, plan)
    verdict['copper == FINAL'] = all(not m and not e for m, e in out.values())
    St = start_model(F, plan, mv)
    sd = {lab: diff(St[lab], Sv[lab], f) for lab, f in (('pads', pk), ('tracks', tk), ('vias', vk))}
    print('[copper] saved board vs START (FINAL with the plan undone): %s' % ', '.join(
        '%s missing %d extra %d' % (lab, len(m), len(e)) for lab, (m, e) in sd.items()))
    verdict['copper == START'] = all(not m and not e for m, e in sd.values())

    O = ole(pcb)
    C = {c['SOURCEDESIGNATOR']: c for c in O['comps']}
    idx = {i: c['SOURCEDESIGNATOR'] for i, c in enumerate(O['comps'])}
    print('\n[components] Components6: %d (start 185, final 201)' % len(O['comps']))
    verdict['components 201'] = len(O['comps']) == 201
    ok_parts = 0
    for p in parts:
        c = C.get(p['ref'])
        if not c:
            print('  %-5s absent' % p['ref'])
            continue
        x, y, rot = mil(c['X']) - O['ox'], mil(c['Y']) - O['oy'], float(c.get('ROTATION', '0')) % 360
        good = (abs(x - p['cx']) <= 0.005 and abs(y - p['cy']) <= 0.005 and abs(rot - p['rot']) < 0.01 and c.get('LAYER') == 'TOP'
                and c.get('PATTERN') == 'R0201' and c.get('NAMEON') == 'FALSE' and c.get('COMMENTON') == 'FALSE')
        ok_parts += good
        print('  %-5s (%.4f, %.4f) rot %5.1f %s %s NAMEON %s COMMENTON %s  %s' % (
            p['ref'], x, y, rot, c.get('LAYER'), c.get('PATTERN'), c.get('NAMEON'), c.get('COMMENTON'),
            'ok' if good else 'DIFFERS (plan (%.4f, %.4f) rot %d TOP R0201 FALSE FALSE)' % (p['cx'], p['cy'], p['rot'])))
    print('  R119-R134 as planned: %d / 16' % ok_parts)
    verdict['R119-R134 placed + hidden'] = ok_parts == 16
    c = C['R83']
    x, y, rot = mil(c['X']) - O['ox'], mil(c['Y']) - O['oy'], float(c['ROTATION']) % 360
    st = 'FINAL' if (abs(x - mv['x']) <= 0.005 and abs(y - mv['y']) <= 0.005 and abs(rot - mv['rot']) < 0.01) else \
         'START' if (abs(x - mv['was']['x']) <= 0.005 and abs(y - mv['was']['y']) <= 0.005 and abs(rot - mv['was']['rot']) < 0.01) else 'NEITHER'
    print('  R83   (%.4f, %.4f) rot %.1f -> %s (start (%.2f, %.2f) rot %d, final (%.2f, %.2f) rot %d)' % (
        x, y, rot, st, mv['was']['x'], mv['was']['y'], mv['was']['rot'], mv['x'], mv['y'], mv['rot']))
    verdict['R83 moved'] = st == 'FINAL'

    cls = [k for k in O['classes'] if k.get('NAME') == 'SDRAM_DATA' and k.get('KIND') == '0']
    mem = []
    if cls:
        k = 0
        while 'M%d' % k in cls[0]:
            mem.append(cls[0]['M%d' % k])
            k += 1
    want = A['net_class']['SDRAM_DATA keeps'] + A['net_class']['SDRAM_DATA add']
    print('\n[class] SDRAM_DATA (%d class record(s)): %d members; D0..D15 %d/16, SDRAM-D0..15 %d/16%s' % (
        len(cls), len(mem), sum(n in mem for n in want[:16]), sum(n in mem for n in want[16:]),
        '; extra: %s' % sorted(set(mem) - set(want)) if set(mem) - set(want) else ''))
    verdict['SDRAM_DATA 32 members'] = len(cls) == 1 and sorted(mem) == sorted(want)

    u3 = next(i for i, c in enumerate(O['comps']) if c['SOURCEDESIGNATOR'] == 'U3')
    got = [t for t in O['tracks'] if t['comp'] == u3 and t['layer'] == 33]
    exp = [s['seg'] for s in silk if s['kind'] == 'track' and 30.5 <= min(s['seg'][0], s['seg'][2]) and max(s['seg'][0], s['seg'][2]) <= 39.5
           and 7.0 <= min(s['seg'][1], s['seg'][3]) and max(s['seg'][1], s['seg'][3]) <= 16.0]
    left = list(got)
    unmatched = []
    for e in exp:
        h = next((t for t in left if same_seg(t['seg'], e[:4]) and abs(t['w'] - e[4]) <= TOL), None)
        if h:
            left.remove(h)
        else:
            unmatched.append(e[:4])
    print('\n[silk] U3 Top Overlay tracks: %d on the board, %d in silk_final.json' % (len(got), len(exp)))
    for t in got:
        print('  (%.3f, %.3f)-(%.3f, %.3f) w %.3f' % tuple(t['seg'] + [t['w']]))
    if unmatched:
        print('  missing vs silk_final.json:', [[round(v, 3) for v in u] for u in unmatched])
    if left:
        print('  extra vs silk_final.json:', [[round(v, 3) for v in t['seg']] for t in left])
    verdict['U3 silk == silk_final'] = not unmatched and not left
    silk_start = (len(got) == 5 and any(same_seg(t['seg'], [30.85, 7.28, 39.15, 7.28]) for t in got) and
                  any(same_seg(t['seg'], [30.85, 15.58, 33.90, 15.58]) for t in got))
    print('  original outline (south 30.85..39.15 + north 30.85..33.90, 5 tracks): %s' % ('yes' if silk_start else 'no'))

    print('\n[bodies] ComponentBodies6: %d bodies (start 182, final 198)' % len(O['bodies']))
    byref = collections.defaultdict(list)
    for b in O['bodies']:
        byref[idx.get(b['comp'])].append(b)
    boxes = {}
    for ln in A['bodies_3d']['addbody_lines']:
        s = ln.split('(', 1)[1].split(')')[0].split(',')
        boxes[s[1].strip().strip("'")] = tuple(float(v) for v in s[2:7])
    okb = 0
    for ref in NEWREFS:
        bs = byref.get(ref, [])
        good = False
        if len(bs) == 1:
            b = bs[0]
            xs, ys = [p[0] for p in b['pts']], [p[1] for p in b['pts']]
            box = (min(xs), min(ys), max(xs), max(ys))
            h = mil(b['props'].get('OVERALLHEIGHT', '0mil'))
            e = boxes[ref]
            good = (all(abs(a - c) <= TOL for a, c in zip(box, e[:4])) and abs(h - e[4]) <= 0.001 and
                    b['props'].get('V7_LAYER') == 'MECHANICAL13' and b['props'].get('BODYPROJECTION') == '0')
            print('  %-5s box (%.3f, %.3f)-(%.3f, %.3f) h %.3f %s proj %s  %s' % (ref, box[0], box[1], box[2], box[3], h,
                  b['props'].get('V7_LAYER'), b['props'].get('BODYPROJECTION'), 'ok' if good else 'DIFFERS from %s' % (e,)))
        else:
            print('  %-5s %d bodies' % (ref, len(bs)))
        okb += good
    verdict['R119-R134 bodies'] = okb == 16
    b83 = byref.get('R83', [])
    if b83:
        xs, ys = [p[0] for p in b83[0]['pts']], [p[1] for p in b83[0]['pts']]
        box = (min(xs), min(ys), max(xs), max(ys))
        where = 'FINAL' if same_seg(box, (28.75, 4.50, 29.75, 5.00)) else 'START' if same_seg(box, (33.70, 6.05, 34.70, 6.55)) else 'NEITHER'
        print('  R83   box (%.3f, %.3f)-(%.3f, %.3f) -> %s' % (box + (where,)))
        verdict['R83 body moved'] = where == 'FINAL'

    print('\n[connections] Connections6 %d bytes (0 = no stale ratsnest objects saved)' % O['conn'])
    verdict['Connections6 empty'] = O['conn'] == 0

    print('\nVERDICT')
    for k, v in verdict.items():
        print('  %-28s %s' % (k, 'yes' if v else 'no'))
    final = all(v for k, v in verdict.items() if k != 'copper == START')
    start = (verdict['copper == START'] and len(O['comps']) == 185 and not any(C.get(r) for r in NEWREFS) and st == 'START'
             and sorted(mem) == sorted(want[:16]) and verdict.get('R83 body moved') is False and silk_start
             and len(O['bodies']) == 182)
    state = 'FINAL (series-R applied exactly as planned)' if final else 'START (untouched; exactly the plan start state)' if start else 'NEITHER'
    print('board state: %s' % state)
    ok = final if expect == 'final' else start
    print('post_apply: %s' % ('PASS' if ok else 'FAIL') + (' (expected %s)' % expect))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
