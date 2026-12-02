# Thinner outer prepreg (1080) and the USB pair narrowed (2026-12-01)

## Why

PCBWay answered our follow-up questions: a laser hole must keep a dielectric depth : hole diameter ratio of 0.8:1 or
less.

- **Outer spans don't qualify:** the 0.10 mm lasers through the 0.1016 mm 3313 outer prepreg are 1.02:1, so they
  are "not feasible". 222 of Rev_2's 0.10 mm lasers are in those spans: 177 Top-L2 and 45 L5-Bottom.
- **Inner spans are fine:** 188 lasers (125 L2-L3, 63 L4-L5) pass through the 0.071 mm 1080 inner prepreg, at
  0.71:1.

If nothing changed, PCBWay would laser the outer ones at 0.127 mm. Most of them are in the FPGA's 0.25 mm ball lands,
where that leaves a 0.0615 mm ring.

The owner chose "Thinner outer prepreg": 1080 (about 0.071 mm) on L1-L2 and L5-L6 as well. Every laser span is then
0.71:1 or less, and the 0.10 / 0.25 mm geometry keeps its 0.075 mm ring. No via, land or route moves.

## Consequences

| Item | Effect |
|---|---|
| Lasers | All 1,357 lasers within PCBWay's 0.8:1; 0.10 mm stays 0.10 mm. |
| Finished thickness | About 1.55 mm instead of 1.61, inside the 1.60 +/-0.16 mm class. The 1.065 mm core is kept, so the 0.15 mm L3-L4 buried drill keeps the aspect ratio PCBWay already approved. |
| USB 2.0 pair (Top over L2) | 0.15 mm lines / 0.15 mm gap were about 89 ohm differential on 0.1016 mm. On 0.071 mm they would be about 70 ohm, below USB's 76.5 ohm limit. Narrowed to 0.10 mm on the same centrelines, which makes the gap 0.20 mm and the pair about 91-94 ohm, about 90 under solder mask. |
| SDRAM (L3/L4) | Unchanged. The lines sit between L2/L5 and the core; the inner prepreg and the core did not change, and the SDRAM lines carry at most 0.5 mm of outer-layer copper. The docs/sdram_si.md results stand. |
| Decoupling | A small gain: L2 GND is about 0.03 mm closer to the Top parts, so the via and loop inductance to the plane drops. |

## Impedance estimate

Edge-coupled microstrip, IPC-2141:

- Z0 = 87 / sqrt(Er + 1.41) x ln(5.98 h / (0.8 w + t))
- Zdiff = 2 Z0 (1 - 0.48 exp(-0.96 s / h))
- t = 0.036 mm and Er = 4.1-4.32.

The formula was calibrated on PCBWay's own calculation for the first Zulu A7 order. That order's file gives
w 5.78 mil, s 6.032 mil and h 4 mil (Er 4.32, coated); PCBWay computed 90.15 ohm and the formula gives 90.5 ohm
uncoated.

| Geometry | h 0.1016 mm | h 0.071 mm |
|---|---|---|
| w 0.15 / s 0.15 (before) | 89 ohm | 70 ohm |
| w 0.10 / s 0.20 (now) | 114 ohm | 91-94 ohm |

The pair is about 8 mm long (USB_D_P 7.71 mm, USB_D_N 7.99 mm, no vias). That is electrically short at 480 Mb/s, so
no impedance control or test coupon is ordered; the notes ask PCBWay not to adjust it.

## Board changes (Altium, 2026-12-01)

The board started at f1e83dd5, after the NPTH fix. Backup: `backups/asar_feather_before_outer_prepreg.PcbDoc`.

1. **USB width:** `tools/AsarUsbNarrow.pas` changed exactly the 14 Top tracks of USB_D_P / USB_D_N from 0.15 to
   0.10 mm. It refuses unless it finds exactly those 14 tracks at 0.15 mm.
2. **Layer Stack Manager:** the board's stack was still the old JLCPCB one (all prepregs 0.112 mm, core 0.93 mm,
   1 oz inner copper). It is now the PCBWay build:

   | Layer | Thickness (mm) |
   |---|---|
   | L1-L2 prepreg | 0.071 |
   | L2-L3 prepreg | 0.0714 |
   | Core | 1.065 |
   | L4-L5 prepreg | 0.0711 |
   | L5-L6 prepreg | 0.071 |
   | L2 / L3 / L4 / L5 copper | 0.018 / 0.015 / 0.015 / 0.018 |

   The outer copper (0.035 mm) and the Dk values were left as they were. "Save to PCB" wrote all three stack copies
   in Board6 (V9_STACK, V9_CACHE and the legacy LAYERn keys).
3. **Saved** at 17:23:25: MD5 **9909beed237b728ac3dc660937cf36c7**.
4. **Checked from the saved file:**
   - Copper: the only changed tracks are the 14 USB ones; widths 0.15 -> 0.10, centrelines identical. All 1,781 vias
     and 880 pads are identical.
   - **DRC** 17:24:06: 36 rules, 0 violations, Component Clearance included.
5. **First Rev_2 exports:** Gerbers 17:25:47, NC drill 17:26:32. The drill is split into plated and non-plated
   files, with G85 slots.
   - `tools/fab_facts.py`: every drill file matches the board, 0 missing and 0 extra.
   - USB width reads 0.10 mm.
   - 109 through vias, none in an SMD pad.

## Release text (`tools/package_fabrication_release.py`, `tools/generate_pcbway_assembly.py`)

- STACK: 1080 on L1-L2 and L5-L6, "was 3313, 0.1016 mm"; the core is kept, and PCBWay is asked for the pressed
  thickness.
- Q2: records PCBWay's 0.8:1 answer and the 1080 outer prepreg, and asks them not to substitute 3313.
- Finished thickness: about 1.55 mm, 1.60 mm class.
- Controlled impedance: the USB pair at 0.10 mm / 0.20 mm gap, about 90 ohm on 1080; not adjusted, no impedance
  control.
- The assembly notes say the same in their HDI summary.

The Rev_2 release package is still not built. Its packager still pins the 2026-11-28 Rev_1 board (6169774b), so it
must be retargeted to 9909beed when the release is built.
