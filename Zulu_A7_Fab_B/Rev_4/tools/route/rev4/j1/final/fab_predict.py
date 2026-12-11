"""fab_predict.py -- judge stage 2026-12-11 (Fab B Rev 4 J1 move + 2.70 in cut, judged plan B v6): predict
tools/fab_facts.py's via / drill facts and the board size for the J1 step from the route models.  An adaptation of
tools/route/rev4/jtag/final/fab_predict.py: the facts() code is IMPORTED from it unchanged (fab_facts' own set logic:
via spans, stacked sites keyed at 0.001 mm, physical HDI sites, via_stacks, different-net projected hole overlaps,
via-in-pad entries / sites, through vias in SMD pads).
Calibration, two links:
  1. facts() on the pre-JTAG model (tools/route/illustration/base.json) == tools/fab_facts.json (PcbDoc e7c1957d), every
     fact it predicts (the JTAG judge's calibration, re-run here);
  2. facts() on the post-JTAG model (jtag/final/gates/final3/result_model.json, 024ff3fc) == jtag/final/fab_predict.json
     "result" (the JTAG step's own prediction), so the J1 deltas start where the JTAG step ends.
Then the J1 result model (gates/B/result_model.json) is predicted, with the board outline / size / area (any panel is
not modelled: no panel drawing is in the project; a 1 x N panel shrinks by 1.27 mm in x only -- a guess).
Read-only; writes <out>.json.

    python -B tools/route/rev4/j1/final/fab_predict.py <result_model.json> <out.json>
"""
import hashlib
import importlib.util
import json
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
J1 = os.path.dirname(HERE)
TOOLS = os.path.abspath(os.path.join(J1, '..', '..', '..'))
JT_FINAL = os.path.join(TOOLS, 'route', 'rev4', 'jtag', 'final')
JT_PREDICT_PY = os.path.join(JT_FINAL, 'fab_predict.py')
JT_PREDICT_JSON = os.path.join(JT_FINAL, 'fab_predict.json')
POST_JTAG = os.path.join(JT_FINAL, 'gates', 'final3', 'result_model.json')
POST_JTAG_MD5 = '024ff3fce62585df47be5ccb7775f362'
PRE_JTAG = os.path.join(TOOLS, 'route', 'illustration', 'base.json')
FACTS = os.path.join(TOOLS, 'fab_facts.json')
W_OLD, W_NEW, H = 69.85, 68.58, 25.40


def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


