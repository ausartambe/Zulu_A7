"""release_constants.py: the one shared table of the Fab B Rev 2 release (PCBWay fabrication and assembly package).

    python -B tools/release_constants.py            # self-check: every table below against the saved PcbDoc and Rev 4's files
    python -B tools/release_constants.py --hash     # MD5 and SHA-256 of the saved PcbDoc, to paste into BOARD_MD5 / BOARD_SHA256

READ-ONLY: it writes nothing (KiCad's reader works in a temporary folder). fab_facts.py, the packager, the assembly
generator, check_export.py and fiducial_check.py import names, dates, hashes and limits from here and type none of them.
A number that can be measured is measured where it is printed; the tables here say what the measurement must give, so a
changed board stops the scripts instead of changing the text. Millimetres, origin at the lower left board corner, y up;
Bottom is given in the same coordinates, seen through the board.

BOARD HASH. The PcbDoc is pinned by MD5 and SHA-256, here and nowhere else. After the last save in Altium run --hash, paste
the two values, then run the self-check. check_board() raises ValueError on any other file, and every script calls it
first.

NOTES. note_problems(text, 'fab' | 'assembly', panel) is the last gate of both notes files: values that must appear, values
that belong to another board, the shared panel text, line counts, ASCII, and no order number, price or local path. The
panel section of both notes is panel_lines(measure_panel()), so the two texts cannot differ.

TAB WINDOWS (measured 2026-12-26 on MD5 15fb8c95). One board per panel, rails along the two long edges, mouse-bite tabs.
A tab bends and shakes the strip of board behind it, so a window counts as free if, from every point of it, each fitted
part (body at its maximum tolerance, and pads) is at least 1.5 mm away, each ceramic capacitor whose long axis runs across
that edge at least 3 mm (the crack direction), and each outer track, land or pour of a net other than GND at least 0.5 mm.
measure_panel() measures this and raises if one window fails. Result:
    south   free x 0 to 14.48 (then CHAN25 on Bottom, 0.327 mm from the edge) and x 57.91 to the corner
    north   free x 0 to 24.88 (then X1, which stands 0.72 mm past the edge) and x 36.08 to 61.18 (then X5)
    east    free y 0 to 16.75 (then X5, 0.40 mm from the edge)
    west    free only in the two corners, y 0 to 3.48 and y 22.94 up: X3 lies 0.80 mm from the edge, C78 0.39 mm, and C13 (0603)
            stands across it at 0.75 mm. A 3.5 mm corner is too short for a tab: no tab on the west edge
The windows in TAB_WINDOWS keep 2 mm from the corners, and 2.4 mm from X1 so that the slot can run round it. J1 and the
four strips of X2 are left out: they are fitted after depanelling. X2's housings are flush with the north and south edges
and lie on three of the four windows, so the rest of a tab must be sanded or milled flush; panel_lines() says so.

FAB_FACTS.JSON, FROZEN SCHEMA (tools/fab_facts.py writes it, the packager and the assembly generator read it). Do not rename
or drop a key; new keys may be added. check_facts() holds a file to it. [P] = read from the plots, everything else from the
PcbDoc; a [P] value is only valid with a real export, never with synthetic plots.
    source {pcb (file name, no folder), md5 (lower case), sha256 (upper case), size}
    layer_order ["Top Layer", "L2-GND", "L3-SIG", "L4-SIG", "L5-VCC3V3", "Bottom Layer"]
    via_total, laser_total, buried_total, through_total                     counts
    via_geometry [{span, land, hole, count}]                                span = a key of SPANS below, everywhere in the file
    stacked {L2_L5_sites, L2_L5_full_top_bottom, top_l2_on_l2_l3, l2_l3_on_buried, l4_l5_on_buried, l5_bot_on_l4_l5, hdi_sites,
             hdi_sites_on_through}
    full_columns [{x, y, net, holes {span: hole}}]                          the five-drill columns Top to Bottom
    via_in_pad [{ref, pad, pad_net, via_net, side ("Top" | "Bottom"), span ("Top-L2" | "L5-Bot"), via_x, via_y, land, hole,
                 position ("centred" | "hole in pad" | "hole on pad edge" | "land only"), pad_shape, pad_size, overlap}]
             one entry per laser via and SMD pad whose copper overlaps in plan view. via_x / via_y, land and hole are the
             audit's x, y, land and hole
    via_in_pad_summary {entries, via_sites, pads, parts, by_side, by_span, by_position}
    through_vias_in_smd_pads [{pad ("REF-PAD"), side, net, via_x, via_y}]   must be empty: through_in_pad_problem()
    through_via_lands_abutting_smd_pads [{x, y, via_net, pad, pad_net, side, land_to_pad_gap, hole_to_pad_gap}]
    drill_hits_per_tool {suffix: {tool: {size, hits}}}                      [P] suffix and tool as in DRILLS below
    drill_vs_board {suffix: {tool: {size, file, board, board_not_in_file, file_not_on_board}}}                       [P]
    plated_slots [{ref, pad, net, x, y, tool, route, length, orientation, land_top, land_inner}]
    pad_holes [{hole, ref, land, count}]
    track_min_width_routed, track_min_width_by_layer {layer: mm}            layer = "Top", "L2-GND" ... "Bottom"
    min_spacing_track_to_other_copper {gap, where, by_layer}                tracks, lands and pads only: pour gaps come from [P]
    min_hole_to_hole {gap, where, by_pair}, hole_wall_to_other_net_track {laser, buried, through_via: {gap, where}}
    different_net_projected_hole_overlaps [{a_net, a_span, a_xy, b_net, b_span, b_xy, centre_distance, hole_overlap}]
    usb_widths {layer: [mm]}, usb_track_length {net: mm}, usb_coupled_length_by_gap {"Top 0.1500": mm}, usb_vias []
    openings {GTS, GBS, GTP, GBP: count}                                                                             [P]
    mask_over_through_vias {side: {openings, through_via_lands_reached [{x, y, via_net, opening_pad, hole_margin}]}} [P]
    mask_cover_different_net {min, worst [{side, track_net, opening_pad, opening_net, cover}]}                       [P]
    copper_to_edge {layer: {west, south, east, north}}                                                               [P]
"""
import csv
import hashlib
import io
import json
import math
import os
import re
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FAB_B = os.path.dirname(ROOT)

# ---- names, date, folders ----------------------------------------------------------------------------------------------
RELEASE_DATE = "2026-12-30"   # of both packages
# This board is folder Rev_2 and prints REV 2.0. Until 2026-12-30 it was called Rev 7, in its files too. "Rev 4" in the release scripts is
# the release of 2026-12-11 in folder Rev_1_3, whose files keep the name Rev_4.
RELEASE_NAME = "Zulu A7 Fab B Rev 2"
RELEASE_PREFIX = "Zulu_A7_Fab_B_Rev_2"
OLD_NAME = "Same board and same data as the files named Rev_7 of 2026-12-30."   # for the notes: PCBWay has those files
BOARD_MARKS = {"Top": "ZULU A7", "Bottom": "REV 2.0"}
LAST_RELEASE = "release of 2026-12-11"   # board mark REV 2.7; the two boards between were never released

PROJECT = os.path.join(ROOT, "Imported zulu_a7.PrjPcb")
BASE = "zulu_a7_fab_b"
PCB = os.path.join(PROJECT, BASE + ".PcbDoc")
OUTPUTS = os.path.join(PROJECT, "Project Outputs for " + BASE)   # Altium's Gerber, drill and DRC output
DRC = os.path.join(OUTPUTS, "Design Rule Check - %s.drc" % BASE)
FACTS = os.path.join(HERE, "fab_facts.json")
FABRICATION = os.path.join(ROOT, "fabrication")
ASSEMBLY = os.path.join(ROOT, "assembly")

FAB_ZIP = "%s_PCBWay_Fabrication_%s.zip" % (RELEASE_PREFIX, RELEASE_DATE)
FAB_NOTES = RELEASE_PREFIX + "_PCBWay_FAB_NOTES.txt"
VIA_IN_PAD_CSV = RELEASE_PREFIX + "_PCBWay_VIA_IN_PAD.csv"
ASM_ZIP = "%s_PCBWay_Assembly_%s.zip" % (RELEASE_PREFIX, RELEASE_DATE)
ASM_BOM = RELEASE_PREFIX + "_PCBWay_BOM.csv"
ASM_CPL = RELEASE_PREFIX + "_PCBWay_CPL.csv"
ASM_NOTES = RELEASE_PREFIX + "_PCBWay_Assembly_Notes.txt"
ASM_TOP = RELEASE_PREFIX + "_PCBWay_Assembly_Drawing_Top.pdf"
ASM_BOTTOM = RELEASE_PREFIX + "_PCBWay_Assembly_Drawing_Bottom.pdf"
ASM_ENTRIES = (ASM_BOM, ASM_CPL, ASM_NOTES, ASM_TOP, ASM_BOTTOM)   # the assembly ZIP, in this order

# ---- the board ---------------------------------------------------------------------------------------------------------
BOARD_MD5 = "09d078eeb815895f5f555b70fc6203a3"      # Bottom label REV 2.0, 2026-12-30. After a new save paste both from --hash
BOARD_SHA256 = "A3E2DE9FE9709B2EED893E08733D972F1668ED80EE2D93B135136923ACA19CD6"
OUTLINE = (0.0, 0.0, 68.58, 25.40)   # x0, y0, x1, y1: 2.70 x 1.00 in, a closed rectangle on the .GM plot
BOARD_WIDTH, BOARD_HEIGHT = OUTLINE[2] - OUTLINE[0], OUTLINE[3] - OUTLINE[1]
LAYERS = ("Top", "L2-GND", "L3-SIG", "L4-SIG", "L5-VCC3V3", "Bottom")   # as in fab_facts.STACK

