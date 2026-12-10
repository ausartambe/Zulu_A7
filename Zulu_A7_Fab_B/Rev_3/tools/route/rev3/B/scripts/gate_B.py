"""gate_B.py <plan.json> <out_dir>  -- full gate of the strategy-B plan (relative to base_cur copper, moves [],
applied to prep/base_new.json = pads moved).  Adapted from tools/route/x3_3m/A/scripts/check_x3.py (G1-G6, G8); the
X3 strip rules (G7) are replaced by the Rev 3 checks:

G1 emit: judge.emit_match on base_cur AND base_new + judge_sync.indep_emit; plan duplicates / zero-length additions
G2 route_check.py CLI (TARGET, unpatched) vs base_new; in-process with SDRAM-D0..15 at EDGE 0.30 and 0.40
G3 widthcheck.py CLI (TARGET PcbDoc + sync prep extra_classes.json)
G4 result = base_new - matched + plan; prune_stubs.py CLI, route_conn.py CLI; in-process dead / open
G5 rev2 judge.py CLI (base_new vs base_cur, incl. usb_metrics) + exact DRC with the SDRAM-Dn patch: NEW vs base_cur;
   exact edge >= 0.40 for every NEW track / via; hole-to-hole >= 0.24 for every new via (all holes, all spans)
G6 through via land overlapping / touching any SMD pad (owner rule); new microvias in SMD pads (listed)
G7 Rev 3: USB pair (usb_metrics: 0.15 / 0.15 gap, Top only, 0 vias, coupled 0.30 +/- 0.01, mismatch); L2 under the
   pair: no non-GND via land within 0.19 of a pair track (0.10 + 0.09, the prep KO rule); body_check on the result
   (X2 run-based housings) with the moved parts' rotations
G8 plane web; counts by layer / via span; VU / USB5V0 / VBATT widths; CHAN7 / CHAN20 lengths; DQ length deltas
"""
import contextlib
import io
import json
import math
import os
import subprocess
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..')).replace('\\', '/')
PREP = TOOLS + '/route/rev3/prep'
PCB = os.path.abspath(os.path.join(TOOLS, '..', 'Imported zulu_a7.PrjPcb', 'zulu_a7_fab_b.PcbDoc')).replace('\\', '/')
sys.path.insert(0, TOOLS)
sys.path.insert(0, TOOLS + '/route/rev2/judge')
sys.path.insert(0, TOOLS + '/route/sync/judge')
import route_conn as C  # noqa: E402
import router as R  # noqa: E402
import prune_stubs as PS  # noqa: E402
import judge as J  # noqa: E402
import judge_sync as JS  # noqa: E402

STACK = R.STACK
PY = sys.executable
W, H = 69.85, 25.4
DQ = ['D%d' % i for i in range(16)] + ['SDRAM-D%d' % i for i in range(16)]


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


def netlen(M, n):
    return round(sum(tlen(t) for t in M['tracks'] if t['net'] == n), 4)


