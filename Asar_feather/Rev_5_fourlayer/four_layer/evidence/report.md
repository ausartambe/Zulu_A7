# Asar Rev 4 on four layers: industry evidence and fabrication cost

Date: 2026-12-25. Scope: what AMD/Xilinx, Lattice and real boards say about a 0.5 mm FPGA BGA plus DRAM on four
layers, what PCBWay can build, and what each stack would cost for 4 boards of 50.8 x 22.86 mm. No board file was
changed and no quote form was submitted.

## Verdict

Industry practice supports four layers for the **FPGA breakout alone**, with microvias or 0.10 mm through vias.
It does **not** show four layers working for a board as dense as Asar (CPG236 with 97 % of its I/O used, an x16
SDRAM, an FT2232H, a PMIC and microSD in 1161 mm2, with parts on both sides). The one real board found with the same
outline, a 0.5 mm FPGA and DRAM (OrangeCrab) uses **six** layers. Per stack:

- **A4 (Top / GND / VCC3V3 / Bottom, 1+2+1 HDI).** This is the textbook four-layer stack. Lattice routes a 0.5 mm,
  10 x 10 mm, 285-ball ECP5 on exactly this stack. Xilinx's Equation 2-1, using Asar's measured 103 signal balls,
  gives 2 signal layers. But Xilinx's own table gives **3** signal layers for a fully used CPG236, and that counts the
  FPGA alone. A4 has 2 signal layers, leaving no room for the SDRAM bus or power routing. Whether it fits is for the
  router to decide; the evidence leans against it. Of the three stacks it is electrically the cleanest: each outer
  layer sits 0.07 mm from a plane.
- **C4 (Top / GND / SIG / Bottom, 1+2+1 HDI).** Its 3 signal layers match Xilinx's estimate, but the physics is
  worse than the count suggests. In a 1+2+1 build, L3 sits about 0.07 mm from Bottom and 1.0-1.4 mm (the core) from
  the GND plane. L3 traces are therefore referenced and coupled mostly to Bottom copper: broadside crosstalk with
  Bottom traces, and high, poorly controlled impedance wherever Bottom is not GND. VCC3V3 loses its plane, so the
  28 VCCO balls and the SDRAM run on routed copper.
- **Non-HDI 4L (through vias only).** AMD says plainly that at 0.5 mm, traces between vias are "not practical or even
  possible"; it recommends microvias under the pads to reach both inner signal layers and power planes (UG1099
  ch. 5-6). Lattice gets a through-via 0.5 mm breakout on 4L only with **0.10 mm (4 mil) drills**. PCBWay's smallest
  mechanical via is 0.15/0.30, too large to place between balls under its own isolation rules. JLCPCB offers
  0.10/0.20 only on boards up to 1.0 mm thick. Not recommended at PCBWay.

**Cost.** Removing two layers is worth about 15-20 % of the bare-board price, per Xilinx's cost adders and PCBWay's
calculator structure. That is roughly **85-205 USD on a 4-board lot** (about 675 to about 470-590 USD), and assembly
does not change. The 3/3 mil line class and via-in-pad keep every variant in PCBWay's advanced price class, because
the 0.5 mm pitch sets the line class, not the layer count. A plain 4L saves perhaps another 100 USD at PCBWay, if it
can be routed at all. A 4L board is a new layout plus at least one new prototype lot (about 540 USD bare plus
assembly). At these quantities the saving takes 3-6 future lots to repay. **Recommendation:** don't re-lay out Asar
on 4L to save money. Use 4L only if the router closes A4 with margin and the board must be redesigned anyway.

## 1. What AMD/Xilinx say about CPG236 (0.5 mm)