# short span name: (from, to, land, drill, count, drill file suffix, kind)
SPANS = {
    "Top-Bot": ("Top", "Bottom", 0.35, 0.20, 376, "RoundHoles.TXT", "through"),
    "L3-L4": ("L3-SIG", "L4-SIG", 0.27, 0.15, 97, "RoundHoles.TX3", "buried"),
    "Top-L2": ("Top", "L2-GND", 0.30, 0.15, 197, "RoundHoles.TX6", "laser"),
    "L2-L3": ("L2-GND", "L3-SIG", 0.30, 0.15, 136, "RoundHoles.TX7", "laser"),
    "L4-L5": ("L4-SIG", "L5-VCC3V3", 0.30, 0.15, 124, "RoundHoles.TX9", "laser"),
    "L5-Bot": ("L5-VCC3V3", "Bottom", 0.30, 0.15, 154, "RoundHoles.TX10", "laser"),
}
THROUGH_VIAS, BURIED_VIAS, LASER_VIAS = (sum(s[4] for s in SPANS.values() if s[6] == k) for k in ("through", "buried", "laser"))
VIA_TOTAL = THROUGH_VIAS + BURIED_VIAS + LASER_VIAS   # 1084 = 376 + 97 + 611; 611 is the DRR's MicroVia total

# drill file suffix: {tool: (size as the file states it, hits, what)}; every hole on the board is plated, there is no NPTH
DRILLS = {
    "RoundHoles.TXT": {"T02": (0.2000, 376, "through via"), "T04": (0.8499, 2, "X1 MH1 and MH2"),
                       "T05": (1.0160, 58, "J1 (12), X2 (40), JP3 (3), JP4 (3)")},
    "RoundHoles.TX3": {"T01": (0.1500, 97, "buried via L3-L4")},
    "RoundHoles.TX6": {"T01": (0.1500, 197, "laser via Top-L2")},
    "RoundHoles.TX7": {"T01": (0.1500, 136, "laser via L2-L3")},
    "RoundHoles.TX9": {"T01": (0.1500, 124, "laser via L4-L5")},
    "RoundHoles.TX10": {"T01": (0.1500, 154, "laser via L5-Bottom")},
    "SlotHoles.TXT": {"T03": (0.6000, 2, "X1 MS1 and MS2, G85 slots 0.60 x 1.30")},
}
DRR_THROUGH_FILE_TOTAL = 438   # 376 + 2 + 58 + the 2 slots, as the DRR adds them up
SLOTS = {"MS1": (26.9799, 23.6085, 24.3085), "MS2": (33.9801, 23.6085, 24.3085)}   # X1: x, y from, y to of the 0.60 mm tool
SLOT_SIZE = (0.60, 1.30)   # finished

# openings on the mask and paste plots, one flash each: every outer pad with an opening; vias have none. GTP = the 447 Top pads
# with paste + the nine windows of U2's exposed pad (nine fills on the paste layer, the pad itself prints none). FD1 to FD6: no paste
OPENINGS = {"GTS": 513, "GBS": 471, "GTP": 456, "GBP": 406}

# smallest distance from copper to the board edge: west, south, east, north. Not in the design rules, so it is checked here
COPPER_TO_EDGE = {
    "Top": (0.400, 0.300, 0.400, 0.400),          # GND fill; south X4-MP1 and MP2 (tracks 0.327); east and north also X5's tabs
    "L2-GND": (0.250, 0.250, 0.250, 0.250),       # the plane
    "L3-SIG": (0.508, 0.327, 0.525, 0.508),       # X2 pads; south track CHAN21; east GND vias
    "L4-SIG": (0.508, 0.327, 0.525, 0.508),       # X2 pads; south track ANALOG-IO0; east GND vias
    "L5-VCC3V3": (0.250, 0.250, 0.250, 0.250),    # the plane
    "Bottom": (0.390, 0.327, 0.400, 0.400),       # west C78; south track CHAN25; GND fill
}
EDGES = ("west", "south", "east", "north")
EDGE_TOL = 0.005

FIDUCIALS = {   # side, x, y: free pad 1.0 mm, mask opening 2.0 mm, no paste, no hole, no net
    "FD1": ("Top", 17.20, 7.65), "FD2": ("Top", 62.10, 1.50), "FD3": ("Top", 37.55, 22.30),
    "FD4": ("Bottom", 2.05, 3.20), "FD5": ("Bottom", 62.15, 1.50), "FD6": ("Bottom", 66.40, 23.00)}
FIDUCIAL_DOT, FIDUCIAL_MASK, FIDUCIAL_GAP = 1.0, 2.0, 0.55   # dot, mask opening, copper pull-back around the dot

# ---- the agreed stack --------------------------------------------------------------------------------------------------
# kind, name, thickness mm, material, Dk (dielectrics). The same values stand in the PcbDoc's layer stack
STACK = (
    ("copper", "Top", 0.035, "1/3 oz foil plated to 1 oz", None),
    ("prepreg", "L1-L2", 0.1015, "3313", 4.32),
    ("copper", "L2-GND", 0.018, "1/3 oz foil plated to 0.5 oz", None),
    ("prepreg", "L2-L3", 0.0713, "1080", 4.21),
    ("copper", "L3-SIG", 0.015, "0.5 oz, core copper", None),
    ("core", "L3-L4", 1.065, "core", 4.60),
    ("copper", "L4-SIG", 0.015, "0.5 oz, core copper", None),
    ("prepreg", "L4-L5", 0.0711, "1080", 4.21),
    ("copper", "L5-VCC3V3", 0.018, "1/3 oz foil plated to 0.5 oz", None),
    ("prepreg", "L5-L6", 0.1015, "3313", 4.32),
    ("copper", "Bottom", 0.035, "1/3 oz foil plated to 1 oz", None),
)
LAMINATE = "Shengyi S1000-2M core and S1000-2MB prepreg, Tg 180"
THICKNESS, THICKNESS_TOL = 1.60, 0.16   # finished, with solder mask
FINISH, MASK_COLOUR, LEGEND_COLOUR = "ENIG", "green", "white"

# ---- process values the notes state --------------------------------------------------------------------------------------
USB_PAIR = {"nets": ("USB_D_P", "USB_D_N"), "layer": "Top", "width": 0.15, "gap": 0.15, "ohm": 90, "tol_percent": 10,
            "length": (12.329, 12.094)}   # not length matched: 0.235 mm apart; no via
LASER_DIMPLE_MAX_UM = 15
MASK_BRIDGE = 0.10               # drawn: eight at 0.100 on Bottom, 0.1035 between R131 and R132 on Top; they stay
MASK_COVER_WANTED, MASK_EXPANSION_MIN = 0.035, 0.02   # CAM may shrink an opening nearer than the first to other-net copper, never below
                                                      # the second per side
PLANE_WEB_MAY_OPEN = 0.10        # L2 and L5: thinner webs between antipads may be removed
SAME_NET_GAP_MAY_FILL = 0.10     # gaps in one net's pour below this may be filled
DRILL_SPACING_INTENDED = 0.24    # plan view, drills of different laminations: closer spots are intended
OUTLINE_TOL = 0.10
BOW_TWIST_PERCENT = 0.5          # X3 has eight contacts in a row and allows very little warp
LEGEND_MIN = (0.80, 0.15)        # text height and line; X4's 0.12 mm lines may print at 0.15
IPC_CLASS = "IPC-6012 Class 2"
# Through vias: plugged with solder-mask ink and covered on both sides (IPC-4761 type IV-b); resin (type VI) is as good. If the fab can
# only tent, the mask opening goes back to the pad edge on the via side at these vias, whose lands touch an SMD pad of the same net
TANGENT_VIAS = (("LD4_A", 3.700, 13.825, "Bottom", ("R108-2",)), ("GND", 4.750, 4.600, "Bottom", ("R102-2",)),
                ("GND", 6.775, 5.950, "Bottom", ("R114-2",)), ("VCC3V3", 58.200, 3.500, "Bottom", ("R1-3", "R1-4")),
                ("EE-CLK", 27.625, 18.425, "Top", ("U2-62",)))
ACCEPTED_THROUGH_IN_PAD = set()   # (pad 'REF-PAD', via x, via y), rounded to 0.001 mm: Fab B accepts none

# ---- panel -------------------------------------------------------------------------------------------------------------
# edge, from, to (x on south and north, y on east), a tab is required in it. See TAB WINDOWS in the docstring
TAB_WINDOWS = (("south", 2.0, 14.0, True), ("south", 61.0, 67.0, True),
               ("north", 2.0, 24.0, True), ("north", 37.0, 61.0, True), ("east", 2.0, 16.0, False))
TAB_PART, TAB_MLCC, TAB_COPPER = 1.5, 3.0, 0.5   # least distance to a part, to an MLCC across the edge, to outer copper not GND
PANEL_SLOT_MIN = 2.0
FITTED_LATER = {"J1", "X2"}      # bought and packed loose, soldered after depanelling
NOT_FITTED = {"JP3", "JP4"}

# ---- the fabrication ZIP -----------------------------------------------------------------------------------------------
GERBERS = (   # extension, what the plot is; the copper extensions are L1 to L6
    ("GTL", "L1 Top copper"), ("G1", "L2 GND plane"), ("G2", "L3 signal copper"), ("G3", "L4 signal copper"),
    ("G4", "L5 VCC3V3 plane"), ("GBL", "L6 Bottom copper"), ("GTS", "Top solder mask"), ("GBS", "Bottom solder mask"),
    ("GTO", "Top legend"), ("GBO", "Bottom legend"), ("GTP", "Top paste"), ("GBP", "Bottom paste"), ("GM", "Board outline"))
COPPER_PLOTS = dict(zip(("GTL", "G1", "G2", "G3", "G4", "GBL"), LAYERS))
DRILL_SUFFIXES = ("RoundHoles.TXT", "RoundHoles.TX3", "RoundHoles.TX6", "RoundHoles.TX7", "RoundHoles.TX9", "RoundHoles.TX10",
                  "SlotHoles.TXT")
