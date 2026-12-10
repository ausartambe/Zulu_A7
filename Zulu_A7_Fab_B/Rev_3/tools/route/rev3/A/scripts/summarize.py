"""summarize.py <gates_dir>: the key gate lines and metrics of check_a.py's check.json, as markdown (for RESULT.md)."""
import json
import os
import sys


def main():
    d = sys.argv[1]
    R = json.load(open(os.path.join(d, 'check.json')))
    L = []
    a = L.append
    a('plan `%s` md5 %s' % (os.path.basename(R['plan']), R['md5']))
    a('')
    a('| gate | result |')
    a('|---|---|')
    a('| G0 moves | %s |' % json.dumps(R['G0_moves'])[:400])
    e = R['G1_emit']
    a('| G1 emit (judge base_cur / base_new, indep) | problems %d / %d, indep %d / %d, kill %d tracks %d vias = remove %d / %d, same sets %s |' % (
        len(e['judge_base_cur']), len(e['judge_base_new']), len(e['indep_base_cur']), len(e['indep_base_new']),
        e['kill_tracks'], e['kill_vias'], e['remove_tracks'], e['remove_vias'], e['same_kill_sets_cur_new']))
    a('| G1 native keys | %s |' % ' '.join(R['G1_native_keys']['out'][:1]))
    a('| G1 plan duplicates / zero length | %s |' % json.dumps(R['G1_plan_dup']))
    a('| G2 route_check (official) | %s |' % ' / '.join(R['G2_route_check_official']['tail']))
    for k in ('G2_route_check_sdram_edge0.30', 'G2_route_check_sdram_edge0.40'):
        a('| %s | %s |' % (k, ' / '.join(R[k]['tail'])))
    a('| G3 widthcheck | %s |' % ' / '.join(R['G3_widthcheck']['tail']))
    a('| G4 prune_stubs (official CLI) | %s |' % ' '.join(R['G4_prune_official']))
    a('| G4 route_conn (official CLI) | %s |' % ' / '.join(R['G4_route_conn_official']))
    a('| G4 dead (in-process) / dead branches / crumbs | %s / %d / %d |' % (json.dumps(R['G4_dead']),
                                                                         len(R['G4_deadbranch_new']), len(R['G4_crumbs'])))
    j = R['G5_judge_official']
    if isinstance(j, dict):
        a('| G5 judge.py (official) | emit problems %d, open %d, DRC %s, through-in-SMD %d, new uvia-in-SMD %d, dup %d/%d |' % (
            j['emit_problems'], j['open_exact'], json.dumps(j['drc_counts']), len(j['through_via_in_smd_pad']),
            j['uvia_in_smd_pad_new'], j['dup_tracks_result'], j['dup_vias_result']))
    s = R['G5_drc_sdram']
    a('| G5 exact DRC incl. hole-to-hole, SDRAM-Dn (NEW vs base_cur) | base_cur %d, result %d, NEW %d, fixed %d |' % (
        s['base_cur'], s['result'], s['new'], s['fixed']))
    a('| G5 edge >= 0.40 for new copper | violations %d, min %.4f mm |' % (len(R['G5_edge_new_copper']['violations_below_0.40']),
                                                                      R['G5_edge_new_copper']['min_edge_gap_new_mm']))
    g = R['G6_via_in_pad']
    a('| G6 through via in SMD pad (overlap / touch / judge) | %d / %d / %d; new microvias in SMD pads %d |' % (
        len(g['through_overlap']), len(g['through_touch_within_1um']), len(g['through_judge_hits']), g['uvia_in_smd_new']))
    a('| G6 real X1 slot hole-to-hole (all nets, rule 0.24) | %s |' % json.dumps(g['real_slot_hole_gap_min (rule 0.24, all nets)'][:2]))
    a('| G6 X1 MH hole-to-hole (all nets) | %s |' % json.dumps(g['mh_hole_gap_min (all nets)'][:2]))
    r = R['G7_rev3']
    a('| G7 USB L2 reference: non-GND via voids within 0.10 of the pair | %d (min gap %.4f mm); non-GND L2 tracks %d |' % (
        len(r['usb_l2_void_within_0.10']), r['usb_l2_void_min_gap_mm'], len(r['non_gnd_tracks_on_L2'])))
    a('| G7 X1 GND ties in pad | %s |' % json.dumps({k: len(v) for k, v in r['x1_gnd_ties_in_pad'].items()}))
    a('| G7 X4-2 GND ties in pad | %d |' % len(r['x4_2_gnd_ties_in_pad']))
    a('| G7 FT-RXTX-LED | vias %s; layers %s; %.3f mm |' % (r['ft_led_vias'], r['ft_led_layers'], r['ft_led_track_mm']))
    a('| G7 USB5V0 north | min pad gaps %s, MH1 gap %s |' % (R['G7_usb5v0_north']['min_pad_gaps'][:3], R['G7_usb5v0_north']['mh1_gap']))
    u = R['G8_usb']
    a('| G8 USB | ok %s; result %s; base_cur P/N %s/%s coupled(0.01) %s |' % (u['ok'], json.dumps(u['result']),
                                                                           u['base_cur']['P_mm'], u['base_cur']['N_mm'],
                                                                           u['base_cur']['coupled_mm_tol0.010']))
    a('| G9 power | %s |' % json.dumps(R['G9_power']))
    if 'G11_body_check' in R:
        a('| G11 body gate | %s |' % json.dumps(R['G11_body_check']))
    a('')
    a('counts: %s' % json.dumps(R['counts']))
    a('')
    a('net lengths (track mm, base_cur -> result, vias): ')
    a('')
    a('| net | base_cur mm | result mm | delta | vias cur | vias result |')
    a('|---|---|---|---|---|---|')
    for n, v in sorted(R['G10_net_lengths'].items()):
        a('| %s | %.3f | %.3f | %+.3f | %d | %d |' % (n, v['base_cur_mm'], v['result_mm'], v['delta_mm'], v['vias_cur'],
                                                   v['vias_result']))
    print('\n'.join(L))


if __name__ == '__main__':
    main()
