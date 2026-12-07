"""check.py <plan.json> <out_dir> -- full gate of ONE emit-ready X3 keep-out plan (relative to the f13a8769 copper).

G1 emit: judge.emit_match on the base model (every removal hits exactly one object); duplicate / zero-length additions
G2 route_check.py CLI (Rev 4, unpatched, edge 0.30) + in-process with R.EDGE = 0.40 (PCBWay V-score) for new copper
G3 widthcheck.py CLI against the PcbDoc's own Width rules
G4 result = base - matched + plan: prune_stubs 0 dead, route_conn 0 open (in-process and CLI)
G5 judge.py CLI (rev2 judge): full-board exact DRC, NEW vs the base = 0
G6 through vias whose land overlaps / touches an SMD pad: no new ones (the base's are listed)
G7 X3 rules: no Top copper (tracks, via lands, other parts' pads) within 0.09 mm of the 9 keep-out boxes;
   no new through via < 0.63 mm (land edge) from G1/G2
G8 USB_D_P/N copper identical to the base; new VU / USB5V0 track widths; vias added/removed by type; nets touched
"""
import json
import math
import os
import subprocess
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(os.path.dirname(HERE))
REV = os.path.dirname(TOOLS)
PCB = os.path.join(REV, 'Imported zulu_a7.PrjPcb', 'Zulu_a7_no_pmod.PcbDoc')
BASE = os.path.join(TOOLS, 'route', 'x3_ko', 'base_model.json')   # frozen copy of release_gate/model.json (f13a8769, md5 117717d8); a release run rewrites release_gate/
sys.path.insert(0, TOOLS)
sys.path.insert(0, os.path.join(TOOLS, 'route', 'rev2', 'judge'))
import route_conn as C  # noqa: E402
import router as R  # noqa: E402
import prune_stubs as PS  # noqa: E402
import judge as J  # noqa: E402
import prep as P  # noqa: E402  (this folder: keep-out geometry)

STACK = R.STACK
PY = sys.executable


def run(cmd, out_txt):
    r = subprocess.run(cmd, cwd=TOOLS, capture_output=True, text=True)
    txt = r.stdout + (('\n[stderr]\n' + r.stderr) if r.stderr.strip() else '')
    open(out_txt, 'w').write(txt)
    return r.returncode, txt


def tlen(t):
    return math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1'])