LDP_LAYERS = {   # drill file suffix: the DrillLayers of its .LDP line (the file writes lower case)
    "RoundHoles.TXT": "gtl,g1,g2,g3,g4,gbl", "SlotHoles.TXT": "gtl,g1,g2,g3,g4,gbl", "RoundHoles.TX3": "g2,g3",
    "RoundHoles.TX6": "gtl,g1", "RoundHoles.TX7": "g1,g2", "RoundHoles.TX9": "g3,g4", "RoundHoles.TX10": "g4,gbl"}
CAM_FILES = tuple("%s.%s" % (BASE, e) for e, _ in GERBERS) + tuple("%s-%s" % (BASE, s) for s in DRILL_SUFFIXES) \
    + (BASE + ".LDP", BASE + ".DRR")   # from OUTPUTS, packed under the same flat names
FAB_ENTRIES = CAM_FILES + (FAB_NOTES, VIA_IN_PAD_CSV)   # the fabrication ZIP, in this order: 24 entries

# ---- the released Rev 4 packages, the reference of every comparison ------------------------------------------------------
_R4 = "Rev_1_3/%s/Zulu_A7_Fab_B_Rev_4_PCBWay_%s"
REV4_FILES = {   # key: (path below Zulu_A7_Fab_B, SHA-256)
    "fab_zip": (_R4 % ("fabrication", "Fabrication_2026-12-11.zip"),
                "FFE63E807F6A774217E3F7D117E8E8A24C644320F78C45CD57B529E7DBAE7A3D"),
    "fab_notes": (_R4 % ("fabrication", "FAB_NOTES.txt"), "6D58786ABDF95CD6934FB8E6EBFB0FAC7CA6E5FC7F9BB398EB7B9BB67AA79391"),
    "asm_zip": (_R4 % ("assembly", "Assembly_2026-12-11.zip"),
                "1E1330AF742B6CB447D7715B84860731B4BBA31DFA422A315610B4A5BCD717D7"),
    "bom": (_R4 % ("assembly", "BOM.csv"), "53FA776027E1A6ACA6057284CEA31020BAF16BD0373125874D365F1129795D8D"),
    "cpl": (_R4 % ("assembly", "CPL.csv"), "3D376ABBBF5C9776EB4C490414E1EB10DBA88C60507E5DA864F6BC6DF610F0E8"),
}

# ---- BOM and CPL against Rev 4 -----------------------------------------------------------------------------------------
BOM_LINES, PLACED, PLACED_BY_SIDE = 74, 203, {"Top": 48, "Bottom": 155}
# designator: (Rev 4 part number, this release's), None = not on Rev 4. Every other designator keeps its Rev 4 number
BOM_CHANGES = {
    "X3": ("2908-05WB-MG", "503398-1892"),                     # 3M socket -> Molex push-push microSD
    "LD5": ("LTST-C191KFKT", "LTST-C191TBKT-5A"),              # orange -> blue, with
    "R135": ("RC0201FR-071KL", "RC0201FR-07140RL"),            # its resistor 1K -> 140R
    "C165": ("GRM0335C1H331JA01D", "GRM0335C1H331JE01D"),      # same 330 pF C0G 50 V 0201; the old suffix was wrong
    "C169": (None, "GRM033R61A104KE15D"), "R137": (None, "RC0201FR-074K7L"), "R138": (None, "RC0201FR-074K7L"),
    "X5": (None, "SM04B-SRSS-TB(LF)(SN)"),                     # STEMMA QT connector, its 100 nF and its two I2C pull-ups
}
# designator: (Rev 4 row, this release's row) as x, y, side, rotation; None = not on Rev 4. Positions within CPL_TOL, side and rotation
# exact; every other row is Rev 4's
CPL_TOL = 0.005
CPL_CHANGES = {
    "X3": ((8.4000, 12.6750, "Top", 90), (8.2150, 11.5800, "Top", 270)),
    "C4": ((28.6002, 3.0500, "Bottom", 0), (28.6000, 3.0500, "Bottom", 180)),
    "C38": ((33.2493, 3.9499, "Bottom", 0), (32.8500, 3.9500, "Bottom", 0)),
    "C40": ((34.4492, 3.9499, "Bottom", 0), (24.4250, 14.0000, "Top", 0)),
    "C41": ((35.6491, 3.9499, "Bottom", 0), (25.3000, 14.2500, "Top", 90)),
    "C119": ((53.5501, 11.0500, "Bottom", 0), (52.2000, 11.1000, "Bottom", 270)),
    "C121": ((53.5501, 14.4500, "Bottom", 0), (51.6750, 13.3000, "Bottom", 180)),
    "C122": ((53.5501, 7.6500, "Bottom", 0), (52.4700, 7.6500, "Bottom", 180)),
    "C133": ((22.4500, 3.9499, "Bottom", 0), (22.4500, 3.9500, "Bottom", 180)),
    "C137": ((27.2497, 3.9499, "Bottom", 0), (24.2500, 2.9000, "Bottom", 180)),
    "C138": ((28.4496, 3.9499, "Bottom", 0), (28.9500, 3.9500, "Bottom", 180)),
    "C139": ((24.0003, 3.0500, "Bottom", 0), (35.1000, 20.4500, "Bottom", 180)),
    "C152": ((29.6495, 3.9499, "Bottom", 0), (25.3000, 12.8500, "Top", 270)),
    "C153": ((30.8494, 3.9499, "Bottom", 0), (35.7000, 17.9000, "Top", 90)),
    "C154": ((32.0494, 3.9499, "Bottom", 0), (35.7000, 12.2500, "Top", 90)),
    "R24": ((59.0500, 5.6500, "Bottom", 0), (42.6250, 19.1250, "Bottom", 270)),
    "R29": ((61.1000, 9.8500, "Bottom", 180), (54.4500, 9.5500, "Bottom", 0)),
    "R33": ((59.0500, 14.1700, "Bottom", 0), (56.0500, 9.8000, "Bottom", 180)),
    "C169": (None, (62.1000, 21.2500, "Top", 90)), "R137": (None, (61.5200, 21.8000, "Top", 90)),
    "R138": (None, (61.9500, 23.4000, "Top", 90)), "X5": (None, (65.4050, 21.6000, "Top", 90)),
}
# part numbers and designators that left the design. stale_parts() refuses them on the BOM; the notes may name one as Rev 4's part
STALE_MPNS = {
    "BQ24232RGTR", "TPS63802DLAR", "SC189ZSKTRT", "SC189LSKTRT", "DFE252010F-R47M=P2", "DFE201610E-2R2M=P2", "RC0201FR-07511KL",
    "RC0201FR-0791KL", "RC0402FR-0756K2L", "RC0402FR-074K32L", "RC0402FR-073K01L", "RC0201FR-07100KL", "RC0201FR-07402KL",
    "RC0201FR-07105KL", "FT2232HL-REEL", "B2B-PH-SM4-TB(LF)(SN)", "B2B-PH-K-S(LF)(SN)", "S2B-PH-K-S(LF)(SN)", "93LC46BT-I/SN",
    "DM3D-SF", "2908-05WB-MG", "LTST-C191KFKT", "GRM0335C1H331JA01D"}
STALE_REFS = {"U5", "U6", "R78", "R104", "R105", "R106", "R109", "R110", "R111", "R112", "C162"}

# ---- order form and first article --------------------------------------------------------------------------------------
FORM_LIMITS = {   # box on PCBWay's order form: characters it takes
    "Other special request": 600, "Detailed information of assembly": 600, "Panel": 600, "Sensitive parts": 500}
# unpowered resistance to GND on the first article: net, pad, side, x, y, ohms of the resistors to GND (None: no resistor path). Chips
# conduct too, so a good board reads less
PROBE_GND = ("GND", "X2-17", "Top", 8.890, 24.130)
PROBES = (
    ("VCC3V3", "X2-18", "Top", 6.350, 24.130, 426e3), ("VCC1V8", "X2-19", "Top", 3.810, 24.130, 270e3),
    ("VCC1V0", "X2-20", "Top", 1.270, 24.130, None), ("VU", "X2-22", "Top", 57.150, 1.270, None),
    ("VBATT", "X4-1", "Top", 30.390, 7.750, None), ("USB5V0", "C150-2", "Bottom", 5.550, 7.475, None),
    ("FT-VCORE", "C139-2", "Bottom", 34.450, 20.450, None))
PROBE_SHORT_OHM, PROBE_SPREAD_PERCENT = 5, 20   # stop: a rail below the first, or boards further apart than the second
# to check before any power: an open upper feedback resistor drives its rail up (R115: VCC3V3 to about 5.6 V, which kills the 3.3 V parts)
FEEDBACK = {"R113": ("150k", "VCC1V8", "PWR_FB2"), "R115": ("324k", "VCC3V3", "PWR_FB3")}
FEEDBACK_PIN = ("U7-4", "VCC1V0", "Bottom", 9.850, 16.875)   # the sense pin of the VCC1V0 regulator

