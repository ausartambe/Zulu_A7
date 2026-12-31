"""fab_predict.py -- judge stage 2026-12-11: predict tools/fab_facts.py's via / drill facts for the Fab B Rev 4 JTAG
change from the route models, with fab_facts' own set logic (via spans, stacked sites keyed at 0.001 mm, physical HDI
sites, via_stacks, the different-net projected hole overlaps, via-in-pad entries / sites, through vias in SMD pads).
Calibration: the same code run on the CURRENT model (tools/route/illustration/base.json) must reproduce
tools/fab_facts.json (PcbDoc e7c1957d) for every fact it predicts; the result is the gate's composed result model.
Read-only; writes <out>.json.

    python -B tools/route/rev4/jtag/final/fab_predict.py <result_model.json> <out.json>
"""
import hashlib
import json
import math
import os
import sys
from collections import Counter, defaultdict

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
CURRENT = os.path.join(TOOLS, 'route', 'illustration', 'base.json')
FACTS = os.path.join(TOOLS, 'fab_facts.json')
NAME = {'Top Layer': 'Top', 'L2-GND': 'L2-GND', 'L3-SIG': 'L3-SIG', 'L4-SIG': 'L4-SIG', 'L5-VCC3V3': 'L5-VCC3V3',
        'Bottom Layer': 'Bottom'}
