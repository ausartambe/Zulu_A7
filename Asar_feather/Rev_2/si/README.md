# Asar Feather Rev_1: SDRAM DQ signal integrity (2026-11-28)

Analysis only. Nothing here touches the PcbDoc, the schematics or the library. The write-up is `../docs/sdram_si.md`.

The two vendor models in `ibis/` are not in the repository. The root `README.md` says where to get them.

| Path | What it is |
|---|---|
| `board/asar_feather_6169774b.PcbDoc` | Snapshot of the PcbDoc that was analysed (md5 `6169774b4ead5c026696c608dab7d9af`). |
| `board/model.json` | `tools/route_model.py` (KiCad 10 python) run on that snapshot (`ASAR_PCB`/`ASAR_MODEL`): 848 pads, 4913 tracks, 1794 vias, planes L2 GND / L5 VCC3V3. |
| `ibis/zulu_a7_no_pmod_u1.ibs` | U1 IBIS: Vivado `write_ibis` for XC7A35T-2CPG236 (copied from `Zulu_A7_no_pmod/Rev_2/si/vivado/`). It uses the same DQ settings as Asar: LVCMOS33, DRIVE 8, SLOW, so the model is `LVCMOS33_S_8_HR`. The ball package R/L/C comes from its `[Define Package Model] xc7a35t_cpg236`, which covers every ball. |
| `ibis/Alliance-Memory_AS4C32M16SB-7TCN_Ibis.ibs` | U3 buffer models (TSOP-II -7TCN; there is no -7BIN IBIS). The package is replaced in `spice/asar_sim.py`. |
| `spice/bus_sim.py`, `ibis2spice.py`, `fieldsolve.py`, `ngs.py`, `ds181_check.py` | Unchanged copies of the no-PMOD Rev_2 engine (`Zulu_A7_no_pmod/Rev_2/si/spice/`). |
| `spice/control_nopmod.py` | Control: on the no-PMOD board this copied engine reproduces `Zulu_A7_no_pmod/Rev_2/si/series_r/r0_pernet.json` exactly (D0 max, D1 typ, D3 typ, D10 max: Vmin and Table 4 budget at the die and the ball match to 4 digits). |
| `spice/asar_sim.py` | Asar cases: read and write, typ and max corners, package sweep, PcbDoc-stack constants. Output: `results/results_all.json` (352 cases, 0 errors). |
| `spice/asar_series.py` | Series-R study: 15, 22 and 33 ohm at the U3 ball, plus 22 ohm at the U1 ball. Output: `results/results_series.json` and `results/results_series_u1.json`. |
| `spice/report.py` | Builds the tables in `docs/sdram_si.md`. |
| `spice/site_scan.py` | First screen for 0201 sites (`results/site_scan.json`). |
| `spice/region_map.py`, `spice/wave_plot.py` | `results/region_map.png` (U1-U3 copper per layer) and `results/read_waves.png`. |
| `wave/*.npz` | Waveforms at the nominal FBGA package and the TSOP reference, fab stack. |

Run with the user's Python 3.11 (numpy, scipy, matplotlib). ngspice is KiCad 10's `ngspice.dll`. Use one case per worker process.