# ---- values the notes must and must not state ----------------------------------------------------------------------------
# (regular expression, what is missing), searched without case in fold(text), so line breaks do not matter
NOTE_REQUIRED = {
    "both": (
        (r"do not start production before we have approved", "the hold: no production before we have approved stack-up, panel and answers"),
        (r"REV 2\.0", "the board mark REV 2.0"), (r"\bZULU A7\b", "the board mark ZULU A7"),
        (r"no V-?(?:cut|score)", "no V-cut anywhere"), (r"\b68\.58 ?x ?25\.40?\b", "the outline 68.58 x 25.40 mm")),
    "fab": (
        (r"3313.{0,60}0\.1015|0\.1015.{0,60}3313", "outer prepreg 3313, 0.1015 mm"),
        (r"1080.{0,60}0\.0713|0\.0713.{0,60}1080", "L2-L3 prepreg 1080, 0.0713 mm"),
        (r"1080.{0,60}0\.0711|0\.0711.{0,60}1080", "L4-L5 prepreg 1080, 0.0711 mm"),
        (r"core.{0,60}1\.065|1\.065.{0,60}core", "the 1.065 mm core"), (r"S1000-2M", "laminate S1000-2M"), (r"Tg ?180", "Tg 180"),
        (r"1\.60 ?mm ?\+/- ?0\.16", "finished thickness 1.60 mm +/-0.16"), (r"\bENIG\b", "ENIG"),
        (r"\b90 ?ohms?\b.{0,40}\+/- ?10 ?%", "USB pair 90 ohm +/-10 %"),
        (r"0\.15 ?mm (?:lines?|wide).{0,30}0\.15 ?mm (?:gap|apart|space)|0\.15 ?/ ?0\.15 ?mm", "USB pair 0.15 mm lines, 0.15 mm gap"),
        (r"\b%d\b.{0,250}solder-?mask ink|solder-?mask ink.{0,250}\b%d\b" % (THROUGH_VIAS, THROUGH_VIAS),
         "the plug sentence: %d through vias, solder-mask ink" % THROUGH_VIAS),
        (r"IPC-4761 type IV-?b", "IPC-4761 type IV-b"), (r"copper[- ]filled|filled with copper", "laser vias copper-filled"),
        (r"dimple.{0,30}15 ?um", "dimple 15 um or less"), (r"buried vias.{0,40}resin", "buried vias resin-filled"), (r"drill sizes?", "via holes are DRILL sizes"),
        (r"finished sizes?", "component holes and slots are FINISHED sizes"),
        (r"bow and twist.{0,30}0\.50? ?%", "bow and twist 0.5 % maximum"), (r"IPC-6012.{0,20}class 2", "IPC-6012 Class 2"),
        (r"100 ?% electrical(?:ly)? test", "100 % electrical test"),
        (r"planes?\b.{0,80}0\.250? ?mm|0\.250? ?mm.{0,80}\bplanes?\b", "planes 0.250 mm from the edges")),
    "assembly": (
        (r"503398-1892", "X3 = Molex 503398-1892"), (r"\b270\b", "X3's rotation 270"),
        (r"\bleft \(west\)", "X3's card opening faces the LEFT (west) edge"),
        (r"do not (?:re-?)?use .{0,20}placement program .{0,30}earlier", "do not reuse the placement program of an earlier board"),
        (r"\bSAC305\b", "SAC305"), (r"no[- ](?:board )?wash|do not wash", "no washing"), (r"255 ?C\b", "X3 at most 255 C"),
        (r"50 ?s above 220 ?C", "X3 at most 50 s above 220 C"), (r"at least 235 ?C.{0,20}10 ?s", "U1 balls at least 235 C for 10 s"),
        (r"60 ?s above 217 ?C", "60 s above 217 C wanted at U1"), (r"pin-in-paste", "X1's MS1 and MS2 soldered pin-in-paste"),
        (r"\bR113\b", "the R113 check"), (r"\bR115\b", "the R115 check"), (r"\bU7-4\b", "the U7-4 check"),
        (r"XC7A35T-2CPG236I", "U1's part number"), (r"300 ?V HBM", "LD5: 300 V HBM"), (r"150 ?V HBM", "LD0: 150 V HBM")),
}
# (regular expression, why it is wrong on this board): text of other boards and of older revisions
_UNTIL_STOP = r"(?:(?!\. ).)"   # any character up to the end of the sentence
NOTE_FORBIDDEN = {
    "both": (
        (r"(?<!no )(?<!not )(?<!any )(?<!never )(?<!without )V-?(?:cut|scor|groov)",
         "a V-cut: every edge is routed (if you mean none, write 'no V-cut')"),
        (r"hybrid panel|\b1 ?x ?4 (?:hybrid |panel)", "the 1x4 hybrid panel: one board per panel"),
        (r"\bprovisional\b", "'provisional': this is the release for the order")),
    "fab": (
        (r"\bL(?:1-L2|5-L6)\b(?:(?!\bL\d|copper).){0,80}\b1080\b", "1080 on an outer prepreg: it is 3313"),
        (r"none requested", "'None requested' for the impedance: the USB pair is 90 ohm"),
        (r"do not plug|tent,? (?:and )?do not|tent only", "'do not plug': the through vias are plugged"),
        (r"(?:thick|finished)" + _UNTIL_STOP + r"{0,40}\b1\.55 ?mm|\b1\.55 ?mm" + _UNTIL_STOP + r"{0,30}(?:thick|finished)",
         "1.55 mm: the finished thickness is 1.60 mm"),
        (r"\b0\.10? ?mm (?:laser|micro|blind)|(?:laser|micro-?via)s?(?: vias?)? of 0\.10? ?mm", "a 0.10 mm laser: all are 0.15 mm"),
        (r"all (?:the )?hole sizes?(?: [a-z]+){0,12} finished", "all holes as finished sizes: via holes are drill sizes"),
        (r"(?:planes?|pull-?back)\b" + _UNTIL_STOP + r"{0,60}\b0\.350? ?mm" + _UNTIL_STOP + r"{0,30}edge",
         "a 0.35 mm plane pull-back: it is 0.250 mm"),
        (r"bridges?" + _UNTIL_STOP + r"{0,60}\b0\.045 ?mm|\b0\.045 ?mm" + _UNTIL_STOP + r"{0,30}bridge", "0.045 mm mask bridges: there are none")),
    "assembly": (
        (r"\bX3\b" + _UNTIL_STOP + r"{0,80}(?:both|two) (?:reflow )?passes", "two passes at X3: it is on Top and sees one"),
        (r"may stay below 240 ?C", "X3 below 240 C: it needs 240 to 255 C"),
        (r"lock[- ]pads?|\b40 ?s above 230 ?C", "process data of the old 3M socket"),
        (r"GRM0335C1H331JA01D", "the wrong part number of C165")),
}
KEY_POINTS_MAX, NOTE_LINES_MAX = 15, 300
# Order and quote numbers stay out of every file: refused by their shape (W, 7 digits, 4 to 6 letters or digits), and by the hash of an
# earlier one when letters or digits run straight into it
ORDER_SHA256 = {"4b77802bdde723a747a12d3526f308f0a84011df15acdd400fb8eeb3018f1674"}
ORDER_TOKEN = re.compile(rb"(?=(W\d{7}[A-Z0-9]{4,6}))", re.I)
LOCAL_PATH = re.compile(rb"(?<![A-Za-z])[A-Za-z]:[\\/](?!/)|[\\/]Users[\\/]")
PRICE = re.compile(rb"(?:US ?\$|(?<![A-Za-z])\$|\bUSD|\bEUR|\xe2\x82\xac) ?\d|\d ?(?:USD|EUR)\b")   # not a net name N$12


# ---- small helpers -----------------------------------------------------------------------------------------------------
def digests(path):
    """(MD5 lower case, SHA-256 upper case) of a file."""
    with open(path, "rb") as handle:
        data = handle.read()
    return hashlib.md5(data).hexdigest(), hashlib.sha256(data).hexdigest().upper()


def check_board(path=PCB):
    """(MD5, SHA-256) of the PcbDoc. ValueError unless it is the pinned file: a script must not go on with another board."""
    if not os.path.isfile(path):
        raise ValueError("no board file %s" % os.path.basename(path))
    got = digests(path)
    if got != (BOARD_MD5, BOARD_SHA256):
        raise ValueError("%s is not the released board: MD5 %s, SHA-256 %s; tools/release_constants.py pins MD5 %s, SHA-256 %s. If the "
                         "board was changed on purpose, export it again, paste the new hashes there and run its self-check"
                         % (os.path.basename(path), *got, BOARD_MD5, BOARD_SHA256))
    return got


def is_free(pad):
    """True for a pad without a component (FD1 to FD6): never a part, never on the BOM or CPL."""
    return not pad["ref"]


def natkey(ref):
    """Sort key of a designator: C2 before C10."""
    return re.sub(r"\d+", "", ref), int(re.sub(r"\D", "", ref) or 0)


def padkey(name):
    """Sort key of a pad 'REF-PAD' or a pad name: numbers by value."""
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", name)]


def names_order(data):
    """True if the text or bytes hold an order number, by its shape or by the hash of an earlier one."""
    if isinstance(data, str):
        data = data.encode("latin-1", "replace")
    return ORDER_TOKEN.search(data) is not None or any(
        hashlib.sha256(m.group(1).upper()[:n]).hexdigest() in ORDER_SHA256
        for m in ORDER_TOKEN.finditer(data) for n in range(12, len(m.group(1)) + 1))


def leak_problems(name, data, text=True):
    """What must not leave in a public file, for one output (name, bytes): order number, local path, and in a text file a price.
    The message never repeats the match. Use text=False for a PDF or a ZIP and pass their decompressed parts as well."""
    if isinstance(data, str):
        data = data.encode("utf-8")
    out = ["%s: an order number in it" % name] if names_order(data) or names_order(name) else []
    if text and LOCAL_PATH.search(data):
        out.append("%s: a local path in it" % name)
    if text and PRICE.search(data):
        out.append("%s: a price in it" % name)
    return out


def packed_bytes(path):
    """The bytes of a file as they go into a ZIP: the .LDP loses the folder on its first line, everything else is unchanged."""
    with open(path, "rb") as handle:
        data = handle.read()
    if path.lower().endswith(".ldp"):
        data = re.sub(rb"^(Layer Pairs Export File for PCB: )[^\r\n]*[\\/]", rb"\1", data, count=1)
    return data


