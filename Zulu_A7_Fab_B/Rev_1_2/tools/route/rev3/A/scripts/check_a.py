"""check_a.py <plan.json> <out_dir>  -- full gate of ONE emit-ready Rev 3 plan (strategy A)

The plan's removals are board objects of base_cur (= base_new copper); it is applied to prep/base_new.json (pads moved).
A plan with 'moves' (final_plan.json) is gated the same way: its moves are only checked against prep/moves.json (G0).

G0 moves   : plan moves vs prep/moves.json; base_cur + moves (translation, compose_plan.apply) vs base_new pads
G1 emit    : judge.emit_match on base_cur AND base_new + judge_sync.indep_emit; native 0.1 um keys (native_keys.py CLI
             against work/native/tgt_e7c1957d.json, an olefile extract of the e7c1957d PcbDoc); duplicates / zero length
G2 route_check.py CLI (unpatched) vs base_new; in-process with SDRAM-D0..15 at EDGE 0.30 and 0.40
G3 widthcheck.py CLI (Rev_3 PcbDoc + tools/route/sync/prep/extra_classes.json)
G4 result = base_new - matched + plan; prune_stubs.py CLI, route_conn.py CLI; dead branches (deadbranch / leafprune)
G5 rev2 judge.py CLI (base_new vs base_cur) + full exact DRC with SDRAM-Dn: NEW vs base_cur; edge >= 0.40 for new copper
G6 through via land overlapping / touching any SMD pad; real-slot hole-to-hole (same net too) at X1 MS1/MS2
G7 Rev 3: USB L2 reference (no non-GND via void within 0.10 of the pair), X1 / X4 GND ties, FT-RXTX-LED via-in-pad
G8 USB metrics (judge.usb_metrics) vs the rules (Top only, 0.15, 0 vias, coupled 0.30 +- 0.01, P/N match)
G9 power widths (VU / USB5V0 / VBATT), via counts per layer change of VU
G10 SDRAM DQ and CHAN / other routed-net lengths before / after
G11 body gate: tools/body_check.py on the result with work/comps_rev3.json (rotations of the moved parts)
"""
import contextlib
import io
import json
import math
import os
import subprocess
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
A = os.path.dirname(HERE)
PREP = os.path.join(os.path.dirname(A), 'prep')
TOOLS = os.path.abspath(os.path.join(A, '..', '..', '..'))
PCB = os.path.abspath(os.path.join(TOOLS, '..', 'Imported zulu_a7.PrjPcb', 'zulu_a7_fab_b.PcbDoc'))
NATIVE = os.path.join(A, 'work', 'native', 'tgt_e7c1957d.json')
COMPS3 = os.path.join(A, 'work', 'comps_rev3.json')
sys.path.insert(0, TOOLS)
sys.path.insert(0, TOOLS + '/route/rev2/judge')
sys.path.insert(0, TOOLS + '/route/sync/judge')
sys.path.insert(0, TOOLS + '/route/sync/A')
import route_conn as C  # noqa: E402
import router as R  # noqa: E402
import prune_stubs as PS  # noqa: E402
import compose_plan as CP  # noqa: E402
import judge as J  # noqa: E402
import judge_sync as JS  # noqa: E402

STACK = R.STACK
PY = sys.executable
W, H = 69.85, 25.4
USB = ('USB_D_P', 'USB_D_N')


def run(cmd, out_txt):
    r = subprocess.run(cmd, cwd=TOOLS, capture_output=True, text=True)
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


def slot_hole_gap(v, p):
    """via hole to the real X1 slot hole (0.60 x 1.30 stadium along y, the footprint's slot) edge distance"""
    return math.hypot(v['x'] - p['x'], max(abs(v['y'] - p['y']) - 0.35, 0)) - 0.30 - v['hole'] / 2


def net_len(M, net):
    return sum(tlen(t) for t in M['tracks'] if t['net'] == net)