def main():
    plan_path, out = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    os.makedirs(out, exist_ok=True)
    plan = json.load(open(plan_path))
    B = json.load(open(BASE))
    for v in B['vias']:
        v['span'] = J.span(v)
    KO = json.load(open(os.path.join(HERE, 'keepouts.json')))
    rep = {'plan': plan_path}
    g = {}
    # ---- G1
    kt, kv, probs = J.emit_match(B, plan)
    tk = Counter(J.tkey(t) for t in plan['tracks'])
    vk = Counter(J.vkey(dict(v, span=J.span(v))) for v in plan['vias'])
    rep['G1'] = {'emit_problems': probs, 'dup_track_additions': sum(c - 1 for c in tk.values() if c > 1),
                 'dup_via_additions': sum(c - 1 for c in vk.values() if c > 1),
                 'zero_len': sum(1 for t in plan['tracks'] if tlen(t) < 1e-6)}
    g['G1'] = not probs and not rep['G1']['dup_track_additions'] and not rep['G1']['dup_via_additions'] and not rep['G1']['zero_len']
    # ---- G2
    rc, txt = run([PY, 'route_check.py', plan_path, BASE], os.path.join(out, 'route_check.txt'))
    rep['G2_cli'] = txt.strip().splitlines()[-3:]
    R.EDGE = 0.40
    Res = {'board': B['board'], 'planes': B['planes'], 'pads': B['pads'],
           'tracks': [t for i, t in enumerate(B['tracks']) if i not in kt] + [dict(t) for t in plan['tracks']],
           'vias': [v for i, v in enumerate(B['vias']) if i not in kv] + [dict(v, span=J.span(v)) for v in plan['vias']]}
    W, H = B['board']['w'], B['board']['h']
    edge_bad = []
    for t in plan['tracks']:
        for x, y in ((t['x1'], t['y1']), (t['x2'], t['y2'])):
            r = t['w'] / 2
            e = min(x - r, y - r, W - x - r, H - y - r)
            if e < 0.40 - 1e-4:
                edge_bad.append('track %s %.3f' % (J.desc('t', t), e))
    for v in plan['vias']:
        r = v['size'] / 2
        e = min(v['x'] - r, v['y'] - r, W - v['x'] - r, H - v['y'] - r)
        if e < 0.40 - 1e-4:
            edge_bad.append('via %s %.3f' % (J.desc('v', dict(v, span=J.span(v))), e))
    rep['G2_edge_0.40_new'] = edge_bad
    g['G2'] = rc == 0 and not edge_bad
    # ---- G3
    rc3, txt3 = run([PY, 'widthcheck.py', PCB, plan_path], os.path.join(out, 'widthcheck.txt'))
    rep['G3'] = txt3.strip().splitlines()[-2:]
    g['G3'] = rc3 == 0 and ('0 of' in txt3 or 'PASS' in txt3)
    # ---- G4
    json.dump(Res, open(os.path.join(out, 'result.json'), 'w'))
    dt, dv, _, _ = PS.analyse(Res)
    oc = C.open_count(C.islands(Res))
    rep['G4'] = {'dead_tracks': len(dt), 'dead_vias': len(dv), 'open': sum(oc.values()), 'open_nets': oc}
    rcp, txtp = run([PY, 'prune_stubs.py', os.path.join(out, 'result.json')], os.path.join(out, 'prune.txt'))
    rcc, txtc = run([PY, 'route_conn.py', os.path.join(out, 'result.json')], os.path.join(out, 'route_conn.txt'))
    rep['G4_cli'] = [txtp.strip().splitlines()[-1] if txtp.strip() else '', txtc.strip().splitlines()[0]]
    g['G4'] = not dt and not dv and not oc
    # ---- G5
    rc5, txt5 = run([PY, os.path.join(TOOLS, 'route', 'rev2', 'judge', 'judge.py'), BASE, BASE, plan_path,
                     os.path.join(out, 'judge')], os.path.join(out, 'judge.txt'))
    jj = json.load(open(os.path.join(out, 'judge', 'judge.json')))
    rep['G5'] = {'drc_counts': jj['drc_counts'], 'drc_new': jj['drc_new'], 'open_exact': jj['open_exact'],
                 'emit_problems': jj['emit_problems']}
    g['G5'] = jj['drc_counts']['new_vs_unmoved'] == 0 and jj['open_exact'] == 0 and not jj['emit_problems']
    # ---- G6
    smd = [p for p in B['pads'] if not p['drill'] and p['layers']]

    def thr_hits(M, touch=0.0):
        out_ = set()
        for v in M['vias']:
            if v['span'][0] == 'Top Layer' and v['span'][-1] == 'Bottom Layer':
                for p in smd:
                    if C.pad_point(p, v['x'], v['y']) < v['size'] / 2 + touch - 1e-4:
                        out_.add((J.desc('v', v), '%s-%s' % (p['ref'], p['pad'])))
        return out_
    b_in, r_in = thr_hits(B), thr_hits(Res)
    b_touch, r_touch = thr_hits(B, 1e-3), thr_hits(Res, 1e-3)
    rep['G6'] = {'base_in_pad': sorted(b_in), 'new_in_pad': sorted(r_in - b_in), 'new_touching': sorted(r_touch - b_touch)}
    g['G6'] = not (r_in - b_in) and not (r_touch - b_touch)
    # ---- G7
    ko_bad = []
    for k in KO['keepouts']:
        if not k['board_keepout']:
            continue
        kp = P.boxpad(k['box'])
        for t in Res['tracks']:
            if t['layer'] == 'Top Layer':
                d = P.gap_pad_track(kp, t)
                if d < P.CLR - 1e-4:
                    ko_bad.append('%s track %s %.4f' % (k['name'], J.desc('t', t), d))
        for v in Res['vias']:
            if 'Top Layer' in v['span']:
                d = P.gap_pad_via(kp, v)
                if d < P.CLR - 1e-4:
                    ko_bad.append('%s via %s %.4f' % (k['name'], J.desc('v', v), d))
        for p in Res['pads']:
            if 'Top Layer' in p['layers'] and p['ref'] != 'X3':
                a, b = k['box'], P.box_of(p)
                d = math.hypot(max(a[0] - b[2], b[0] - a[2], 0), max(a[1] - b[3], b[1] - a[3], 0))
                if d < P.CLR - 1e-4:
                    ko_bad.append('%s pad %s-%s %.4f' % (k['name'], p['ref'], p['pad'], d))
        # X3's own pads: report how close (Keepout script skips them; Altium checks them with the 0.09 rule)
    x3own = []
    for k in KO['keepouts']:
        if not k['board_keepout']:
            continue
        for p in Res['pads']:
            if p['ref'] == 'X3':
                a, b = k['box'], P.box_of(p)
                d = math.hypot(max(a[0] - b[2], b[0] - a[2], 0), max(a[1] - b[3], b[1] - a[3], 0))
                if d < 0.2:
                    x3own.append('%s X3-%s %.4f' % (k['name'], p['pad'], d))
    ring = []
    base_ring = set()
    for M, sink in ((B, base_ring), (Res, None)):
        for gname in ('g1', 'g2'):
            gp = P.boxpad(KO[gname])
            for v in M['vias']:
                if v['span'][0] == 'Top Layer' and v['span'][-1] == 'Bottom Layer':
                    d = P.gap_pad_via(gp, v)
                    if d < P.G_RING - 1e-4:
                        key = (gname, J.desc('v', v), round(d, 3))
                        if sink is not None:
                            sink.add(key)
                        elif key not in base_ring:
                            ring.append(key)
    rep['G7'] = {'top_copper_in_keepout_clearance': ko_bad, 'x3_own_pads_within_0.2': x3own,
                 'new_through_vias_lt_0.63_from_G1G2': ring, 'base_through_vias_lt_0.63_from_G1G2': sorted(base_ring)}
    g['G7'] = not ko_bad and not ring
    # ---- G8
    usb = lambda M: sorted(J.tkey(t) for t in M['tracks'] if t['net'] in ('USB_D_P', 'USB_D_N'))  # noqa: E731
    usbv = lambda M: sorted(J.vkey(v) for v in M['vias'] if v['net'] in ('USB_D_P', 'USB_D_N'))  # noqa: E731
    pw = [J.desc('t', t) for t in plan['tracks'] if t['net'] == 'VU' and t['w'] < 0.40 - 1e-6 and t['layer'] in ('Top Layer', 'Bottom Layer')]
    pw += [J.desc('t', t) for t in plan['tracks'] if t['net'] == 'USB5V0' and t['w'] < 0.20 - 1e-6]
    rep['G8'] = {'usb_identical': usb(B) == usb(Res) and usbv(B) == usbv(Res), 'thin_power_tracks': pw,
                 'vias_added_by_type': dict(Counter(J.vkind(dict(v, span=J.span(v))) for v in plan['vias'])),
                 'vias_removed_by_type': dict(Counter(J.vkind(dict(v, span=J.span(v))) for v in plan['remove_vias'])),
                 'tracks_added': len(plan['tracks']), 'tracks_removed': len(plan['remove']),
                 'added_mm': round(sum(map(tlen, plan['tracks'])), 2), 'removed_mm': round(sum(map(tlen, plan['remove'])), 2),
                 'nets_touched': sorted({o['net'] for o in plan['tracks'] + plan['vias'] + plan['remove'] + plan['remove_vias']}),
                 'board_tracks': len(Res['tracks']), 'board_vias': len(Res['vias']),
                 'through_vias': sum(1 for v in Res['vias'] if v['span'] == STACK)}
    g['G8'] = rep['G8']['usb_identical'] and not pw
    rep['gates'] = g
    rep['PASS'] = all(g.values())
    json.dump(rep, open(os.path.join(out, 'check.json'), 'w'), indent=1, default=str)
    print(json.dumps(rep, indent=1, default=str))
    print('CHECK %s' % ('PASS' if rep['PASS'] else 'FAIL: ' + ' '.join(k for k, v in g.items() if not v)))
    return 0 if rep['PASS'] else 1


if __name__ == '__main__':
    sys.exit(main())
