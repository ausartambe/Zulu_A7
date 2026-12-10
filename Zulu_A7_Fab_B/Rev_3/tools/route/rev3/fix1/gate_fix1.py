"""gate_fix1.py <tag> <twin_plan (moves [], base_moved)> <emit_plan or -> <out_dir>

Fab B Rev 3 fix 1 gate (2026-12-10): final/gate3.py adapted, read-only on the project, every output in <out_dir>
(here tools/route/rev3/fix1/gates/<tag>).  Differences from gate3.py:
  * the "current" board is final/model_saved.json (the saved Rev 3 board, PcbDoc 704a641b), not prep/base_cur.json, and
    the moved base is fix1/base_moved.json (LD6 translated), not prep/base_new.json;
  * body_check runs on both with the Rev 3 rotations (comps_rev3.json), so the counts compare like for like (Rev 3: 15);
  * added: sliver (fix1/sliver.py with the plan's mask rules) and an unchanged-board check (every pad but the moved
    parts' and every track / via identical to model_saved).
"""
import contextlib
import hashlib
import io
import json
import math
import os
import subprocess
import sys
from collections import Counter

TOOLS = 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_3/tools'
PREP = TOOLS + '/route/rev3/prep'
SAVED = TOOLS + '/route/rev3/final/model_saved.json'
BN = TOOLS + '/route/rev3/fix1/base_moved.json'
FIX1 = TOOLS + '/route/rev3/fix1'
PCB = TOOLS + '/../Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc'
sys.path.insert(0, TOOLS)
sys.path.insert(0, TOOLS + '/route/rev2/judge')
import route_conn as C  # noqa: E402
import router as R  # noqa: E402
import prune_stubs as PS  # noqa: E402
import judge as J  # noqa: E402
import compose_plan as CP  # noqa: E402

STACK = R.STACK
PY = sys.executable
W, H = 69.85, 25.4
DQ = ['D%d' % i for i in range(16)] + ['SDRAM-D%d' % i for i in range(16)]
LASER_PAIRS = {('Top Layer', 'L2-GND'), ('L2-GND', 'L3-SIG'), ('L4-SIG', 'L5-VCC3V3'), ('L5-VCC3V3', 'Bottom Layer')}


def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


def run(cmd, out_txt):
    r = subprocess.run(cmd, cwd=TOOLS, capture_output=True, text=True)
    txt = r.stdout + (('\n[stderr]\n' + r.stderr) if r.stderr.strip() else '')
    open(out_txt, 'w').write(txt)
    return r.returncode, txt


def tlen(t):
    return math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1'])


def sp(v):
    return J.span(v)


def is_laser(v):
    s = sp(v)
    return len(s) == 2 and (s[0], s[1]) in LASER_PAIRS and abs(v['size'] - 0.30) < 1e-4 and abs(v['hole'] - 0.15) < 1e-4


def tk(t):
    a = (round(t['x1'], 4), round(t['y1'], 4))
    b = (round(t['x2'], 4), round(t['y2'], 4))
    return (t['net'], t['layer'], round(t['w'], 4), tuple(sorted((a, b))))


def vk(v):
    s = sp(v)
    return (v['net'], round(v['x'], 4), round(v['y'], 4), round(v['size'], 4), round(v['hole'], 4), s[0], s[-1])


def edge_gap(x, y, r):
    g = min(x - r, y - r, W - x - r, H - y - r)
    for cx, cy in ((0, 0), (W, 0), (0, H), (W, H)):
        if abs(x - cx) < 1.2 + r and abs(y - cy) < 1.2 + r:
            g = min(g, -1)
    return g


def pt_rect(px, py, p):
    return math.hypot(max(abs(px - p['x']) - p['w'] / 2, 0), max(abs(py - p['y']) - p['h'] / 2, 0))


def via_pad_overlap(v, p):
    """>0: the via land (circle size/2) overlaps the pad copper by that much; <=0: gap"""
    r = v['size'] / 2
    if C.pad_round(p):
        d = math.hypot(v['x'] - p['x'], v['y'] - p['y']) - min(p['w'], p['h']) / 2
    else:
        d = pt_rect(v['x'], v['y'], p)
    return r - d