| Document (version found) | Section | Guidance, in my own words |
|---|---|---|
| UG1099 *Recommended Design Rules and Strategies for BGA Devices* v1.0, 2016-03-01 | Ch. 2, Table 2-1 | A 236-ball 0.5 mm package fits only one trace per channel, and routing all I/O needs about **3 signal layers**. The 196-ball 0.5 mm part needs 2. |
| same | Ch. 2, Eq. 2-1 | Layers = signals / (channels x routes per channel). A 19 x 19 grid has (19-1) x 4 = 72 channels. With Asar's 103 signal balls (u1_rings.py): 103/72 = 1.43, so 2 layers for the breakout. This counts the FPGA breakout only. |
| same | Ch. 2, "Fabrication Technologies" | Cost adders: blind +20-40 %, buried +25-60 %, microvia +30 %, via-in-pad +30 %, two extra layers +20 %. Adding layers can be cheaper than adding a via technology. |
| same | Ch. 5, Fig. 5-2 | Land 0.27 mm, mask opening 0.30 mm, microvia 0.10 hole / 0.25 land, 0.35 mm from the ball centre, 0.13 mm neck. |
| same | Ch. 5, "Trace Widths" and Fig. 5-4 | Only one trace fits between balls: 0.07 mm trace with 0.07 mm gaps (about 2.8 mil). A "standard" process (3.5/3.5 mil) does not fit it, so the 0.5 mm pitch forces the fine-line class at **any** layer count. |
| same | Ch. 5, "Trace Routing Between Vias" | Routing between vias at 0.5 mm is not practical, even with advanced processes. Recommends microvias under the pads to reach a lower layer. |
| same | Ch. 5, Figs. 5-5 / 5-6 | The CPG236 sample breakout uses Top plus **one inner signal layer** reached by microvias ("advanced PCB process"). Rings 1-2 escape on Top; the ring-3 microvias escape on layer 2. Note: in that sample layer 2 is a signal layer, whereas A4/C4 put GND on L2. |
| same | Ch. 6 | Standard vias cannot fit between 0.5 mm balls, so power balls should also reach the planes with **microvias under the pads**. |
| WP484 *DDR2/DDR3 Low-Cost PCB Design Guidelines for Artix-7 and Spartan-7* v1.0, 2016-09-27 | Table 1 | Same estimate: CPG236 needs 3 signal layers, with one trace per channel. |
| same | "Layer Count Estimation and Cost Trade-Offs" | Via-in-pad +10-15 %, microvia about +15 % per via type, two extra layers +15-20 %. Advanced vias are "not mandatory" for a DDR3 design in general (not said for 0.5 mm pitch). |
| UG483 *7 Series FPGAs PCB Design Guide* v1.13, 2017-08-18 | Ch. 1 "Vias" / "Lands" | Microvias reach only one or two layers but can be stacked. Only microvia technology puts a via inside a land. Lands and BGA rules: see UG475, Appendix "Recommended PCB Design Rules for BGA Packages". |
| same | Ch. 2 "PCB Stackup and Layer Order" | Put high-transient supplies near the FPGA side. Give every VCC plane an adjacent GND plane. Never share capacitor vias. |
| UG475 *7 Series Packaging and Pinout* v1.20, 2024-03-13 | Appendix A (BGA PCB rules) | **Not read.** Every copy is over the fetch tool's 10 MB limit and the AMD viewer needs a browser script. Its CPG236 land values are not quoted here. |

**Why rings 4-6 are empty.** Measured with `Rev_5/four_layer/u1_rings.py`: a 19 x 19 grid with 238 balls. Rings 1-3
hold 103 signal, 16 power and 46 GND balls. Rings 4-6 are 120 empty sites. Rings 7-9 hold 24 power and 22 GND
balls. I found no AMD sentence giving the reason. The industry reason is that fine-pitch packages leave rows empty
to make room for escape routing and vias, and so allow cheaper board rules (Bayasen et al., 34th ASEMEP symposium,
§3.1.1-3.1.2). The geometry agrees. Signals need at most three rows to escape (rings 1-2 on Top, ring 3 one layer down).
The 1.5 mm moat is the only place inside the package where a via larger than a microvia fits. It also keeps the
plane copper under the power core whole. A KiCad forum reply says the same thing (open centre, at most three rows,
fewer layers).

## 2. Real boards with a 0.5 mm FPGA BGA

