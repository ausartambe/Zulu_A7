"""gates.py -- every gate of strategy C, all output in tools/route/rev3/C/work/gates/ (nothing written elsewhere).

    python -B tools/route/rev3/C/scripts/gates.py

Inputs: C/final_plan_moved.json (moves [], base prep/base_new.json) and C/final_plan.json (moves X1/X4/LD6, base
prep/base_cur.json).  Modelled on tools/route/x3_3m/A/scripts/check_x3.py and route/sync/judge/judge_sync.py.

G1 emit: judge.emit_match + judge_sync.indep_emit, final_plan.json on base_cur and final_plan_moved.json on base_new;
   duplicates / zero-length additions; the emitter's guard via
G2 route_check.py CLI (official) vs base_new; in-process with SDRAM-D0..15 at EDGE 0.30 and 0.40
G3 widthcheck.py CLI (Rev 3 PcbDoc + route/sync/prep/extra_classes.json)
G4 result = base_new - emit-matched + plan (the judge's result.json); prune_stubs.py CLI, route_conn.py CLI
G5 rev2 judge.py CLI (base_new vs base_cur); full exact DRC with the SDRAM-Dn patch, NEW vs base_cur; edge of NEW copper
G6 through via in an SMD pad (judge + land-overlap test); new microvias in SMD pads (listed)
G7 hole-to-hole 0.24 over the whole result (every via pair sharing a layer, same net included, stacks at one point
   excepted; every via vs every drilled pad, circle model), NEW vs base_cur
G8 body gate: tools/body_check.py (run-based X2 housings) on the result with R84/R86/R136 rotations, vs base_cur
G9 USB: judge usb_metrics, pair geometry == prep prediction, no non-GND via whose L2 void comes within 0.10 of the pair
G10 planeweb (L2 / L5) result vs base_cur (informational)
Metrics: counts per layer / via type, net lengths (CHAN7, CHAN20, DQ, power), VU / USB5V0 / VBATT widths, USB5V0 gaps.
"""
import contextlib
import io
import json
import math
import os
import subprocess
import sys
from collections import Counter, defaultdict

C_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REV3 = os.path.dirname(C_DIR)
TOOLS = os.path.dirname(os.path.dirname(REV3)).replace('\\', '/')
PREP = os.path.join(REV3, 'prep').replace('\\', '/')
PCB = os.path.join(os.path.dirname(TOOLS), 'Imported zulu_a7.PrjPcb', 'zulu_a7_fab_b.PcbDoc')
OUT = os.path.join(C_DIR, 'work', 'gates')
PLAN_M = os.path.join(C_DIR, 'final_plan_moved.json')
PLAN_E = os.path.join(C_DIR, 'final_plan.json')
sys.path.insert(0, TOOLS)
sys.path.insert(0, TOOLS + '/route/rev2/judge')
sys.path.insert(0, TOOLS + '/route/sync/judge')
import route_conn as C  # noqa: E402
import router as R  # noqa: E402
import prune_stubs as PS  # noqa: E402
import judge as J  # noqa: E402
import judge_sync as JS  # noqa: E402
import body_check as BC  # noqa: E402

STACK = R.STACK
PY = sys.executable
W, H = 69.85, 25.4
DQ = ['SDRAM-D%d' % i for i in range(16)]


def run(cmd, out_txt):
    r = subprocess.run([PY, '-B'] + cmd, cwd=TOOLS, capture_output=True, text=True)
    txt = r.stdout + (('\n[stderr]\n' + r.stderr) if r.stderr.strip() else '')
    open(out_txt, 'w').write(txt)
    return r.returncode, txt


def tlen(t):
    return math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1'])


def edge_gap_pt(x, y, r):
    g = min(x - r, y - r, W - x - r, H - y - r)
    for cx, cy in ((0, 0), (W, 0), (0, H), (W, H)):
        if abs(x - cx) < 1.2 + r and abs(y - cy) < 1.2 + r:
            g = min(g, -1)
    return g


def md5(p):
    return subprocess.run(['md5sum', p], capture_output=True, text=True).stdout.split()[0]


