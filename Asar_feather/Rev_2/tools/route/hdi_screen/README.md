# hdi_screen: through-via conversion screen (2026-12-09)

Read-only study scripts for `docs/hdi_optimization_study.md`. Nothing here writes to a board. Run from `Asar_feather/Rev_2`
with `python -B` (no .pyc). The scripts take every path as an argument.

| File | What it is |
|---|---|
| `screen.py` | The screen: Zulu's method with Asar's rules. Imports `tools/fab_facts.py` for read_board() and its geometry helpers; never calls its main(). |
| `rev2_screen.txt` / `.json`, `rev1_screen.txt` / `.json` | Main results, Rev 2 (board MD5 e9c20db0) and Rev 1 (296763a9). |
| `rev?_relaxed.txt`, `rev?_h2h025.txt`, `rev?_sdram_track.txt` | Variants: `--relaxed`, `--h2h-diff 0.25`, `--sdram track`. |
| `check/` | Independent re-screen with its own reader (`myread.py`, `myscreen.py`), order-independent spacing (`spacing.py`), census, Rules6 dump. `check/rev2_check.txt` compares it with `rev2_screen.json`; `check/rev2_q5.txt` (PCBWay Q5 hole limits) and `check/rev2_ko005.txt` (X3 keep-out 0.05 mm grow) are the two extra variants. |
| `zulu_method/` | `rule_fit.py` rebuilds the lost Zulu screen; `rule_fit_track.txt` shows it reproduces `through_conversion_plan.json` exactly. `recon.py`, `variants.py` are the reconstruction and sensitivity scripts. |
| `value/` | `buried_sites.py` (laser-on-buried sites) and `u1_extra.py` (U1-box counts) used in the value section; outputs `value/buried_sites.txt`, `value/u1_extra.txt`. |

```
python -B tools/route/hdi_screen/screen.py Asar_feather.PrjPcb/asar_feather.PcbDoc tools tools/route/hdi_screen/rev2_screen.json > tools/route/hdi_screen/rev2_screen.txt
python -B tools/route/hdi_screen/screen.py ../Rev_1/Asar_feather.PrjPcb/asar_feather.PcbDoc tools tools/route/hdi_screen/rev1_screen.json > tools/route/hdi_screen/rev1_screen.txt
python -B tools/route/hdi_screen/check/myscreen.py Asar_feather.PrjPcb/asar_feather.PcbDoc tools/route/hdi_screen/rev2_screen.json <scratch>/check.json > tools/route/hdi_screen/check/rev2_check.txt
python -B tools/route/hdi_screen/check/myscreen.py Asar_feather.PrjPcb/asar_feather.PcbDoc tools/route/hdi_screen/rev2_screen.json <scratch>/q5.json --h2h-blind 0.2032 --h2h-mech-diff 0.25 --h2h-mech-same 0.20 > tools/route/hdi_screen/check/rev2_q5.txt
python -B tools/route/hdi_screen/check/myscreen.py Asar_feather.PrjPcb/asar_feather.PcbDoc tools/route/hdi_screen/rev2_screen.json <scratch>/ko.json --ko 0.05 > tools/route/hdi_screen/check/rev2_ko005.txt
python -B tools/route/hdi_screen/check/spacing.py Asar_feather.PrjPcb/asar_feather.PcbDoc 0.24
python -B tools/route/hdi_screen/value/buried_sites.py Asar_feather.PrjPcb/asar_feather.PcbDoc tools/fab_facts.json tools > tools/route/hdi_screen/value/buried_sites.txt
python -B tools/route/hdi_screen/value/u1_extra.py Asar_feather.PrjPcb/asar_feather.PcbDoc tools/fab_facts.json tools > tools/route/hdi_screen/value/u1_extra.txt
python -B tools/route/hdi_screen/zulu_method/rule_fit.py ../../Zulu_Altium_VS_Code_HDI_Optimized/tools track
```

Rev 1 is read with Rev 2's `fab_facts.py`; its read_board() is byte-identical to Rev 1's.