def main():
    plan_path, out = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    os.makedirs(out, exist_ok=True)
    P = json.load(open(plan_path))
    Bc = json.load(open(PREP + '/base_cur.json'))
    Bn = json.load(open(PREP + '/base_new.json'))
    for M in (Bc, Bn):
        for v in M['vias']:
            v['span'] = J.span(v)
    rep = {'plan': plan_path, 'md5': subprocess.run(['md5sum', plan_path], capture_output=True, text=True).stdout.split()[0],
           'moves': len(P.get('moves', []))}
    # ---- CLIs (TARGET, unpatched)
    rc, txt = run([PY, '-B', 'route_check.py', plan_path, PREP + '/base_new.json'], out + '/route_check_official.txt')
    rep['G2_route_check_official'] = {'rc': rc, 'tail': txt.strip().splitlines()[-4:]}
    rc, txt = run([PY, '-B', 'widthcheck.py', PCB, plan_path, TOOLS + '/route/sync/prep/extra_classes.json'],
                  out + '/widthcheck.txt')
    rep['G3_widthcheck'] = {'rc': rc, 'tail': txt.strip().splitlines()[-3:]}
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
        rep['G5_judge_official'] = {k: jo.get(k) for k in ('open_exact', 'drc_counts', 'through_via_in_smd_pad_result',
                                                           'dup_tracks_result', 'dup_vias_result')}
        rep['G5_judge_official']['emit_problems'] = len(jo['emit_problems'])
        rep['G5_judge_official']['drc_new'] = jo['drc_new'][:20]
        rep['G5_judge_official']['uvia_in_smd_pad_new'] = len(jo['uvia_in_smd_pad_new'])
        rep['G5_judge_official']['usb'] = {k: v for k, v in jo.get('usb', {}).items() if k != 'geom'} \
            if isinstance(jo.get('usb'), dict) else jo.get('usb')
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
    oc = C.open_count(C.islands(Res))
    rep['G4_open'] = {'total': sum(oc.values()), 'by_net': {k: v for k, v in oc.items() if v}}
    v_res = J.drc(Res)
    v_cur = J.drc(Bc)
    new = {k: s for k, s in v_res.items() if k not in v_cur}
    rep['G5_drc_sdram'] = {'base_cur': len(v_cur), 'result': len(v_res), 'new': len(new),
                           'new_list': sorted(new.values())[:30], 'fixed': sum(1 for k in v_cur if k not in v_res)}
    e_bad, emin = [], 99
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
    # hole-to-hole: every new via hole against every hole of the result (vias of any span, drilled pads).  Split by the
    # spans: 'shared' = the two drills share a layer (the rule the board's own checker geo.problems / route_check and the
    # released board apply), 'disjoint' = the drills never share a layer (e.g. a Top-L3 stack over an L4-Bot stack; the
    # released base_cur carries 155 such pairs below 0.24, 41 below 0.05 -- reported, compared with base_cur)
    def spanof(v):
        return v['span']

    def hh(M, only=None):
        holes = [(v['x'], v['y'], v['hole'], 'v', J.desc('v', v), v['net'], set(spanof(v))) for v in M['vias']] + \
                [(p['x'], p['y'], p['drill'], 'p', '%s-%s' % (p['ref'], p['pad']), p['net'], set(STACK))
                 for p in M['pads'] if p['drill']]
        bad, mn, seen = {'shared': [], 'disjoint': []}, 99, set()
        for v in M['vias']:
            if only is not None and JS.k3v(v) not in only:
                continue
            for (x, y, d, kind, desc, net, sp) in holes:
                if abs(x - v['x']) > 1.0 or abs(y - v['y']) > 1.0:
                    continue
                if kind == 'v' and abs(x - v['x']) < 1e-9 and abs(y - v['y']) < 1e-9:
                    continue                                       # the via itself / its stack partners
                g = math.hypot(x - v['x'], y - v['y']) - d / 2 - v['hole'] / 2
                if kind == 'p' and desc in ('X1-MS1', 'X1-MS2'):
                    # the X1 shell slots are 0.60 x 1.30 plated slots along y (prep/README.md), modelled as 1.30
                    # circles in the router / judge models: measure the real slot here
                    yy = min(max(v['y'], y - 0.35), y + 0.35)
                    g = math.hypot(x - v['x'], yy - v['y']) - 0.30 - v['hole'] / 2
                cls = 'shared' if sp & set(spanof(v)) else 'disjoint'
                if cls == 'shared':
                    mn = min(mn, g)
                if g < 0.24 - 1e-4:
                    key = tuple(sorted((J.desc('v', v), desc)))
                    if key in seen:
                        continue
                    seen.add(key)
                    bad[cls].append((J.desc('v', v), desc, net, round(g, 4)))
        return bad, mn
    nk = {JS.k3v(v) for v in newv}
    bad_new, mn_new = hh(Res, nk)
    bad_all_res, _ = hh(Res)
    bad_all_cur, _ = hh(Bc)
    rep['G5_hole_to_hole_new_vias'] = {
        'shared_layer_below_0.24': bad_new['shared'], 'min_shared_layer_mm': round(mn_new, 4),
        'disjoint_span_below_0.24_new': bad_new['disjoint'],
        'board_pairs_below_0.24': {'result': {k: len(v) for k, v in bad_all_res.items()},
                                   'base_cur': {k: len(v) for k, v in bad_all_cur.items()}}}
    # ---- G6 via in SMD pad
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
    rep['G6_uvia_in_smd_base_cur_total'] = len(old_uv)
    rep['G6_uvia_in_smd_result_total'] = sum(1 for v in Res['vias'] if v['span'] != STACK and J.via_pad_hits(v, smd))
    old_th_touch = {JS.k3v(v) for v in Bc['vias'] if v['span'] == STACK and any(
        JS.pad_land_overlap(v, p) > -0.001 for p in smd0 if set(p['layers']) & set(v['span']))}
    rep['G6_through_touch_not_in_base_cur'] = [r for r in th_touch if not any(
        abs(float(r[0].split()[1].split(',')[0]) - k[1]) < 1e-3 and abs(float(r[0].split()[1].split(',')[1]) - k[2]) < 1e-3
        for k in old_th_touch)]
    rep['G6_via_in_pad'] = {'through_overlap': th_over, 'through_touch_within_1um': th_touch,
                            'through_judge_hits': th2, 'uvia_in_smd_new': len(uv_new), 'uvia_in_smd_new_list': uv_new}
    # ---- G7 Rev 3: USB pair + L2 reference + bodies
    ub, ur = J.usb_metrics(Bc), J.usb_metrics(Res)
    def l2ref(M):
        pair = [t for t in M['tracks'] if t['net'] in ('USB_D_P', 'USB_D_N')]
        out = []
        for v in M['vias']:
            if v['net'] == 'GND' or 'L2-GND' not in v['span']:
                continue
            d = min(J.gap('v', v, 't', t) for t in pair)
            if d < 0.19 - 1e-4:
                out.append((J.desc('v', v), round(d, 4)))
        return out
    l2 = l2ref(Res)
    l2_cur = l2ref(Bc)
    rep['G7_usb'] = {'base_cur': {k: v for k, v in ub.items() if k != 'geom'},
                     'result': {k: v for k, v in ur.items() if k != 'geom'},
                     'non_gnd_L2_land_within_0.19_of_pair': l2,
                     'base_cur_non_gnd_L2_land_within_0.19_of_pair': l2_cur,
                     'new_vs_base_cur': [x for x in l2 if x[0] not in {y[0] for y in l2_cur}]}
    comps = json.load(open(TOOLS + '/route/illustration/comps.json'))
    rot = {'R136': 0.0, 'R84': 180.0, 'R86': 270.0, 'LD6': 180.0}
    for c in comps['comps']:
        if c['ref'] in rot:
            c['rot'] = rot[c['ref']]
    json.dump(comps, open(out + '/comps_B.json', 'w'))
    rc, txt = run([PY, '-B', 'body_check.py', res_path, '--comps', out + '/comps_B.json'], out + '/body_check.txt')
    rc0, txt0 = run([PY, '-B', 'body_check.py', PREP + '/base_cur.json'], out + '/body_check_base_cur.txt')
    f_res = sorted(l for l in txt.strip().splitlines() if l.startswith(('Top', 'Bottom')))
    f_cur = sorted(l for l in txt0.strip().splitlines() if l.startswith(('Top', 'Bottom')))
    rep['G7_body_check'] = {'rc': rc, 'tail': txt.strip().splitlines()[-1:], 'base_cur_rc': rc0,
                            'base_cur_tail': txt0.strip().splitlines()[-1:],
                            'only_in_result': [l for l in f_res if l not in f_cur],
                            'only_in_base_cur': [l for l in f_cur if l not in f_res]}
    # ---- G8
    import planeweb as PW
    rep['G8_planeweb_result'] = PW.run(Res, 'result')
    rep['G8_planeweb_base_cur'] = PW.run(Bc, 'cur')
    vk = Counter(J.vkind(v) for v in newv)
    rk = Counter(J.vkind(dict(v, span=J.span(v))) for v in P['remove_vias'])
    rm_k = Counter(JS.k3t(t) for t in P['remove'])
    rep['counts'] = {
        'remove_tracks': len(P['remove']), 'remove_vias': len(P['remove_vias']),
        'add_tracks': len(P['tracks']), 'add_vias': len(P['vias']),
        'add_track_mm': round(sum(map(tlen, P['tracks'])), 2), 'remove_track_mm': round(sum(map(tlen, P['remove'])), 2),
        'add_track_mm_excl_readded': round(sum(tlen(t) for t in P['tracks'] if JS.k3t(t) not in rm_k), 2),
        'vias_added_by_type': dict(sorted(vk.items())), 'vias_removed_by_type': dict(sorted(rk.items())),
        'added_tracks_by_layer': dict(Counter(t['layer'] for t in P['tracks'])),
        'removed_tracks_by_layer': dict(Counter(t['layer'] for t in P['remove'])),
        'added_mm_by_layer': {l: round(sum(tlen(t) for t in P['tracks'] if t['layer'] == l), 2)
                              for l in sorted({t['layer'] for t in P['tracks']})},
        'removed_mm_by_layer': {l: round(sum(tlen(t) for t in P['remove'] if t['layer'] == l), 2)
                                for l in sorted({t['layer'] for t in P['remove']})},
        'added_by_net': dict(Counter(o['net'] for o in P['tracks'] + P['vias'])),
        'removed_by_net': dict(Counter(o['net'] for o in P['remove'] + P['remove_vias'])),
        'result': {'tracks': len(Res['tracks']), 'vias': len(Res['vias']),
                   'through': sum(1 for v in Res['vias'] if v['span'] == STACK)},
        'base_cur': {'tracks': len(Bc['tracks']), 'vias': len(Bc['vias']),
                     'through': sum(1 for v in Bc['vias'] if v['span'] == STACK)}}
    pw = {}
    for n in ('VU', 'USB5V0', 'VBATT'):
        pw[n] = {'result_min_w': min(t['w'] for t in Res['tracks'] if t['net'] == n),
                 'base_cur_min_w': min(t['w'] for t in Bc['tracks'] if t['net'] == n),
                 'new_widths_mm': {str(round(w, 3)): round(sum(tlen(t) for t in P['tracks'] if t['net'] == n and
                                                               round(t['w'], 3) == w), 3)
                                   for w in sorted({round(t['w'], 3) for t in P['tracks'] if t['net'] == n})},
                 'new_vias': [J.desc('v', v) for v in newv if v['net'] == n]}
    rep['power_widths'] = pw
    rep['lengths'] = {n: {'base_cur': netlen(Bc, n), 'result': netlen(Res, n),
                          'vias_result': sum(1 for v in Res['vias'] if v['net'] == n)}
                      for n in ('CHAN7', 'CHAN20', 'CHAN13', 'CHAN10', 'CHAN12', 'CHAN19', 'CHAN23', 'CHAN25', 'TDI',
                                'FT-RXTX-LED', 'UART_FT_RTS#', 'LED2', 'N$BTN')}
    dq = {}
    for n in DQ:
        a, b = netlen(Bc, n), netlen(Res, n)
        va = sum(1 for v in Bc['vias'] if v['net'] == n)
        vb = sum(1 for v in Res['vias'] if v['net'] == n)
        if abs(a - b) > 1e-4 or va != vb:
            dq[n] = {'base_cur_mm': a, 'result_mm': b, 'delta_mm': round(b - a, 4), 'vias': [va, vb]}
    rep['dq_changes'] = dq or 'none (all 32 DQ nets: same track length and via count as base_cur)'
    json.dump(rep, open(out + '/check.json', 'w'), indent=1, default=str)
    short = {k: v for k, v in rep.items() if not k.startswith('G8_planeweb')}
    print(json.dumps(short, indent=1, default=str))
    for nm in ('G8_planeweb_base_cur', 'G8_planeweb_result'):
        for layer, res in rep[nm].items():
            for mode, r in res.items():
                print(nm, layer, mode, {k: (len(v) if isinstance(v, list) else v) for k, v in r.items()})


if __name__ == '__main__':
    main()
