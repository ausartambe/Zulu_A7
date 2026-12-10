"""check_x3.py <plan.json> <out_dir>   -- full gate of ONE emit-ready X3 plan (relative to base_cur, applied to base_new)

G1 emit: judge.emit_match on base_cur AND base_new + judge_sync.indep_emit re-count; native 0.1 um keys (native_keys.py
   CLI against a native Tracks6/Vias6 extract of the f3a2a8a8 PcbDoc copy); duplicates / zero-length additions
G2 route_check.py CLI (TARGET, unpatched) vs base_new; in-process with SDRAM-D0..15 AND EDGE 0.40
G3 widthcheck.py CLI (TARGET PcbDoc + sync prep extra_classes.json)
G4 result = base_new - matched + plan; prune_stubs.py CLI, route_conn.py CLI; in-process dead / open
G5 rev2 judge.py CLI (base_new vs base_cur) + full exact DRC with the SDRAM-Dn patch: NEW vs base_cur (edge 0.30 as the
   judge) ; exact edge check at 0.40 for every NEW track / via
G6 through via land overlapping / touching any SMD pad (two tests)
G7 X3 rules: Top copper (tracks, via lands, pads of other parts) within 0.09 of the strip / slot boxes; through vias
   < 0.63 from G1/G2 (land edge to pad); inner-layer copper under the slots (informational)
G8 USB_D_P/N copper identical to base_cur; plane web; counts by span; VU widths; GND cap via distances
"""
import contextlib
import io
import json
import math
import os
import subprocess
import sys
from collections import Counter

TOOLS = 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_3/tools'
PREP = TOOLS + '/route/x3_3m/prep'
PCB = 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_3/Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc'
HERE = os.path.dirname(os.path.abspath(__file__))
NATIVE = HERE + '/native/tgt_f3a2a8a8.json'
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


def boxpad(b):
    return {'x': (b[0] + b[2]) / 2, 'y': (b[1] + b[3]) / 2, 'w': b[2] - b[0], 'h': b[3] - b[1], 'shape': 'rect',
            'layers': ['Top Layer'], 'drill': 0, 'ref': 'KO', 'pad': '', 'net': ''}