STACK = ['Top', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom']
TOOL = {('Top', 'Bottom'): 'TXT through 0.35/0.20', ('L3-SIG', 'L4-SIG'): 'TX3 buried 0.27/0.15',
        ('Top', 'L2-GND'): 'TX6 Top-L2 0.30/0.15', ('L2-GND', 'L3-SIG'): 'TX7 L2-L3 0.30/0.15',
        ('L4-SIG', 'L5-VCC3V3'): 'TX9 L4-L5 0.30/0.15', ('L5-VCC3V3', 'Bottom'): 'TX10 L5-Bottom 0.30/0.15'}


def vias_of(M):
    out = []
    for v in M['vias']:
        s = v['span'] if 'span' in v else None
        out.append(dict(net=v['net'], x=v['x'], y=v['y'], size=v['size'], hole=v['hole'], span=(NAME[s[0]], NAME[s[-1]])))
    return out


def facts(M):
    vias = vias_of(M)
    rep = {}
    rep['via_total'] = len(vias)
    rep['by_tool'] = {TOOL.get(k, '%s-%s' % k): n for k, n in sorted(Counter(v['span'] for v in vias).items(),
                                                                      key=lambda kv: TOOL.get(kv[0], 'z'))}

    def key(v):
        return (round(v['x'], 3), round(v['y'], 3))
    by_span = defaultdict(set)
    for v in vias:
        by_span[v['span']].add(key(v))
    s12, s23, s34 = by_span[('Top', 'L2-GND')], by_span[('L2-GND', 'L3-SIG')], by_span[('L3-SIG', 'L4-SIG')]
    s45, s56 = by_span[('L4-SIG', 'L5-VCC3V3')], by_span[('L5-VCC3V3', 'Bottom')]
    l2l5 = s23 & s34 & s45
    rep['stacked_L2_L5_sites'] = len(l2l5)
    rep['stacked_L2_L5_full_top_bottom'] = len(l2l5 & s12 & s56)
    hdi = {key(v) for v in vias if v['span'] != ('Top', 'Bottom')}
    rep['physical_hdi_sites'] = len(hdi)
    rep['hdi_sites_on_through_vias'] = len(hdi & by_span[('Top', 'Bottom')])
    rep['via_stacks'] = dict(top_l2_on_l2_l3=len(s12 & s23), l2_l3_on_l3_l4_buried=len(s23 & s34),
                             l3_l4_buried_with_l4_l5=len(s34 & s45), l4_l5_under_l5_bottom=len(s45 & s56))
    # different-net projected hole overlaps (fab_facts' loop, one row per net pair at one place)
    proj = []
    hv = sorted(vias, key=lambda v: v['x'])
    for i, a in enumerate(hv):
        for b in hv[i + 1:]:
            if b['x'] - a['x'] > 0.5:
                break
            if a['net'] == b['net'] or abs(b['y'] - a['y']) > 0.5:
                continue
            ia = (STACK.index(a['span'][0]), STACK.index(a['span'][1]))
            ib = (STACK.index(b['span'][0]), STACK.index(b['span'][1]))
            if ia[0] <= ib[1] and ib[0] <= ia[1]:
                continue
            d = math.hypot(a['x'] - b['x'], a['y'] - b['y'])
            ov = (a['hole'] + b['hole']) / 2 - d
            if ov > 0:
                proj.append((a['net'], b['net'], (a['x'] + b['x']) / 2, (a['y'] + b['y']) / 2, round(ov, 4)))
    seen, rows = set(), []
    for e in sorted(proj, key=lambda e: -e[4]):
        k = (tuple(sorted((e[0], e[1]))), round(e[2], 1), round(e[3], 1))
        if k not in seen:
            seen.add(k)
            rows.append([e[0], e[1], round(e[2], 3), round(e[3], 3), e[4]])
    rep['different_net_projected_hole_overlaps'] = len(rows)
    rep['different_net_projected_hole_overlaps_rows'] = rows
    # via in SMD pad (axis-aligned model pads; fab_facts uses the rotated pad shape: calibrated below)
    vip, thr = [], []
    for v in vias:
        r = v['size'] / 2
        for L in (v['span'][0], v['span'][1]):
            if L not in ('Top', 'Bottom'):
                continue
            for p in M['pads']:
                if p['drill'] or NAME[p['layers'][0]] != L or len(p['layers']) != 1:
                    continue
                if abs(p['x'] - v['x']) > 3 or abs(p['y'] - v['y']) > 3:
                    continue
                hx, hy = p['w'] / 2, p['h'] / 2
                rr = 0.0
                if p['shape'] == 'circle':
                    rr = min(hx, hy)
                    hx, hy = hx - rr, hy - rr
                dx, dy = max(abs(v['x'] - p['x']) - hx, 0.0), max(abs(v['y'] - p['y']) - hy, 0.0)
                d = max(math.hypot(dx, dy) - rr, 0.0)
                if d < r - 1e-4:
                    vip.append((round(v['x'], 4), round(v['y'], 4), '%s-%s' % v['span'], L, p['ref'], p['pad'],
                                d < v['hole'] / 2 - 1e-4))
                    if v['span'] == ('Top', 'Bottom'):
                        thr.append('%s-%s' % (p['ref'], p['pad']))
    sites = {(e[0], e[1]) for e in vip}
    rep['via_in_pad_summary'] = dict(entries=len(vip), via_sites=len(sites),
                                     hole_touches_pad=len({(e[0], e[1]) for e in vip if e[6]}),
                                     by_span=dict(Counter(e[2] for e in {(e[0], e[1]): e for e in vip}.values())))
    rep['through_vias_in_smd_pads'] = thr
    return rep


def main():
    res_p, out = sys.argv[1:3]
    cur = facts(json.load(open(CURRENT)))
    F = json.load(open(FACTS))
    calib = {
        'via_total': (cur['via_total'], F['via_total']),
        'stacked_L2_L5_sites': (cur['stacked_L2_L5_sites'], F['stacked_L2_L5_sites']),
        'stacked_L2_L5_full_top_bottom': (cur['stacked_L2_L5_full_top_bottom'], F['stacked_L2_L5_full_top_bottom']),
        'physical_hdi_sites': (cur['physical_hdi_sites'], F['physical_hdi_sites']),
        'hdi_sites_on_through_vias': (cur['hdi_sites_on_through_vias'], F['hdi_sites_on_through_vias']),
        'via_stacks': (cur['via_stacks'], F['via_stacks']),
        'different_net_projected_hole_overlaps': (cur['different_net_projected_hole_overlaps'],
                                                  len(F['different_net_projected_hole_overlaps'])),
        'via_in_pad entries': (cur['via_in_pad_summary']['entries'], F['via_in_pad_summary']['entries']),
        'via_in_pad sites': (cur['via_in_pad_summary']['via_sites'], F['via_in_pad_summary']['via_sites']),
        'through_vias_in_smd_pads': (len(cur['through_vias_in_smd_pads']), len(F['through_vias_in_smd_pads'])),
        'TXT vias': (cur['by_tool'].get('TXT through 0.35/0.20'), F['drill_vs_board']['TXT']['board_vias']),
        'TX3': (cur['by_tool'].get('TX3 buried 0.27/0.15'), F['drill_vs_board']['TX3']['board']),
        'TX6': (cur['by_tool'].get('TX6 Top-L2 0.30/0.15'), F['drill_vs_board']['TX6']['board']),
        'TX7': (cur['by_tool'].get('TX7 L2-L3 0.30/0.15'), F['drill_vs_board']['TX7']['board']),
        'TX9': (cur['by_tool'].get('TX9 L4-L5 0.30/0.15'), F['drill_vs_board']['TX9']['board']),
        'TX10': (cur['by_tool'].get('TX10 L5-Bottom 0.30/0.15'), F['drill_vs_board']['TX10']['board']),
    }
    ok = {k: a == b for k, (a, b) in calib.items()}
    res = facts(json.load(open(res_p)))
    rep = {'result_model': res_p, 'result_md5': hashlib.md5(open(res_p, 'rb').read()).hexdigest(),
           'fab_facts_md5_source': F['source']['md5'], 'calibration': {k: [a, b, ok[k]] for k, (a, b) in calib.items()},
           'current': cur, 'result': res}
    json.dump(rep, open(out, 'w', newline='\n'), indent=1, default=str)
    print('calibration on CURRENT vs tools/fab_facts.json (%s):' % F['source']['md5'][:8])
    for k, (a, b) in calib.items():
        print('   %-40s model %-60s fab_facts %-60s %s' % (k, a, b, 'OK' if ok[k] else 'DIFFERS'))
    print('prediction (current -> result):')
    for k in ('via_total', 'stacked_L2_L5_sites', 'stacked_L2_L5_full_top_bottom', 'physical_hdi_sites',
              'hdi_sites_on_through_vias', 'different_net_projected_hole_overlaps'):
        print('   %-40s %s -> %s' % (k, cur[k], res[k]))
    for k in cur['by_tool']:
        print('   %-40s %s -> %s' % (k, cur['by_tool'][k], res['by_tool'].get(k)))
    print('   %-40s %s -> %s' % ('via_stacks', cur['via_stacks'], res['via_stacks']))
    print('   %-40s %s -> %s' % ('via_in_pad_summary', cur['via_in_pad_summary'], res['via_in_pad_summary']))
    print('   %-40s %s -> %s' % ('through_vias_in_smd_pads', cur['through_vias_in_smd_pads'], res['through_vias_in_smd_pads']))
    new_rows = [r for r in res['different_net_projected_hole_overlaps_rows'] if r not in cur['different_net_projected_hole_overlaps_rows']]
    print('   new projected-overlap rows: %s' % new_rows)


if __name__ == '__main__':
    main()