def load_jtag_predict():
    spec = importlib.util.spec_from_file_location('jtag_fab_predict', JT_PREDICT_PY)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def main():
    res_p, out = sys.argv[1:3]
    FP = load_jtag_predict()
    assert md5(POST_JTAG) == POST_JTAG_MD5, 'post-JTAG model changed'
    F = json.load(open(FACTS))
    pre = FP.facts(json.load(open(PRE_JTAG)))
    calib = {
        'via_total': (pre['via_total'], F['via_total']),
        'stacked_L2_L5_sites': (pre['stacked_L2_L5_sites'], F['stacked_L2_L5_sites']),
        'stacked_L2_L5_full_top_bottom': (pre['stacked_L2_L5_full_top_bottom'], F['stacked_L2_L5_full_top_bottom']),
        'physical_hdi_sites': (pre['physical_hdi_sites'], F['physical_hdi_sites']),
        'hdi_sites_on_through_vias': (pre['hdi_sites_on_through_vias'], F['hdi_sites_on_through_vias']),
        'via_stacks': (pre['via_stacks'], F['via_stacks']),
        'different_net_projected_hole_overlaps': (pre['different_net_projected_hole_overlaps'],
                                                  len(F['different_net_projected_hole_overlaps'])),
        'via_in_pad entries': (pre['via_in_pad_summary']['entries'], F['via_in_pad_summary']['entries']),
        'via_in_pad sites': (pre['via_in_pad_summary']['via_sites'], F['via_in_pad_summary']['via_sites']),
        'through_vias_in_smd_pads': (len(pre['through_vias_in_smd_pads']), len(F['through_vias_in_smd_pads'])),
        'TXT vias': (pre['by_tool'].get('TXT through 0.35/0.20'), F['drill_vs_board']['TXT']['board_vias']),
        'TX3': (pre['by_tool'].get('TX3 buried 0.27/0.15'), F['drill_vs_board']['TX3']['board']),
        'TX6': (pre['by_tool'].get('TX6 Top-L2 0.30/0.15'), F['drill_vs_board']['TX6']['board']),
        'TX7': (pre['by_tool'].get('TX7 L2-L3 0.30/0.15'), F['drill_vs_board']['TX7']['board']),
        'TX9': (pre['by_tool'].get('TX9 L4-L5 0.30/0.15'), F['drill_vs_board']['TX9']['board']),
        'TX10': (pre['by_tool'].get('TX10 L5-Bottom 0.30/0.15'), F['drill_vs_board']['TX10']['board']),
        'board size (mm)': (F['board_outline']['size_mm'], [W_OLD, H]),
    }
    ok = {k: a == b for k, (a, b) in calib.items()}
    cur = FP.facts(json.load(open(POST_JTAG)))
    jt = json.load(open(JT_PREDICT_JSON))
    link2 = json.loads(json.dumps(cur, default=str)) == json.loads(json.dumps(jt['result'], default=str))
    res = FP.facts(json.load(open(res_p)))
    board = {'size_mm': [[W_OLD, H], [W_NEW, H]], 'size_in': [[round(W_OLD / 25.4, 4), round(H / 25.4, 4)],
                                                             [round(W_NEW / 25.4, 4), round(H / 25.4, 4)]],
             'area_mm2': [round(W_OLD * H, 1), round(W_NEW * H, 1)],
             'area_change_pct': round(100.0 * (W_NEW - W_OLD) / W_OLD, 2),
             'outline_vertices_after': [[0.0, 0.0], [W_NEW, 0.0], [W_NEW, H], [0.0, H], [0.0, 0.0]]}
    rep = {'result_model': os.path.relpath(res_p, HERE).replace(os.sep, '/'), 'result_md5': md5(res_p),
           'fab_predict_jtag_py_md5': md5(JT_PREDICT_PY), 'fab_facts_md5_source': F['source']['md5'],
           'calibration_pre_jtag_vs_fab_facts': {k: [a, b, ok[k]] for k, (a, b) in calib.items()},
           'calibration_post_jtag_equals_jtag_prediction': link2,
           'board': board, 'current_post_jtag': cur, 'result': res}
    json.dump(rep, open(out, 'w', newline='\n'), indent=1, default=str)
    print('link 1: facts() on the pre-JTAG model vs tools/fab_facts.json (%s):' % F['source']['md5'][:8])
    for k, (a, b) in calib.items():
        print('   %-40s model %-60s fab_facts %-60s %s' % (k, a, b, 'OK' if ok[k] else 'DIFFERS'))
    print('link 2: facts() on the post-JTAG model == jtag/final/fab_predict.json "result": %s' % link2)
    print('board: %s' % board)
    print('prediction (post-JTAG -> after the J1 step):')
    for k in ('via_total', 'stacked_L2_L5_sites', 'stacked_L2_L5_full_top_bottom', 'physical_hdi_sites',
              'hdi_sites_on_through_vias', 'different_net_projected_hole_overlaps'):
        print('   %-40s %s -> %s' % (k, cur[k], res[k]))
    for k in cur['by_tool']:
        print('   %-40s %s -> %s' % (k, cur['by_tool'][k], res['by_tool'].get(k)))
    print('   %-40s %s -> %s' % ('via_stacks', cur['via_stacks'], res['via_stacks']))
    print('   %-40s %s -> %s' % ('via_in_pad_summary', cur['via_in_pad_summary'], res['via_in_pad_summary']))
    print('   %-40s %s -> %s' % ('through_vias_in_smd_pads', cur['through_vias_in_smd_pads'], res['through_vias_in_smd_pads']))
    new_rows = [r for r in res['different_net_projected_hole_overlaps_rows'] if r not in cur['different_net_projected_hole_overlaps_rows']]
    gone = [r for r in cur['different_net_projected_hole_overlaps_rows'] if r not in res['different_net_projected_hole_overlaps_rows']]
    print('   new projected-overlap rows: %s; gone: %s' % (new_rows, gone))
    return 0 if all(ok.values()) and link2 else 1


if __name__ == '__main__':
    sys.exit(main())