| Board | FPGA / package | Layers | Source for layers | DRAM / RAM | USB bridge | Size vs Asar (50.8 x 22.86 = 1161 mm2) |
|---|---|---|---|---|---|---|
| Digilent Cmod A7-35T (Rev B/C) | XC7A35T-1CPG236C | **unknown** | Digilent keeps the PCB files private; its forum and reference pages block automated reads (Cloudflare check, not bypassed). | 512 KB async SRAM, IS61WV5128BLL-10BLI, 36-ball 6 x 8 mm mini-BGA | FT2232HQ | 17.78 x 69.85 mm = 1242 mm2 (0.7 x 2.75 in, Cmod A7 manual rev. 2018-04-03). The closest match in area and part mix; it also has an LTC3569 triple buck. |
| Digilent Basys 3 | XC7A35T-1CPG236C | **unknown** | Digilent forum: the PCB files are not public. | none (32 Mbit QSPI only) | FT2232HQ | Large trainer board, many times Asar's area (size not verified). |
| OrangeCrab r0.2.1 (open source) | Lattice ECP5 25F/85F, csfBGA285, 0.5 mm, 10 x 10 mm | **6** (F, In1-In4, B) | Its KiCad PCB file, layers section. Every via sampled was a **through via, 0.15 mm drill, 0.28-0.30 mm pad**, with microvias switched off and 0.0889/0.0889 mm rules. | DDR3L x16 (128 or 512 MB) | none (USB to FPGA) | **22.86 x 50.8 mm: the same Feather outline** |
| Lattice reference layout (FPGA-TN-02024 v5.7, 2026-09, §4.4.4) | ECP5 csfBGA285, 0.5 mm | **4** (Primary / GND / Power / Secondary) | TN-02024 §4.4.4 | none: a breakout example | none | FPGA area only. Maximum I/O, 4 mil traces, **4 mil (0.10 mm) via drills**, no blind or buried vias, 0402 decoupling on the secondary side. |
| Lattice 132-ball csBGA, 0.5 mm, partly populated (TN-02024 §4.10.14/15) | 8 x 8 mm | 4 or 6 | TN-02024 Tables 4.17/4.18 | none | none | 6L: 4/4 mil rules with 0.152/0.305 vias. **4L needs 3/3 mil and 0.127/0.254 vias.** Fewer layers means finer rules. |
| CPArti (open source) | XC7A50T **FTG256, 1.0 mm** | 4 (JLC04161H-7628) | GitHub README | IS61WV25616 async SRAM | FT232H | Not CPG236. It shows hobby 4L Artix boards picking a 1.0 mm package. |

What it means: no published four-layer CPG236 board with DRAM turned up. The four-layer 0.5 mm examples are breakout
demonstrations: Lattice's, using a 0.10 mm drill on a thin board, and AMD's sample, using microvias. The
same-outline product with DRAM went to six layers. A 2015 EEVblog thread is anecdote, not proof: it calls 4L the
minimum for high-speed CPG236 work, and its 0.5 mm discussion says dog-bones with 18/8 mil vias will not work, so
via-in-pad or microvias are needed. The two Digilent layer counts stay unknown. I did not guess them.

## 3. PCBWay capability