def form_text(box, text):
    """The text, if it fits the box of PCBWay's order form. ValueError if it is too long, not ASCII or the box is unknown."""
    if box not in FORM_LIMITS:
        raise ValueError("no form box %r; known: %s" % (box, ", ".join(FORM_LIMITS)))
    if len(text) > FORM_LIMITS[box]:
        raise ValueError("form box '%s' takes %d characters, the text has %d" % (box, FORM_LIMITS[box], len(text)))
    if not text.isascii():
        raise ValueError("form box '%s': the text is not plain ASCII" % box)
    return text


# ---- gates on facts and notes --------------------------------------------------------------------------------------------
def through_in_pad_problem(facts):
    """None if the through vias in SMD pads are the accepted set, else the refusal text."""
    got = {(e["pad"], round(e["via_x"], 3), round(e["via_y"], 3)) for e in facts["through_vias_in_smd_pads"]}
    if got == ACCEPTED_THROUGH_IN_PAD:
        return None
    return ("through vias in SMD pads: %s; Fab B accepts none (the solder runs into the open hole: use laser via stacks)"
            % "; ".join("%s at %.3f / %.3f" % e for e in sorted(got)))


FACT_KEYS = {   # key of fab_facts.json: the keys its entries (list) or itself (dict) must have; None = a plain value or free keys
    "source": ("pcb", "md5", "sha256", "size"), "layer_order": None, "via_total": None, "laser_total": None, "buried_total": None,
    "through_total": None, "via_geometry": ("span", "land", "hole", "count"),
    "stacked": ("L2_L5_sites", "L2_L5_full_top_bottom", "top_l2_on_l2_l3", "l2_l3_on_buried", "l4_l5_on_buried", "l5_bot_on_l4_l5",
                "hdi_sites", "hdi_sites_on_through"),
    "full_columns": ("x", "y", "net", "holes"),
    "via_in_pad": ("ref", "pad", "pad_net", "via_net", "side", "span", "via_x", "via_y", "land", "hole", "position", "pad_shape",
                   "pad_size", "overlap"),
    "via_in_pad_summary": ("entries", "via_sites", "pads", "parts", "by_side", "by_span", "by_position"),
    "through_vias_in_smd_pads": ("pad", "side", "net", "via_x", "via_y"),
    "through_via_lands_abutting_smd_pads": ("x", "y", "via_net", "pad", "pad_net", "side", "land_to_pad_gap", "hole_to_pad_gap"),
    "drill_hits_per_tool": None, "drill_vs_board": None,
    "plated_slots": ("ref", "pad", "net", "x", "y", "tool", "route", "length", "orientation", "land_top", "land_inner"),
    "pad_holes": ("hole", "ref", "land", "count"), "track_min_width_routed": None, "track_min_width_by_layer": LAYERS,
    "min_spacing_track_to_other_copper": ("gap", "where", "by_layer"), "min_hole_to_hole": ("gap", "where", "by_pair"),
    "hole_wall_to_other_net_track": ("laser", "buried", "through_via"),
    "different_net_projected_hole_overlaps": ("a_net", "a_span", "a_xy", "b_net", "b_span", "b_xy", "centre_distance", "hole_overlap"),
    "usb_widths": None, "usb_track_length": USB_PAIR["nets"], "usb_coupled_length_by_gap": None, "usb_vias": None,
    "openings": tuple(OPENINGS), "mask_over_through_vias": ("Top", "Bottom"), "mask_cover_different_net": ("min", "worst"),
    "copper_to_edge": LAYERS,
}
POSITIONS = ("centred", "hole in pad", "hole on pad edge", "land only")


def check_facts(facts):
    """fab_facts.json (loaded) against the frozen schema and the pinned board. ValueError with every fault; else the facts."""
    bad = []
    for key, want in FACT_KEYS.items():
        if key not in facts:
            bad.append("no key %s" % key)
            continue
        for e in (facts[key] if isinstance(facts[key], list) else [facts[key]]) if want else []:
            lack = [k for k in want if k not in e]
            if lack:
                bad.append("%s without %s" % (key, ", ".join(lack)))
                break
    if not bad:
        if (facts["source"]["md5"], facts["source"]["sha256"]) != (BOARD_MD5, BOARD_SHA256):
            bad.append("measured on another board (MD5 %s, pinned %s)" % (facts["source"]["md5"], BOARD_MD5))
        got = {g["span"]: (g["land"], g["hole"], g["count"]) for g in facts["via_geometry"]}
        want = {s: v[2:5] for s, v in SPANS.items()}
        if set(got) != set(want) or len(got) != len(facts["via_geometry"]) or any(
                got[s][2] != want[s][2] or max(abs(got[s][k] - want[s][k]) for k in (0, 1)) > 0.0015 for s in want):
            bad.append("via_geometry %s; SPANS says %s" % (got, want))
        n = (facts["via_total"], facts["laser_total"], facts["buried_total"], facts["through_total"])
        if n != (VIA_TOTAL, LASER_VIAS, BURIED_VIAS, THROUGH_VIAS):
            bad.append("via totals %s, not %s" % (n, (VIA_TOTAL, LASER_VIAS, BURIED_VIAS, THROUGH_VIAS)))
        if facts["via_in_pad_summary"]["entries"] != len(facts["via_in_pad"]):
            bad.append("via_in_pad_summary says %s entries, the list has %d"
                       % (facts["via_in_pad_summary"]["entries"], len(facts["via_in_pad"])))
        odd = [e for e in facts["via_in_pad"] if e["position"] not in POSITIONS
               or (e["side"], e["span"]) not in (("Top", "Top-L2"), ("Bottom", "L5-Bot")) or e["pad_net"] != e["via_net"]]
        if odd:
            bad.append("via_in_pad entry with a wrong side, span, position or net: %s-%s (%d in all)"
                       % (odd[0]["ref"], odd[0]["pad"], len(odd)))
        bad += [p for p in (through_in_pad_problem(facts),) if p] + edge_problems(facts["copper_to_edge"])
        if facts["openings"] != OPENINGS:
            bad.append("openings %s, not %s" % (facts["openings"], OPENINGS))
    if bad:
        raise ValueError("fab_facts.json refused (run tools/fab_facts.py on the released board): " + "; ".join(bad))
    return facts


def edge_problems(measured):
    """Differences between {layer: {west, south, east, north}} and COPPER_TO_EDGE, as a list of texts."""
    out = []
    for layer, want in COPPER_TO_EDGE.items():
        for edge, w in zip(EDGES, want):
            got = measured.get(layer, {}).get(edge)
            if got is None or abs(got - w) > EDGE_TOL:
                out.append("copper to the %s edge on %s: %s mm, expected %.3f" % (edge, layer, got if got is None else "%.4f" % got, w))
    return out


def fold(text):
    """The text on one line: a word broken at its hyphen is joined again, every other run of white space is one space."""
    return re.sub(r"\s+", " ", re.sub(r"(?<=\w)-[ \t]*\r?\n\s*(?=\w)", "-", text)).strip()


def note_problems(text, kind, panel=None):
    """Faults of a finished notes text, kind 'fab' or 'assembly' (list of texts, empty = good). panel: the lines of panel_lines(),
    which must stand in the notes word for word (line breaks are free). The headings KEY POINTS and QUESTIONS start their own line."""
    if kind not in ("fab", "assembly"):
        raise ValueError("kind must be 'fab' or 'assembly', not %r" % (kind,))
    lines, flat = text.splitlines(), fold(text)
    out = ["the %s notes do not state: %s" % (kind, what) for rx, what in NOTE_REQUIRED["both"] + NOTE_REQUIRED[kind]
           if not re.search(rx, flat, re.I)]
    for rx, what in NOTE_FORBIDDEN["both"] + NOTE_FORBIDDEN[kind]:
        m = re.search(rx, flat, re.I)
        if m:
            out.append("the %s notes state %s ('...%s...')" % (kind, what, flat[max(m.start() - 15, 0):m.end() + 15]))
    out += ["the %s notes lack a line of the shared panel text: %s" % (kind, p) for p in panel or ()
            if fold(p) not in flat]
    head = {h: next((i for i, s in enumerate(lines) if s.startswith(h)), None) for h in ("KEY POINTS", "QUESTIONS")}
    if None in head.values() or head["KEY POINTS"] > head["QUESTIONS"]:
        out.append("the %s notes need the headings KEY POINTS and then QUESTIONS, each at the start of a line" % kind)
    else:
        n = sum(1 for s in lines[head["KEY POINTS"] + 1:head["QUESTIONS"]] if re.search(r"\w", s))
        if n > KEY_POINTS_MAX:
            out.append("KEY POINTS of the %s notes has %d lines, at most %d" % (kind, n, KEY_POINTS_MAX))
    if len(lines) > NOTE_LINES_MAX:
        out.append("the %s notes have %d lines, at most %d" % (kind, len(lines), NOTE_LINES_MAX))
    if re.search(r"[{}]|%[sd]", text):
        out.append("the %s notes hold an unfilled place: %r" % (kind, re.search(r".{0,20}(?:[{}]|%[sd]).{0,20}", text).group()))
    if not text.isascii():
        out.append("the %s notes are not plain ASCII: %r" % (kind, sorted({c for c in text if ord(c) > 126})[:5]))
    return out + leak_problems("the %s notes" % kind, text)


# ---- Rev 4 comparison --------------------------------------------------------------------------------------------------
def rev4_path(key):
    """Path of a released Rev 4 file (key of REV4_FILES) after its SHA-256 was checked."""
    rel, sha = REV4_FILES[key]
    path = os.path.join(FAB_B, *rel.split("/"))
    if not os.path.isfile(path):
        raise ValueError("%s not found: the comparison with Rev 4 needs it" % rel)
    if digests(path)[1] != sha:
        raise ValueError("%s is not the released file (its SHA-256 changed)" % rel)
    return path


