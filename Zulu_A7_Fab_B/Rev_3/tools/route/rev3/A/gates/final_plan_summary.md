plan `final_plan.json` md5 \cdfacd008b1597b6a2c1c7900adb33ed

| gate | result |
|---|---|
| G0 moves | {"moves": 6, "moves_not_matching_prep": [], "refs_missing": [], "translation_apply_vs_base_new_pad_diffs": ["R136-2 apply (35.6000,19.4000) base_new (35.9000,19.1000)", "R136-1 apply (35.6000,18.8000) base_new (35.3000,19.1000)", "X2-30 apply (36.8300,1.2700) base_new (26.6700,1.2700)", "X2-10 apply (36.8300,24.1300) base_new (26.6700,24.1300)", "R86-2 apply (32.4000,22.9500) base_new (31.7500,22. |
| G1 emit (judge base_cur / base_new, indep) | problems 0 / 0, indep 0 / 0, kill 151 tracks 38 vias = remove 151 / 38, same sets True |
| G1 native keys | final_plan.json: 151 track + 38 via removals; native-key misses: 0 tracks, 0 vias; duplicate keys in plan: 0 |
| G1 plan duplicates / zero length | {"remove_tracks_dup": 0, "remove_vias_dup": 0, "add_tracks_dup": 0, "add_vias_dup": 0, "zero_len_add": 0, "short_add_lt_0.01": 0} |
| G2 route_check (official) | plan: 143 tracks, 72 vias, 151 removed; board then: 5683 tracks, 2093 vias / violations: 0 / open connections after the plan: 0 on 0 nets / PASS |
| G2_route_check_sdram_edge0.30 | plan: 143 tracks, 72 vias, 151 removed; board then: 5683 tracks, 2093 vias / violations: 0 / open connections after the plan: 0 on 0 nets / PASS |
| G2_route_check_sdram_edge0.40 | plan: 143 tracks, 72 vias, 151 removed; board then: 5683 tracks, 2093 vias / violations: 0 / open connections after the plan: 0 on 0 nets / PASS |
| G3 widthcheck | width violations 0 of 143 tracks; classes {'PWR_SWITCH': 6, 'PWR_RAILS': 10} |
| G4 prune_stubs (official CLI) | 0 tracks, 0 vias dead; open after prune: 0 {} |
| G4 route_conn (official CLI) | open connections 0 on 0 nets |
| G4 dead (in-process) / dead branches / crumbs | {"tracks": 0, "vias": 0} / 0 / 0 |
| G5 judge.py (official) | emit problems 0, open 0, DRC {"unmoved_base": 34, "base_moved": 107, "result": 31, "new_vs_unmoved": 0, "fixed_vs_unmoved": 3}, through-in-SMD 0, new uvia-in-SMD 12, dup 23/0 |
| G5 exact DRC incl. hole-to-hole, SDRAM-Dn (NEW vs base_cur) | base_cur 34, result 31, NEW 0, fixed 3 |
| G5 edge >= 0.40 for new copper | violations 0, min 0.5619 mm |
| G6 through via in SMD pad (overlap / touch / judge) | 0 / 10 / 0; new microvias in SMD pads 12 |
| G6 real X1 slot hole-to-hole (all nets, rule 0.24) | [[0.5051, "GND 30.400,23.950 Top>L2- 0.30/0.15", "MS1"], [0.5951, "GND 35.550,23.959 Top>L2- 0.30/0.15", "MS2"]] |
| G6 X1 MH hole-to-hole (all nets) | [[0.484, "CHAN12 34.625,20.850 L3->L4- 0.27/0.15", "MH2"], [0.5066, "CHAN12 36.550,21.200 Top>Bot 0.35/0.20", "MH2"]] |
| G7 USB L2 reference: non-GND via voids within 0.10 of the pair | 6 (min gap -0.2400 mm); non-GND L2 tracks 0 |
| G7 X1 GND ties in pad | {"5": 1, "MP1": 1, "MP2": 1, "MP3": 1, "MP4": 1} |
| G7 X4-2 GND ties in pad | 2 |
| G7 FT-RXTX-LED | vias ['FT-RXTX-LED 31.750,18.975 Top>L2- 0.30/0.15', 'FT-RXTX-LED 31.750,18.975 L2->L3- 0.30/0.15', 'FT-RXTX-LED 34.700,19.575 Top>L2- 0.30/0.15', 'FT-RXTX-LED 34.700,19.575 L2->L3- 0.30/0.15']; layers ['L3-SIG', 'Top Layer']; 3.888 mm |
| G7 USB5V0 north | min pad gaps [[0.1175, 'X1-2'], [0.1193, 'X1-2'], [0.124, 'X1-3']], MH1 gap 0.4277 |
| G8 USB | ok True; result {"P_mm": 14.7263, "N_mm": 14.7263, "mismatch_mm": 0.0, "layers": ["Top Layer"], "widths": [0.15], "vias": 0, "segments": [12, 24], "coupled_mm_tol0.005": 11.691, "coupled_mm_tol0.010": 12.092, "coupled_mm_tol0.030": 12.929, "min_gap_mm": 0.15}; base_cur P/N 12.1863/12.1863 coupled(0.01) 9.552 |
| G9 power | {"VU": {"new_tracks": 7, "new_widths": {"0.4": 5, "0.3": 1, "0.35": 1}, "new_min_w": 0.3, "new_vias": [], "new_mm": 9.926, "result_outer_min_w": 0.2}, "USB5V0": {"new_tracks": 5, "new_widths": {"0.2": 5}, "new_min_w": 0.2, "new_vias": [], "new_mm": 2.993, "result_outer_min_w": 0.2}, "VBATT": {"new_tracks": 1, "new_widths": {"0.4": 1}, "new_min_w": 0.4, "new_vias": [], "new_mm": 2.719, "result_outer_min_w": 0.2}} |
| G11 body gate | {"cli_rc": 1, "cli_tail": ["body_check: 15 pair findings (gap < 0.10 mm or max-tolerance overlap)"], "FAIL_overlaps(<0)": [], "warn_lt_0.10_result": 15, "warn_lt_0.10_base_cur(released)": 15, "min_gap_result": 0.0} |

counts: {"remove_tracks": 151, "remove_vias": 38, "add_tracks": 143, "add_vias": 72, "add_track_mm": 178.19, "remove_track_mm": 146.66, "add_track_mm_excl_readded": 178.19, "vias_added_by_type": {"buried L3-L4": 19, "laser L2-L3": 14, "laser L4-L5": 10, "laser L5-Bottom": 10, "laser Top-L2": 17, "through": 2}, "vias_removed_by_type": {"buried L3-L4": 3, "laser L2-L3": 10, "laser L4-L5": 4, "laser L5-Bottom": 4, "laser Top-L2": 13, "through": 4}, "net_via_change_by_type": {"buried L3-L4": 16, "laser L2-L3": 4, "laser L4-L5": 6, "laser L5-Bottom": 6, "laser Top-L2": 4, "through": -2}, "added_tracks_by_layer": {"Top Layer": 41, "L4-SIG": 34, "Bottom Layer": 13, "L3-SIG": 55}, "removed_tracks_by_layer": {"Bottom Layer": 35, "Top Layer": 53, "L3-SIG": 46, "L4-SIG": 17}, "added_mm_by_layer": {"Bottom Layer": 18.05, "L3-SIG": 51.31, "L4-SIG": 45.4, "Top Layer": 63.43}, "removed_mm_by_layer": {"Bottom Layer": 40.55, "L3-SIG": 35.99, "L4-SIG": 25.67, "Top Layer": 44.45}, "added_by_net": {"CHAN19": 11, "N$BTN": 5, "CHAN13": 9, "USB_D_P": 3, "USB_D_N": 3, "VU": 7, "UART_FT_RTS#": 17, "FPGA-TCK": 3, "LED0_R": 3, "CHAN23": 9, "GND": 20, "D3": 5, "CHAN10": 5, "CHAN12": 34, "TDI": 33, "CHAN25": 12, "CHAN20": 5, "CHAN7": 7, "FT-RXTX-LED": 10, "LED2": 6, "NetLD6_A": 1, "USB5V0": 5, "VBATT": 1, "VCC3V3": 1}, "removed_by_net": {"N$BTN": 4, "LED2": 23, "FPGA-TCK": 1, "CHAN12": 12, "VCC3V3": 3, "FT-RXTX-LED": 7, "VU": 16, "VBATT": 1, "USB_D_P": 2, "USB_D_N": 2, "USB5V0": 3, "CHAN19": 1, "CHAN10": 6, "TDI": 8, "GND": 13, "CHAN7": 1, "CHAN25": 19, "CHAN13": 15, "CHAN23": 13, "UART_FT_RTS#": 34, "LED0_R": 1, "CHAN20": 1, "D3": 3}, "lasers_0.30/0.15_added": 51, "lasers_0.30/0.15_removed": 31, "result": {"tracks": 5683, "vias": 2093, "through": 325}, "base_cur": {"tracks": 5691, "vias": 2059, "through": 327}}

net lengths (track mm, base_cur -> result, vias): 

| net | base_cur mm | result mm | delta | vias cur | vias result |
|---|---|---|---|---|---|
| CHAN10 | 44.562 | 44.332 | -0.230 | 8 | 8 |
| CHAN12 | 56.528 | 56.940 | +0.412 | 15 | 25 |
| CHAN13 | 52.979 | 53.357 | +0.378 | 6 | 4 |
| CHAN19 | 98.316 | 99.754 | +1.438 | 30 | 32 |
| CHAN20 | 17.417 | 27.310 | +9.893 | 4 | 5 |
| CHAN23 | 45.421 | 42.173 | -3.249 | 18 | 14 |
| CHAN25 | 45.022 | 43.135 | -1.887 | 13 | 10 |
| CHAN7 | 19.896 | 31.087 | +11.190 | 11 | 13 |
| D3 | 19.116 | 18.655 | -0.461 | 2 | 4 |
| FPGA-TCK | 95.972 | 96.181 | +0.209 | 21 | 21 |
| FT-RXTX-LED | 2.875 | 3.888 | +1.013 | 0 | 4 |
| GND | 191.112 | 190.307 | -0.805 | 225 | 234 |
| LED0_R | 82.280 | 82.489 | +0.209 | 34 | 34 |
| LED2 | 40.648 | 34.520 | -6.128 | 19 | 21 |
| N$BTN | 26.295 | 26.379 | +0.083 | 11 | 11 |
| NetLD6_A | 0.600 | 0.850 | +0.250 | 0 | 0 |
| TDI | 58.491 | 69.081 | +10.590 | 12 | 22 |
| UART_FT_RTS# | 33.402 | 33.070 | -0.332 | 14 | 16 |
| USB5V0 | 66.174 | 68.733 | +2.558 | 12 | 12 |
| USB_D_N | 12.186 | 14.726 | +2.540 | 0 | 0 |
| USB_D_P | 12.186 | 14.726 | +2.540 | 0 | 0 |
| VBATT | 32.796 | 34.744 | +1.948 | 5 | 5 |
| VCC3V3 | 121.363 | 120.915 | -0.448 | 126 | 125 |
| VU | 96.697 | 96.515 | -0.183 | 28 | 28 |