def holes(M):
    """hole-to-hole findings: {key: text}; vias sharing a layer (same net too, one-point stacks excepted) and
    via vs drilled pad (circle of the larger slot dimension, as judge / router model them)"""
    out = {}
    V = M['vias']
    dp = [p for p in M['pads'] if p.get('drill')]
    grid = defaultdict(list)
    for i, v in enumerate(V):
        grid[(int(v['x'] / 0.5), int(v['y'] / 0.5))].append(i)
    for i, a in enumerate(V):
        gx, gy = int(a['x'] / 0.5), int(a['y'] / 0.5)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for j in grid.get((gx + dx, gy + dy), ()):
                    if j <= i:
                        continue
                    b = V[j]
                    if not set(a['span']) & set(b['span']):
                        continue
                    d = math.hypot(a['x'] - b['x'], a['y'] - b['y'])
                    if d < 1e-4:
                        continue                        # a stack at one point
                    g = d - (a['hole'] + b['hole']) / 2
                    if g < 0.24 - 1e-4:
                        k = tuple(sorted((J.vkey(a), J.vkey(b))))
                        out[k] = 'via-via %.4f: %s | %s' % (g, J.desc('v', a), J.desc('v', b))
        for p in dp:
            if p['net'] == a['net'] and p['net']:
                continue                                # same-net via in a drilled land (Altium checks real slots)
            if not set(a['span']) & set(J.pad_layers(p)):
                continue
            d = math.hypot(a['x'] - p['x'], a['y'] - p['y'])
            g = d - a['hole'] / 2 - max(p['drill'], p.get('drill_h', 0) or 0) / 2
            if g < 0.24 - 1e-4:
                out[(J.vkey(a), J.pkey(p))] = 'via-pad %.4f: %s | %s-%s(%s)' % (g, J.desc('v', a), p['ref'], p['pad'], p['net'])
    return out


def body(M, comps, tag, gap):
    parts = BC.build(M, comps)
    res = BC.check(parts, None, gap)
    worst = {}
    for r in res:
        k = r[:5]
        if k not in worst or r[5] < worst[k][5]:
            worst[k] = r
    return worst


def net_len(M, n):
    ts = [t for t in M['tracks'] if t['net'] == n]
    by = Counter(t['layer'] for t in ts)
    return {'mm': round(sum(map(tlen, ts)), 4), 'tracks': len(ts), 'layers': dict(by),
            'vias': len([v for v in M['vias'] if v['net'] == n]),
            'via_kinds': dict(Counter(J.vkind(v) for v in M['vias'] if v['net'] == n))}