| Item | PCBWay figure | Source |
|---|---|---|
| HDI builds | 1+N+1 is the **normal** tier; 2+N+2 (Rev 4's build) is **high difficulty**; stacked and staggered both offered. PCBWay has built 4-layer HDI (product pages: 1 laser, 1 lamination). | capabilities.html (advanced table), hdi-pcb.html, HDI_4layer_02/07 pages |
| Laser drill | 4 mil (0.10) standard, 3 mil on evaluation, 8 mil max (dielectric at most 0.15 mm). For Asar PCBWay wrote that the laser aspect ratio is at most **0.8:1** (dielectric/hole), so a 0.10 laser needs at most 0.08 mm of prepreg (1080 pressed to about 0.071 qualifies). Laser tools 0.10/0.127/0.15. | hdi-pcb.html; PCBWay EQ reply 2026-11-30 (project memory) |
| Buried via | 0.15 / 0.27 accepted on Rev 4 through the 1.065 mm core (aspect ratio about 7.1:1). In a 1.6 mm 1+2+1 build the core is about 1.4 mm, so 0.15 mm would be about 9.3:1, above "normal" (at most 8) and "medium" for drills under 0.20. **Use a 1.2 mm finished board** (core about 1.0, 6.7:1) or a 0.20 mm buried drill. | Rev_4 fab notes (package_fabrication_release.py); capabilities.html |
| Stacked laser on buried / via-in-pad | Copper-filled lasers (holes up to 0.2 mm) and resin plug plus electroplated cap. The order form's "via in pad" box means resin plus cap; copper-filled lasers are a separate box. Resin plugging of chosen through vias was quoted at about **70 USD per order**. | hdi_fab_facts.md (2026-09-29); pcbway-order-form and EQ 2026-11-16 (project memory) |
| Lines | HDI page 0.065/0.065 mm. The advanced table lists 4/4 mil (18 um, medium); 3/3 mil is a "sample" option and was accepted on Rev 4. | hdi-pcb.html, capabilities.html |
| Standard 4L mechanical via | CNC drill 0.15-6.0 mm. Standard ring 0.15 mm (6 mil); advanced via ring 5/4 mil (0.5 oz, normal/medium). PCBWay's practical smallest via is 0.15/0.30. 0.20 mm drill up to 1.6 mm thick; aspect ratio 8 normal, 10 medium. **4L inner hole-to-copper isolation at least 7 mil.** | capabilities.html; EQ 2026-11-16 |
| 4L minimum thickness | 0.60 mm normal, 0.40 mm medium. | capabilities.html |

**Why non-HDI 4L fails at PCBWay (geometry, computed):** an interstitial via sits 0.354 mm from four 0.25 mm lands.
At 0.15/0.30 it leaves 0.079 mm (3.1 mil) of copper gap and 0.154 mm (6.1 mil) from hole to land. The 6.1 mil is
below PCBWay's 7 mil 4L inner isolation, and no trace can pass. At Lattice's 0.10/0.20 the gap is 0.129 mm, which
is why Lattice can do it on 4L. Through via-in-pad on ring-2/3 GND or VCCO balls (62 of them in rings 1-3) blocks
the escape channels on **every** layer. A laser only blocks Top to L2.

## 4. Price for 4 boards, 50.8 x 22.86 mm (bare boards; assembly is separate and the same for all)

Measured anchors:
- Asar Rev 4, PCBWay, 6L 2+N+2 HDI, copper-filled via-in-pad, 4 boards: **about 675 USD** (PCBWay's quote as
  given in the task context; still subject to their review).
- PCBWay live calculators on 2026-09-29, Zulu A7 board 69.85 x 25.4 mm, 6L 1.6 mm ENIG, qty 5
  (`Zulu_Altium_VS_Code/docs/hdi_fab_facts.md`):

  | case | qty 5 |
  |---|---|
  | all-through, 4/4 mil | 179.90 |
  | all-through, 3/3 mil, 0.2 mm hole, impedance | 433.92 |
  | HDI (1+N+1 only), 3/3 mil, 0.2 mm hole, impedance | 495.01 |
  | through-hole, 3/3 mil, 0.15 mm hole, ENIG 2u" (advanced form) | 365.15 |
  | through-hole + via-in-pad (advanced form) | 490.76 |
  | HDI (advanced form) | 510.36 |
  | HDI + via-in-pad, with or without copper fill (advanced form) | 680.76 |

  On PCBWay's prices, the steps that cost money are 4 to 3 mil (x2.4) and via-in-pad (+125 to +170 USD). HDI adds
  only 60-75 USD over through vias at the same line class. The Rev 4 2-step build (675 for 4) costs about the same
  as the Zulu 1+N+1 + via-in-pad (681 for 5), so PCBWay's 2-step premium is small. At these sizes the price is
  fixed per lot, not per area.
- JLCPCB, same Zulu board, 2026-09-29, qty 5: standard 6L 186.13, HDI 1-step 208.96, 2-step 309.34. The HDI
  structure fee is 66.92 (1-step) against 167.30 (2-step).

| Build | Estimate, 4 boards | Saving vs (a) | Method | Confidence |
|---|---|---|---|---|
| (a) 6L 2+N+2 HDI (Rev 4) | **about 675 USD** | n/a | PCBWay quote | High; final price after EQ may move |
| (b) 4L 1+2+1 HDI, stacked laser-buried-laser, copper-filled via-in-pad, 3/3 mil | **about 470-590 USD** | about 85-205 USD (13-30 %) | (a) and the 680.76 anchor, less 15-20 % for two layers (WP484, UG1099), less 25-100 USD for one fewer lamination/laser cycle (PCBWay premium recorded as about 0-40; JLC fee difference 100) | Low-medium: no 4L HDI quote was taken. PCBWay prices 1+N+1 online, so the owner can get the real figure in minutes. |
| (c) plain 4L, 0.15-0.20 mm mechanical vias, resin-filled via-in-pad, 3/3 mil, at PCBWay | **about 400-430 USD** | about 245-275 USD | 490.76 through + via-in-pad anchor, less 15-20 % for two layers | Low. Routability at PCBWay's 0.15/0.30 via is doubtful (section 3). |
| (c') plain 4L at JLCPCB, 1.0 mm or thinner, 0.10/0.20 through vias, POFV, ENIG | not estimated; plausibly well under 200 USD | n/a | JLC charges extra for POFV on 4L (free on 6L and up) and for 0.10 vias. No 4L figure was found and the calculator was not used. | Very low. This is the only fab route found that copies Lattice's 4L method. JLC assembles standard boards; HDI assembly was unavailable in 2026-09. |

## Facts vs assumptions

Measured or cited:
- Ball map and ring counts: `u1_rings.py` on `rev4_model.json`.
- UG1099, WP484, UG483 and TN-02024: text read from the PDFs (the web fetch tool cached them in its own results
  folder, not in the project).
- OrangeCrab layers and vias: its KiCad file.
- PCBWay and JLC capability pages: read 2026-12-25.
- Prices: the PCBWay quote for (a), and the calculator values recorded on 2026-09-29.

Assumptions:
- The 15-20 % layer adder carries over from Xilinx's generic cost model to PCBWay.
- The 2-step premium is 25-100 USD per lot.
- A 1.2 mm finished thickness is acceptable for the Feather headers and micro-B.
- Digilent's layer counts remain unknown. The UG475 Appendix A land values were not read.

## Sources

- AMD UG1099 v1.0 (mirror): https://sigma.octopart.com/138898726/technical_drawing/Xilinx-XC7S6-1CPGA196C.pdf
- AMD WP484 v1.0: https://docs.amd.com/api/khub/documents/5nsKm1RuqnImVfm4JrmN2Q/content
- AMD UG483 v1.13 (mirror): https://0x04.net/~mwk/doc/xilinx/ug/ug483_7Series_PCB.pdf
- AMD UG475 page (v1.20, not read): https://docs.amd.com/v/u/en-US/ug475_7Series_Pkg_Pinout
- Lattice FPGA-TN-02024 v5.7: https://www.latticesemi.com/view_document?document_id=671
- OrangeCrab r0.2.1: https://orangecrab-fpga.github.io/orangecrab-hardware/docs/r0.2.1/ and
  https://raw.githubusercontent.com/orangecrab-fpga/orangecrab-hardware/main/hardware/orangecrab_r0.2.1/OrangeCrab.kicad_pcb
- Cmod A7 reference manual (rev. 2018-04-03): https://media.distrelec.com/Web/Downloads/_t/ds/Digilent_Cmod_A7_eng_tds.pdf
- Basys 3 reference manual (rev. 2017-03-23): https://www.physics.umd.edu/hep/drew/495/basys3_rm.pdf
- Basys 3 PCB files not public: https://forum.digilent.com/topic/351-pcb-design-files-basys-3/
- IS61WV5128BLL-10BLI package: https://www.digikey.co.uk/product-detail/en/IS61WV5128BLL-10BLI/706-1063-ND/1894614
- CPArti: https://github.com/AAWO/CPArti-FPGA-Development-Board
- KiCad forum (CPG236 open centre): https://forum.kicad.info/t/how-to-route-bga-type-ic-xc7a35t/52179
- EEVblog 0.5 mm BGA thread (2015): https://www.eevblog.com/forum/manufacture/0-5mm-pitch-bga-too-small-to-bother-with/
- ASEMEP 2026 package-miniaturization paper: https://seipi.org.ph/wp-content/uploads/2026/01/34TH-ANTS_PACKAGE-MINIATURIZATION_BAYASEN.pdf
- PCBWay: https://www.pcbway.com/capabilities.html, https://www.pcbway.com/hdi-pcb.html,
  https://www.pcbway.com/pcb-products/HDI_4layer_02.html
- JLCPCB: https://jlcpcb.com/pcb-fabrication/hdi-pcb, https://jlcpcb.com/help/article/hdi-pcb-capabilities-faq,
  https://jlcpcb.com/capabilities/pcb-capabilities, https://jlcpcb.com/news/free-via-in-pad-6-20-layer-pcbs-pofv
- Project: `Rev_4/tools/package_fabrication_release.py` (stack), `Zulu_Altium_VS_Code/docs/hdi_fab_facts.md` (2026-09-29 prices)