def main():
    plan_path, out = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    os.makedirs(out, exist_ok=True)
    P = json.load(open(plan_path))
    Bc = json.load(open(PREP + '/base_cur.json'))
    Bn = json.load(open(PREP + '/base_new.json'))
    KO = json.load(open(PREP + '/keepouts.json'))
    for M in (Bc, Bn):
        for v in M['vias']:
            v['span'] = J.span(v)
    rep = {'plan': plan_path, 'md5': subprocess.run(['md5sum', plan_path], capture_output=True, text=True).stdout.split()[0]}
    rep['moves'] = len(P.get('moves', []))
    # ---- CLIs (TARGET, unpatched)
    rc, txt = run([PY, 'route_check.py', plan_path, PREP + '/base_new.json'], out + '/route_check_official.txt')
    rep['G2_route_check_official'] = {'rc': rc, 'tail': txt.strip().splitlines()[-4:]}
    rc, txt = run([PY, 'widthcheck.py', PCB, plan_path, TOOLS + '/route/sync/prep/extra_classes.json'], out + '/widthcheck.txt')
    rep['G3_widthcheck'] = {'rc': rc, 'tail': txt.strip().splitlines()[-3:]}
    rc, txt = run([PY, TOOLS + '/route/sync/prep/scripts/native_keys.py', plan_path, NATIVE], out + '/native_keys.txt')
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
    rc, txt = run([PY, 'prune_stubs.py', res_path], out + '/prune.txt')
    rep['G4_prune_official'] = txt.strip().splitlines()[-1:]
    rc, txt = run([PY, 'route_conn.py', res_path], out + '/route_conn.txt')
    rep['G4_route_conn_official'] = txt.strip().splitlines()[-3:]
    rc, txt = run([PY, TOOLS + '/route/rev2/judge/judge.py', PREP + '/base_new.json', PREP + '/base_cur.json', plan_path,
                   out + '/judge_official'], out + '/judge_official.txt')
    try:
        jo = json.load(open(out + '/judge_official/judge.json'))
        rep['G5_judge_official'] = {'emit_problems': len(jo['emit_problems']), 'open_exact': jo['open_exact'],
                                    'drc_counts': jo['drc_counts'], 'drc_new': jo['drc_new'][:20],
                                    'through_via_in_smd_pad': jo['through_via_in_smd_pad_result'],
                                    'uvia_in_smd_pad_new': len(jo['uvia_in_smd_pad_new']),
                                    'dup_tracks_result': jo['dup_tracks_result'], 'dup_vias_result': jo['dup_vias_result']}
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
    rep['G4_open'] = {'total': sum(oc.values()), 'by_net': oc}
    v_res = J.drc(Res)
    v_cur = J.drc(Bc)
    new = {k: s for k, s in v_res.items() if k not in v_cur}
    rep['G5_drc_sdram'] = {'base_cur': len(v_cur), 'result': len(v_res), 'new': len(new), 'new_list': sorted(new.values())[:30],
                           'fixed': sum(1 for k in v_cur if k not in v_res)}
    # exact edge >= 0.40 for every NEW object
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
    rep['G6_via_in_pad'] = {'through_overlap': th_over, 'through_touch_within_1um': th_touch, 'through_judge_hits': th2,
                            'uvia_in_smd_new': len(uv_new), 'uvia_in_smd_new_list': uv_new}
    # ---- G7 X3 rules
    ko_bad, ko_min = [], {}
    tops = [('t', t) for t in Res['tracks'] if t['layer'] == 'Top Layer'] + \
           [('v', v) for v in Res['vias'] if 'Top Layer' in v['span']] + \
           [('p', p) for p in Res['pads'] if 'Top Layer' in J.pad_layers(p)]
    for k in KO['keepouts']:
        if not k['board_keepout']:
            continue
        kp = boxpad(k['box'])
        m = 99
        for kind, o in tops:
            if kind == 't':
                g = C.pad_seg(kp, (o['x1'], o['y1'], o['x2'], o['y2'])) - o['w'] / 2
            elif kind == 'v':
                g = C.pad_point(kp, o['x'], o['y']) - o['size'] / 2
            else:
                g = J.pad_pad(kp, o)
            m = min(m, g)
            if g < 0.09 - 1e-4:
                ko_bad.append((k['name'], kind, J.desc(kind, o), round(g, 4)))
        ko_min[k['name']] = round(m, 4)
    ring = []
    gmin = {}
    for gname in ('g1', 'g2'):
        b = KO[gname]
        gp = boxpad(b)
        m = 99
        for v in Res['vias']:
            if v['span'] == STACK:
                d = C.pad_point(gp, v['x'], v['y']) - v['size'] / 2
                m = min(m, d)
                if d < 0.63 - 1e-4:
                    ring.append((gname, J.desc('v', v), round(d, 4)))
        gmin[gname] = round(m, 4)
    inner_under = []
    for k in KO['keepouts']:
        if not k['name'].startswith('SLOT'):
            continue
        kp = boxpad(k['box'])
        for t in Res['tracks']:
            if t['layer'] != 'Top Layer' and C.pad_seg(kp, (t['x1'], t['y1'], t['x2'], t['y2'])) - t['w'] / 2 < 0:
                inner_under.append((k['name'], J.desc('t', t)))
        for v in Res['vias']:
            if C.pad_point(kp, v['x'], v['y']) - v['size'] / 2 < 0:
                inner_under.append((k['name'], J.desc('v', v)))
    rep['G7_x3'] = {'top_copper_within_0.09_of_strip_or_slot': ko_bad, 'min_gap_per_box': ko_min,
                    'through_vias_lt_0.63_from_G1_G2': ring, 'min_through_via_gap_G': gmin,
                    'non_top_copper_under_slots_info': inner_under}
    # ---- G8
    ub, ur = J.usb_metrics(Bc), J.usb_metrics(Res)
    rep['G8_usb'] = {'identical_to_base_cur': ub['geom'] == ur['geom'],
                     'usb_vias_equal': sorted(JS.k3v(v) for v in Bc['vias'] if v['net'] in ('USB_D_P', 'USB_D_N')) ==
                     sorted(JS.k3v(v) for v in Res['vias'] if v['net'] in ('USB_D_P', 'USB_D_N')),
                     'usb_touched_in_plan': sum(1 for o in P['remove'] + P['tracks'] + P['remove_vias'] + P['vias']
                                                if o['net'] in ('USB_D_P', 'USB_D_N'))}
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
        'added_mm_by_layer': {l: round(sum(tlen(t) for t in P['tracks'] if t['layer'] == l), 2) for l in sorted({t['layer'] for t in P['tracks']})},
        'added_by_net': dict(Counter(o['net'] for o in P['tracks'] + P['vias'])),
        'removed_by_net': dict(Counter(o['net'] for o in P['remove'] + P['remove_vias'])),
        'result': {'tracks': len(Res['tracks']), 'vias': len(Res['vias']), 'through': sum(1 for v in Res['vias'] if v['span'] == STACK)},
        'base_cur': {'tracks': len(Bc['tracks']), 'vias': len(Bc['vias']), 'through': sum(1 for v in Bc['vias'] if v['span'] == STACK)}}
    rep['VU'] = {'new_tracks_widths': dict(Counter(round(t['w'], 3) for t in P['tracks'] if t['net'] == 'VU')),
                 'new_vias': [J.desc('v', v) for v in newv if v['net'] == 'VU'],
                 'USB5V0_new_widths': dict(Counter(round(t['w'], 3) for t in P['tracks'] if t['net'] == 'USB5V0'))}
    caps = {}
    for ref in ('C149', 'C161', 'C168', 'C78'):
        p = [q for q in Res['pads'] if q['ref'] == ref and q['net'] == 'GND'][0]
        ds = sorted((round(C.pad_point(p, v['x'], v['y']) - v['size'] / 2, 3), J.desc('v', v)) for v in Res['vias']
                    if v['net'] == 'GND' and 'Bottom Layer' in v['span'] and v['span'] == STACK and
                    C.pad_point(p, v['x'], v['y']) < 1.5)
        caps[ref] = ds[:3]
    rep['gnd_cap_vias_land_to_pad_mm'] = caps
    json.dump(rep, open(out + '/check.json', 'w'), indent=1, default=str)
    short = {k: v for k, v in rep.items() if not k.startswith('G8_planeweb')}
    print(json.dumps(short, indent=1, default=str))
    for nm in ('G8_planeweb_base_cur', 'G8_planeweb_result'):
        for layer, res in rep[nm].items():
            for mode, r in res.items():
                print(nm, layer, mode, {k: (len(v) if isinstance(v, list) else v) for k, v in r.items()})


if __name__ == '__main__':
    main()