def main():
    os.makedirs(OUT, exist_ok=True)
    Pm = json.load(open(PLAN_M))
    Pe = json.load(open(PLAN_E))
    Bc = json.load(open(PREP + '/base_cur.json'))
    Bn = json.load(open(PREP + '/base_new.json'))
    KO = json.load(open(PREP + '/keepouts.json'))
    for M in (Bc, Bn):
        for v in M['vias']:
            v['span'] = J.span(v)
    rep = {'plan_moved': PLAN_M, 'plan_moved_md5': md5(PLAN_M), 'plan_emit': PLAN_E, 'plan_emit_md5': md5(PLAN_E),
           'base_new_md5': md5(PREP + '/base_new.json'), 'base_cur_md5': md5(PREP + '/base_cur.json'),
           'pcbdoc_md5': md5(PCB)}
    same = all(Pm[k] == Pe[k] for k in ('remove', 'remove_vias', 'tracks', 'vias'))
    rep['plans_same_copper'] = same
    # ---------------- G2 / G3 CLIs
    rc, txt = run(['route_check.py', PLAN_M, PREP + '/base_new.json'], OUT + '/route_check_official.txt')
    rep['G2_route_check_official'] = {'rc': rc, 'tail': txt.strip().splitlines()[-3:]}
    rc, txt = run(['widthcheck.py', PCB, PLAN_M, TOOLS + '/route/sync/prep/extra_classes.json'], OUT + '/widthcheck.txt')
    rep['G3_widthcheck'] = {'rc': rc, 'tail': txt.strip().splitlines()[-3:]}
    # ---------------- G1 emit
    kt0, kv0, pr0 = J.emit_match(Bc, Pe)
    kt, kv, pr = J.emit_match(Bn, Pm)
    rmv = Pe.get('remove_vias', [])
    free = [v for v in Pe['vias'] if not any(abs(v['x'] - r['x']) < 0.02 and abs(v['y'] - r['y']) < 0.02 for r in rmv)]
    rep['G1_emit'] = {'judge_base_cur': pr0, 'judge_base_new': pr, 'indep_base_cur': JS.indep_emit(Bc, Pe),
                      'indep_base_new': JS.indep_emit(Bn, Pm), 'kill_tracks': len(kt), 'kill_vias': len(kv),
                      'remove_tracks': len(Pm['remove']), 'remove_vias': len(Pm['remove_vias']),
                      'same_kill_sets_cur_new': (kt0 == kt and kv0 == kv),
                      'guard_via': J.desc('v', dict(free[0], span=J.span(free[0]))) if free else None,
                      'guard_via_already_on_base_cur': bool(free) and any(
                          abs(v['x'] - free[0]['x']) < 0.0075 and abs(v['y'] - free[0]['y']) < 0.0075 for v in Bc['vias'])}
    rep['G1_plan_dup'] = {
        'remove_tracks_dup': len(Pm['remove']) - len({JS.k3t(t) for t in Pm['remove']}),
        'remove_vias_dup': len(Pm['remove_vias']) - len({JS.k3v(v) for v in Pm['remove_vias']}),
        'add_tracks_dup': len(Pm['tracks']) - len({JS.k3t(t) for t in Pm['tracks']}),
        'add_vias_dup': len(Pm['vias']) - len({JS.k3v(v) for v in Pm['vias']}),
        'zero_len_add': sum(1 for t in Pm['tracks'] if tlen(t) < 1e-6),
        'short_add_lt_0.01': sum(1 for t in Pm['tracks'] if tlen(t) < 0.01)}
    # ---------------- G5 judge CLI (writes result.json)
    jdir = OUT + '/judge'
    rc, txt = run([TOOLS + '/route/rev2/judge/judge.py', PREP + '/base_new.json', PREP + '/base_cur.json', PLAN_M, jdir],
                  OUT + '/judge.txt')
    jo = json.load(open(jdir + '/judge.json'))
    rep['G5_judge_official'] = {'rc': rc, 'emit_problems': jo['emit_problems'], 'open_exact': jo['open_exact'],
                                'drc_counts': jo['drc_counts'], 'drc_new': jo['drc_new'],
                                'dup_tracks_result': jo['dup_tracks_result'], 'dup_vias_result': jo['dup_vias_result'],
                                'zero_len_tracks_plan': jo['zero_len_tracks_plan'], 'counts': jo['counts']}
    res_path = jdir + '/result.json'
    Res = json.load(open(res_path))
    for v in Res['vias']:
        v['span'] = J.span(v)
    # ---------------- G4
    rc, txt = run(['prune_stubs.py', res_path], OUT + '/prune.txt')
    rep['G4_prune_official'] = {'rc': rc, 'tail': txt.strip().splitlines()[-2:]}
    rc, txt = run(['route_conn.py', res_path], OUT + '/route_conn.txt')
    rep['G4_route_conn_official'] = {'rc': rc, 'tail': txt.strip().splitlines()[-3:]}
    dt, dv, _, _ = PS.analyse(Res)
    rep['G4_dead'] = {'tracks': len(dt), 'vias': len(dv)}
    oc = C.open_count(C.islands(Res))
    rep['G4_open'] = {'total': sum(oc.values()), 'by_net': oc}
    # ---------------- G2 patched (SDRAM-D0..15)
    R.SDRAM |= set(DQ)
    import route_check as RCK
    for edge in (0.30, 0.40):
        R.EDGE = edge
        buf = io.StringIO()
        argv = sys.argv[:]
        sys.argv[:] = ['route_check.py', PLAN_M, PREP + '/base_new.json']
        with contextlib.redirect_stdout(buf):
            rcc = RCK.main()
        sys.argv[:] = argv
        open(OUT + '/route_check_sdram_edge%.2f.txt' % edge, 'w').write(buf.getvalue())
        rep['G2_route_check_sdram_edge%.2f' % edge] = {'rc': rcc, 'tail': buf.getvalue().strip().splitlines()[-3:],
                                                       'violations': [l for l in buf.getvalue().splitlines()
                                                                      if l.startswith(' ') or 'edge' in l.lower()][:10]}
    R.EDGE = 0.30
    # ---------------- G5 patched DRC
    v_res = J.drc(Res)
    v_cur = J.drc(Bc)
    new = {k: s for k, s in v_res.items() if k not in v_cur}
    rep['G5_drc_sdram'] = {'base_cur': len(v_cur), 'result': len(v_res), 'new': len(new), 'new_list': sorted(new.values()),
                           'fixed': sum(1 for k in v_cur if k not in v_res)}
    newv = [dict(v, span=J.span(v)) for v in Pm['vias']]
    e_bad, emin = [], 99
    for t in Pm['tracks']:
        g = min(edge_gap_pt(t['x1'], t['y1'], t['w'] / 2), edge_gap_pt(t['x2'], t['y2'], t['w'] / 2))
        emin = min(emin, g)
        if g < 0.40 - 1e-4:
            e_bad.append((J.desc('t', t), round(g, 4)))
    for v in newv:
        g = edge_gap_pt(v['x'], v['y'], v['size'] / 2)
        emin = min(emin, g)
        if g < 0.40 - 1e-4:
            e_bad.append((J.desc('v', v), round(g, 4)))
    rep['G5_edge_new_copper'] = {'below_0.40': e_bad, 'min_edge_gap_new_mm': round(emin, 4)}
    # ---------------- G6 via in SMD pad
    smd = [p for p in Res['pads'] if not p['drill'] and p['layers']]
    th_over = []
    for v in Res['vias']:
        if v['span'] != STACK:
            continue
        for p in smd:
            if not set(p['layers']) & set(v['span']):
                continue
            d = JS.pad_land_overlap(v, p)
            if d > -0.001:
                th_over.append((J.desc('v', v), '%s-%s(%s)' % (p['ref'], p['pad'], p['net']), round(d, 4)))
    cur_vk = {JS.k3v(v) for v in Bc['vias']}
    vdesc_new = {J.desc('v', dict(v, span=J.span(v))) for v in Pm['vias']}
    th_overlap = [r for r in th_over if r[2] > 1e-6]
    th_touch_new = [r for r in th_over if r[0] in vdesc_new]
    th_touch_old = [r for r in th_over if r[0] not in vdesc_new and r[2] <= 1e-6]
    th2 = [J.desc('v', v) for v in Res['vias'] if v['span'] == STACK and J.via_pad_hits(v, smd)]
    smd0 = [p for p in Bc['pads'] if not p['drill'] and p['layers']]
    old_uv = {JS.k3v(v) for v in Bc['vias'] if v['span'] != STACK and J.via_pad_hits(v, smd0)}
    uv_new = [(J.desc('v', v), [h[0] for h in J.via_pad_hits(v, smd)]) for v in Res['vias']
              if v['span'] != STACK and J.via_pad_hits(v, smd) and JS.k3v(v) not in old_uv]
    rep['G6_via_in_pad'] = {'through_overlap_gt_1um': th_overlap, 'through_new_touch_or_overlap': th_touch_new,
                            'through_preexisting_tangent_within_1um_base_cur_copper': th_touch_old,
                            'through_judge_hits': th2,
                            'judge_through_via_in_smd_pad_result': jo['through_via_in_smd_pad_result'],
                            'uvia_in_smd_new': len(uv_new), 'uvia_in_smd_new_list': uv_new,
                            'new_through_vias': jo['new_through_vias']}
    # ---------------- G7 hole-to-hole
    h_res, h_cur = holes(Res), holes(Bc)
    hn = {k: s for k, s in h_res.items() if k not in h_cur}
    rep['G7_hole_hole'] = {'base_cur': len(h_cur), 'result': len(h_res), 'new': len(hn), 'new_list': sorted(hn.values())}
    # ---------------- G8 body gate
    comps_cur = json.load(open(BC.COMPS))
    comps_new = json.load(open(BC.COMPS))
    MV = json.load(open(PREP + '/moves.json'))
    for c in comps_new['comps']:
        if c['ref'] in MV['components']:
            c['rot'] = MV['components'][c['ref']]['rot_to']
    json.dump(comps_new, open(OUT + '/comps_rev3.json', 'w'), indent=1)
    rcb, txt = run(['body_check.py', res_path, '--comps', OUT + '/comps_rev3.json'], OUT + '/body_check.txt')
    run(['body_check.py', PREP + '/base_cur.json'], OUT + '/body_check_base_cur.txt')
    b_res = body(Res, comps_new, 'result', 0.10)
    b_cur = body(Bc, comps_cur, 'cur', 0.10)
    fail = [r for r in b_res.values() if r[5] < 0]
    def norm(d):
        o = {}
        for r in d.values():
            k = (r[0], r[1], r[2].split('[')[0], r[3].split('[')[0], r[4])
            if k not in o or r[5] < o[k]:
                o[k] = r[5]
        return o
    nb_res, nb_cur = norm(b_res), norm(b_cur)
    warn_new = [(k, v, nb_cur.get(k)) for k, v in nb_res.items() if k not in nb_cur or v < nb_cur[k] - 1e-3]
    b_new = body(Bn, comps_new, 'base_new', 0.10)
    same_as_base_new = norm(b_new) == nb_res
    moved = {'X1', 'X4', 'LD6', 'R136', 'R84', 'R86', 'X2'}
    cc = body(Res, comps_new, 'result', 0.254)
    cc_moved = sorted(r for r in cc.values() if (r[2].split('[')[0] in moved or r[3].split('[')[0] in moved)
                      and r[1] != 'body_pad' and r[5] < (0.05 if 'X2' in (r[2][:2], r[3][:2]) else 0.254) - 1e-4)
    rep['G8_body'] = {'cli_rc': rcb, 'cli_tail': txt.strip().splitlines()[-1:], 'base_cur_findings': len(b_cur),
                      'result_findings': len(b_res), 'fail_overlaps': fail, 'new_or_worse_vs_base_cur_x2_runs_normalised': warn_new,
                      'result_equals_base_new_placement': same_as_base_new,
                      'warn_list_result': sorted(b_res.values(), key=lambda r: r[5]),
                      'component_clearance_0.254_moved_parts_(X2_0.05)': cc_moved}
    # ---------------- G9 USB
    usb = J.usb_metrics(Res)
    rep['G9_usb'] = {k: v for k, v in usb.items() if k != 'geom'}
    pair = [t for t in Res['tracks'] if t['net'] in ('USB_D_P', 'USB_D_N')]
    pred = KO['usb_pair_predicted']
    pk = sorted(J.tkey(t) for t in pred) if pred else []
    rep['G9_usb']['new_pair_tracks_equal_prediction'] = bool(pk) and sorted(
        J.tkey(t) for t in Pm['tracks'] if t['net'] in ('USB_D_P', 'USB_D_N')) == pk
    rep['G9_usb']['pair_layers'] = sorted({t['layer'] for t in pair})
    rep['G9_usb']['pair_widths'] = sorted({round(t['w'], 4) for t in pair})
    rep['G9_usb']['pair_vias'] = len([v for v in Res['vias'] if v['net'] in ('USB_D_P', 'USB_D_N')])
    bad = []
    for v in Res['vias']:
        if v['net'] == 'GND' or 'L2-GND' not in v['span']:
            continue
        clr = 0.175 if v['span'] == STACK else 0.09
        for t in pair:
            d = C.seg_dist(t['x1'], t['y1'], t['x2'], t['y2'], v['x'], v['y'])
            g = d - t['w'] / 2 - v['size'] / 2 - clr
            if g < 0.10 - 1e-4:
                bad.append((J.desc('v', v), t['net'], round(g, 4)))
    bad_new = [b for b in bad if b[0] in vdesc_new]
    rep['G9_usb']['non_gnd_L2_void_within_0.10_of_pair_NEW'] = bad_new
    rep['G9_usb']['non_gnd_L2_void_within_0.10_of_pair_preexisting_base_cur'] = [b for b in bad if b[0] not in vdesc_new]
    # ---------------- G10 planeweb
    try:
        import planeweb as PW
        pw_r, pw_c = PW.run(Res, 'result'), PW.run(Bc, 'base_cur')

        def short(d):
            return {l: {m: {kk: (len(vv) if isinstance(vv, list) else vv) for kk, vv in r.items()} for m, r in x.items()}
                    for l, x in d.items()}
        rep['G10_planeweb'] = {'result': short(pw_r), 'base_cur': short(pw_c)}
    except Exception as e:  # noqa: BLE001
        rep['G10_planeweb'] = 'FAILED %r' % e
    # ---------------- metrics
    met = {}
    lay = defaultdict(lambda: [0, 0.0, 0, 0.0])
    for t in Pm['tracks']:
        lay[t['layer']][0] += 1
        lay[t['layer']][1] += tlen(t)
    for t in Pm['remove']:
        lay[t['layer']][2] += 1
        lay[t['layer']][3] += tlen(t)
    met['tracks_per_layer_added_n_mm_removed_n_mm'] = {k: [v[0], round(v[1], 3), v[2], round(v[3], 3)] for k, v in sorted(lay.items())}
    va, vr = Counter(J.vkind(v) for v in Pm['vias']), Counter(J.vkind(v) for v in Pm['remove_vias'])
    met['via_elements_by_kind_added_removed'] = {k: [va[k], vr[k]] for k in sorted(set(va) | set(vr))}
    sa = Counter(tuple(J.span(v)[i] for i in (0, -1)) for v in Pm['vias'])
    sr = Counter(tuple(J.span(v)[i] for i in (0, -1)) for v in Pm['remove_vias'])
    met['via_elements_by_span_added_removed'] = {'%s..%s' % k: [sa[k], sr[k]] for k in sorted(set(sa) | set(sr))}
    pts_a = Counter((v['net'], round(v['x'], 4), round(v['y'], 4)) for v in Pm['vias'])
    pts_r = Counter((v['net'], round(v['x'], 4), round(v['y'], 4)) for v in Pm['remove_vias'])
    met['via_sites_added_removed'] = [len(pts_a), len(pts_r)]
    met['board_tracks_vias_base_cur_result'] = [len(Bc['tracks']), len(Bc['vias']), len(Res['tracks']), len(Res['vias'])]
    nets = sorted({t['net'] for t in Pm['tracks'] + Pm['remove']} | {v['net'] for v in Pm['vias'] + Pm['remove_vias']})
    met['net_lengths_base_cur_vs_result'] = {n: {'cur': net_len(Bc, n), 'res': net_len(Res, n)} for n in nets}
    met['dq'] = {n: {'cur_mm': net_len(Bc, n)['mm'], 'res_mm': net_len(Res, n)['mm'],
                     'delta_mm': round(net_len(Res, n)['mm'] - net_len(Bc, n)['mm'], 4),
                     'cur_vias': net_len(Bc, n)['via_kinds'], 'res_vias': net_len(Res, n)['via_kinds']} for n in DQ}
    for n in ('VU', 'USB5V0', 'VBATT'):
        ts = [t for t in Res['tracks'] if t['net'] == n]
        nt = [t for t in Pm['tracks'] if t['net'] == n]
        met['width_' + n] = {'result_min': min(t['w'] for t in ts), 'result_min_top': min(t['w'] for t in ts if t['layer'] == 'Top Layer'),
                             'new_min': min((t['w'] for t in nt), default=None),
                             'new_widths': sorted({round(t['w'], 4) for t in nt}),
                             'thin_new_le_0.2': [J.desc('t', t) for t in nt if t['w'] < 0.2 - 1e-6]}
    # USB5V0 / VU / VBATT gaps to X1 / X4 lands of other nets
    def min_gap(net, refs):
        best = (99, None)
        for t in Res['tracks']:
            if t['net'] != net:
                continue
            for p in Res['pads']:
                if p['ref'] not in refs or p['net'] == net or t['layer'] not in J.pad_layers(p):
                    continue
                g = C.pad_seg(p, (t['x1'], t['y1'], t['x2'], t['y2'])) - t['w'] / 2
                if g < best[0]:
                    best = (round(g, 4), '%s-%s(%s) <- %s' % (p['ref'], p['pad'], p['net'], J.desc('t', t)))
        return best
    best = (99, None)
    for t in Res['tracks']:
        if t['net'] != 'USB5V0':
            continue
        for p in Res['pads']:
            if p['ref'] == 'X1' and p['pad'] == 'MH1' and t['layer'] in J.pad_layers(p):
                g = C.pad_seg(p, (t['x1'], t['y1'], t['x2'], t['y2'])) - t['w'] / 2
                if g < best[0]:
                    best = (round(g, 4), J.desc('t', t))
    met['USB5V0_gap_to_X1_MH1'] = best
    met['USB5V0_min_gap_to_X1_other_lands'] = min_gap('USB5V0', {'X1'})
    met['VBATT_min_gap_to_X4_other_lands'] = min_gap('VBATT', {'X4'})
    met['VU_min_gap_to_X4_other_lands'] = min_gap('VU', {'X4'})
    rep['metrics'] = met
    # ---------------- verdict
    ok = {
        'route_check_official': rep['G2_route_check_official']['rc'] == 0 and 'PASS' in ' '.join(rep['G2_route_check_official']['tail']),
        'route_check_sdram_edge0.30': rep['G2_route_check_sdram_edge0.30']['rc'] in (0, None) and
        'violations: 0' in ' '.join(rep['G2_route_check_sdram_edge0.30']['tail']),
        'widthcheck': rep['G3_widthcheck']['rc'] == 0,
        'emit': not (pr0 or pr or rep['G1_emit']['indep_base_cur'] or rep['G1_emit']['indep_base_new']) and
        rep['G1_emit']['same_kill_sets_cur_new'] and not rep['G1_emit']['guard_via_already_on_base_cur'],
        'plan_dup_zero': not any(rep['G1_plan_dup'].values()),
        'judge_new_0': jo['drc_counts']['new_vs_unmoved'] == 0 and not jo['emit_problems'] and jo['open_exact'] == 0,
        'drc_sdram_new_0': len(new) == 0,
        'prune_0_stubs': len(dt) == 0 and len(dv) == 0,
        'route_conn_0_opens': sum(oc.values()) == 0,
        'hole_hole_new_0': len(hn) == 0,
        'no_through_via_in_smd_pad': not th_overlap and not th_touch_new and not th2 and not jo['through_via_in_smd_pad_result'],
        # release_body_gate criteria (FAIL = overlap at nominal or max); the copper plan cannot change bodies, so the
        # result must equal the prep placement (base_new); WARNs (< 0.10, X2 >= 0.05) are listed, not failed
        'body_no_overlap_same_as_placement': not fail and not cc_moved and same_as_base_new,
        'usb_pair_rules': rep['G9_usb']['pair_layers'] == ['Top Layer'] and rep['G9_usb']['pair_widths'] == [0.15] and
        rep['G9_usb']['pair_vias'] == 0 and not bad_new and rep['G9_usb']['new_pair_tracks_equal_prediction'],
    }
    rep['verdict'] = ok
    rep['ALL_PASS'] = all(ok.values())
    json.dump(rep, open(OUT + '/gates.json', 'w'), indent=1, default=str)
    show = {k: v for k, v in rep.items() if k not in ('metrics',)}
    print(json.dumps(show, indent=1, default=str))


if __name__ == '__main__':
    main()