def rev4_rows(what):
    """Rows (dicts) of the released Rev 4 'BOM' or 'CPL', read from the assembly ZIP that went out."""
    with zipfile.ZipFile(rev4_path("asm_zip")) as archive:
        name = next(n for n in archive.namelist() if n.endswith("_%s.csv" % what))
        return read_csv(archive.read(name))


def read_csv(data):
    """Rows (dicts) of a BOM or CPL file, given as bytes."""
    return list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline="")))


def bom_parts(rows):
    """{designator: part number} of BOM rows. ValueError if a designator stands on two lines."""
    out = {}
    for r in rows:
        for ref in r["Designator"].replace(" ", "").split(","):
            if ref in out:
                raise ValueError("%s is on two BOM lines" % ref)
            out[ref] = r["Mfg Part #"].strip()
    return out


def stale_parts(rows):
    """['ref part number'] of BOM rows that carry a part number or a designator that left the design."""
    return ["%s %s" % (ref, mpn) for ref, mpn in sorted(bom_parts(rows).items(), key=lambda e: natkey(e[0]))
            if mpn in STALE_MPNS or ref in STALE_REFS]


def check_bom(rows):
    """This release's BOM rows against Rev 4's released ones: only BOM_CHANGES may differ, BOM_LINES lines, nothing stale.
    ValueError with every fault; else {designator: (Rev 4 number or None, new number)} for the notes."""
    was, now = bom_parts(rev4_rows("BOM")), bom_parts(rows)
    diff = {ref: (was.get(ref), now.get(ref)) for ref in sorted(set(was) | set(now), key=natkey) if was.get(ref) != now.get(ref)}
    bad = ["%s: %s -> %s, allowed is %s" % (ref, *(diff.get(ref) or (was.get(ref), now.get(ref))),
                                            "%s -> %s" % BOM_CHANGES[ref] if ref in BOM_CHANGES else "no change")
           for ref in sorted(set(diff) | set(BOM_CHANGES), key=natkey) if diff.get(ref) != BOM_CHANGES.get(ref)]
    bad += ["stale part %s" % s for s in stale_parts(rows)]
    if len(rows) != BOM_LINES:
        bad.append("%d BOM lines, expected %d" % (len(rows), BOM_LINES))
    if bad:
        raise ValueError("BOM against the released Rev 4: " + "; ".join(bad))
    return diff


def cpl_places(rows):
    """{designator: (x, y, side, rotation)} of CPL rows."""
    return {r["Designator"]: (float(r["Mid X"].replace("mm", "")), float(r["Mid Y"].replace("mm", "")), r["Layer"], float(r["Rotation"]))
            for r in rows}


def same_place(a, b):
    """True if two places (or None) agree: position within CPL_TOL, side and rotation exact."""
    if a is None or b is None:
        return a is b
    return max(abs(a[0] - b[0]), abs(a[1] - b[1])) <= CPL_TOL + 1e-9 and (a[2], a[3] % 360) == (b[2], b[3] % 360)


def check_cpl(rows):
    """This release's CPL rows against Rev 4's released ones: exactly the rows of CPL_CHANGES differ, with those values.
    ValueError with every fault; else {designator: (Rev 4 place or None, new place)} for the notes."""
    was, now = cpl_places(rev4_rows("CPL")), cpl_places(rows)
    bad = ["%s stands %s times" % (r, n) for r, n in ((r, [q["Designator"] for q in rows].count(r)) for r in now) if n > 1]
    for ref in sorted(set(was) | set(now) | set(CPL_CHANGES), key=natkey):
        a, b = CPL_CHANGES.get(ref, (was.get(ref), was.get(ref)))
        if not same_place(was.get(ref), a) or not same_place(now.get(ref), b):
            bad.append("%s: Rev 4 %s, now %s, expected %s" % (ref, was.get(ref), now.get(ref), b))
    sides = {s: sum(1 for p in now.values() if p[2] == s) for s in PLACED_BY_SIDE}
    if len(rows) != PLACED or sides != PLACED_BY_SIDE:
        bad.append("%d rows %s, expected %d %s" % (len(rows), sides, PLACED, PLACED_BY_SIDE))
    if bad:
        raise ValueError("CPL against the released Rev 4: " + "; ".join(bad))
    return {ref: (was.get(ref), now[ref]) for ref in CPL_CHANGES}


# ---- measured on the board ------------------------------------------------------------------------------------------------
def _tools():
    """fab_facts and regions, imported when needed: fab_facts.py imports this module."""
    for p in (os.path.join(HERE, "route", "expert"), HERE):
        if p not in sys.path:
            sys.path.insert(0, p)
    import fab_facts
    import regions
    return fab_facts, regions


def _pad_box(ff, pad, layer):
    """Bounding box of a pad's copper on a layer."""
    q = ff.pad_view(pad, layer)
    hx, hy, r = ff.pad_core(q)
    c, s = abs(math.cos(math.radians(q["rot"]))), abs(math.sin(math.radians(q["rot"])))
    ex, ey = hx * c + hy * s + r, hx * s + hy * c + r
    return q["x"] - ex, q["y"] - ey, q["x"] + ex, q["y"] + ey


def copper_to_edge(pcb=PCB):
    """{layer: {edge: (mm, what)}} from the board's tracks, vias, pads, pours and teardrops. The packager measures the plots; this is
    the same table from the source."""
    ff, regions = _tools()
    board, (areas, _, _) = ff.read_board(pcb), regions.load(pcb)
    out = {}
    for layer in LAYERS:
        boxes = []
        for t in board["tracks"]:
            if t["layer"] == layer:
                w = t["width"] / 2
                boxes.append((min(t["x1"], t["x2"]) - w, min(t["y1"], t["y2"]) - w, max(t["x1"], t["x2"]) + w,
                              max(t["y1"], t["y2"]) + w, "track %s" % t["net"]))
        for v in board["vias"]:
            if LAYERS.index(v["span"][0]) <= LAYERS.index(layer) <= LAYERS.index(v["span"][1]):
                r = v["size"] / 2
                boxes.append((v["x"] - r, v["y"] - r, v["x"] + r, v["y"] + r, "via %s" % v["net"]))
        boxes += [_pad_box(ff, p, layer) + ("pad %s-%s" % (p["ref"], p["pad"]),) for p in board["pads"] if ff.pad_on_layer(p, layer)]
        for a in areas:
            if a["layer"] == {"Top": "Top Layer", "Bottom": "Bottom Layer"}.get(layer, layer) and not a["keepout"]:
                xs, ys = [p[0] for p in a["pts"]], [p[1] for p in a["pts"]]
                boxes.append((min(xs), min(ys), max(xs), max(ys), "area %s" % a["net"]))
        x0, y0, x1, y1 = OUTLINE
        out[layer] = {"west": min((b[0] - x0, b[4]) for b in boxes), "south": min((b[1] - y0, b[4]) for b in boxes),
                      "east": min((x1 - b[2], b[4]) for b in boxes), "north": min((y1 - b[3], b[4]) for b in boxes)}
    return out


def _bodies(pcb):
    """(body_check parts, {ref: footprint}) of the board, by KiCad's reader as in release_body_gate.py, in a temporary folder."""
    _tools()
    import body_check
    import release_body_gate as gate
    quiet = {"FABB_PCB": pcb, "PYTHONDONTWRITEBYTECODE": "1"}
    with tempfile.TemporaryDirectory() as tmp:
        model, comps = os.path.join(tmp, "model.json"), os.path.join(tmp, "comps.json")
        gate._kicad(os.path.join(HERE, "route_model.py"), env=dict(quiet, FABB_MODEL=model))
        gate._kicad(os.path.join(HERE, "route", "illustration", "comps_from_board.py"), comps, env=quiet)
        with open(model) as m, open(comps) as c:
            M, D = json.load(m), json.load(c)
    lost = gate.unmodelled(D)
    if lost:
        raise ValueError("no body for the tab windows: " + "; ".join(lost))
    return body_check.build(M, D), {c["ref"]: c["pattern"] for c in D["comps"]}