def main():
    plan_path, out = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    os.makedirs(out, exist_ok=True)
    P = json.load(open(plan_path))
    Bc = json.load(open(PREP + '/base_cur.json'))
    Bn = json.load(open(PREP + '/base_new.json'))
    MV = json.load(open(PREP + '/moves.json'))
    for M in (Bc, Bn):
        for v in M['vias']:
            v['span'] = J.span(v)
    rep = {'plan': plan_path, 'md5': subprocess.run(['md5sum', plan_path], capture_output=True, text=True).stdout.split()[0]}
    # ---- G0 moves
    mv = P.get('moves', [])
    g0 = {'moves': len(mv)}
    if mv:
        want = {r: c for r, c in MV['components'].items()}
        bad = []
        for m in mv:
            c = want.get(m['ref'])
            if c is None or abs(m['x'] - c['to'][0]) > 1e-4 or abs(m['y'] - c['to'][1]) > 1e-4 or \
                    abs(m['dx'] - c['dx']) > 1e-4 or abs(m['dy'] - c['dy']) > 1e-4:
                bad.append(m)
        g0['moves_not_matching_prep'] = bad
        g0['refs_missing'] = sorted(set(want) - {m['ref'] for m in mv})
        Ma = CP.apply(Bc, {'moves': mv, 'tracks': [], 'vias': []})
        pn = {(p['ref'], p['pad']): p for p in Bn['pads']}
        diff = []
        for p in Ma['pads']:
            q = pn[(p['ref'], p['pad'])]
            if abs(p['x'] - q['x']) > 1e-3 or abs(p['y'] - q['y']) > 1e-3:
                diff.append('%s-%s apply (%.4f,%.4f) base_new (%.4f,%.4f)' % (p['ref'], p['pad'], p['x'], p['y'], q['x'], q['y']))
        g0['translation_apply_vs_base_new_pad_diffs'] = diff
    rep['G0_moves'] = g0
    # ---- CLIs (unpatched)
    rc, txt = run([PY, '-B', 'route_check.py', plan_path, PREP + '/base_new.json'], out + '/route_check_official.txt')
    rep['G2_route_check_official'] = {'rc': rc, 'tail': txt.strip().splitlines()[-4:]}
    rc, txt = run([PY, '-B', 'widthcheck.py', PCB, plan_path, TOOLS + '/route/sync/prep/extra_classes.json'], out + '/widthcheck.txt')
    rep['G3_widthcheck'] = {'rc': rc, 'tail': txt.strip().splitlines()[-3:]}
    rc, txt = run([PY, '-B', TOOLS + '/route/sync/prep/scripts/native_keys.py', plan_path, NATIVE], out + '/native_keys.txt')
    rep['G1_native_keys'] = {'rc': rc, 'out': txt.strip().splitlines()[:6]}
    # ---- G1 emit
    kt0, kv0, pr0 = J.emit_match(Bc, P)
    kt, kv, pr = J.emit_match(Bn, P)
    rep['G1_emit'] = {'judge_base_cur': pr0, 'judge_base_new': pr, 'indep_base_cur': JS.indep_emit(Bc, P),
                      'indep_base_new': JS.indep_emit(Bn, P), 'kill_tracks': len(kt), 'kill_vias': len(kv),
                      'remove_tracks': len(P['remove']), 'remove_vias': len(P['remove_vias']),
                      'same_kill_sets_cur_new': (kt0 == kt and kv0 == kv)}
    rep['G1_plan_dup'] = {
        'remove_tracks_dup': len(P['remove']) - len({JS.k3t(t) for t in P['remove']}),
        'remove_vias_dup': len(P['remove_vias']) - len({JS.k3v(v) for v in P['remove_vias']}),
        'add_tracks_dup': len(P['tracks']) - len({JS.k3t(t) for t in P['tracks']}),
        'add_vias_dup': len(P['vias']) - len({JS.k3v(v) for v in P['vias']}),
        'zero_len_add': sum(1 for t in P['tracks'] if tlen(t) < 1e-6),
        'short_add_lt_0.01': sum(1 for t in P['tracks'] if tlen(t) < 0.01)}
    # ---- result
    newv = [dict(v, span=J.span(v)) for v in P['vias']]
    for v in newv:
        v.pop('from', None)
        v.pop('to', None)
    Res = {'board': Bn['board'], 'planes': Bn['planes'], 'pads': Bn['pads'],
           'tracks': [t for i, t in enumerate(Bn['tracks']) if i not in kt] + [dict(t) for t in P['tracks']],
           'vias': [v for i, v in enumerate(Bn['vias']) if i not in kv] + newv}
    res_path = out + '/result.json'
    json.dump(Res, open(res_path, 'w'))
    rc, txt = run([PY, '-B', 'prune_stubs.py', res_path], out + '/prune.txt')
    rep['G4_prune_official'] = txt.strip().splitlines()[-1:]
    rc, txt = run([PY, '-B', 'route_conn.py', res_path], out + '/route_conn.txt')
    rep['G4_route_conn_official'] = txt.strip().splitlines()[-3:]
    rc, txt = run([PY, '-B', TOOLS + '/route/rev2/judge/judge.py', PREP + '/base_new.json', PREP + '/base_cur.json',
                   plan_path, out + '/judge_official'], out + '/judge_official.txt')
    try:
        jo = json.load(open(out + '/judge_official/judge.json'))
        rep['G5_judge_official'] = {'emit_problems': len(jo['emit_problems']), 'open_exact': jo['open_exact'],
                                    'drc_counts': jo['drc_counts'], 'drc_new': jo['drc_new'][:30],
                                    'through_via_in_smd_pad': jo['through_via_in_smd_pad_result'],
                                    'uvia_in_smd_pad_new': len(jo['uvia_in_smd_pad_new']),
                                    'dup_tracks_result': jo['dup_tracks_result'], 'dup_vias_result': jo['dup_vias_result'],
                                    'new_through_vias': jo['new_through_vias'],
                                    'dup_tracks_base_cur': sum(c - 1 for c in __import__('collections').Counter(
                                        CP.tkey(t) for t in Bc['tracks']).values() if c > 1)}
    except Exception as e:  # noqa: BLE001
        rep['G5_judge_official'] = 'FAILED %r' % e
    # ---- patched (SDRAM-D0..15) from here
    R.SDRAM |= {'SDRAM-D%d' % i for i in range(16)}
    import route_check as RC
    for edge in (0.30, 0.40):
        R.EDGE = edge
        buf = io.StringIO()
        argv = sys.argv[:]
        sys.argv[:] = ['route_check.py', plan_path, PREP + '/base_new.json']
        with contextlib.redirect_stdout(buf):
            rcc = RC.main()
        sys.argv[:] = argv
        open(out + '/route_check_sdram_edge%.2f.txt' % edge, 'w').write(buf.getvalue())
        rep['G2_route_check_sdram_edge%.2f' % edge] = {'rc': rcc, 'tail': buf.getvalue().strip().splitlines()[-4:]}
    R.EDGE = 0.30
    dt, dv, _, _ = PS.analyse(Res)
    rep['G4_dead'] = {'tracks': len(dt), 'vias': len(dv)}
    try:
        import deadbranch as DB
        import leafprune as LP
        DB.SKIP_LOOPS = True
        b0t, b0v, _ = DB.analyse(Bc)
        k0 = {CP.tkey(t) for t in b0t} | {CP.vkey(v) for v in b0v}
        bt, bv, _ = DB.analyse(Res)
        cr = LP.crumbs(Res)
        rep['G4_deadbranch_new'] = [J.desc('t', t) for t in bt if CP.tkey(t) not in k0] + \
                                   [J.desc('v', v) for v in bv if CP.vkey(v) not in k0]
        rep['G4_crumbs'] = [J.desc('t', t) for t in cr]
    except Exception as e:  # noqa: BLE001
        rep['G4_deadbranch_new'] = 'FAILED %r' % e
    oc = C.open_count(C.islands(Res))
    rep['G4_open'] = {'total': sum(oc.values()), 'by_net': oc}
    v_res = J.drc(Res)
    v_cur = J.drc(Bc)
    new = {k: s for k, s in v_res.items() if k not in v_cur}
    rep['G5_drc_sdram'] = {'base_cur': len(v_cur), 'result': len(v_res), 'new': len(new), 'new_list': sorted(new.values())[:40],
                           'fixed': sum(1 for k in v_cur if k not in v_res)}
    e_bad = []
    emin = 99
    for t in P['tracks']:
        g = min(edge_gap_pt(t['x1'], t['y1'], t['w'] / 2), edge_gap_pt(t['x2'], t['y2'], t['w'] / 2))
        emin = min(emin, g)
        if g < 0.40 - 1e-4:
            e_bad.append((J.desc('t', t), round(g, 4)))
    for v in newv:
        g = edge_gap_pt(v['x'], v['y'], v['size'] / 2)
        emin = min(emin, g)
        if g < 0.40 - 1e-4:
            e_bad.append((J.desc('v', v), round(g, 4)))
    rep['G5_edge_new_copper'] = {'violations_below_0.40': e_bad, 'min_edge_gap_new_mm': round(emin, 4)}
    # ---- G6 via in SMD pad, real slots
    smd = [p for p in Res['pads'] if not p['drill'] and p['layers']]
    th_over, th_touch = [], []
    for v in Res['vias']:
        if v['span'] != STACK:
            continue
        for p in smd:
            if not set(p['layers']) & set(v['span']):
                continue
            d = JS.pad_land_overlap(v, p)
            if d > -0.001:
                rec = (J.desc('v', v), '%s-%s(%s)' % (p['ref'], p['pad'], p['net']), round(d, 4))
                (th_over if d > 1e-6 else th_touch).append(rec)
    th2 = [J.desc('v', v) for v in Res['vias'] if v['span'] == STACK and J.via_pad_hits(v, smd)]
    smd0 = [p for p in Bc['pads'] if not p['drill'] and p['layers']]
    old_uv = {JS.k3v(v) for v in Bc['vias'] if v['span'] != STACK and J.via_pad_hits(v, smd0)}
    uv_new = [(J.desc('v', v), [h[0] for h in J.via_pad_hits(v, smd)]) for v in Res['vias']
              if v['span'] != STACK and J.via_pad_hits(v, smd) and JS.k3v(v) not in old_uv]
    slots = [p for p in Res['pads'] if p['ref'] == 'X1' and p['pad'] in ('MS1', 'MS2')]
    sl = sorted((round(slot_hole_gap(v, p), 4), J.desc('v', v), p['pad']) for v in Res['vias'] for p in slots
                if math.hypot(v['x'] - p['x'], v['y'] - p['y']) < 2.0)
    mh = [p for p in Res['pads'] if p['ref'] == 'X1' and p['pad'] in ('MH1', 'MH2')]
    mhg = sorted((round(math.hypot(v['x'] - p['x'], v['y'] - p['y']) - p['drill'] / 2 - v['hole'] / 2, 4),
                  J.desc('v', v), p['pad']) for v in Res['vias'] for p in mh if math.hypot(v['x'] - p['x'], v['y'] - p['y']) < 2.0)
    rep['G6_via_in_pad'] = {'through_overlap': th_over, 'through_touch_within_1um': th_touch, 'through_judge_hits': th2,
                            'uvia_in_smd_new': len(uv_new), 'uvia_in_smd_new_list': uv_new,
                            'real_slot_hole_gap_min (rule 0.24, all nets)': sl[:4],
                            'mh_hole_gap_min (all nets)': mhg[:4]}
    # ---- G7 Rev 3 specifics
    def l2voids(Mx):
        pair = [t for t in Mx['tracks'] if t['net'] in USB]
        bad, mn = [], 99
        for v in Mx['vias']:
            if 'L2-GND' not in v['span'] or v['net'] == 'GND':
                continue
            void = v['size'] / 2 + (0.175 if v['span'] == STACK else 0.09)
            for t in pair:
                g = C.seg_dist(t['x1'], t['y1'], t['x2'], t['y2'], v['x'], v['y']) - t['w'] / 2 - void
                mn = min(mn, g)
                if g < 0.10 - 1e-4:
                    bad.append((J.desc('v', v), t['net'], round(g, 4)))
        return bad, mn
    l2bad, l2min = l2voids(Res)
    l2bad0, _ = l2voids(Bc)
    old_v = {b[0] for b in l2bad0}
    l2new = [b for b in l2bad if b[0] not in old_v]
    l2other = [J.desc('t', t) for t in Res['tracks'] if t['layer'] == 'L2-GND' and t['net'] != 'GND']
    padsby = {(p['ref'], p['pad']): p for p in Res['pads']}

    def ties(ref, pad, kinds=None):
        p = padsby[(ref, pad)]
        return [J.desc('v', v) for v in Res['vias'] if v['net'] == p['net'] and 'L2-GND' in v['span'] and
                set(v['span']) & set(p['layers'] or STACK) and C.pad_point(p, v['x'], v['y']) <= v['size'] / 2]
    rep['G7_rev3'] = {
        'usb_l2_void_within_0.10': l2bad, 'usb_l2_void_min_gap_mm': round(l2min, 4),
        'usb_l2_void_within_0.10_base_cur': l2bad0, 'usb_l2_void_within_0.10_NEW_vias': l2new,
        'non_gnd_tracks_on_L2': l2other,
        'x1_gnd_ties_in_pad': {k: ties('X1', k) for k in ('5', 'MP1', 'MP2', 'MP3', 'MP4')},
        'x4_2_gnd_ties_in_pad': ties('X4', '2'),
        'ft_led_vias': [J.desc('v', v) for v in Res['vias'] if v['net'] == 'FT-RXTX-LED'],
        'ft_led_layers': sorted({t['layer'] for t in Res['tracks'] if t['net'] == 'FT-RXTX-LED'}),
        'ft_led_track_mm': round(net_len(Res, 'FT-RXTX-LED'), 3)}
    # USB5V0 gap to MH1 / pads
    u5 = [t for t in Res['tracks'] if t['net'] == 'USB5V0' and t['layer'] == 'Top Layer' and
          min(t['x1'], t['x2']) > 29 and max(t['y1'], t['y2']) > 20]
    gaps = []
    for t in u5:
        for p in Res['pads']:
            if p['net'] != 'USB5V0' and 'Top Layer' in (p['layers'] or STACK) and math.hypot(p['x'] - t['x1'], p['y'] - t['y1']) < 5:
                gaps.append((round(C.pad_seg(p, (t['x1'], t['y1'], t['x2'], t['y2'])) - t['w'] / 2, 4), '%s-%s' % (p['ref'], p['pad'])))
    gaps.sort()
    rep['G7_usb5v0_north'] = {'tracks': [J.desc('t', t) for t in u5], 'min_pad_gaps': gaps[:5],
                              'mh1_gap': min([g for g in gaps if g[1] == 'X1-MH1'] or [(None,)])[0]}
    # ---- G8 USB
    ub, ur = J.usb_metrics(Bc), J.usb_metrics(Res)
    ub.pop('geom'), ur.pop('geom')
    rep['G8_usb'] = {'base_cur': ub, 'result': ur,
                     'ok': ur['layers'] == ['Top Layer'] and ur['widths'] == [0.15] and ur['vias'] == 0 and
                     ur['mismatch_mm'] <= 0.01 and ur['min_gap_mm'] >= 0.15 - 1e-4}
    # ---- G9 power
    pw = {}
    for net in ('VU', 'USB5V0', 'VBATT'):
        nt = [t for t in P['tracks'] if t['net'] == net]
        pw[net] = {'new_tracks': len(nt), 'new_widths': dict(Counter(round(t['w'], 3) for t in nt)),
                   'new_min_w': min([t['w'] for t in nt] or [None]),
                   'new_vias': [J.desc('v', v) for v in newv if v['net'] == net],
                   'new_mm': round(sum(map(tlen, nt)), 3),
                   'result_outer_min_w': min(t['w'] for t in Res['tracks'] if t['net'] == net and t['layer'] in ('Top Layer', 'Bottom Layer'))}
    rep['G9_power'] = pw
    # ---- G10 lengths
    touched = sorted({o['net'] for o in P['tracks'] + P['vias'] + P['remove'] + P['remove_vias']})
    ln = {}
    for net in touched:
        a, b = net_len(Bc, net), net_len(Res, net)
        va = sum(1 for v in Bc['vias'] if v['net'] == net)
        vb = sum(1 for v in Res['vias'] if v['net'] == net)
        ln[net] = {'base_cur_mm': round(a, 3), 'result_mm': round(b, 3), 'delta_mm': round(b - a, 3), 'vias_cur': va, 'vias_result': vb}
    rep['G10_net_lengths'] = ln
    rep['G10_sdram_touched'] = {n: ln[n] for n in touched if n in R.SDRAM}
    # ---- G11 body gate
    if os.path.exists(COMPS3):
        rc, txt = run([PY, '-B', 'body_check.py', res_path, '--comps', COMPS3], out + '/body_check.txt')
        import body_check as BC
        res_b = BC.check(BC.load(res_path, COMPS3))
        cur_b = BC.check(BC.load(PREP + '/base_cur.json', TOOLS + '/route/release_gate/comps.json'))
        fail = sorted({r for r in res_b if r[5] < 0})
        rep['G11_body_check'] = {'cli_rc': rc, 'cli_tail': txt.strip().splitlines()[-1:],
                                 'FAIL_overlaps(<0)': fail,
                                 'warn_lt_0.10_result': len({r[:4] for r in res_b}),
                                 'warn_lt_0.10_base_cur(released)': len({r[:4] for r in cur_b}),
                                 'min_gap_result': min([r[5] for r in res_b] or [None])}
    # ---- planeweb (info)
    import planeweb as PW
    rep['planeweb_result'] = PW.run(Res, 'result')
    rep['planeweb_base_cur'] = PW.run(Bc, 'cur')
    # ---- counts
    vk = Counter(J.vkind(v) for v in newv)
    rk = Counter(J.vkind(dict(v, span=J.span(v))) for v in P['remove_vias'])
    rm_k = Counter(JS.k3t(t) for t in P['remove'])
    rep['counts'] = {
        'remove_tracks': len(P['remove']), 'remove_vias': len(P['remove_vias']),
        'add_tracks': len(P['tracks']), 'add_vias': len(P['vias']),
        'add_track_mm': round(sum(map(tlen, P['tracks'])), 2), 'remove_track_mm': round(sum(map(tlen, P['remove'])), 2),
        'add_track_mm_excl_readded': round(sum(tlen(t) for t in P['tracks'] if JS.k3t(t) not in rm_k), 2),
        'vias_added_by_type': dict(sorted(vk.items())), 'vias_removed_by_type': dict(sorted(rk.items())),
        'net_via_change_by_type': {k: vk[k] - rk[k] for k in sorted(set(vk) | set(rk))},
        'added_tracks_by_layer': dict(Counter(t['layer'] for t in P['tracks'])),
        'removed_tracks_by_layer': dict(Counter(t['layer'] for t in P['remove'])),
        'added_mm_by_layer': {l: round(sum(tlen(t) for t in P['tracks'] if t['layer'] == l), 2) for l in sorted({t['layer'] for t in P['tracks']})},
        'removed_mm_by_layer': {l: round(sum(tlen(t) for t in P['remove'] if t['layer'] == l), 2) for l in sorted({t['layer'] for t in P['remove']})},
        'added_by_net': dict(Counter(o['net'] for o in P['tracks'] + P['vias'])),
        'removed_by_net': dict(Counter(o['net'] for o in P['remove'] + P['remove_vias'])),
        'lasers_0.30/0.15_added': sum(1 for v in newv if abs(v['size'] - 0.30) < 1e-3 and abs(v['hole'] - 0.15) < 1e-3 and len(v['span']) == 2),
        'lasers_0.30/0.15_removed': sum(1 for v in P['remove_vias'] if abs(v['size'] - 0.30) < 1e-3 and abs(v['hole'] - 0.15) < 1e-3 and len(J.span(v)) == 2),
        'result': {'tracks': len(Res['tracks']), 'vias': len(Res['vias']), 'through': sum(1 for v in Res['vias'] if v['span'] == STACK)},
        'base_cur': {'tracks': len(Bc['tracks']), 'vias': len(Bc['vias']), 'through': sum(1 for v in Bc['vias'] if v['span'] == STACK)}}
    json.dump(rep, open(out + '/check.json', 'w'), indent=1, default=str)
    short = {k: v for k, v in rep.items() if not k.startswith('planeweb')}
    print(json.dumps(short, indent=1, default=str))
    for nm in ('planeweb_base_cur', 'planeweb_result'):
        for layer, res in rep[nm].items():
            for mode, r in res.items():
                print(nm, layer, mode, {k: (len(v) if isinstance(v, list) else v) for k, v in r.items()})


if __name__ == '__main__':
    main()