def slot_gap(v, p):
    """real X1 shell slot 0.60 x 1.30 (long along y) vs a via hole"""
    yy = min(max(v['y'], p['y'] - 0.35), p['y'] + 0.35)
    return math.hypot(p['x'] - v['x'], yy - v['y']) - 0.30 - v['hole'] / 2


def main():
    tag, twin_path, emit_path, out = sys.argv[1], os.path.abspath(sys.argv[2]), sys.argv[3], os.path.abspath(sys.argv[4])
    os.makedirs(out, exist_ok=True)
    P = json.load(open(twin_path))
    Bc = json.load(open(SAVED))
    Bn = json.load(open(BN))
    for M in (Bc, Bn):
        for v in M['vias']:
            v['span'] = sp(v)
    rep = {'tag': tag, 'twin': twin_path, 'twin_md5': md5(twin_path), 'twin_moves': len(P.get('moves', [])),
           'model_saved_md5': md5(SAVED), 'base_moved_md5': md5(BN),
           'pcb_md5': md5(PCB)}
    assert not P.get('moves'), 'twin must have moves []'

    # ---------------- G0 emit file == twin (copper), and its moves put moved pads on base_moved
    if emit_path != '-':
        E = json.load(open(emit_path))
        g0 = {'emit': os.path.abspath(emit_path), 'emit_md5': md5(emit_path)}
        for k, f in (('remove', tk), ('remove_vias', vk), ('tracks', tk), ('vias', vk)):
            a, b = Counter(f(o) for o in P[k]), Counter(f(o) for o in E[k])
            g0['same_' + k] = (a == b)
        Ma = CP.apply(Bc, E)
        Mb = CP.apply(Bn, P)
        pa = {(p['ref'], p['pad']): (round(p['x'], 4), round(p['y'], 4)) for p in Ma['pads']}
        pb = {(p['ref'], p['pad']): (round(p['x'], 4), round(p['y'], 4)) for p in Mb['pads']}
        diff = sorted('%s-%s' % k for k in pb if abs(pa[k][0] - pb[k][0]) > 2e-4 or abs(pa[k][1] - pb[k][1]) > 2e-4)
        g0['pads_differing_after_apply'] = diff
        g0['moves'] = [(m['ref'], m.get('x'), m.get('y'), m.get('dx'), m.get('dy')) for m in E.get('moves', [])]
        rep['G0_emit_vs_twin'] = g0

    # ---------------- official CLIs
    rc, txt = run([PY, '-B', 'route_check.py', twin_path, BN], out + '/route_check_official.txt')
    rep['CLI_route_check'] = {'rc': rc, 'tail': txt.strip().splitlines()[-3:]}
    rc, txt = run([PY, '-B', 'widthcheck.py', PCB, twin_path, TOOLS + '/route/sync/prep/extra_classes.json'],
                  out + '/widthcheck.txt')
    rep['CLI_widthcheck'] = {'rc': rc, 'tail': txt.strip().splitlines()[-3:]}
    rc, txt = run([PY, '-B', TOOLS + '/route/rev2/judge/judge.py', BN, SAVED,
                   twin_path, out + '/judge'], out + '/judge.txt')
    jo = json.load(open(out + '/judge/judge.json'))
    rep['CLI_judge'] = {'rc': rc, 'emit_problems': len(jo['emit_problems']), 'open_exact': jo['open_exact'],
                        'drc_counts': jo['drc_counts'], 'drc_new': jo['drc_new'],
                        'through_via_in_smd_pad_result': jo['through_via_in_smd_pad_result'],
                        'uvia_in_smd_pad_new': jo['uvia_in_smd_pad_new'],
                        'uvia_in_smd_pad_result_total': jo['uvia_in_smd_pad_result_total'],
                        'uvia_in_smd_pad_unmoved_base': jo['uvia_in_smd_pad_unmoved_base'],
                        'new_through_vias': jo['new_through_vias'],
                        'dup_tracks_result': jo['dup_tracks_result'], 'dup_vias_result': jo['dup_vias_result'],
                        'usb': {k: v for k, v in jo['usb'].items() if k != 'geom'}, 'counts': jo['counts']}
    res_path = out + '/judge/result.json'
    rc, txt = run([PY, '-B', 'prune_stubs.py', res_path], out + '/prune.txt')
    rep['CLI_prune_stubs'] = {'rc': rc, 'tail': txt.strip().splitlines()[-2:]}
    rc, txt = run([PY, '-B', 'route_conn.py', res_path], out + '/route_conn.txt')
    rep['CLI_route_conn'] = {'rc': rc, 'tail': txt.strip().splitlines()[-2:]}
    comps = json.load(open(TOOLS + '/route/illustration/comps.json'))
    rot = {'R136': 0.0, 'R84': 180.0, 'R86': 270.0, 'LD6': 180.0}
    for c in comps['comps']:
        if c['ref'] in rot:
            c['rot'] = rot[c['ref']]
    json.dump(comps, open(out + '/comps_rev3.json', 'w'))
    rc, txt = run([PY, '-B', 'body_check.py', res_path, '--comps', out + '/comps_rev3.json'], out + '/body_check.txt')
    rc0, txt0 = run([PY, '-B', 'body_check.py', SAVED, '--comps', out + '/comps_rev3.json'], out + '/body_check_saved.txt')
    f_res = sorted(l for l in txt.strip().splitlines() if l.startswith(('Top', 'Bottom')))
    f_cur = sorted(l for l in txt0.strip().splitlines() if l.startswith(('Top', 'Bottom')))
    rep['CLI_body_check'] = {'rc': rc, 'n': len(f_res), 'saved_rc': rc0, 'saved_n': len(f_cur),
                             'only_in_result': [l for l in f_res if l not in f_cur],
                             'only_in_saved': [l for l in f_cur if l not in f_res],
                             'overlap_lines': [l for l in f_res if '-' in l.split()[-1] or ' 0.000' in l]}

    # ---------------- result model (own build, compose_plan.apply semantics) + cross-check with judge result
    Res = CP.apply(Bn, P)
    for v in Res['vias']:
        v['span'] = sp(v)
    Rj = json.load(open(res_path))
    rep['result_same_as_judge'] = (Counter(tk(t) for t in Res['tracks']) == Counter(tk(t) for t in Rj['tracks']) and
                                   Counter(vk(v) for v in Res['vias']) == Counter(vk(dict(v, span=sp(v))) for v in Rj['vias']))
    # removals all found
    bt, bv = Counter(tk(t) for t in Bn['tracks']), Counter(vk(v) for v in Bn['vias'])
    rep['removals_found'] = {'tracks': sum(1 for t in P['remove'] if bt[tk(t)] == 1),
                             'tracks_total': len(P['remove']),
                             'vias': sum(1 for v in P['remove_vias'] if bv[vk(dict(v, span=sp(v)))] == 1),
                             'vias_total': len(P['remove_vias'])}

    # ---------------- SDRAM-D patched exact checks
    R.SDRAM |= {'SDRAM-D%d' % i for i in range(16)}
    import route_check as RC
    for edge in (0.30, 0.40):
        R.EDGE = edge
        buf = io.StringIO()
        argv = sys.argv[:]
        sys.argv[:] = ['route_check.py', twin_path, BN]
        with contextlib.redirect_stdout(buf):
            rcc = RC.main()
        sys.argv[:] = argv
        open(out + '/route_check_sdram_edge%.2f.txt' % edge, 'w').write(buf.getvalue())
        lines = buf.getvalue().strip().splitlines()
        rep['RC_sdram_edge%.2f' % edge] = {'rc': rcc, 'tail': lines[-3:],
                                           'violation_lines': [l for l in lines if 'edge' in l or 'clear' in l][:12]}
    R.EDGE = 0.30
    dt, dv, _, _ = PS.analyse(Res)
    rep['dead'] = {'tracks': len(dt), 'vias': len(dv)}
    oc = C.open_count(C.islands(Res))
    rep['open'] = {'total': sum(oc.values()), 'by_net': {k: v for k, v in oc.items() if v}}
    v_res, v_cur = J.drc(Res), J.drc(Bc)
    new = {k: s for k, s in v_res.items() if k not in v_cur}
    rep['DRC_sdram'] = {'saved': len(v_cur), 'result': len(v_res), 'new': len(new), 'new_list': sorted(new.values()),
                        'fixed': sum(1 for k in v_cur if k not in v_res)}

    # ---------------- new copper: edge
    newv = [dict(v, span=sp(v)) for v in P['vias']]
    eb, emin = [], 99
    for t in P['tracks']:
        g = min(edge_gap(t['x1'], t['y1'], t['w'] / 2), edge_gap(t['x2'], t['y2'], t['w'] / 2))
        emin = min(emin, g)
        if g < 0.40 - 1e-4:
            eb.append((J.desc('t', t), round(g, 4)))
    for v in newv:
        g = edge_gap(v['x'], v['y'], v['size'] / 2)
        emin = min(emin, g)
        if g < 0.40 - 1e-4:
            eb.append((J.desc('v', v), round(g, 4)))
    rep['edge_new'] = {'below_0.40': eb, 'min': round(emin, 4)}

    # ---------------- hole-to-hole for every NEW via against every hole of the result
    holes = [('v', v) for v in Res['vias']] + [('p', p) for p in Res['pads'] if p['drill'] > 0]
    nk = {vk(v) for v in newv}
    shared, disjoint, mn_sh = [], [], 99
    seen = set()
    for v in Res['vias']:
        if vk(v) not in nk:
            continue
        for kind, o in holes:
            if abs(o['x'] - v['x']) > 1.2 or abs(o['y'] - v['y']) > 1.2:
                continue
            if kind == 'v':
                if abs(o['x'] - v['x']) < 1e-6 and abs(o['y'] - v['y']) < 1e-6:
                    continue
                g = math.hypot(o['x'] - v['x'], o['y'] - v['y']) - o['hole'] / 2 - v['hole'] / 2
                share = bool(set(o['span']) & set(v['span']))
                d = J.desc('v', o)
            else:
                if o['ref'] == 'X1' and o['pad'] in ('MS1', 'MS2'):
                    g = slot_gap(v, o)
                else:
                    g = math.hypot(o['x'] - v['x'], o['y'] - v['y']) - o['drill'] / 2 - v['hole'] / 2
                share = True
                d = '%s-%s(%s)' % (o['ref'], o['pad'], o['net'])
            key = tuple(sorted((J.desc('v', v), d)))
            if key in seen:
                continue
            seen.add(key)
            if share:
                mn_sh = min(mn_sh, g)
                if g < 0.24 - 1e-4:
                    shared.append((J.desc('v', v), d, round(g, 4)))
            elif g < 0.24 - 1e-4:
                disjoint.append((J.desc('v', v), d, round(g, 4)))
    # board-wide disjoint-span pairs below 0.24 (saved vs result) for context
    def disjoint_count(M):
        vs = M['vias']
        n, n05 = 0, 0
        grid = {}
        for i, v in enumerate(vs):
            grid.setdefault((int(v['x'] // 1), int(v['y'] // 1)), []).append(i)
        for i, v in enumerate(vs):
            gx, gy = int(v['x'] // 1), int(v['y'] // 1)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for j in grid.get((gx + dx, gy + dy), ()):
                        if j <= i:
                            continue
                        o = vs[j]
                        if set(o['span']) & set(v['span']):
                            continue
                        dd = math.hypot(o['x'] - v['x'], o['y'] - v['y'])
                        if dd < 1e-6:
                            continue
                        g = dd - o['hole'] / 2 - v['hole'] / 2
                        if g < 0.24 - 1e-4:
                            n += 1
                            if g < 0.05:
                                n05 += 1
        return n, n05
    rep['hole_hole_new'] = {'shared_below_0.24': shared, 'min_shared': round(mn_sh, 4),
                            'disjoint_below_0.24': sorted(disjoint, key=lambda x: x[2]),
                            'board_disjoint_pairs_below_0.24 (n, n<0.05)': {'saved': disjoint_count(Bc),
                                                                              'result': disjoint_count(Res)}}

    # ---------------- via-in-SMD-pad (own geometry)
    smd = [p for p in Res['pads'] if not p['drill'] and p['layers']]
    smd0 = [p for p in Bc['pads'] if not p['drill'] and p['layers']]
    th_over, th_touch = [], []
    for v in Res['vias']:
        if v['span'] != STACK:
            continue
        for p in smd:
            if not set(p['layers']) & set(v['span']):
                continue
            d = via_pad_overlap(v, p)
            if d > 1e-6:
                th_over.append((J.desc('v', v), '%s-%s' % (p['ref'], p['pad']), round(d, 4)))
            elif d > -0.001:
                th_touch.append((J.desc('v', v), '%s-%s' % (p['ref'], p['pad']), round(d, 4)))
    old_th_touch = set()
    for v in Bc['vias']:
        if v['span'] != STACK:
            continue
        for p in smd0:
            if set(p['layers']) & set(v['span']) and via_pad_overlap(v, p) > -0.001:
                old_th_touch.add(vk(v))
    new_th_touch = [r for r in th_touch if not any(abs(float(r[0].split()[1].split(',')[0]) - k[1]) < 1e-3 and
                                                   abs(float(r[0].split()[1].split(',')[1]) - k[2]) < 1e-3
                                                   for k in old_th_touch)]
    # new through vias near SMD pads (gap < 0.10): solder-thief risk list
    th_near = []
    for v in newv:
        if v['span'] != STACK:
            continue
        for p in smd:
            if set(p['layers']) & set(v['span']):
                d = -via_pad_overlap(v, p)
                if d < 0.15:
                    th_near.append((J.desc('v', v), '%s-%s(%s)' % (p['ref'], p['pad'], p['net']), round(d, 4)))
    uv_new = []
    for v in newv:
        if v['span'] == STACK:
            continue
        hits = [('%s-%s' % (p['ref'], p['pad']), round(via_pad_overlap(v, p), 3)) for p in smd
                if set(p['layers']) & set(v['span']) and via_pad_overlap(v, p) > 1e-4]
        if hits:
            uv_new.append((J.desc('v', v), hits))
    rep['via_in_smd'] = {'through_overlap': th_over, 'through_touch_new': new_th_touch,
                         'through_touch_total': len(th_touch), 'new_through_near_smd_lt_0.15': th_near,
                         'new_uvia_in_smd': uv_new, 'new_uvia_in_smd_n': len(uv_new)}

    # ---------------- USB pair + L2 reference
    ub, ur = J.usb_metrics(Bc), J.usb_metrics(Res)
    rep['usb'] = {'saved': {k: v for k, v in ub.items() if k != 'geom'},
                  'result': {k: v for k, v in ur.items() if k != 'geom'},
                  'geom_hash': hashlib.md5(json.dumps(ur['geom']).encode()).hexdigest()}
    pair = [t for t in Res['tracks'] if t['net'] in ('USB_D_P', 'USB_D_N')]

    def pair_gap_pt(x, y):
        return min(C.seg_dist(t['x1'], t['y1'], t['x2'], t['y2'], x, y) - t['w'] / 2 for t in pair)

    def l2_voids(M):
        out = []
        for v in M['vias']:
            if v['net'] == 'GND' or 'L2-GND' not in v['span']:
                continue
            g = pair_gap_pt(v['x'], v['y']) - (v['size'] / 2 + 0.09)   # void edge to pair copper edge
            if g < 0.10 - 1e-4:
                out.append((J.desc('v', v), round(g, 4)))
        for p in M['pads']:
            if p['net'] == 'GND' or 'L2-GND' not in p['layers'] or not p['drill']:
                continue
            g = (pair_gap_pt(p['x'], p['y']) - max(p['w'], p['h']) / 2 - 0.09)
            if g < 0.10:
                out.append(('pad %s-%s' % (p['ref'], p['pad']), round(g, 4)))
        for t in M['tracks']:
            if t['layer'] == 'L2-GND' and t['net'] != 'GND':
                out.append(('L2 track ' + J.desc('t', t), 0))
        return out
    l2r, l2c = l2_voids(Res), l2_voids(Bc)
    rep['usb_L2_ref'] = {'result': l2r, 'saved': l2c,
                         'new': [x for x in l2r if x[0] not in {y[0] for y in l2c}]}
    # anything under the pair on Top within 0.25 that is not the pair (other-net Top copper near the pair, information)
    near_top = []
    for t in P['tracks']:
        if t['layer'] != 'Top Layer' or t['net'] in ('USB_D_P', 'USB_D_N'):
            continue
        g = min(C.seg_seg((t['x1'], t['y1'], t['x2'], t['y2']), (u['x1'], u['y1'], u['x2'], u['y2'])) - t['w'] / 2 -
                u['w'] / 2 for u in pair)
        if g < 0.20:
            near_top.append((J.desc('t', t), round(g, 4)))
    rep['usb_new_top_copper_within_0.20'] = near_top

    # ---------------- power widths, lengths, DQ, SDRAM nets touched
    pw = {}
    for n in ('VU', 'USB5V0', 'VBATT'):
        nt = [t for t in P['tracks'] if t['net'] == n]
        pw[n] = {'result_min_w': min(t['w'] for t in Res['tracks'] if t['net'] == n),
                 'saved_min_w': min(t['w'] for t in Bc['tracks'] if t['net'] == n),
                 'new_min_w': round(min((t['w'] for t in nt), default=0), 3),
                 'new_mm_by_w': {str(round(w, 3)): round(sum(tlen(t) for t in nt if round(t['w'], 3) == w), 3)
                                 for w in sorted({round(t['w'], 3) for t in nt})},
                 'removed_mm_by_w': {str(round(w, 3)): round(sum(tlen(t) for t in P['remove'] if t['net'] == n and
                                                                 round(t['w'], 3) == w), 3)
                                     for w in sorted({round(t['w'], 3) for t in P['remove'] if t['net'] == n})},
                 'new_vias': [J.desc('v', v) for v in newv if v['net'] == n],
                 'new_layers': sorted({t['layer'] for t in nt})}
    rep['power'] = pw

    def netlen(M, n):
        return round(sum(tlen(t) for t in M['tracks'] if t['net'] == n), 4)
    nets_touched = sorted({o['net'] for o in P['tracks'] + P['vias'] + P['remove'] + P['remove_vias']})
    rep['nets_touched'] = nets_touched
    rep['lengths'] = {n: {'cur': netlen(Bc, n), 'res': netlen(Res, n), 'd': round(netlen(Res, n) - netlen(Bc, n), 3),
                          'vias_cur': sum(1 for v in Bc['vias'] if v['net'] == n),
                          'vias_res': sum(1 for v in Res['vias'] if v['net'] == n)} for n in nets_touched}
    sd = {}
    for n in sorted(R.SDRAM):
        if n in nets_touched:
            sd[n] = {'removed_tracks': sum(1 for t in P['remove'] if t['net'] == n),
                     'added_tracks': sum(1 for t in P['tracks'] if t['net'] == n),
                     'removed_vias': [J.desc('v', dict(v, span=sp(v))) for v in P['remove_vias'] if v['net'] == n],
                     'added_vias': [J.desc('v', v) for v in newv if v['net'] == n],
                     'len_cur': netlen(Bc, n), 'len_res': netlen(Res, n)}
    rep['sdram_touched'] = sd

    # ---------------- counts, lasers (--expect)
    rmv = [dict(v, span=sp(v)) for v in P['remove_vias']]
    lr = sum(1 for v in rmv if is_laser(v))
    la = sum(1 for v in newv if is_laser(v))
    l_cur = sum(1 for v in Bc['vias'] if is_laser(v))
    l_res = sum(1 for v in Res['vias'] if is_laser(v))
    rep['lasers'] = {'saved': l_cur, 'removed': lr, 'added': la, 'expect_formula': l_cur - lr + la,
                     'result_count': l_res}
    rep['counts'] = {'remove_tracks': len(P['remove']), 'remove_vias': len(P['remove_vias']),
                     'add_tracks': len(P['tracks']), 'add_vias': len(P['vias']),
                     'add_mm': round(sum(map(tlen, P['tracks'])), 2), 'remove_mm': round(sum(map(tlen, P['remove'])), 2),
                     'vias_added_by_type': dict(Counter(J.vkind(v) for v in newv)),
                     'vias_removed_by_type': dict(Counter(J.vkind(v) for v in rmv)),
                     'via_sites_added': len({(round(v['x'], 4), round(v['y'], 4)) for v in newv}),
                     'board_tracks': len(Res['tracks']), 'board_vias': len(Res['vias']),
                     'board_through': sum(1 for v in Res['vias'] if v['span'] == STACK),
                     'base_through': sum(1 for v in Bc['vias'] if v['span'] == STACK)}
    # deep stacks (>= 3 microvia levels at one point, new)
    pts = Counter((round(v['x'], 4), round(v['y'], 4)) for v in Res['vias'])
    newpts = {(round(v['x'], 4), round(v['y'], 4)) for v in newv}
    rep['new_stack_sites_ge3'] = sorted(['%s@%s n=%d' % (next(v['net'] for v in Res['vias'] if (round(v['x'], 4), round(v['y'], 4)) == p), p, c)
                                         for p, c in pts.items() if p in newpts and c >= 3])
    import planeweb as PW
    with contextlib.redirect_stdout(io.StringIO()):
        pwr, pwc = PW.run(Res, 'result'), PW.run(Bc, 'cur')

    def pwsum(x):
        return {layer: {mode: {k: (len(v) if isinstance(v, list) else v) for k, v in r.items()}
                        for mode, r in res.items()} for layer, res in x.items()}
    rep['planeweb'] = {'result': pwsum(pwr), 'saved': pwsum(pwc)}
    # ---------------- fix1 additions: sliver with the plan's rules, unchanged-board check
    sys.path.insert(0, FIX1)
    import sliver as SL
    E = json.load(open(emit_path)) if emit_path != '-' else {}
    json.dump(Res, open(out + '/result_model.json', 'w'))
    with contextlib.redirect_stdout(io.StringIO()) as sb:
        ch = SL.check(out + '/result_model.json', SL.PCB, 0.11, None, quiet=False, rules=E.get('mask_rules'))
        ch0 = SL.check(SAVED, SL.PCB, 0.11, None, quiet=True)
    open(out + '/sliver.txt', 'w').write(sb.getvalue())
    k0 = {(r[1], r[2], r[5]): r[0] for r in ch0['rows']}
    k1 = {(r[1], r[2], r[5]): r[0] for r in ch['rows']}
    rep['sliver'] = {'rule': ch['rule'], 'rules_planned': [r['name'] for r in E.get('mask_rules', [])],
                     'saved_below_rule': sum(1 for r in ch0['rows'] if r[0] < ch0['rule'] - SL.EPS),
                     'result_below_rule': sum(1 for r in ch['rows'] if r[0] < ch['rule'] - SL.EPS),
                     'saved_below_0.11': len(ch0['rows']), 'result_below_0.11': len(ch['rows']),
                     'gone': sorted('%.4f %s %s/%s' % (v, k[0], k[1], k[2]) for k, v in k0.items() if k not in k1),
                     'new_or_changed': sorted('%.4f %s %s/%s' % (v, k[0], k[1], k[2]) for k, v in k1.items()
                                              if k not in k0 or abs(k0[k] - v) > 1e-6),
                     'overlaps': [ch0['overlaps'], ch['overlaps']]}
    moved = {m['ref'] for m in E.get('moves', [])}
    p0 = {(p['ref'], p['pad']): p for p in Bc['pads']}
    pchg = sorted('%s-%s' % (p['ref'], p['pad']) for p in Res['pads']
                  if abs(p['x'] - p0[(p['ref'], p['pad'])]['x']) > 1e-6 or abs(p['y'] - p0[(p['ref'], p['pad'])]['y']) > 1e-6)
    rep['unchanged'] = {'pads_changed': pchg, 'pads_changed_outside_moves': [x for x in pchg if x.split('-')[0] not in moved],
                        'tracks_identical': Counter(tk(t) for t in Res['tracks']) == Counter(tk(t) for t in Bc['tracks']),
                        'vias_identical': Counter(vk(v) for v in Res['vias']) == Counter(vk(v) for v in Bc['vias']),
                        'counts': [len(Res['pads']), len(Res['tracks']), len(Res['vias'])]}
    json.dump(rep, open(out + '/gate_fix1.json', 'w'), indent=1, default=str)
    print('done', tag)


if __name__ == '__main__':
    main()