def measure_panel(pcb=PCB, windows=TAB_WINDOWS):
    """What the panel text states, measured on the saved board. ValueError if a tab window is not free.
    {'x1_past_north': mm, 'windows': [{'edge', 'from', 'to', 'required', 'part': (mm, ref, side, height), 'mlcc': (mm, ref) or None,
    'copper': (mm, what), 'gnd': mm}]}; every distance is the least one from any point of the window."""
    ff, regions = _tools()
    parts, pattern = _bodies(pcb)
    with open(os.path.join(HERE, "body_heights.json"), encoding="utf-8") as handle:
        height = json.load(handle)["height_max_mm"]
    board, (areas, _, _) = ff.read_board(pcb), regions.load(pcb)
    x0, y0, x1, y1 = OUTLINE
    fitted = []   # ref, side, boxes (body at maximum tolerance, pads), axis of a two-pad capacitor
    for side in parts:
        for name, v in parts[side].items():
            ref = name.split("[")[0]
            if ref in FITTED_LATER | NOT_FITTED or not v["body"] and not v["pads"]:
                continue
            p = [q for _, q in v["pads"]]
            axis = ""
            if ref[0] == "C" and len(p) == 2:
                axis = "y" if abs(p[0]["y"] - p[1]["y"]) > abs(p[0]["x"] - p[1]["x"]) else "x"
            fitted.append((ref, side, list(v["bodyt"]) + [b for b, _ in v["pads"]], axis))
    out, bad = [], []
    for edge, a, b, required in windows:
        s = {"south": (a, y0, b, y0), "north": (a, y1, b, y1), "west": (x0, a, x0, b), "east": (x1, a, x1, b)}[edge]
        line = dict(x1=s[0], y1=s[1], x2=s[2], y2=s[3])

        def box(q):
            return math.hypot(max(q[0] - s[2], s[0] - q[2], 0), max(q[1] - s[3], s[1] - q[3], 0))
        near = sorted((min(box(q) for q in boxes), ref, side, axis) for ref, side, boxes, axis in fitted)
        across = [n for n in near if n[3] == ("y" if edge in ("south", "north") else "x")]
        copper = []
        for layer in ("Top", "Bottom"):
            copper += [(ff.seg_seg_dist(s, (t["x1"], t["y1"], t["x2"], t["y2"])) - t["width"] / 2, t["net"], "track", layer)
                       for t in board["tracks"] if t["layer"] == layer]
            copper += [(ff.seg_point_dist(*s, v["x"], v["y"]) - v["size"] / 2, v["net"], "via", layer)
                       for v in board["vias"] if layer in v["span"]]
            copper += [(ff.seg_pad_dist(line, ff.pad_view(p, layer)), p["net"], "pad %s-%s" % (p["ref"] or "free", p["pad"]), layer)
                       for p in board["pads"] if ff.pad_on_layer(p, layer)]
            copper += [(min(ff.seg_seg_dist(s, (*p, *q)) for p, q in zip(r["pts"], r["pts"][1:] + r["pts"][:1])), r["net"], "area", layer)
                       for r in areas if r["layer"] == layer + " Layer" and not r["keepout"]]
        other = min((d, "%s %s on %s" % (kind, net or "without net", layer)) for d, net, kind, layer in copper if net != "GND")
        w = {"edge": edge, "from": a, "to": b, "required": required, "part": near[0][:3] + (height.get(pattern[near[0][1]]),),
             "mlcc": across[0][:2] if across else None, "copper": other, "gnd": min(c[0] for c in copper if c[1] == "GND")}
        out.append(w)
        where = "%s edge %.1f to %.1f mm" % (edge, a, b)
        if w["part"][0] < TAB_PART - 1e-3:
            bad.append("%s: %s on %s is %.3f mm away, at least %.1f" % (where, w["part"][1], w["part"][2], w["part"][0], TAB_PART))
        if w["mlcc"] and w["mlcc"][0] < TAB_MLCC - 1e-3:
            bad.append("%s: capacitor %s across the edge is %.3f mm away, at least %.1f" % (where, *w["mlcc"][::-1], TAB_MLCC))
        if other[0] < TAB_COPPER - 1e-3:
            bad.append("%s: %s is %.3f mm away, at least %.1f" % (where, other[1], other[0], TAB_COPPER))
    for edge in ("south", "north"):
        if sum(1 for w in out if w["edge"] == edge and w["required"]) < 2:
            bad.append("fewer than two tab windows on the %s edge: the board would bend under the squeegee" % edge)
    if bad:
        raise ValueError("tab windows not free: " + "; ".join(bad))
    x1_top = max(q[3] for v in (parts[s].get("X1") for s in parts) if v for q in v["body"])
    return {"x1_past_north": x1_top - y1, "windows": out}


def _window_text(windows, required):
    rows = {}
    for w in windows:
        if w["required"] == required:
            rows.setdefault(w["edge"], []).append("%.1f to %.1f" % (w["from"], w["to"]))
    return ["%s edge %s %s" % (e.capitalize(), "x" if e in ("south", "north") else "y", " and ".join(v)) for e, v in rows.items()]


def panel_lines(measured):
    """The panel section, the same in the fabrication and the assembly notes (measured = measure_panel()): one statement per item.
    Print them as bullets and wrap them freely, but change no word: note_problems(..., panel) looks for each."""
    w = measured["windows"]
    must, may = _window_text(w, True), _window_text(w, False)
    return [
        "Every edge of the board is ROUTED. No V-cut and no V-score anywhere.",
        "One board per panel, for the bare boards and the extra profile board too.",
        "Rails along the two long edges (north and south), each behind a routed slot of at least %.0f mm." % PANEL_SLOT_MIN,
        "Connector X1 stands %.2f mm past the north edge: keep rail, tabs and tooling clear of it." % measured["x1_past_north"],
        "Global fiducials on the rails, top and bottom. Your marks go on the rails only, never on the board.",
        "Mouse-bite tabs with all perforations fully OUTSIDE the board outline. Tabs only in these windows (mm from the lower left "
        "board corner, seen from the Top):",
    ] + ["%s: at least one tab in each window." % m for m in must] + ["%s: free for one more tab if you want it." % m for m in may] + [
        "West edge: no tab (X3, C78 and C13 are too close).",
        "Measured from these windows: nearest part %.2f mm, nearest capacitor across the edge %.2f mm, nearest outer copper of a net "
        "other than GND %.2f mm." % (min(q["part"][0] for q in w), min(q["mlcc"][0] for q in w if q["mlcc"]),
                                     min(q["copper"][0] for q in w)),
        "Depanel with a router and a support fixture, never by hand. Sand or mill the tab rests flush with the outline (+/-%.2f mm): "
        "pin header housings will sit flush with the long edges." % OUTLINE_TOL,
        "Before routing and sanding, cover the openings of X3 and X1 with tape. Remove dust with vacuum or dry air, no washing. Remove "
        "the tape afterwards.",
        "Send the panel drawing for our approval before production.",
    ]


def panel_form_text(measured):
    """The text of the order form's panel box, from the same numbers."""
    w = measured["windows"]
    return form_text("Panel", "One board per panel, bare boards too. All edges routed, no V-cut. Rails on both long edges behind a slot of at least "
                     "%.0f mm, clear of X1 (%.2f mm past the north edge). Mouse-bite tabs, perforations outside the outline, at least one in "
                     "each window (mm from the lower left corner, Top view): %s. No tab on the west edge. Global fiducials on the rails. Your marks on the rails only. Depanel by router with "
                     "support, rests flush. Please send the panel drawing for approval. Ship all boards single, without rails."
                     % (PANEL_SLOT_MIN, measured["x1_past_north"], "; ".join(_window_text(w, True))))


def x1_slot_paste(pcb=PCB):
    """Least distance from the rim of X1's slots MS1 and MS2 to the rim of the paste opening on MP1 and MP4 (mm; negative = not
    covered). The paste opening is the pad 1:1; its corners are taken as round as a full obround, the plot rounds them less."""
    ff, _ = _tools()
    import fiducial_check
    import olefile
    x1 = {p["name"]: p for p in fiducial_check.pads(olefile.OleFileIO(pcb)) if p["ref"] == "X1"}
    pads = {p["pad"]: p for p in ff.read_board(pcb)["pads"] if p["ref"] == "X1"}
    if any(x1[n]["paste"] != 0 or x1[n]["layer"] != "Top" for n in ("MP1", "MP4")):
        raise ValueError("X1 MP1 or MP4 has no 1:1 paste opening on Top")
    out = []
    for slot, pad in (("MS1", "MP1"), ("MS2", "MP4")):
        x, ya, yb = SLOTS[slot]
        out += [ff.pad_inner_depth(pads[pad], x, y) - SLOT_SIZE[0] / 2 for y in (ya, yb)]
    return min(out)


# ---- self-check ----------------------------------------------------------------------------------------------------------
def self_check(pcb=PCB):
    """Every table above against the board and the Rev 4 files; prints one line per item, returns the number of failures."""
    import collections
    import olefile
    ff, _ = _tools()
    import fiducial_check
    failed = []

    def ok(good, text, got=None):
        print("%-4s %s%s" % ("ok" if good else "FAIL", text, "" if good or got is None else " | measured %s" % (got,)))
        good or failed.append(text)

    def attempt(text, call):
        try:
            got = call()
        except (ValueError, RuntimeError) as exc:
            ok(False, "%s: %s" % (text, exc))
            return None
        ok(True, text)
        return got

    attempt("board file is the pinned one", lambda: check_board(pcb))
    board = ff.read_board(pcb)
    ole = olefile.OleFileIO(pcb)
    raw = list(fiducial_check.pads(ole))
    kv = dict(e.split("=", 1) for e in reversed(board["board"].split("|")) if "=" in e)   # reversed: the first of a repeated key counts
    mm = lambda key: float(kv[key].replace("mil", "")) * 0.0254   # noqa: E731
    box = [f(float(v.replace("mil", "")) * 0.0254 for k, v in kv.items() if re.fullmatch(p, k)) for f, p in
           ((min, r"VX\d+"), (min, r"VY\d+"), (max, r"VX\d+"), (max, r"VY\d+"))]
    box = [box[0] - mm("ORIGINX"), box[1] - mm("ORIGINY"), box[2] - mm("ORIGINX"), box[3] - mm("ORIGINY")]
    ok(max(abs(a - b) for a, b in zip(box, OUTLINE)) < 0.001, "outline %.2f x %.2f mm" % (BOARD_WIDTH, BOARD_HEIGHT), box)

    vias = collections.Counter((v["span"], round(v["size"], 3), round(v["hole"], 3)) for v in board["vias"])
    want = {((s[0], s[1]), s[2], s[3]): s[4] for s in SPANS.values()}
    ok(vias == want, "%d vias: %d through, %d buried, %d laser, by span and size" % (VIA_TOTAL, THROUGH_VIAS, BURIED_VIAS, LASER_VIAS), vias)
    ok(all(DRILLS[s[5]][{"RoundHoles.TXT": "T02"}.get(s[5], "T01")][:2] == (s[3], s[4]) for s in SPANS.values()),
       "drill table agrees with the span table")
    holes = collections.Counter((round(p["hole"], 4), "slot" if p["ref"] == "X1" and p["pad"].startswith("MS") else "round")
                                for p in board["pads"] if p["hole"] > 0)
    ok(holes == {(0.8499, "round"): 2, (1.0160, "round"): 58, (0.6000, "slot"): 2}, "pad holes: 2 x 0.85, 58 x 1.016, 2 slots 0.60", holes)
    ok(sum(v[1] for s in DRILLS.values() for v in s.values() if s is DRILLS["RoundHoles.TXT"] or s is DRILLS["SlotHoles.TXT"])
       == DRR_THROUGH_FILE_TOTAL, "DRR total of the through files %d" % DRR_THROUGH_FILE_TOTAL)
    at = {(p["ref"], p["pad"]): p for p in board["pads"]}
    ok(all(abs(at["X1", n]["x"] - x) < 0.001 and abs(at["X1", n]["y"] - (a + b) / 2) < 0.001 for n, (x, a, b) in SLOTS.items()),
       "X1 slot centres")

    # an opening exists where the expansion leaves one; Altium keeps the U2 windows as fills on the paste layer (35)
    outer = [p for p in raw if p["layer"] in ("Top", "Bottom", "Multi")]
    fills = collections.Counter(b[0] for b in ff.simple_records(ole.openstream("Fills6/Data").read(), 6))
    got = {name: sum(1 for p in outer if p["layer"] in (side, "Multi") and min(p["sx"], p["sy"]) / 2 + p["mask"] > 0)
           for name, side in (("GTS", "Top"), ("GBS", "Bottom"))}
    got.update({name: sum(1 for p in outer if p["layer"] == side and min(p["sx"], p["sy"]) / 2 + p["paste"] > 0) + fills[layer]
                for name, side, layer in (("GTP", "Top", 35), ("GBP", "Bottom", 36))})
    ok(got == OPENINGS, "openings %s" % " ".join("%s %d" % e for e in OPENINGS.items()), got)
    free = {p["pad"]: (p["layer"], round(p["x"], 3), round(p["y"], 3), round(p["sx"], 3)) for p in board["pads"] if is_free(p)}
    ok(free == {k: v + (FIDUCIAL_DOT,) for k, v in FIDUCIALS.items()}, "the free pads are FD1 to FD6 at their places", free)

    data, i, marks = ole.openstream("Texts6/Data").read(), 0, set()   # two blocks per text: the record (layer first), then the string
    while i < len(data):
        layer, i = data[i + 5], i + 5 + int.from_bytes(data[i + 1:i + 5], "little")
        size = int.from_bytes(data[i:i + 4], "little")
        marks.add(({33: "Top", 34: "Bottom"}.get(layer), data[i + 5:i + 4 + size].decode("latin-1")))
        i += 4 + size
    ok(set(BOARD_MARKS.items()) <= marks, "board marks %s on Top, %s on Bottom" % (BOARD_MARKS["Top"], BOARD_MARKS["Bottom"]),
       sorted(t for s, t in marks if s and re.match("ZULU|REV", t)))

    stack = []
    for n in range(40):
        name = kv.get("V9_STACK_LAYER%d_NAME" % n)
        if "V9_STACK_LAYER%d_COPTHICK" % n in kv:
            stack.append(({"Top Layer": "Top", "Bottom Layer": "Bottom"}.get(name, name), mm("V9_STACK_LAYER%d_COPTHICK" % n), None))
        elif "V9_STACK_LAYER%d_DIELHEIGHT" % n in kv and "Solder" not in name:
            stack.append(("dielectric", mm("V9_STACK_LAYER%d_DIELHEIGHT" % n), float(kv["V9_STACK_LAYER%d_DIELCONST" % n])))
    ok(len(stack) == len(STACK) and all((a[0] == w[1] or w[0] != "copper") and abs(a[1] - w[2]) < 0.0002 and a[2] == w[4]
                                        for a, w in zip(stack, STACK)), "the PcbDoc's stack is the agreed one", stack)

    pair = {n: [t for t in board["tracks"] if t["net"] == n] for n in USB_PAIR["nets"]}
    length = [round(sum(math.hypot(t["x2"] - t["x1"], t["y2"] - t["y1"]) for t in pair[n]), 3) for n in USB_PAIR["nets"]]
    ok({(t["layer"], round(t["width"], 3)) for v in pair.values() for t in v} == {(USB_PAIR["layer"], USB_PAIR["width"])}
       and not [v for v in board["vias"] if v["net"] in USB_PAIR["nets"]] and tuple(length) == USB_PAIR["length"],
       "USB pair: %.2f mm lines on Top, no via, %.3f and %.3f mm long" % (USB_PAIR["width"], *USB_PAIR["length"]), length)
    p, q = pair.values()
    gaps = []   # (gap, length of line it holds for), every 0.01 mm along the first line
    for t in p:
        size = math.hypot(t["x2"] - t["x1"], t["y2"] - t["y1"])
        n = max(int(size / 0.01), 1)
        for i in range(n):
            f = (i + 0.5) / n
            x, y = t["x1"] + (t["x2"] - t["x1"]) * f, t["y1"] + (t["y2"] - t["y1"]) * f
            gaps.append((min(ff.seg_point_dist(u["x1"], u["y1"], u["x2"], u["y2"], x, y) - u["width"] / 2 for u in q) - t["width"] / 2,
                         size / n))
    near, total = sum(d for g, d in gaps if abs(g - USB_PAIR["gap"]) < 0.005), sum(d for _, d in gaps)
    ok(abs(min(g for g, _ in gaps) - USB_PAIR["gap"]) < 0.002 and near / total > 0.7,
       "USB pair: smallest gap %.2f mm, held over %.1f of %.1f mm" % (USB_PAIR["gap"], near, total), min(gaps))

    edge = copper_to_edge(pcb)
    problems = edge_problems({layer: {e: v[0] for e, v in d.items()} for layer, d in edge.items()})
    ok(not problems, "copper to edge, six layers and four edges", "; ".join(problems))

    def pad_at(name, net, side, x, y):
        ref, _, num = name.partition("-")
        p = at.get((ref, num))
        return p and p["net"] == net and p["layer"] in (side, "Multi") and max(abs(p["x"] - x), abs(p["y"] - y)) < 0.006
    ok(all(pad_at(n[1], n[0], *n[2:5]) for n in (PROBE_GND,) + PROBES) and pad_at(FEEDBACK_PIN[0], FEEDBACK_PIN[1], *FEEDBACK_PIN[2:]),
       "probe points: pads, nets and places")
    ok(all({at[r, "1"]["net"], at[r, "2"]["net"]} == set(v[1:]) for r, v in FEEDBACK.items()), "R113 and R115 sit between rail and feedback pin")
    through = [v for v in board["vias"] if v["span"] == ("Top", "Bottom")]
    touching = []   # a through via land that touches (0.001 mm) an SMD pad, in plan view
    for v in through:
        hits = {}
        for p in board["pads"]:
            if p["layer"] in ("Top", "Bottom") and not is_free(p) and max(abs(p["x"] - v["x"]), abs(p["y"] - v["y"])) < 6 \
                    and ff.pad_point_dist(p, v["x"], v["y"]) - v["size"] / 2 < 0.001:
                hits.setdefault(p["layer"], []).append("%s-%s" % (p["ref"], p["pad"]))
        touching += [(v["net"], round(v["x"], 3), round(v["y"], 3), s, tuple(sorted(n, key=padkey))) for s, n in hits.items()]
    ok(sorted(touching) == sorted(TANGENT_VIAS), "the %d through vias whose land touches an SMD pad" % len(TANGENT_VIAS), sorted(touching))
    paste = attempt("X1 MP1 and MP4 have 1:1 paste", lambda: x1_slot_paste(pcb))
    ok(paste is not None and paste > 0.1, "that paste covers the slots MS1 and MS2 with %.2f mm to spare" % (paste or 0), paste)

    panel = attempt("every tab window is free, two on each long edge", lambda: measure_panel(pcb))
    if panel:
        for w in panel["windows"]:
            print("       %-5s %4.1f to %4.1f: part %.2f mm (%s, %s, %s mm high), capacitor across %s, copper %.3f mm (%s), GND %.3f mm"
                  % (w["edge"], w["from"], w["to"], *w["part"], "%.2f mm (%s)" % w["mlcc"] if w["mlcc"] else "none", *w["copper"], w["gnd"]))
        attempt("the panel text fits the form box (%d characters)" % FORM_LIMITS["Panel"], lambda: panel_form_text(panel))
        text = "\n".join(panel_lines(panel))
        ok(not [f for rx, f in NOTE_FORBIDDEN["both"] if re.search(rx, text, re.I)] and not leak_problems("panel text", text),
           "the panel text passes the notes gate")
    for key in REV4_FILES:
        attempt("Rev 4 %s has its released SHA-256" % key, lambda key=key: rev4_path(key))
    rows = {ref: was for ref, (was, _) in CPL_CHANGES.items() if was}
    old = cpl_places(rev4_rows("CPL"))
    ok(all(same_place(old.get(r), p) for r, p in rows.items()) and not [r for r, c in CPL_CHANGES.items() if not c[0] and r in old],
       "the Rev 4 side of CPL_CHANGES is the released CPL")
    old = bom_parts(rev4_rows("BOM"))
    ok(all(old.get(r) == c[0] for r, c in BOM_CHANGES.items()), "the Rev 4 side of BOM_CHANGES is the released BOM")
    ok(len(FAB_ENTRIES) == 24 and set(LDP_LAYERS) == set(DRILL_SUFFIXES) == set(DRILLS), "24 files in the fabrication ZIP")
    ok(not any(names_order(n) for n in FAB_ENTRIES + ASM_ENTRIES + (FAB_ZIP, ASM_ZIP)), "no order number in a file name")
    print("%s: %d failures" % (RELEASE_NAME, len(failed)))
    return len(failed)


def main(argv):
    sys.dont_write_bytecode = True
    if argv == ["--hash"]:
        md5, sha = digests(PCB)
        print('BOARD_MD5 = "%s"\nBOARD_SHA256 = "%s"' % (md5, sha))
        return 0
    if argv:
        print(__doc__.split("\n\n")[1])
        return 2
    return 1 if self_check() else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
