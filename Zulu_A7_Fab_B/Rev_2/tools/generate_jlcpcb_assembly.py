# -*- coding: utf-8 -*-
"""Assembly package of the Fab B Rev 2 release for PCBWay (turnkey): BOM, CPL, notes, two drawings and their ZIP.

    python -B tools/generate_jlcpcb_assembly.py                     # writes ../assembly
    python -B tools/generate_jlcpcb_assembly.py --assembly-dir DIR  # the same release into another folder
    python -B tools/generate_jlcpcb_assembly.py --form-out FILE     # where the texts for the order form go

The file keeps its old name, because other tools and documents name it. There is no JLCPCB mode any more.

SOURCES. The BOM comes from the Altium schematics; places, sides, rotations, pads and nets from the PcbDoc that
tools/release_constants.py pins; via-in-pad from tools/fab_facts.json; the connector directions from tools/mating_gate.py;
body sizes from the body gate; the copper that solder can wet from the plots in the fabrication ZIP. Names, dates, limits and
the comparison with the released Rev 4 are in release_constants.py. A number that can be measured is measured here; typed are
only data sheet limits, buying rules and what the notes ask for.

ORDER. The fabrication package comes first: this script reads its ZIP, checks that it holds the current FAB_NOTES of this board and
takes the plots from it. Nothing is written before the body, mating and parameter gates have passed. Everything is written into a
staging folder beside assembly/, read back and checked by validate(), packed, and only then moved, the ZIP last. A stopped run
leaves assembly/ as it was. The same inputs give the same bytes.

ORDER FORM. The texts for PCBWay's form go to a file outside the repository (the temporary folder, or --form-out), never into
the ZIP. release_constants.form_text() refuses a text that is too long for its box.
"""
import argparse
import csv
import json
import math
import os
import re
import struct
import sys
import tempfile
import textwrap
import zipfile
from collections import defaultdict
from itertools import combinations

sys.dont_write_bytecode = True
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"   # the gates start KiCad's python

import olefile
import pymupdf as fitz

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "route", "expert")]
import body_check
import bom_audit
import fab_facts
import mating_gate
import param_sync_gate
import release_body_gate
import release_constants as RC
import unequal_wetting
from release_constants import natkey
from route_inputs import U, kvs

ASSEMBLY = RC.ASSEMBLY         # the staging folder while main() writes
MATING = {}                    # mating_gate's result per connector, filled by main()
BODIES = {}                    # body_check's parts by side, filled by main()
ARTWORK_REFS = {"U$2", "U$3", "U$4", "U$5"}
SMALL = ("R0201", "C0201")
NON_PART_LIBS = {"DOCFIELD", "CC_BY", "CC_CC", "CC_SA", "CC_COPYRIGHT"}
ASSEMBLY_LAYER_OVERRIDES = {"X2": "Bottom"}   # its housings sit on the Bottom: its labels go on that drawing

# ---- process limits the notes, the BOM and the form texts state ----------------------------------------------------------
# X3: Molex PS-503398-002, as read in Asar_feather/Rev_4/tools/route/x3_molex/drawing_check.md. U1: AMD UG475 table 5-2.
# X1: Molex 105017-0001 data sheet, page 3 and drawing SD-105017-001. LD5: Lite-On. LD0: Everlight.
X3_PEAK, X3_ABOVE_220 = (240, 255), (20, 50)       # C, s, at its contact joints
U1_BALL, U1_BALL_S, U1_BODY = 235, 10, 260         # C at the coldest ball, for s; C at the body
U1_ABOVE_217 = 60                                  # s wanted at the balls
SOAK = "150-190 C for 60-120 s"
X3_IRON = "350 C, 3 s, at most two touches"
X3_FLATNESS = 0.02                                 # mm of board warpage across the connector
X3_LEAD_PLANE = 0.10                               # mm its leads may stand out of plane
X1_LEG = 0.60                                      # mm, length of its shell legs and pegs
FOIL, FOIL_X3, FOIL_U1 = 0.10, 0.12, 0.08          # mm, Top stencil: general, step-up, step-down
PASTE_SOLID = 0.5                                  # share of the paste volume that stays as solder
U8_WINDOWS = "50-60 %"
LD5_ESD, LD0_ESD, LD5_FLOOR = 300, 150, "within 168 h after the bag is opened, else bake 24 h at 60 C"
FEEDBACK_LOW = 55e3                                # ohm: a reading below it is a solder bridge
FEEDBACK_LIMIT = 95e3                              # ohm at R113 and R115 in circuit; feedback_checks() proves it
WETTING_LARGE = unequal_wetting.LIST_FROM          # pad areas: parts larger than 0201 are named from here on

# ---- buying ----------------------------------------------------------------------------------------------------------------
MPN_MANUFACTURER = {"GRM": "Murata", "DFE": "Murata", "BLM": "Murata", "CL05": "Samsung", "CL10": "Samsung", "CL21": "Samsung",
                    "RC0201": "Yageo", "RC0402": "Yageo"}   # the maker each part number prefix belongs to
FOOTPRINT_MPN = {   # the prefixes of the part numbers, alternates included, that fit each footprint
    "C0201": ("GRM033",), "C0402": ("GRM155", "CL05", "MSASJ105", "JMK105"), "C0603": ("GRM188", "CL10", "LMK107", "EMK107"),
    "C0805": ("GRM21", "CL21", "LMK212", "CC0805"), "R0201": ("RC0201", "RMCF0201", "ERJ-1GN"), "R0402": ("RC0402",),
    "IND2520": ("DFE2520",), "IND0603": ("BLM18",)}
# part number: approved alternates in this order. Same value, size and tolerance class, same or higher voltage (check_mpns()
# compares the value); for C165 25 V is ample, the node stays below 6 V
ALTERNATES = {
    "GRM21BR61A226ME44L": ("LMK212BJ226MG-T", "CL21A226MPQNNNE"),
    "CL21A106KPFNNNG": ("CC0805KRX5R6BB106", "LMK212BJ106KD-T"),
    "CL10A226MP8NUNE": ("LMK107BBJ226MA-T",),
    "GRM188R61C475KE11D": ("EMK107ABJ475KA-T",),
    "MSASJ105BB5475MFNA01": ("JMK105BBJ475MV-F",),
    "GRM155R61A105KE15D": ("CL05A105KA5NQNC",),
    "GRM0335C1H331JE01D": ("GRM0335C1E331JA01D",),
    "RC0201FR-07845RL": ("RMCF0201FT845R", "ERJ-1GNF8450C"),
    "RC0201FR-072K21L": ("RMCF0201FT2K21",),
    "RC0201FR-0715KL": ("RMCF0201FT15K0",),
}
U1_MPN = "XC7A35T-2CPG236I"
ALTERNATE_REMARKS = {"GRM0335C1E331JA01D": "25 V, approved for this position"}
U1_ALTERNATES = ("XC7A35T-2CPG236C", "XC7A35T-1CPG236I", "XC7A35T-1CPG236C")
X3_MPN, X3_PATTERN = "503398-1892", "MOLEX-503398-1892"
SERIES_R_MPN, SERIES_R_REFS = "RC0201FR-0722RL", [f"R{i}" for i in range(119, 135)]   # SDRAM data lines

PCBWAY_COLUMNS = ["Item #", "Designator", "Qty", "Manufacturer", "Mfg Part #", "Description / Value", "Package/Footprint",
                  "Type", "Your Instructions / Notes"]
PACKAGE_NAMES = {   # footprint names that are not package names, spelled out for the buyer
    "742C043": "CTS 742C043: 2-element concave resistor array, 1.6 x 1.6 mm, 0.8 mm pitch",
    "742C083": "CTS 742C083: 4-element concave resistor array, 3.2 x 1.6 mm, 0.8 mm pitch",
    "742C163": "CTS 742C163: 8-element concave resistor array, 6.4 x 1.6 mm, 0.8 mm pitch",
    "32X25": "3.2 x 2.5 mm SMD oscillator",
    "IND2520": "2520 SMD inductor, 2.5 x 2.0 mm",
    "IND0603": "0603 SMD ferrite bead",
    "LED0603": "0603 SMD LED",
    "EVERLIGHT-19-337": "1.6 x 1.6 mm SMD RGB LED (Everlight 19-337 land)",
    "XC7A35T-CPG236": "CPG236 BGA, 10 x 10 mm, 0.5 mm pitch",
    "FT2232HQ-QFN64": "QFN-64, 9 x 9 mm body, 0.5 mm pitch, 4.20 mm exposed pad (pad EP)",
    "TSOPII-54": "TSOP-II-54, 400 mil, 0.8 mm pitch",
    "SOIC-8_208MIL": "SOIC-8, 208 mil (5.3 mm) body",
    "MSOP-8_3X3_P0.65": "MSOP-8, 3 x 3 mm body, 0.65 mm pitch",
    "QFN28-UFD-4X5": "QFN-28 (ADI UFD), 4 x 5 mm, 0.5 mm pitch, exposed pad (pin 29)",
    "SOT23-5": "SOT-23-5",
    "MOLEX-105017-0001": "Molex 105017 micro-USB-B, SMT with plated slots and holes",
    X3_PATTERN: "Molex 503398 microSD push-push socket, SMT, 13.1 x 14.05 mm, 1.28 mm high",
    "JST-S2B-PH-SM4-TB": "JST PH 2-pin side-entry SMT header, 2.0 mm pitch",
    "JST-SM04B-SRSS-TB": "JST SH 4-pin side-entry SMT header, 1.0 mm pitch",
    "2X06": "2x6 2.54 mm female header, through-hole",
    "PTS810": "C&K PTS810 SMT tactile switch, 4.2 x 3.2 mm",
}
DESCRIPTION_OVERRIDES = {   # where the schematic's SPEC is mostly design commentary
    X3_MPN: "microSD card socket, push-push, 8 contacts, SMT, 1.28 mm high",
    "ECS-3225SMV-120-FP-TR": "12 MHz HCMOS SMD oscillator, +-10 ppm, 1.62-3.63 V, 3.2 x 2.5 mm",
    "LTC3556EUFD#PBF": "USB power manager with PowerPath, 4.2 V Li-ion charger, two 400 mA buck regulators and a 1 A buck-boost, "
                       "QFN-28 4 x 5 mm (UFD), exposed pad",
    "SC189ASKTRT": "1.5 A synchronous buck regulator, fixed 1.0 V output, SOT-23-5",
    "SM04B-SRSS-TB(LF)(SN)": "JST SH 1.0 mm, 4 circuits, side-entry SMT header with fixing tabs (STEMMA QT / Qwiic)",
    "LTST-C191KGKT": "green 0603 SMD indicator LED",
    "LTST-C191KRKT": "red 0603 SMD indicator LED",
    "LTST-C191KSKT": "yellow 0603 SMD indicator LED",
    "LTST-C191TBKT-5A": "blue 0603 SMD indicator LED, 470-475 nm, VF 2.65-3.05 V at 5 mA",
    "742C163101JP": "8 x 100 ohm +-5% isolated concave resistor array, 6.4 x 1.6 mm, 0.8 mm pitch",
    "MSASJ105BB5475MFNA01": "4.7uF X5R 6.3V +-20% 0402 MLCC, 0.65 mm max",
}
MSL = "Moisture sensitive: follow the MSL label."
LINE_NOTES = {   # part number: the instruction in its BOM line
    U1_MPN: f"Buy this number. If it cannot be had, approved in this order: {', '.join(U1_ALTERNATES)}. One part number for the "
            f"whole order; name it in the quote. AMD-authorized distributors only, no broker stock. X-ray every board. {MSL}",
    "FT2232HQ-REEL": "FT2232HQ-TRAY is the same part. FTDI-authorized distributors only (clones exist); report any other source "
                     f"before you buy. Exposed pad EP: the paste layer already has nine windows, do not reduce it further. {MSL}",
    "AS4C32M16SB-7TCN": MSL,
    "W25Q128JVSIQ": MSL,
    "LTC3556EUFD#PBF": "Bottom side. LTC3556EUFD#TRPBF (tape and reel) is the same part. Exposed pad 29: windowpane paste, "
                       f"{U8_WINDOWS}. {MSL}",
    "SC189ASKTRT": "U7 = 1.0 V FPGA core supply (the only SOT-23-5 on the board). Check the joint of lead 4 on every board before any "
                   "power (see notes).",
    "DFE252012F-2R2M=P2": "L1, L2, L9 = 2.2 uH. Look-alike bodies: L3 is 1.5 uH and L8 3.3 uH. Load each position from its own "
                          "reel.",
    "DFE252010P-1R5M=P2": "L3 = 1.5 uH. Look-alike of L1, L2, L8 and L9: load from its own reel.",
    "DFE252012F-3R3M=P2": "L8 = 3.3 uH. Look-alike of L1, L2, L3 and L9: load from its own reel.",
    "MSASJ105BB5475MFNA01": "Must stay 4.7 uF: core supply capacitor of the USB chip.",
    "RC0201FR-07150KL": "R113: check both joints on every board before any power (see notes).",
    "RC0201FR-07324KL": "R115: check both joints on every board before any power (see notes).",
    SERIES_R_MPN: "Series resistors of the SDRAM data bus. No substitute in value or package. Place them exactly as in the CPL.",
    "GRM0335C1H331JE01D": "The number on the BOM of 2026-12-11 had a wrong suffix. Buy this one.",
}
LED_LINE_NOTES = {   # added to the polarity text
    "LTST-C191TBKT-5A": f" Order the -5A version (graded at 5 mA), not the plain LTST-C191TBKT. ESD sensitive ({LD5_ESD} V HBM): "
                        f"ground operators and tools. Solder {LD5_FLOOR}.",
}
LD0_NOTE = ("Water-clear lens. Polarity: cathodes on the {side} side, the column with the cathode mark (pads 2, 4, 6 of the "
            "board; some data sheet revisions number them 1, 2, 3: follow the mark). The red bar on the drawing and the white "
            f"dot on the board mark that column. A part turned by 180 degrees fits but stays dark. ESD sensitive ({LD0_ESD} V "
            "HBM). LCSC stocks it.")
EDGE_LINE_NOTES = {   # part number: (designator, text); the edge words come from the mating gate
    X3_MPN: ("X3", "microSD socket, {side} side, NEW since the release of 2026-12-11. Card opening to the {edge} ({compass}) board edge, rotation "
                   "{rot}. One reflow, together with U1: "
                   f"{X3_PEAK[0]}-{X3_PEAK[1]} C peak, {X3_ABOVE_220[0]}-{X3_ABOVE_220[1]} s above 220 C at its joints. Do not "
                   "wash. No card in it during soldering."),
    "105017-0001": ("X1", "Micro-USB, {side} side, opening to the {compass} edge. Rated for ONE reflow: Top side pass only. "
                          "Shell legs in the slots MS1 and MS2: pin-in-paste, touch-up from the Top only (see notes)."),
    "S2B-PH-SM4-TB(LF)(SN)": ("X4", "Side-entry SMT, {side} side: plug opening to the {compass} edge. Pin 1 (the {pin1} "
                                    "contact, red dot on the drawing, white dot on the board) is battery +, pin 2 is GND."),
    "SM04B-SRSS-TB(LF)(SN)": ("X5", "Side-entry SMT, {side} side: plug opening to the {compass} edge. Pin 1 (the {pin1} "
                                    "contact, red dot on the drawing, white dot on the board) is GND."),
}

# ---- parts that are bought but not soldered: one BOM line each, holes stay empty -------------------------------------------
LOOSE_PARTS = {   # designator: (part number, maker, quantity per board, what, description, package, extra text of the BOM line)
    "J1": ("PPTC062LFBN-RC", "Sullins", 1, "header", "2x6 female header, 2.54 mm pitch, through-hole, 12 way (Pmod)",
           "2x6 2.54 mm female header, through-hole", ""),
    "X2": ("PRPC010SAAN-RC", "Sullins", 4, "strips", "1x10 male breakaway header strip, 2.54 mm pitch, 0.64 mm square pins, "
                                                     "gold flash",
           "1x10 through-hole strip", " (one strip each for X2 pins 1-10, 11-20, 21-30 and 31-40)"),
}
X2_RUNS = [(1, 10), (11, 20), (21, 30), (31, 40)]   # the pins of the four strips; check_parts() holds them to the pads
LOOSE_TYPE = "Ship loose"
LOOSE_NOTE = ("SHIP LOOSE - do not solder. Buy {qty} per assembled board and pack {qty} with each assembled "
              "board{extra}. {ref}'s {holes} plated holes stay EMPTY: no paste, no solder. We solder the {what} ourselves. Not "
              "in the CPL.")
DNS_NOTE = "DNS - do not populate, do not buy. Bare plated holes: no paste, no solder."
LOOSE_LEGEND = ('Dashed grey outline + red "DNP" label = not placed (DNS); red "holes left empty" label = header shipped loose.')
FIT_WORDS = re.compile(r"solder|\bfit|\bmount|populat|\binstall|\binsert", re.I)   # never asked for a loose part


# ---- small helpers -----------------------------------------------------------------------------------------------------
def clean(value):
    return " ".join((value or "").split())


def join_and(items):
    items = [str(i) for i in items]
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def by_ref(refs):
    return sorted(refs, key=natkey)


def refuse(faults, what):
    """ValueError with every fault of the list, if there is one."""
    if faults:
        raise ValueError(what + ": " + "; ".join(faults))


def configure():
    """(assembly folder, file for the order form texts) from the command line."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--assembly-dir", default=RC.ASSEMBLY, help="folder of the release files")
    parser.add_argument("--form-out", default=os.path.join(tempfile.gettempdir(), RC.RELEASE_PREFIX + "_order_form.txt"),
                        help="file for the texts of the order form, outside the repository")
    args = parser.parse_args()
    form = os.path.abspath(args.form_out)
    folder = os.path.dirname(form)
    while folder != os.path.dirname(folder):
        if os.path.exists(os.path.join(folder, ".git")) or os.path.normcase(folder) == os.path.normcase(RC.FAB_B):
            parser.error("--form-out must lie outside the repository")
        folder = os.path.dirname(folder)
    return os.path.abspath(args.assembly_dir), form


# ---- board and schematics ------------------------------------------------------------------------------------------------
def read_board():
    """(component records by designator, pads with a designator, white dots {designator: (x, y)}). Pad sizes turned with the pad."""
    ole = olefile.OleFileIO(RC.PCB)
    records = kvs(ole, "Components6/Data", "SOURCEDESIGNATOR=")
    dots = {}
    for arc in fab_facts.simple_records(ole.openstream("Arcs6/Data").read(), 1):
        owner = records.get(struct.unpack_from("<H", arc, 7)[0])
        x, y, radius = (v * U for v in struct.unpack_from("<3i", arc, 13))
        if arc[0] in (33, 34) and owner and radius < 0.15:   # the two overlays; the dots are arcs of 0.1 mm radius
            dots[owner["SOURCEDESIGNATOR"]] = (x, y)
    outline = next(iter(kvs(ole, "Board6/Data", "VX0=").values()))
    ole.close()
    corners = [tuple(float(outline[f"V{a}{k}"].removesuffix("mil")) * 0.0254 for a in "XY")
               for k in range(sum(1 for key in outline if re.fullmatch(r"VX\d+", key)))]
    x0, y0, x1, y1 = RC.OUTLINE
    if {(round(x, 3), round(y, 3)) for x, y in corners} != {(x, y) for x in (x0, x1) for y in (y0, y1)}:
        raise ValueError(f"the board outline is not the {RC.BOARD_WIDTH:.2f} x {RC.BOARD_HEIGHT:.2f} mm rectangle: {corners}")
    pads = []
    for pad in fab_facts.read_board(RC.PCB)["pads"]:
        if RC.is_free(pad):
            continue                    # the fiducials
        turned = round(pad["rot"]) % 180 == 90
        pads.append({"ref": pad["ref"], "pad": pad["pad"], "layer": pad["layer"], "net": pad["net"], "x": pad["x"], "y": pad["y"],
                     "sx": pad["sy" if turned else "sx"], "sy": pad["sx" if turned else "sy"], "hole": pad["hole"],
                     "round": all(size[2] == 1 for size in pad["size"].values())})
    return {record["SOURCEDESIGNATOR"]: record for record in records.values()}, pads, dots


def component_geometry(components, pads):
    grouped = defaultdict(list)
    for pad in pads:
        grouped[pad["ref"]].append(pad)
    geometry = {}
    for ref, component in components.items():
        if ref in ARTWORK_REFS:
            continue
        own = grouped.get(ref)
        if not own:
            raise ValueError(f"{ref} has no PCB pads")
        boxes = [pad_box(pad) for pad in own]
        x0, y0 = (min(box[k] for box in boxes) for k in (0, 1))
        x1, y1 = (max(box[k] for box in boxes) for k in (2, 3))
        pcb_layer = "Bottom" if component.get("LAYER") == "BOTTOM" else "Top"
        geometry[ref] = {
            "ref": ref, "footprint": component.get("PATTERN", ""), "layer": ASSEMBLY_LAYER_OVERRIDES.get(ref, pcb_layer),
            "rotation": int(round(float(component.get("ROTATION", "0")))) % 360, "x": (x0 + x1) / 2, "y": (y0 + y1) / 2,
            "bbox": (x0, y0, x1, y1), "pads": own, "at": {pad["pad"]: pad for pad in own},
            "has_smd": any(pad["hole"] <= 1e-6 for pad in own)}
    return geometry


def pad_box(pad):
    return pad["x"] - pad["sx"] / 2, pad["y"] - pad["sy"] / 2, pad["x"] + pad["sx"] / 2, pad["y"] + pad["sy"] / 2


def box_gap(a, b):
    """Distance of two rectangles, 0 if they touch or overlap."""
    return math.hypot(max(a[0] - b[2], b[0] - a[2], 0.0), max(a[1] - b[3], b[1] - a[3], 0.0))


def disc_gap(cx, cy, rect):
    """Distance from (cx, cy) to the nearest point of a rectangle, 0 inside it."""
    return box_gap((cx, cy, cx, cy), tuple(rect))


def schematic_parts():
    return {ref: part for ref, part in bom_audit.load_components().items() if part["lib"] not in NON_PART_LIBS}


def param(parts, ref, name):
    return clean(parts[ref]["params"].get(name))


def dns_refs(parts):
    return {ref for ref in parts if param(parts, ref, "DNS") == "Yes"}


def fitted_refs(parts):
    """Placed and soldered by the assembler: neither DNS nor shipped loose."""
    return set(parts) - dns_refs(parts) - set(LOOSE_PARTS)


# ---- checks on the parts ---------------------------------------------------------------------------------------------------
def scaled(digits, letter, rest):
    """'2', 'K', '21' -> 2210: the way Yageo and Stackpole write a resistance."""
    return float(f"{digits}.{rest or 0}") * (1e3 if letter == "K" else 1)


def code3(code):
    """An EIA value code: '104' -> 100000, '4R7' -> 4.7."""
    return float(code.replace("R", ".")) if "R" in code else float(code[:2]) * 10 ** int(code[2])


MPN_VALUE = (   # pattern of a part number: (kind, value it encodes in ohm, F or H)
    (r"RC0[24]0[12]FR-07(\d+)([RK])(\d*)L", lambda m: ("R", scaled(*m.groups()))),
    (r"RMCF0201FT(\d+)([RK])(\d*)", lambda m: ("R", scaled(*m.groups()))),
    (r"ERJ-1GNF(\d{3})(\d)C", lambda m: ("R", float(m.group(1)) * 10 ** int(m.group(2)))),
    (r"742C\d{3}(\d{3})JP", lambda m: ("R", code3(m.group(1)))),
    (r"GRM(?:03|15|18|21)\w{3}\d\w(\d\d[\dR])\w+", lambda m: ("C", code3(m.group(1)) * 1e-12)),
    (r"CL\d\d\w(\d{3})\w+", lambda m: ("C", code3(m.group(1)) * 1e-12)),
    (r"MSASJ105\w{3}(\d{3})\w+", lambda m: ("C", code3(m.group(1)) * 1e-12)),
    (r"[LEJ]MK\d{3}[A-Z]+(\d{3})[KM][\w-]+", lambda m: ("C", code3(m.group(1)) * 1e-12)),
    (r"CC\d{4}\w+?(\d{3})", lambda m: ("C", code3(m.group(1)) * 1e-12)),
    (r"DFE\d{6}\w-(\d)R(\d)M=P2", lambda m: ("L", float(f"{m.group(1)}.{m.group(2)}") * 1e-6)),
)


def mpn_value(mpn):
    """(kind, value) that a part number encodes, None if its series is not in MPN_VALUE."""
    for pattern, read in MPN_VALUE:
        m = re.fullmatch(pattern, mpn)
        if m:
            return read(m)
    return None


def stated_value(kind, text):
    """The value in a schematic Comment ('4.7K', '0.1uF', '2.2uH'), None if it is not readable."""
    m = re.match({"R": r"([\d.]+)([kK]?)", "C": r"([\d.]+)([pnu])F", "L": r"([\d.]+)(u)H"}[kind], text)
    return m and float(m.group(1)) * {"": 1, "k": 1e3, "p": 1e-12, "n": 1e-9, "u": 1e-6}[m.group(2).lower()]


def check_mpns(parts):
    """Every fitted part has a part number and a maker; the number's series belongs to the maker and the footprint; the value it
    encodes is the schematic's; every approved alternate has the same value and size."""
    bad = []
    for ref in by_ref(fitted_refs(parts)):
        mpn, maker, fp = param(parts, ref, "MANF#"), param(parts, ref, "MANF"), parts[ref]["fp"]
        if not mpn or not maker:
            bad.append(f"{ref} has no MANF# or MANF")
            continue
        want = next((m for prefix, m in MPN_MANUFACTURER.items() if mpn.startswith(prefix)), maker)
        if want != maker:
            bad.append(f"{ref} {mpn} is made by {want}, the schematic says {maker}")
        value = mpn_value(mpn)
        for number in (mpn,) + ALTERNATES.get(mpn, ()):
            if not number.startswith(FOOTPRINT_MPN.get(fp, "")):
                bad.append(f"{ref}: {number} is no {fp} part")
            if mpn in ALTERNATES and mpn_value(number) is None:
                bad.append(f"{ref}: no value readable in {number}")
        if value:
            stated = stated_value(value[0], param(parts, ref, "Comment"))
            if not stated or abs(stated - value[1]) > 1e-3 * value[1]:
                bad.append(f"{ref} {mpn} encodes {value[1]:g}, the Comment says '{param(parts, ref, 'Comment')}'")
            for number, other in ((a, mpn_value(a)) for a in ALTERNATES.get(mpn, ())):
                if other and (other[0] != value[0] or abs(other[1] / value[1] - 1) > 1e-3):
                    bad.append(f"{ref}: alternate {number} is not the value of {mpn}")
    used = {param(parts, ref, "MANF#") for ref in fitted_refs(parts)}
    bad += [f"{mpn} has a note or an alternate in this script but is on no fitted part"
            for mpn in sorted(set(ALTERNATES) | set(LINE_NOTES) | set(LED_LINE_NOTES) | set(EDGE_LINE_NOTES)) if mpn not in used]
    series = {ref for ref in parts if param(parts, ref, "MANF#") == SERIES_R_MPN}
    if series != set(SERIES_R_REFS):
        bad.append(f"{SERIES_R_MPN} is on {by_ref(series)}, not on R119 to R134")
    refuse(bad, "part numbers")


def x2_runs(geometry):
    """X2's strips as the board has them: [(first pin, last pin)], a row of pads split where the 2.54 mm pitch is interrupted."""
    rows, runs = defaultdict(list), []
    for pad in geometry["X2"]["pads"]:
        rows[round(pad["y"], 2)].append(pad)
    for pads in rows.values():
        pads.sort(key=lambda p: p["x"])
        run = [pads[0]]
        for pad in pads[1:] + [None]:
            if pad is None or pad["x"] - run[-1]["x"] > 2.54 * 1.5:
                pins = sorted(int(p["pad"]) for p in run)
                if pins != list(range(pins[0], pins[-1] + 1)):
                    raise ValueError(f"X2 strip pins are not consecutive: {pins}")
                runs.append((pins[0], pins[-1]))
                run = []
            run.append(pad)
    return sorted(runs)


def check_parts(parts, geometry):
    """Footprints agree between schematic and board; the loose parts are what the schematic buys, through-hole only, and nothing else
    is left for through-hole assembly; X2's strips fit its pads."""
    bad = [f"{ref}: footprint {part['fp']} in the schematic, {geometry[ref]['footprint']} on the board"
           for ref, part in parts.items() if (part["fp"] or "") != geometry[ref]["footprint"]]
    if set(LOOSE_PARTS) != RC.FITTED_LATER or dns_refs(parts) != RC.NOT_FITTED:
        bad.append(f"loose {sorted(LOOSE_PARTS)} or DNS {sorted(dns_refs(parts))} is not what release_constants.py says")
    for ref, (mpn, maker, qty, *_) in LOOSE_PARTS.items():
        want = mpn if qty == 1 else f"{qty}x {mpn}"
        got = param(parts, ref, "MANF"), param(parts, ref, "MANF#")
        if got != (maker, want) or param(parts, ref, "DNS") == "Yes":
            bad.append(f"{ref} is {got[0]} {got[1]} in the schematic, LOOSE_PARTS says {maker} {want}")
        if geometry[ref]["has_smd"]:
            bad.append(f"loose part {ref} has SMD pads")
    if x2_runs(geometry) != X2_RUNS or len(X2_RUNS) != LOOSE_PARTS["X2"][2]:
        bad.append(f"X2's pads form the strips {x2_runs(geometry)}, not {X2_RUNS}")
    bad += [f"{ref} is a through-hole part and would be placed: ship it loose or make it DNS"
            for ref in by_ref(fitted_refs(parts)) if not geometry[ref]["has_smd"]]
    if geometry["X3"]["footprint"] != X3_PATTERN or param(parts, "X3", "MANF#") != X3_MPN:
        bad.append(f"X3 is {param(parts, 'X3', 'MANF#')} on {geometry['X3']['footprint']}; the notes are written for {X3_MPN}")
    refuse(bad, "parts")


# ---- resistor network ------------------------------------------------------------------------------------------------------
def resistor_network(parts, geometry):
    """[(designator, net, net, ohm)] of every fitted resistor and array element (pad k to pad n+1-k). Inductors and ferrite beads
    count as 0.001 ohm. LEDs, capacitors and chips are left out."""
    out = []
    for ref in by_ref(fitted_refs(parts)):
        kind = ref[0]
        if kind not in "RL" or not ref[1:].isdigit():
            continue
        at, value = geometry[ref]["at"], 0.001
        if kind == "R":
            value = mpn_value(param(parts, ref, "MANF#"))[1]
        n = len(at)
        if set(at) != {str(k + 1) for k in range(n)} or n % 2:
            raise ValueError(f"{ref} has the pads {sorted(at)}: no resistor network")
        out += [(ref, at[str(k)]["net"], at[str(n + 1 - k)]["net"], value) for k in range(1, n // 2 + 1)]
    return out


def to_ground(net, network, without=()):
    """Resistance from a net to GND through the network, None without a path. Every other net is eliminated (star-mesh)."""
    g = defaultdict(lambda: defaultdict(float))
    for ref, a, b, ohm in network:
        if ref not in without and a != b and a and b:
            g[a][b] += 1 / ohm
            g[b][a] += 1 / ohm
    for node in [n for n in g if n not in (net, "GND")]:
        near = g.pop(node)
        for other in near:
            del g[other][node]
        total = sum(near.values())
        for a, b in combinations(near, 2):
            g[a][b] += near[a] * near[b] / total
            g[b][a] += near[a] * near[b] / total
    return 1 / g[net]["GND"] if "GND" in g[net] else None


def probe_table(parts, geometry):
    """[(net, pad, side, x, y, ohm or None)] of the first article's resistance check: release_constants.PROBES, each held to the
    board's net and to the value of the resistor network."""
    network, bad = resistor_network(parts, geometry), []
    for net, pad, side, x, y, ohm in (RC.PROBE_GND + (0,),) + RC.PROBES:
        ref, name = pad.split("-")
        p = geometry[ref]["at"][name]
        if p["net"] != net or max(abs(p["x"] - x), abs(p["y"] - y)) > 0.006 or p["layer"] not in (side, "Multi"):
            bad.append(f"{pad} is {p['net']} at {p['x']:.3f} / {p['y']:.3f}, not {net} at {x:.3f} / {y:.3f}")
        got = 0 if net == "GND" else to_ground(net, network)
        if (got is None) != (ohm is None) or got and abs(got / ohm - 1) > 0.005:
            bad.append(f"{net} to GND is {got and round(got)} ohm by the netlist, release_constants.py says {ohm}")
    refuse(bad, "resistance check")
    return RC.PROBES


def feedback_checks(parts, geometry):
    """The unpowered check of the two upper feedback resistors, in circuit: [(designator, value, rail, rail point, feedback point,
    good ohm, least ohm with an open joint)]. The rail is joined to GND for it: otherwise the chips and the bulk capacitors of the rail,
    which nobody knows, lie in series with the lower resistor. Then good joints read R1 || R2, and an open one leaves R1 or R2 alone.
    FEEDBACK_LIMIT must lie between them."""
    network, points, out = resistor_network(parts, geometry), {p[0]: p for p in RC.PROBES}, []
    for ref, (text, rail, feedback) in RC.FEEDBACK.items():
        ohm = next(r for name, a, b, r in network if name == ref and {a, b} == {rail, feedback})
        lower = to_ground(feedback, network, without={ref})
        if abs(ohm - stated_value("R", text)) > 1 or lower is None:
            raise ValueError(f"{ref} is {ohm:.0f} ohm from {rail} to {feedback}, release_constants.py says {text}")
        good, broken = ohm * lower / (ohm + lower), min(ohm, lower)
        if not FEEDBACK_LOW < good * 0.95 or not good * 1.05 < FEEDBACK_LIMIT < broken * 0.95:
            raise ValueError(f"{ref}: good joints read {good:.0f} ohm, an open one {broken:.0f} ohm: "
                             f"{FEEDBACK_LIMIT:.0f} ohm does not tell them apart")
        below = next(name for name, a, b, _ in network if name != ref and {a, b} == {feedback, "GND"})
        pad = next(p for p in geometry[below]["pads"] if p["net"] == feedback)
        out.append((ref, text, rail, points[rail], (f"{below}-{pad['pad']}", geometry[below]["layer"], pad["x"], pad["y"]), good, broken))
    return out


# ---- measured on the board and on the plots ----------------------------------------------------------------------------------
def load_facts():
    """tools/fab_facts.json, held to its schema, to the pinned board and to 'no through via in an SMD pad'."""
    try:
        with open(RC.FACTS, encoding="utf-8") as handle:
            facts = json.load(handle)
    except OSError:
        raise ValueError("no tools/fab_facts.json: run tools/fab_facts.py") from None
    return RC.check_facts(facts)


def fab_package():
    """{extension: bytes} of the copper, mask and paste plots in the fabrication ZIP. ValueError unless the ZIP is complete, carries
    the FAB_NOTES that lie beside it, and those describe the pinned board."""
    zip_path, notes_path = (os.path.join(RC.FABRICATION, name) for name in (RC.FAB_ZIP, RC.FAB_NOTES))
    for path in (zip_path, notes_path):
        if not os.path.isfile(path):
            raise ValueError(f"no fabrication/{os.path.basename(path)}: build the fabrication package first")
    with zipfile.ZipFile(zip_path) as archive:
        names = archive.namelist()
        if sorted(names) != sorted(RC.FAB_ENTRIES) or archive.testzip() is not None:
            raise ValueError(f"{RC.FAB_ZIP} is damaged or has other files than the release: missing "
                             f"{sorted(set(RC.FAB_ENTRIES) - set(names))}, extra {sorted(set(names) - set(RC.FAB_ENTRIES))}")
        with open(notes_path, "rb") as handle:
            notes = handle.read()
        if archive.read(RC.FAB_NOTES) != notes:
            raise ValueError(f"{RC.FAB_ZIP} does not carry the {RC.FAB_NOTES} that lies beside it")
        if RC.BOARD_SHA256.encode() not in notes.upper():
            raise ValueError(f"{RC.FAB_NOTES} describes another board: the SHA-256 of the pinned PcbDoc is not in it")
        return {ext: archive.read(f"{RC.BASE}.{ext}") for ext in ("GTL", "GBL", "GTS", "GBS", "GTP", "GBP")}


def wetting(plots, geometry, fitted, sided):
    """{designator: difference of the two ends in pad areas} to name in the notes: the 0201 parts of unequal_wetting's list, and from
    WETTING_LARGE on the larger parts and the 0201 parts that the notes do not name for a one-sided laser via (sided) anyway, the most
    unequal first."""
    measured = unequal_wetting.measure(plots["GTL"], plots["GBL"], plots["GTS"], plots["GBS"], RC.PCB)
    small = {ref for ref in fitted if geometry[ref]["footprint"] in SMALL}
    if small - set(measured) or any(measured[ref][1] != geometry[ref]["layer"] for ref in small):
        raise ValueError(f"unequal wetting not measured on {by_ref(small - set(measured)) or 'the right side'}")
    problem = unequal_wetting.problem(measured)
    if problem:
        raise ValueError(problem)
    return {ref: measured[ref][0] for ref in unequal_wetting.unequal(measured, WETTING_LARGE)
            if ref in fitted and (ref not in small or ref not in sided or measured[ref][0] >= unequal_wetting.CUT)}


def one_sided(facts, geometry, fitted):
    """The two-pad 0201 parts with a laser via in one pad only: the via leads the heat of that end into a plane."""
    ends = defaultdict(set)
    for e in facts["via_in_pad"]:
        ends[e["ref"]].add(e["pad"])
    return by_ref(ref for ref, pads in ends.items() if ref in fitted and geometry[ref]["footprint"] in SMALL and len(pads) == 1)


def paste(plots, geometry):
    """{'U2': (windows, share of the pad), 'U8': share, 'MP1': mm2} from the paste plots, after proving what the notes say: one
    opening of the pad's size on every SMD pad, except U2's exposed pad."""
    read = {side: unequal_wetting.read_gerber(plots[ext], f"{RC.BASE}.{ext}").shapes
            for side, ext in (("Top", "GTP"), ("Bottom", "GBP"))}
    bad = []
    for item in geometry.values():
        for pad in item["pads"]:
            if pad["layer"] not in read or (pad["ref"], pad["pad"]) == ("U2", "EP"):
                continue
            box = pad_box(pad)
            if not any(max(abs(a - b) for a, b in zip(shape.box, box)) < 0.005 for shape in read[pad["layer"]]):
                bad.append(f"{pad['ref']}-{pad['pad']}")
    refuse(bad and [f"{len(bad)} pads, first {', '.join(bad[:5])}"], "pads without a 1:1 paste opening")

    def share(ref, name):
        """(openings inside the pad, share of its area they cover)"""
        pad = geometry[ref]["at"][name]
        box = pad_box(pad)
        inside = [s for s in read[pad["layer"]] if disc_gap((s.box[0] + s.box[2]) / 2, (s.box[1] + s.box[3]) / 2, box) == 0]
        return len(inside), float(unequal_wetting.render(inside, box, 0.005)[0].mean())
    mp1 = geometry["X1"]["at"]["MP1"]
    return {"U2": share("U2", "EP"), "U8": share("U8", "29"), "MP1": share("X1", "MP1")[1] * mp1["sx"] * mp1["sy"]}


def nearest_pad(geometry, ref, fitted):
    """(mm, 'REF-PAD'): the pad of another fitted part nearest to ref's pads, on ref's side."""
    side = geometry[ref]["layer"]
    own = [pad_box(p) for p in geometry[ref]["pads"] if p["layer"] == side]
    return min((min(box_gap(pad_box(p), box) for box in own), f"{p['ref']}-{p['pad']}")
               for other in fitted if other != ref for p in geometry[other]["pads"] if p["layer"] == side)


def tight_pads(facts, geometry):
    """(mm, [(pad, pad)]): the thinnest mask bridge between two pads of a side, and the pairs of two nets that have it. More than one
    bridge size, or none between two nets, is refused: the sentence in the notes names one size."""
    pairs, size = [], set()
    for bridge in facts["mask_bridges"].values():
        for pair in bridge["where"]:
            ends = sorted(pair.split(" / "), key=lambda name: natkey(name.split("-")[0]))
            nets = {geometry[ref]["at"][pad]["net"] for ref, pad in (name.split("-") for name in ends)}
            if len(nets) == 2:
                pairs.append(tuple(ends))
                size.add(f"{bridge['min']:.2f}")
    if len(size) != 1:
        raise ValueError(f"the thinnest mask bridges between two nets measure {by_ref(size) or 'nothing'} mm: change their text")
    return size.pop(), sorted(pairs, key=lambda pair: [natkey(name.split("-")[0]) for name in pair])


def under_body(geometry, ref, fitted):
    """The fitted parts of the other side with a pad below ref's body."""
    side = geometry[ref]["layer"]
    body = BODIES[side][ref]["body"][0]
    return by_ref({p["ref"] for other in fitted for p in geometry[other]["pads"]
                   if p["layer"] not in (side, "Multi") and box_gap(pad_box(p), body) == 0})


def mating_edge(ref):
    """(edge word, gate result) of an edge connector, from the mating gate on this board: no opening direction is ever typed."""
    try:
        return mating_gate.opening_edge(MATING, ref)
    except RuntimeError as exc:
        raise ValueError(str(exc)) from None


def pin_side(geometry, ref, first, last):
    """'south' if pad `first` lies south of pad `last`, and so on for the longer of the two directions."""
    a, b = (geometry[ref]["at"][n] for n in (first, last))
    dx, dy = b["x"] - a["x"], b["y"] - a["y"]
    return ("west" if dx > 0 else "east") if abs(dx) > abs(dy) else "south" if dy > 0 else "north"


def x3_facts(geometry, dots):
    """X3 at its edge: the words and numbers of its section, from the mating gate, its table, the body gate and the board."""
    word, result = mating_edge("X3")
    item, front = geometry["X3"], -max(result["face_out"])
    x0, y0, x1, y1 = BODIES[item["layer"]]["X3"]["body"][0]
    card = mating_gate.load_table()["footprints"][X3_PATTERN]["card_out"]
    if abs(card["ejected"] - front - result["grip_out"]) > 0.002:
        raise ValueError("X3: the card positions in tools/mating.json do not agree with the mating gate")
    end = pin_side(geometry, "X3", "1", "8")
    dot = dots.get("X3")
    if dot is None or (dot[1] < (y0 + y1) / 2) != (end == "south"):
        raise ValueError(f"X3's white dot {dot} is not at its {end} end")
    return {"word": word, "compass": result["edge_compass"], "front": front, "end": end, "dot": dot,
            "housing": ((x0 + x1) / 2, (y0 + y1) / 2), "card": {state: mm - front for state, mm in card.items()}}


def led_sides(geometry):
    """{designator: (side of pad K, its x)} of the two-pad LEDs."""
    out = {}
    for ref, item in geometry.items():
        if set(item["at"]) == {"A", "K"}:
            out[ref] = (pin_side(geometry, ref, "K", "A").upper(), item["at"]["K"]["x"])
    return out


def ld0_side(geometry):
    """Where LD0's cathode column (pads 2, 4, 6) lies from its anodes."""
    return pin_side(geometry, "LD0", "4", "3").upper()


# LEDs with several dies: the drawings bar the cathode column instead of dotting pad 1, an anode
LED_CATHODE_PADS = {"EVERLIGHT-19-337": ("2", "4", "6")}


def pin_one_refs(geometry, fitted):
    """The placed parts that the drawings mark with a red dot at pad 1 or A1: more than two pads and no cathode column."""
    return by_ref(ref for ref in fitted if len(geometry[ref]["at"]) > 2 and {"1", "A1"} & set(geometry[ref]["at"])
                  and geometry[ref]["footprint"] not in LED_CATHODE_PADS)


# ---- BOM and CPL -----------------------------------------------------------------------------------------------------------
def buyer_spec(spec):
    """The schematic SPEC without the design commentary some parts carry (calculations after ' -- ', sourcing history, data sheet page
    references), cut near 160 characters at a clause."""
    kept = []
    for clause in clean(spec).split(" -- ")[0].split("; "):
        if re.search(r"replace|flagged|sheet p\d|section \d|DS_|same die|typo|alias|successor|obsolete|catalog|on 20\d\d-\d\d", clause):
            continue
        if kept and len("; ".join(kept + [clause])) > 160:
            break
        kept.append(clause)
    return "; ".join(kept)


def line_note(mpn, refs, geometry):
    """The instruction of a BOM line: polarity of LEDs, edge connectors, LINE_NOTES, then the approved alternates."""
    note = LINE_NOTES.get(mpn, "")
    leds = led_sides(geometry)
    if refs == ["LD0"]:
        note = LD0_NOTE.format(side=ld0_side(geometry))
    elif refs[0] in leds:
        side, x = leds[refs[0]]
        if any(leds[ref][0] != side or abs(leds[ref][1] - x) > 0.005 for ref in refs):
            raise ValueError(f"{refs} do not face the same way on one column: one BOM note does not fit")
        other = by_ref(ref for ref in leds if leds[ref][0] != side)
        note = (f"Polarity: cathode = pad K on the {side} side (X {x:.2f} mm), anode = pad A. "
                + (f"{join_and(other)} {'faces' if len(other) == 1 else 'face'} the opposite way: follow the "
                   "drawing." if other else "")
                + LED_LINE_NOTES.get(mpn, ""))
    elif mpn in EDGE_LINE_NOTES:
        ref, text = EDGE_LINE_NOTES[mpn]
        word, result = mating_edge(ref)
        last = {"X3": "8", "X1": "5", "X4": "2", "X5": "4"}[ref]
        note = text.format(edge=word, compass=result["edge_compass"], side=result["side"], rot=geometry[ref]["rotation"],
                           pin1=pin_side(geometry, ref, "1", last))
    others = ALTERNATES.get(mpn, ())
    if others:
        named = [f"{other} ({ALTERNATE_REMARKS[other]})" if other in ALTERNATE_REMARKS else other for other in others]
        note += f" Approved alternate{'s, in this order' if len(others) > 1 else ''}: {', '.join(named)}."
    return note.strip()


def description(parts, refs, mpn):
    """What the buyer reads as value: the schematic's Comment, then its SPEC without a second mention of that value. check_mpns() has
    proven that the Comments of one line state the same value."""
    if mpn in DESCRIPTION_OVERRIDES:
        return DESCRIPTION_OVERRIDES[mpn]
    comment = min((param(parts, ref, "Comment") for ref in refs), key=lambda text: (len(text), text))
    spec = buyer_spec(param(parts, refs[0], "SPEC"))
    if not comment or comment == mpn:
        return spec or mpn
    spec = re.sub(rf"(?<!x )(?<!\S){re.escape(comment)}(?=[,;]? |[,;]?$)", "", spec)
    spec = re.sub(r" +([,;])", r"\1", clean(spec)).strip(",; ")
    return f"{comment}: {spec}" if spec else comment


def bom_rows(parts, geometry):
    """PCBWay's BOM: placed parts by part number, the loose parts, then the DNS lines. '_refs' is not written."""
    groups = defaultdict(list)
    for ref in by_ref(set(parts) - dns_refs(parts)):
        mpn = LOOSE_PARTS[ref][0] if ref in LOOSE_PARTS else param(parts, ref, "MANF#")
        groups[mpn, param(parts, ref, "MANF"), parts[ref]["fp"]].append(ref)
    rows = []
    for (mpn, maker, footprint), refs in groups.items():
        row = {"Designator": ",".join(refs), "Qty": str(len(refs)), "Manufacturer": maker, "Mfg Part #": mpn, "Type": "SMD",
               "_refs": refs}
        if refs[0] in LOOSE_PARTS:
            if len(refs) != 1:
                raise ValueError(f"a loose part shares a BOM line: {refs}")
            _, _, qty, what, text, package, extra = LOOSE_PARTS[refs[0]]
            row.update({"Qty": str(qty), "Type": LOOSE_TYPE, "Description / Value": text,
                        "Package/Footprint": f"{package} (not placed: shipped loose)",
                        "Your Instructions / Notes": LOOSE_NOTE.format(ref=refs[0], qty=qty, what=what, extra=extra,
                                                                       holes=len(geometry[refs[0]]["pads"]))})
        else:
            row.update({"Description / Value": description(parts, refs, mpn),
                        "Package/Footprint": PACKAGE_NAMES.get(footprint, footprint),
                        "Your Instructions / Notes": line_note(mpn, refs, geometry)})
        rows.append(row)
    rows.sort(key=lambda row: natkey(row["_refs"][0]))
    rows += [{"Designator": ref, "Qty": "0", "Manufacturer": "", "Mfg Part #": "none (do not populate)", "Type": "DNS",
              "_refs": [ref],
              "Description / Value": buyer_spec(param(parts, ref, "SPEC")) or param(parts, ref, "Comment"),
              "Package/Footprint": parts[ref]["fp"], "Your Instructions / Notes": DNS_NOTE} for ref in by_ref(dns_refs(parts))]
    for item, row in enumerate(rows, 1):
        row["Item #"] = str(item)
    return rows


def write_csv(name, columns, rows):
    path = os.path.join(ASSEMBLY, name)
    with open(path, "w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    return path


def cpl_rows(geometry, fitted):
    """The placed parts with their pad centre, side and rotation as Altium stores them; Bottom seen through the board."""
    return [{"Designator": ref, "Mid X": f'{geometry[ref]["x"]:.4f}mm', "Mid Y": f'{geometry[ref]["y"]:.4f}mm',
             "Layer": geometry[ref]["layer"], "Rotation": geometry[ref]["rotation"]} for ref in by_ref(fitted)]


# ---- notes -----------------------------------------------------------------------------------------------------------------
NOTE_WIDTH = 88


class Notes(list):
    """The lines of the notes: text() and item() wrap at NOTE_WIDTH and never break a word at its hyphen."""

    def head(self, title):
        self.extend(["", title])

    def text(self, text, first="", follow=""):
        self.extend(textwrap.wrap(text, NOTE_WIDTH, initial_indent=first, subsequent_indent=follow, break_on_hyphens=False))

    def item(self, text):
        self.text(text, "- ", "  ")

    def table(self, rows):
        """Columns as wide as their longest cell; the first row is the heading."""
        width = [max(len(row[k]) for row in rows) for k in range(len(rows[0]))]
        self.extend(("  " + "  ".join(cell.ljust(w) for cell, w in zip(row, width))).rstrip() for row in rows)


def ohms(value):
    return "no path" if value is None else f"{value / 1e3:.0f} kohm"


def measure(parts, geometry, dots, facts, plots, changes):
    """Everything the notes and the form texts state, measured once: a plain dictionary."""
    fitted, panel = fitted_refs(parts), RC.measure_panel()
    sided = one_sided(facts, geometry, fitted)
    return {
        "fitted": fitted, "geometry": geometry, "panel": RC.panel_lines(panel), "panel_form": RC.panel_form_text(panel),
        "x1_past_north": panel["x1_past_north"], "bom_changes": changes[0], "cpl_changes": changes[1],
        "side": {side: sum(1 for ref in fitted if geometry[ref]["layer"] == side) for side in ("Top", "Bottom")},
        "wetting": wetting(plots, geometry, fitted, sided), "one_sided": sided, "paste": paste(plots, geometry),
        "tight": tight_pads(facts, geometry), "under_u1": under_body(geometry, "U1", fitted), "x3": x3_facts(geometry, dots),
        "dots": dots,
        "near": {ref: nearest_pad(geometry, ref, fitted) for ref in ("X3", "U1")}, "slot_paste": RC.x1_slot_paste(),
        "probes": probe_table(parts, geometry), "feedback": feedback_checks(parts, geometry), "vip": facts["via_in_pad_summary"],
        "tallest": max(body_heights()[geometry[ref]["footprint"]] for ref in fitted if geometry[ref]["layer"] == "Bottom"),
    }


def body_heights():
    """{footprint: greatest height in mm}"""
    with open(os.path.join(HERE, "body_heights.json"), encoding="utf-8") as handle:
        return json.load(handle)["height_max_mm"]


def x1_text(m):
    """The X1 section: numbers from the board, the leg length from Molex's drawing."""
    x1 = m["geometry"]["X1"]["at"]
    slot = (RC.SLOT_SIZE[0] * (RC.SLOT_SIZE[1] - RC.SLOT_SIZE[0]) + math.pi * RC.SLOT_SIZE[0] ** 2 / 4) * RC.THICKNESS
    solder = m["paste"]["MP1"] * FOIL * PASTE_SOLID
    if X1_LEG >= RC.THICKNESS - RC.THICKNESS_TOL or m["slot_paste"] <= 0 or solder >= slot:
        raise ValueError("X1: the soldering text does not fit this board (leg length, paste over the slots or solder volume)")
    mh, near = x1["MH2"], []
    for ref in m["fitted"]:
        for p in m["geometry"][ref]["pads"]:
            if p["layer"] == "Bottom":
                near.append((disc_gap(mh["x"], mh["y"], pad_box(p)) - mh["sx"] / 2, f"{p['ref']}-{p['pad']}", p["net"]))
    gap, pad, net = min(n for n in near if n[2] == "FT-VCORE")
    if gap > 1.0:
        raise ValueError(f"X1: {pad} is {gap:.2f} mm from MH2 now, the warning about it is out of date")
    return slot, solder, gap, pad


def write_notes(m, rows):
    n, g, x3 = Notes(), m["geometry"], m["x3"]

    def at(ref, pad):   # 'G3 at X 13.47 Y 5.10'
        p = g[ref]["at"][pad]
        return f"{pad} X {p['x']:.2f} Y {p['y']:.2f}"

    placed = [row for row in rows if row["Type"] == "SMD"]
    _, x1 = mating_edge("X1")
    slot, solder, vcore_gap, vcore_pad = x1_text(m)
    rail = {p[0]: p for p in m["probes"]}
    leds = led_sides(g)
    n.append(f"{RC.RELEASE_NAME.upper()} - PCBWAY ASSEMBLY NOTES")
    n.text(f"Release {RC.RELEASE_DATE}. Board marks: {RC.BOARD_MARKS['Top']} on Top, {RC.BOARD_MARKS['Bottom']} on Bottom. "
           f"{RC.BOARD_WIDTH:.2f} x {RC.BOARD_HEIGHT:.2f} mm, {RC.THICKNESS:.2f} mm thick, six-layer HDI.")
    n.append(f"Board file SHA-256: {RC.BOARD_SHA256}")
    n.append(RC.OLD_NAME)
    n.append("")
    n.text("Please do not start production before we have approved your stack-up, your panel drawing and your answers to the "
           "questions below.")

    n.head("KEY POINTS")
    for line in (
            f"Turnkey, both sides: {len(m['fitted'])} SMD parts, {m['side']['Top']} on Top, {m['side']['Bottom']} on Bottom. "
            "Bottom first, Top last.",
            "Two reflows at most, no third pass. SAC305, no-clean. Do not wash the boards.",
            f"X3 is new: Molex {X3_MPN}, rotation {g['X3']['rotation']}, card opening to the {x3['word']} ({x3['compass']}) "
            "edge.",
            f"Top profile: X3 at most {X3_PEAK[1]} C and {X3_ABOVE_220[1]} s above 220 C, U1 balls at least {U1_BALL} C "
            f"for {U1_BALL_S} s.",
            f"Top stencil {FOIL:.2f} mm: {FOIL_X3:.2f} mm at X3 only, {FOIL_U1:.2f} mm at U1 only.",
            "X1: shell legs pin-in-paste in the Top pass. Touch up from the Top only.",
            f"U1 is {U1_MPN}, AMD-authorized source. X-ray U1 and U8 on every board.",
            "J1 and X2: buy, pack loose, do not solder. JP3 and JP4: do not populate.",
            "One board per panel. All edges routed, no V-cut. Depanel with a router.",
            f"Every board, before any power: check {join_and([*RC.FEEDBACK, RC.FEEDBACK_PIN[0]])}. Do not power the boards.",
            "First board: photos, X-rays, profiles, resistances. Then wait for our approval.",
            "Ask us before any hot-air rework of U1, U2 or X3."):
        if len(line) > NOTE_WIDTH - 2:
            raise ValueError(f"key point longer than a line: {line}")
        n.append("- " + line)

    n.head("QUESTIONS (please answer before production)")
    for k, line in enumerate((
            f"X3: please confirm in your CAM: Top side, rotation {g['X3']['rotation']}, card opening to the {x3['word']} "
            f"({x3['compass']}) board edge, contact 1 at the {x3['end']} end.",
            f"Top profile: can one pass keep X3 inside its limits (max {X3_PEAK[1]} C, max {X3_ABOVE_220[1]} s above 220 C) while the "
            f"balls of U1 reach at least {U1_BALL} C for {U1_BALL_S} s? Please also tell us the time above 217 C you can reach at U1 "
            f"(wanted: {U1_ABOVE_217} s).",
            "Top stencil: can you make both steps? If not, what do you propose at X3 and at U1?",
            "X1: which paste apertures do you propose at MP1 and MP4 for the slots MS1 and MS2? Please send us your paste plan of "
            "X1, X3, U1 and U8 before you order the stencils.",
            "Bottom side: please confirm your rotation convention against the Bottom drawing.",
            "U1 and U2: which part number and which distributor will you use?"), 1):
        n.text(line, f"{k}. ", "   ")

    n.head("FILES")
    n.item(f"Bare board: {RC.FAB_ZIP}. It holds {RC.FAB_NOTES} and the paste layers GTP and GBP.")
    n.item(f"{RC.ASM_BOM}: {len(rows)} lines ({len(placed)} placed, {len(LOOSE_PARTS)} shipped loose, {len(RC.NOT_FITTED)} not "
           "fitted). The last column holds instructions and approved alternates.")
    n.item(f"{RC.ASM_CPL}: {len(m['fitted'])} rows, both sides in one file.")
    n.item(f"{RC.ASM_TOP} and {RC.ASM_BOTTOM}: red dots mark pin 1, red bars mark LED cathodes.")
    n.item("If two files disagree, please ask.")

    n.head("SOLDERING")
    n.item("Order: Bottom side first, Top side last. Two reflows at most for any part, no third pass. No Bottom part needs glue.")
    n.item("Solder: SAC305. Paste, wire and flux no-clean (ROL0 or ROL1) on both sides. No water-soluble flux.")
    n.item("Do not wash the boards: no immersion, spray or ultrasonic cleaning. X3 is open, and residue stays in its contacts "
           "and its eject mechanism. If a joint must be cleaned, clean only that joint.")
    n.item("No card in X3 and no plug in any connector during soldering and depanelling.")
    n.item(f"Support for the Top print and placement: {m['side']['Bottom']} parts are on the Bottom by then, up to "
           f"{m['tallest']:.2f} mm tall. Use a gel support or a machined block, no pins on parts. Under U1 lie "
           f"{len(m['under_u1'])} parts of size 0201 ({', '.join(m['under_u1'])}): full support there.")
    n.append("- Limits of the Top pass, which U1 and X3 see together:")
    n.table([("", "limit", "wanted"),
             ("X3, contact joints", f"max {X3_PEAK[1]} C, max {X3_ABOVE_220[1]} s above 220 C",
              f"{X3_PEAK[0]}-{X3_PEAK[1]} C, {X3_ABOVE_220[0]}-{X3_ABOVE_220[1]} s above 220 C"),
             ("U1, coldest ball", f"min {U1_BALL} C for {U1_BALL_S} s", f"{U1_ABOVE_217} s above 217 C"),
             ("U1, body", f"max {U1_BODY} C", ""),
             ("X1", "one reflow, max 260 C for 10 s", ""),
             ("Soak, both passes", "", SOAK)])
    n.item(f"Thermocouples: an outer ball of U1, a contact joint of X3, a rear shell pad of X3 ({at('X3', 'G3')} or "
           f"{at('X3', 'G4')}). Measure the profile before the build.")
    n.item("Profile board: an extra board from this production, not one of the ordered boards; a reject is fine. Same panel as the assembled "
           "boards, with a dummy BGA (10 x 10 mm, 0.5 mm pitch) at U1 and one extra X3. Please quote these parts. Do not fix a thermocouple under U1 of a board that you "
           "assemble for us. Mark the profile board PROFILE and send it with the others.")
    n.item("If you cannot meet both limits, please send us the measured profile and wait. Do not decide it on the line.")

    n.head("STENCILS")
    n.item(f"Paste layers: every aperture is 1:1 with its land, except the exposed pad of U2. Bottom: your thickness for 0201.")
    n.item(f"Top: {FOIL:.2f} mm foil. Step UP to {FOIL_X3:.2f} mm at X3 only, all {len(g['X3']['pads'])} pads, apertures 100 %: "
           f"its leads may stand {X3_LEAD_PLANE:.2f} mm out of plane. No overprint at X3: paste must not reach the contacts.")
    land = g["U1"]["pads"][0]["sx"]
    n.item(f"Step DOWN to {FOIL_U1:.2f} mm at U1 only, or use your proven aperture for its {land:.3f} mm round lands. Never "
           f"{FOIL_X3:.2f} mm over the whole Top: the area ratio at U1 would be {land / 4 / FOIL_X3:.2f} "
           f"({land / 4 / FOIL_U1:.2f} at {FOIL_U1:.2f} mm).")
    n.item(f"Room for the steps: next pad beside X3 {m['near']['X3'][0]:.2f} mm away ({m['near']['X3'][1]}), beside U1 "
           f"{m['near']['U1'][0]:.2f} mm ({m['near']['U1'][1]}).")
    n.item(f"U2, exposed pad: the paste layer already has {m['paste']['U2'][0]} windows, {100 * m['paste']['U2'][1]:.0f} % of "
           "the pad. Do not reduce it further.")
    if m["paste"]["U8"][0] != 1 or m["paste"]["U8"][1] < 0.99:
        raise ValueError(f"U8's exposed pad is not printed 1:1 any more ({m['paste']['U8']}): change its text")
    n.item(f"U8, exposed pad (pad 29, Bottom): the paste layer prints it 1:1. Please make a windowpane of {U8_WINDOWS}.")

    n.head(f"X3, MICROSD SOCKET (Molex {X3_MPN}, {g['X3']['layer']})")
    n.item("New part and new rotation. Do not use the placement program or library rotation of any earlier Zulu A7 board.")
    n.item(f"The card opening faces the {x3['word']} ({x3['compass']}) board edge, seen from the Top. The housing starts "
           f"{x3['front']:.2f} mm inside that edge.")
    n.item(f"CPL point (centre of the pads): X {g['X3']['x']:.3f}, Y {g['X3']['y']:.3f}, rotation {g['X3']['rotation']}. Centre "
           f"of the housing: X {x3['housing'][0]:.3f}, Y {x3['housing'][1]:.3f}.")
    c1, c8 = (g["X3"]["at"][k] for k in ("1", "8"))
    n.item(f"Contact 1 is at the {x3['end']} end (X {c1['x']:.2f}, Y {c1['y']:.2f}), contact 8 at X {c8['x']:.2f}, Y "
           f"{c8['y']:.2f}. The white dot at X {x3['dot'][0]:.2f}, Y {x3['dot'][1]:.2f} marks the {x3['end']} end.")
    xs, ys = ([p[k] for p in g["X3"]["pads"]] for k in "xy")
    n.item(f"X3 needs a flat seat (Molex: {X3_FLATNESS:.2f} mm across the socket). Use the flattest boards for assembly. Before the Top "
           f"print, lay a straightedge across the pads of X3 (X {min(xs) - 1:.0f} to {max(xs):.0f}, Y {min(ys):.0f} to {max(ys):.0f}). If "
           "you see a gap, send us a photo before you go on. After reflow, look at all "
           f"{len(g['X3']['pads'])} joints of X3 under the microscope.")
    n.item("After depanelling, first board: insert, lock and eject a microSD card once. The ejected card stands "
           f"{x3['card']['ejected']:.1f} mm past the edge.")

    n.head(f"X1, MICRO-USB (Molex 105017-0001, {g['X1']['layer']})")
    n.item(f"The opening faces the {x1['edge_compass']} edge and stands {m['x1_past_north']:.2f} mm past it. Rated for one "
           "reflow: Top pass only.")
    n.item(f"Its shell legs and pegs are {X1_LEG:.2f} mm long and end inside the {RC.THICKNESS:.2f} mm board. An iron on the "
           "Bottom cannot reach them.")
    n.item(f"Slots MS1 and MS2: pin-in-paste in the Top pass. The paste on MP1 and MP4 covers them fully, "
           f"but brings only about {solder:.2f} mm3 of solder for a slot of {slot:.1f} mm3. So please plan a touch-up "
           "with iron and wire from the Top.")
    n.item(f"No iron and no solder at MH1 and MH2 from the Bottom: {vcore_pad} (net FT-VCORE) is {vcore_gap:.2f} mm from the "
           "land of MH2. A bridge there disables USB and JTAG.")
    n.item(f"Pads of X1: {at('X1', 'MP1')}, {at('X1', 'MP4')}, slots {at('X1', 'MS1')} and {at('X1', 'MS2')}, holes "
           f"{at('X1', 'MH1')} and {at('X1', 'MH2')}. {vcore_pad} (Bottom): {at(*vcore_pad.split('-')).split(' ', 1)[1]}.")

    n.head("ORIENTATION OF THE OTHER PARTS")
    for ref, last, text in (("X4", "2", "battery +, the other contact GND"), ("X5", "4", "GND")):
        n.item(f"{ref} ({g[ref]['footprint'].split('-')[0]}, {g[ref]['layer']}): the plug opening faces the "
               f"{mating_edge(ref)[1]['edge_compass']} edge. Pin 1 is the {pin_side(g, ref, '1', last)} contact: {text}. All its "
               "pads are soldered in the reflow.")
    groups = [(side, by_ref(ref for ref in leds if leds[ref][0] == side)) for side in ("EAST", "WEST", "NORTH", "SOUTH")]
    text = [f"{', '.join(refs)} on the {side} side (X {', '.join(sorted({f'{leds[ref][1]:.2f}' for ref in refs}))})"
            for side, refs in groups if refs]
    n.item("0603 LEDs, pad K = cathode: " + "; ".join(text) + (". The two groups face opposite ways." if len(text) == 2 else "."))
    n.item(f"LD0 (RGB): the cathode column is on the {ld0_side(g)} side (pads 2, 4, 6). A part turned by 180 degrees fits but "
           "stays dark.")
    pin1 = pin_one_refs(g, m["fitted"])
    dotted = [ref for ref in pin1 if ref in m["dots"] and ref != "X3"]
    n.item(f"Please check pin 1 against the drawings: {', '.join(ref for ref in pin1 if ref[0] != 'R')}. The board has a white "
           f"dot at pin 1 of {', '.join(dotted)}, a white line beside pin 1 of U10 and a white dot at each LED cathode.")
    n.item("L1, L2, L9 (2.2 uH), L3 (1.5 uH) and L8 (3.3 uH) look the same: load each from its own reel and check them on the "
           "first board.")

    n.head("PLACEMENT FILE (CPL)")
    n.item("Millimetres, origin at the lower left board corner. Both sides as seen from the Top: Bottom X values are not "
           "mirrored.")
    n.item("Mid X and Mid Y are the centre of the pads, not of the body. For X1, X3, X4 and X5 align the part to its pads.")
    n.item("Rotations are Altium's values, not converted for the Bottom side.")

    n.head("FIDUCIALS")
    n.item(f"Three per side on the board: {RC.FIDUCIAL_DOT:.1f} mm copper dot, {RC.FIDUCIAL_MASK:.1f} mm mask opening, no paste.")
    for side in ("Top", "Bottom"):
        places = [(name, x, y) for name, (s, x, y) in RC.FIDUCIALS.items() if s == side]
        n.append(f"  {side + ':':8}" + "   ".join(f"{name} X {x:.2f} Y {y:.2f}" for name, x, y in places))
    # places is the Bottom's now: the pair that a board turned by 180 degrees fits best
    off, a, b = min((math.hypot(RC.BOARD_WIDTH - ax - bx, RC.BOARD_HEIGHT - ay - by), a, b)
                    for (a, ax, ay), (b, bx, by) in combinations(places, 2))
    n.item(f"Bottom: use all three. {a} and {b} alone almost fit a board turned by 180 degrees ({off:.1f} mm off).")

    n.head("PANEL (the same text as in the fabrication notes)")
    for line in m["panel"]:
        n.item(line)

    n.head("LOOSE PARTS AND EMPTY HOLES")
    for ref, (mpn, maker, qty, what, *_) in LOOSE_PARTS.items():
        n.item(f"{ref}: buy {qty} x {maker} {mpn} for each assembled board and pack {'them' if qty > 1 else 'it'} loose with that board. Do not "
               f"solder. Leave its {len(g[ref]['pads'])} plated holes empty: we solder the {what} ourselves.")
    n.item(f"{join_and(by_ref(RC.NOT_FITTED))}: nothing to buy, bare plated holes, no paste, no solder.")

    n.head("MOISTURE AND ESD")
    n.item("U1, U2, U3, U4 and U8: follow the MSL label, bake if the floor life is exceeded.")
    n.item(f"LD5 (LTST-C191TBKT-5A): ESD {LD5_ESD} V HBM. Solder {LD5_FLOOR}.")
    n.item(f"LD0: ESD {LD0_ESD} V HBM. Ground operators and tools for both LEDs.")

    n.head("SOURCING")
    n.item("Buy by Manufacturer and Mfg Part #. The last BOM column names the alternates we have approved. For anything else "
           "ask first. Never a lower voltage, never Y5V.")
    n.item(f"U1: {U1_MPN}. If it cannot be had, in this order: {', '.join(U1_ALTERNATES)}. One part number for the whole order, "
           "named in the quote. AMD-authorized distributors only.")
    n.item("U2: FT2232HQ-REEL or FT2232HQ-TRAY, the same part. FTDI-authorized distributors only. Report any other source "
           "before you buy.")
    n.item("Passive parts and LD0 may come from LCSC.")
    n.item(f"{SERIES_R_REFS[0]} to {SERIES_R_REFS[-1]} ({SERIES_R_MPN}): no substitute in value or package.")

    n.head("INSPECTION")
    n.item("IPC-A-610 Class 2. AOI of all parts on both sides.")
    n.item(f"X-ray: U1 and U8 on every board, U1 straight and oblique ({len(m['under_u1'])} small parts lie under it). U2 on the first "
           "board. Voids in the exposed pads of U2 and U8 about 30 % or less.")
    pins = sorted((p["pad"] for p in g["U8"]["pads"] if p["net"] in {net for _, _, net in RC.FEEDBACK.values()}), key=int)
    if pins != ["7", "17"]:
        raise ValueError(f"the feedback pins of U8 are {pins}, not 7 and 17")
    n.item(f"U8, pins {join_and(pins)}: check both joints under the microscope on every board. An open joint there can also drive a "
           "supply too high, and the ohmmeter does not show it.")
    n.item("Tombstoning, lands with unequal copper (difference in pad areas): "
           + ", ".join(f"{ref} ({d:.2f})" for ref, d in m["wetting"].items()) + ".")
    n.item(f"Tombstoning, {len(m['one_sided'])} parts of size 0201 with a filled laser via in one pad only: "
           f"{', '.join(m['one_sided'])}.")
    n.item(f"Solder bridges, lands of two nets with only {m['tight'][0]} mm of solder mask between them: "
           + ", ".join(f"{a} / {b}" for a, b in m["tight"][1]) + ".")
    n.item(f"{m['vip']['via_sites']} laser vias lie in or at {m['vip']['pads']} pads of {m['vip']['parts']} parts. They must arrive "
           f"filled with copper and flat (dimple {RC.LASER_DIMPLE_MAX_UM} um or less). If not, tell us before you print paste. "
           "No through via lies in an SMD pad.")

    n.head("CHECK BEFORE ANY POWER, EVERY BOARD")
    n.item("PCBWay does not power the boards. An open joint at one of these three points drives a supply too high on the first "
           "power-up: at R115 VCC3V3 goes to about 5.6 V and destroys the 3.3 V parts.")
    gnd = RC.PROBE_GND
    n.item("AOI, then an ohmmeter without power.")
    n.item(f"{join_and(RC.FEEDBACK)}: join point 1 to GND ({gnd[1]}, X {gnd[3]:.2f} Y {gnd[4]:.2f}) with a clip lead. Without it "
           "the chips and capacitors on the supply falsify the reading. Black lead on point 1, red lead on point 2. Do not touch the "
           "resistor itself. Take the clip lead off afterwards.")
    table = [("joints of", "point 1", "point 2", "good")]
    for ref, text, net, p, (pad, side, x, y), good, _ in m["feedback"]:
        table.append((f"{ref} ({text})", f"{p[1]} {p[2]} {p[3]:.2f}/{p[4]:.2f}", f"{pad} {side} {x:.2f}/{y:.2f}",
                      ohms(good)))
    pin, net, side, x, y = RC.FEEDBACK_PIN
    ref, num = pin.split("-")
    if g[ref]["at"][num]["net"] != net:
        raise ValueError(f"{pin} is not {net}")
    p = rail[net]
    table.append((pin, f"{p[1]} {p[2]} {p[3]:.2f}/{p[4]:.2f}", f"lead {num} of {ref} {side} {x:.2f}/{y:.2f}", "below 1 ohm"))
    n.table(table)
    n.item(f"{pin}: no clip lead. Touch the lead of the part lightly, not its land: pressure closes an open joint.")
    n.item(f"An open joint reads {join_and(f'{ohms(f[6])} or more at {f[0]}' for f in m['feedback'])}; a solder "
           f"bridge reads near 0. Below {FEEDBACK_LOW / 1e3:.0f} kohm, or from {FEEDBACK_LIMIT / 1e3:.0f} kohm on, look at the resistor and "
           "the parts beside it and tell us the value.")

    n.head("FIRST BOARD")
    n.item("Build one board, send us the results and wait for our approval before the next one. Every board has its own panel, "
           "so this costs no extra reflow.")
    n.item("Photos of both sides, and of X3 on the board before the Top reflow.")
    n.item("X-ray pictures of U1, U2 and U8. The measured profiles of both passes, from the profile board.")
    n.item(f"Resistance of each supply to GND ({gnd[1]}) without power, red lead on the supply, after 5 s; then with the leads "
           "swapped. Same meter and same range on every board. Chips conduct too, so a good board reads less than its resistors.")
    n.table([("supply", "point", "side", "X", "Y", "resistors alone")]
            + [(net, pad, side, f"{x:.2f}", f"{y:.2f}", ohms(ohm)) for net, pad, side, x, y, ohm in m["probes"]])
    n.item(f"Stop and tell us: a supply below {RC.PROBE_SHORT_OHM} ohm, or two boards more than {RC.PROBE_SPREAD_PERCENT} % "
           "apart.")

    n.head("REWORK")
    n.item("No third reflow pass: X1 has no reflow left after the Top pass.")
    n.item("Ask us before any hot-air rework of U1, U2 or X3, and before any rework that preheats the whole board.")
    n.item(f"X3 contact joints: iron only, {X3_IRON}.")

    n.head(f"CHANGES AGAINST THE {RC.LAST_RELEASE.upper()} (board mark REV 2.7)")
    n.item("New bare board: new copper, stencils, placement data and drawings. Nothing of that release can be used again.")
    text = []
    for ref, (was, now) in m["bom_changes"].items():
        hidden = was and any(re.search(rx, was, re.I) for rx, _ in RC.NOTE_FORBIDDEN["assembly"])
        text.append(f"{ref} {now} ({'new' if was is None else 'the old number was wrong' if hidden else 'was ' + was})")
    n.item("Parts: " + "; ".join(text) + ".")
    moved = {ref: v for ref, v in m["cpl_changes"].items() if v[0]}
    flipped = [ref for ref, (was, now) in moved.items() if was[2] != now[2]]
    turned = [ref for ref, (was, now) in moved.items() if ref not in flipped and math.dist(was[:2], now[:2]) <= RC.CPL_TOL]
    n.item(f"Placement: {len(moved)} parts changed, {len(m['cpl_changes']) - len(moved)} new. From Bottom to Top: "
           f"{', '.join(by_ref(flipped))}. Turned by 180 degrees: {', '.join(by_ref(turned))}. Moved: "
           f"{', '.join(by_ref(set(moved) - set(flipped) - set(turned)))}.")
    path = os.path.join(ASSEMBLY, RC.ASM_NOTES)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(n) + "\n")
    return path


# ---- drawings ----------------------------------------------------------------------------------------------------------------
INK, GREY = (0.08, 0.10, 0.14), (0.25, 0.28, 0.32)
RED_TEXT, LABEL_TEXT = (0.55, 0.12, 0.10), (0.05, 0.07, 0.09)
PLACED_GREEN, NOT_PLACED = (0.10, 0.40, 0.24), (0.60, 0.60, 0.60)
OUTLINE_STROKES = {PLACED_GREEN, NOT_PLACED}
PAD_STROKE = (0.22, 0.30, 0.38)
RED_MARK_FILL, PAD_DOT_STROKE, OUTER_DOT_STROKE = (0.92, 0.15, 0.12), (0.78, 0.08, 0.08), (0.55, 0.04, 0.04)
FIDUCIAL_VIOLET, X3_ORANGE = (0.45, 0.15, 0.62), (0.72, 0.36, 0.02)
DOT_CLEARANCE = 1.0            # pt, an outer pin-1 dot to anything of another part
LABEL_CLEARANCE = (2.0, 0.5)   # pt (sideways, up/down), an X2 label to any pad, outline or label
X2_LABEL_STEP = 0.25           # mm, the X2 labels' search step along their hole row
X2_LABELS = (("X2 holes left empty - upper strips shipped loose", 23.1),
             ("X2 holes left empty - lower strips shipped loose", 2.3))
WORD_OVERLAP = 0.05            # pt, word boxes sharing less than this in x or y only touch
HELV = fitz.Font("helv")
PLOT = fitz.Rect(52, 78, 1190.55 - 42, 841.89 - 58)   # pt, where the board is drawn on the A3 page


def board_to_page(x, y, region, plot, side):
    x0, y0, x1, y1 = region
    scale = min(plot.width / (x1 - x0), plot.height / (y1 - y0))
    left = plot.x0 + (plot.width - (x1 - x0) * scale) / 2
    top = plot.y0 + (plot.height - (y1 - y0) * scale) / 2
    source_x = x1 - (x - x0) if side == "Bottom" else x
    return left + (source_x - x0) * scale, top + (y1 - y) * scale, scale


def inside(box, region):
    """True if a rectangle lies in the region a page shows."""
    return all(a >= b - 0.01 for a, b in zip(box[:2], region[:2])) and all(a <= b + 0.01 for a, b in zip(box[2:], region[2:]))


def label_box(centre_x, centre_y, text, size):
    """The white box behind a label centred on (centre_x, centre_y)."""
    half = fitz.get_text_length(text, fontname="helv", fontsize=size) / 2 + 1.2
    return fitz.Rect(centre_x - half, centre_y - size * 0.75, centre_x + half, centre_y + size * 0.55)


def text_keep_out(centre_x, centre_y, text, size):
    """The page area a label covers: its white box and its words as text extraction boxes them, so that placement and validate()
    measure the same thing."""
    box, baseline = label_box(centre_x, centre_y, text, size), centre_y + size * 0.30
    return fitz.Rect(box.x0, min(box.y0, baseline - HELV.ascender * size), box.x1, max(box.y1, baseline - HELV.descender * size))


def put_label(page, centre_x, centre_y, text, size, colour):
    page.draw_rect(label_box(centre_x, centre_y, text, size), color=None, fill=(1, 1, 1), fill_opacity=0.86)
    width = fitz.get_text_length(text, fontname="helv", fontsize=size)
    page.insert_text((centre_x - width / 2, centre_y + size * 0.30), text, fontsize=size, fontname="helv", color=colour)


def outer_dot_spot(ref, marker, box, space, radii, keep_out):
    """Where ref's larger pin-1 dot goes, as (spot, radius): `space` outside its outline `box`, level with pad 1 (`marker`), on one of the
    two sides nearest to pin 1, where it is DOT_CLEARANCE from everything of another part in keep_out ((owner, page rect)). The first of
    `radii` that fits is taken. None when neither side is clear: the far sides would point at another pin."""
    x, y = marker
    for radius in radii:
        gap = radius + space
        spots = sorted((round(d, 3), k, spot) for d, k, spot in (
            (x - box.x0, "west", (box.x0 - gap, y)), (box.x1 - x, "east", (box.x1 + gap, y)),
            (y - box.y0, "north", (x, box.y0 - gap)), (box.y1 - y, "south", (x, box.y1 + gap))))
        for _, _, spot in spots[:2]:
            if all(owner == ref or disc_gap(*spot, rect) >= radius + DOT_CLEARANCE for owner, rect in keep_out):
                return spot, radius
    return None


def x2_label_spot(item, text, label_y, size, region, plot, side, board_rect, keep_out):
    """The page point an X2 label is centred on: at X2's centre when that is clear, else the nearest clear point X2_LABEL_STEP steps
    east or west along the row. Clear = on the board and LABEL_CLEARANCE from everything in keep_out."""
    cx, cy = LABEL_CLEARANCE
    for k in [0] + [s * n for n in range(1, int(RC.BOARD_WIDTH / X2_LABEL_STEP) + 1) for s in (1, -1)]:
        x = item["x"] + k * X2_LABEL_STEP
        if not region[0] <= x <= region[2]:
            continue
        px, py, _ = board_to_page(x, label_y, region, plot, side)
        area = text_keep_out(px, py, text, size) + (-cx, -cy, cx, cy)
        if board_rect.contains(area) and not any(area.intersects(rect) for _, rect in keep_out):
            return px, py
    return None


def draw_fiducials(page, side, region, plot, size, keep_out):
    """The fiducials of this side in violet: the copper dot, a dashed ring for the mask opening, the name on the first clear side."""
    r = RC.FIDUCIAL_MASK / 2
    for name, (where, x, y) in RC.FIDUCIALS.items():
        if where != side or not inside((x - r, y - r, x + r, y + r), region):
            continue
        px, py, scale = board_to_page(x, y, region, plot, side)
        ring, half = r * scale, fitz.get_text_length(name, fontname="helv", fontsize=size) / 2 + 3
        page.draw_circle((px, py), RC.FIDUCIAL_DOT / 2 * scale, color=FIDUCIAL_VIOLET, fill=FIDUCIAL_VIOLET, width=0.3)
        page.draw_circle((px, py), ring, color=FIDUCIAL_VIOLET, width=0.6, dashes="[2 2]")
        spots = ((px, py + ring + size * 0.9), (px, py - ring - size * 0.9), (px + ring + half, py), (px - ring - half, py))
        spot = next((s for s in spots if not any(text_keep_out(*s, name, size).intersects(rect) for _, rect in keep_out)), None)
        if spot is None:
            raise ValueError(f"{side} drawing: no clear place for the label of {name}")
        put_label(page, *spot, name, size, FIDUCIAL_VIOLET)
        keep_out += [(name, fitz.Rect(px - ring, py - ring, px + ring, py + ring)), (name, text_keep_out(*spot, name, size))]


def draw_x3_housing(page, region, plot, size, geometry, keep_out):
    """X3's housing as a dashed orange outline, an arrow through its card opening and the words 'card opening'. Its green outline is
    only the box round its pads."""
    word, result = mating_edge("X3")
    if word != "left":
        raise ValueError(f"X3 opens to the {word}: draw_x3_housing() draws an opening to the left")
    bx0, by0, bx1, by1 = BODIES["Top"]["X3"]["body"][0]
    if not inside(geometry["X3"]["bbox"], region):
        return
    a, b = board_to_page(bx0, by1, region, plot, "Top"), board_to_page(bx1, by0, region, plot, "Top")
    page.draw_rect(fitz.Rect(a[0], a[1], b[0], b[1]), color=X3_ORANGE, width=0.9, dashes="[4 2]")
    at = geometry["X3"]["at"]
    x, y = (bx0 + bx1) / 2 - 1.0, (at["4"]["y"] + at["5"]["y"]) / 2   # between contacts 4 and 5, where no pad lies
    tail, head = board_to_page(x - 1.0, y, region, plot, "Top"), board_to_page(bx0 + 0.25, y, region, plot, "Top")
    page.draw_line(tail[:2], head[:2], color=X3_ORANGE, width=1.2)
    for s in (-1, 1):
        page.draw_line(head[:2], (head[0] + 5, head[1] + s * 2.8), color=X3_ORANGE, width=1.2)
    text = "card opening"
    half = fitz.get_text_length(text, fontname="helv", fontsize=size) / 2
    centre = tail[0] + half + 4
    put_label(page, centre, tail[1], text, size, X3_ORANGE)
    keep_out.append(("X3", text_keep_out(centre, tail[1], text, size)))


def draw_assembly_page(doc, side, region, label, parts, geometry):
    """One page: the parts of `side` that lie wholly in the region. Returns their designators."""
    page = doc.new_page(width=1190.55, height=841.89)
    x0, y0, x1, y1 = region
    fiducials = ", ".join(name for name, v in RC.FIDUCIALS.items() if v[0] == side)
    page.insert_text((42, 37), f"{RC.RELEASE_NAME} - {side} Assembly Drawing - {label}", fontsize=18, fontname="hebo", color=INK)
    view = "MIRRORED - viewed from bottom" if side == "Bottom" else "Viewed from top"
    note = f"{view}; dimensions and coordinate grid in millimetres. Violet: fiducials {fiducials} (dashed ring = mask opening)."
    if side == "Top":
        note += " Dashed orange: housing of X3, the arrow points out of its card opening."
    page.insert_text((42, 57), note, fontsize=9, color=GREY)
    plot = PLOT
    p0, p1 = (board_to_page(x, y, region, plot, side) for x, y in ((x0, y0), (x1, y1)))
    board_rect = fitz.Rect(min(p0[0], p1[0]), min(p0[1], p1[1]), max(p0[0], p1[0]), max(p0[1], p1[1]))
    page.draw_rect(board_rect, color=INK, fill=(0.97, 0.98, 0.98), width=1.2)
    for axis, first, last in (("x", x0, x1), ("y", y0, y1)):
        for mm in range(math.ceil(first / 5) * 5, int(last) + 1, 5):
            a = board_to_page(*((mm, y0) if axis == "x" else (x0, mm)), region, plot, side)
            b = board_to_page(*((mm, y1) if axis == "x" else (x1, mm)), region, plot, side)
            page.draw_line(a[:2], b[:2], color=(0.87, 0.88, 0.89), width=0.35)
            at = (a[0] - 7, board_rect.y1 + 13) if axis == "x" else (board_rect.x0 - 23, a[1] + 2)
            page.insert_text(at, str(mm), fontsize=6.5)

    side_refs = [ref for ref in by_ref(parts)
                 if geometry[ref]["layer"] == side and (ref == "X2" or inside(geometry[ref]["bbox"], region))]
    keep_out = []   # (owner, page rect) of every pad, outline and label: the X2 labels and the outer pin-1 dots stay clear of them
    for item in geometry.values():
        for pad in item["pads"]:
            hole = pad["hole"] > 1e-6
            if not hole and (item["ref"] not in side_refs or pad["layer"] != side) or not inside(pad_box(pad), region):
                continue
            cx, cy, scale = board_to_page(pad["x"], pad["y"], region, plot, side)
            width, height = max(pad["sx"] * scale, 0.8), max(pad["sy"] * scale, 0.8)
            rect = fitz.Rect(cx - width / 2, cy - height / 2, cx + width / 2, cy + height / 2)
            keep_out.append((item["ref"], rect))
            style = {"color": PAD_STROKE, "fill": (0.72, 0.77, 0.82) if hole else (0.42, 0.62, 0.78), "width": 0.35}
            if pad["round"] and abs(width - height) < 0.25:
                page.draw_circle((cx, cy), width / 2, **style)
            else:
                page.draw_rect(rect, **style)
            empty = {"color": (0.2, 0.2, 0.2), "fill": (1, 1, 1), "width": 0.3}
            if item["ref"] == "X1" and pad["pad"] in RC.SLOTS:
                w, h = (v / 2 * scale for v in RC.SLOT_SIZE)
                page.draw_rect(fitz.Rect(cx - w, cy - h, cx + w, cy + h), radius=0.5, **empty)
            elif hole:
                page.draw_circle((cx, cy), max(pad["hole"] * scale / 2, 0.45), **empty)

    detail = (x1 - x0) < RC.BOARD_WIDTH - 1
    size = 7.0 if detail else 4.6
    marks = []   # polarity marks, drawn after every part, so that no later outline or label covers them
    for ref in side_refs:
        item = geometry[ref]
        c0, c1 = (board_to_page(*corner, region, plot, side) for corner in (item["bbox"][:2], item["bbox"][2:]))
        box = fitz.Rect(min(c0[0], c1[0]), min(c0[1], c1[1]), max(c0[0], c1[0]), max(c0[1], c1[1]))
        centre = (box.x0 + box.x1) / 2, (box.y0 + box.y1) / 2
        dnp = ref in RC.NOT_FITTED
        if ref == "X2":
            continue          # its labels come after all other parts
        if ref in LOOSE_PARTS or dnp:
            page.draw_rect(box, color=NOT_PLACED, width=0.55, dashes="[2 2]")
        else:
            page.draw_rect(box, color=PLACED_GREEN, width=0.55)
        keep_out.append((ref, box))
        lines = (f"{ref} holes left empty", "header shipped loose") if ref in LOOSE_PARTS else (f"DNP {ref}" if dnp else ref,)
        for k, text in enumerate(lines):
            line_y = centre[1] + (k - (len(lines) - 1) / 2) * size * 1.45
            keep_out.append((ref, text_keep_out(centre[0], line_y, text, size)))
            put_label(page, centre[0], line_y, text, size, LABEL_TEXT if ref not in LOOSE_PARTS and not dnp else RED_TEXT)
        if ref in LOOSE_PARTS or dnp:
            continue
        bar = LED_CATHODE_PADS.get(item["footprint"], ()) or (("K",) if set(item["at"]) == {"A", "K"} else ())
        if bar:               # a red bar over the cathode column of LD0, across pad K of the others
            corners = [board_to_page(p["x"] + sx * p["sx"] / 2, p["y"] + sy * p["sy"] / 2, region, plot, side)
                       for p in (item["at"][name] for name in bar) for sx in (-1, 1) for sy in (-1, 1)]
            xs, ys = [c[0] for c in corners], [c[1] for c in corners]
            half = (1.0 if detail else 0.7, max((max(ys) - min(ys)) / 2, 2.0 if detail else 1.3))
            marks.append(("bar", sum(xs) / len(xs), (min(ys) + max(ys)) / 2, half, ref))
        elif len(item["at"]) > 2:   # a 2-pin R, C or L carries no mark: it has no polarity
            pin = item["at"].get("1") or item["at"].get("A1")
            if pin:
                marker = board_to_page(pin["x"], pin["y"], region, plot, side)
                marks.append(("pad", marker[0], marker[1], 2.1 if detail else 1.35, ref))
                marks.append(("body", marker[:2], (box, 1.0 if detail else 0.7), (3.8,) if detail else (2.9, 2.0), ref))
    draw_fiducials(page, side, region, plot, size, keep_out)
    if side == "Top":
        draw_x3_housing(page, region, plot, size, geometry, keep_out)
    for text, label_y in X2_LABELS if side == geometry["X2"]["layer"] else ():
        spot = x2_label_spot(geometry["X2"], text, label_y, size, region, plot, side, board_rect, keep_out)
        if spot is None:
            raise ValueError(f"{side} drawing, {label}: no clear place on its row for '{text}'")
        keep_out.append(("X2", text_keep_out(*spot, text, size)))
        put_label(page, *spot, text, size, RED_TEXT)

    placed = [(ref, fitz.Rect(mx - sx, my - sy, mx + sx, my + sy)) for kind, mx, my, half, ref in marks if kind != "body"
              for sx, sy in [half if kind == "bar" else (half, half)]]
    no_room = []
    for kind, *mark, ref in marks:
        if kind == "body":
            marker, (box, space), radii = mark
            found = outer_dot_spot(ref, marker, box, space, radii, keep_out + placed)
            if found is None and detail:
                raise ValueError(f"{side} drawing, {label}: no room for the pin-1 dot beside pin 1 of {ref}")
            if found is None:     # on the overview the dot on the pad is enough; a detail page shows both
                no_room.append(ref)
                continue
            spot, radius = found
            page.draw_circle(spot, radius, color=OUTER_DOT_STROKE, fill=RED_MARK_FILL, width=0.6)
            placed.append((ref, fitz.Rect(spot[0] - radius, spot[1] - radius, spot[0] + radius, spot[1] + radius)))
        elif kind == "bar":
            mx, my, (half_w, half_h) = mark
            box = fitz.Rect(mx - half_w, my - half_h, mx + half_w, my + half_h)
            page.draw_rect(box, color=PAD_DOT_STROKE, fill=RED_MARK_FILL, width=0.3)
        else:
            page.draw_circle(tuple(mark[:2]), mark[2], color=PAD_DOT_STROKE, fill=RED_MARK_FILL, width=0.4)

    for k, text in enumerate((
            "Red dots = pin 1/A1 of every placed multi-pin part: one on the pad, a larger one just outside the outline beside "
            f"it{f' (no room at {join_and(no_room)}: see the detail page)' if no_room else ''}. 2-pin R/C/L carry none. Red bar = LED cathode "
            "(pad K; LD0's cathode column).",
            f"{LOOSE_LEGEND} Verify every rotation and polarity in PCBWay's engineering review.")):
        page.insert_text((52, page.rect.height - 28 + 11 * k), text, fontsize=8, color=GREY)
    return set(side_refs)


def write_drawing(side, parts, geometry):
    """(path, designators) of the drawing of one side: the whole board, then its west and its east part, each as wide as the page
    allows at full height. Counted are the parts that one of the two shows whole."""
    width, height, part = RC.BOARD_WIDTH, RC.BOARD_HEIGHT, math.floor(RC.BOARD_HEIGHT * PLOT.width / PLOT.height * 100) / 100
    document = fitz.open()
    draw_assembly_page(document, side, (0.0, 0.0, width, height), "Overview", parts, geometry)
    shown = draw_assembly_page(document, side, (0.0, 0.0, part, height), "West Detail", parts, geometry)
    shown |= draw_assembly_page(document, side, (width - part, 0.0, width, height), "East Detail", parts, geometry)
    document.set_metadata({"title": f"{RC.RELEASE_NAME} {side} Assembly Drawing", "author": "Zulu A7 project",
                           "subject": "PCBWay assembly reference", "keywords": "Zulu A7, PCBWay, assembly, pick and place",
                           "creator": "Zulu A7 assembly generator", "producer": "PyMuPDF",
                           "creationDate": f"D:{RC.RELEASE_DATE.replace('-', '')}000000-07'00'"})
    path = os.path.join(ASSEMBLY, RC.ASM_TOP if side == "Top" else RC.ASM_BOTTOM)
    document.save(path, garbage=4, deflate=True, no_new_id=True)   # no random /ID: the same bytes on every run
    document.close()
    return path, shown


def drawing_clash_problems(path):
    """Read a drawing back and list what is drawn over something else, per page: two words whose boxes overlap; a red pin-1 dot on
    another part's outline or on a cathode bar. The dot on pad 1 may touch only the outline it sits in; the larger outer dot may touch
    no outline, bar, pad, word or other dot. An outline is named by the word nearest its centre."""
    def colour(value):
        return tuple(round(c, 2) for c in value or ())

    problems = []
    with fitz.open(path) as document:
        for number, page in enumerate(document, 1):
            where = f"{os.path.basename(path)} page {number}"
            words = [(fitz.Rect(w[:4]), w[4]) for w in page.get_text("words")]
            for (a, one), (b, two) in combinations(words, 2):
                if min(a.x1, b.x1) - max(a.x0, b.x0) > WORD_OVERLAP and min(a.y1, b.y1) - max(a.y0, b.y0) > WORD_OVERLAP:
                    problems.append(f"{where}: the words '{one}' and '{two}' overlap at ({a.x0:.1f}, {a.y0:.1f}) pt")

            def name(rect):
                inside = [(abs(b.x0 + b.x1 - rect.x0 - rect.x1) + abs(b.y0 + b.y1 - rect.y0 - rect.y1), w) for b, w in words
                          if rect.contains(fitz.Point((b.x0 + b.x1) / 2, (b.y0 + b.y1) / 2))]
                return min(inside)[1] if inside else "?"

            outlines, bars, pads, dots = [], [], [], []
            for drawing in page.get_drawings():
                kinds, half = {item[0] for item in drawing["items"]}, (drawing.get("width") or 0) / 2
                rect, stroke = drawing["rect"] + (-half, -half, half, half), colour(drawing.get("color"))
                if colour(drawing.get("fill")) == RED_MARK_FILL:
                    if kinds == {"re"}:
                        bars.append(rect)
                    elif "c" in kinds:
                        dots.append((stroke != PAD_DOT_STROKE, (rect.x0 + rect.x1) / 2, (rect.y0 + rect.y1) / 2, rect.width / 2))
                elif drawing["type"] == "s" and kinds == {"re"} and stroke in OUTLINE_STROKES:
                    outlines.append(rect)
                elif stroke == PAD_STROKE:
                    pads.append(rect)
            for k, (outer, cx, cy, r) in enumerate(dots):
                around = sorted((o for o in outlines if o.contains(fitz.Point(cx, cy))), key=lambda o: o.width * o.height)
                own = None if outer or not around else around[0]
                clear = [o for o in outlines if disc_gap(cx, cy, o) >= r]
                owner = own or (min(clear, key=lambda o: disc_gap(cx, cy, o)) if clear else None)
                hits = [f"{name(o)}'s outline" for o in outlines if o is not own and disc_gap(cx, cy, o) < r]
                hits += ["a cathode bar" for b in bars if disc_gap(cx, cy, b) < r]
                if outer:
                    hits += ["a pad" for p in pads if disc_gap(cx, cy, p) < r]
                    hits += [f"the text '{w}'" for b, w in words if disc_gap(cx, cy, b) < r]
                    others = [(x, y, q) for n, (_, x, y, q) in enumerate(dots) if n != k]
                    hits += ["another dot" for x, y, q in others if math.hypot(cx - x, cy - y) < r + q]
                whose = f"the {'outer ' if outer else ''}pin-1 dot of {name(owner) if owner else '?'}"
                problems += [f"{where}: {whose} touches {hit}" for hit in hits]
    return problems


# ---- texts for the order form --------------------------------------------------------------------------------------------------
def write_form(path, m, rows):
    """The settings and the four box texts of PCBWay's form. Every text goes through the length check of release_constants.py."""
    x3, placed = m["x3"], [row for row in rows if row["Type"] == "SMD"]
    large = by_ref(ref for ref in m["fitted"] if ref in ("U1", "U2", "U8"))
    texts = {
        "Panel": m["panel_form"],
        "Detailed information of assembly":
            f"Top reflow (the last of two) holds X3 (Molex {X3_MPN}: {X3_PEAK[0]}-{X3_PEAK[1]} C peak, "
            f"{X3_ABOVE_220[0]}-{X3_ABOVE_220[1]} s above 220 C) and U1 (balls at least {U1_BALL} C for {U1_BALL_S} s): tell us if one "
            f"profile cannot meet both. SAC305 no-clean, NO WASHING. Top stencil {FOIL:.2f} mm, {FOIL_X3:.2f} at X3, "
            f"{FOIL_U1:.2f} at U1. All edges routed, see Panel. X3 opens to the {x3['word']} board edge, rotation "
            f"{m['geometry']['X3']['rotation']}, not as on earlier boards. J1 and X2: buy, pack loose, do not solder. JP3, JP4: not fitted. "
            f"X-ray U1 and U8 on every board. Check {join_and([*RC.FEEDBACK, RC.FEEDBACK_PIN[0]])} on every board, no power. First "
            "board: photos, X-ray, profiles, then wait for our approval. Details: Assembly_Notes.txt.",
        "Sensitive parts":
            f"U1 BGA and U2, U3, U4, U8: moisture sensitive, follow the MSL label. X3 (Molex {X3_MPN}): no washing, max "
            f"{X3_PEAK[1]} C and max {X3_ABOVE_220[1]} s above 220 C. X1 (micro-USB): one reflow only, Top pass. LD5: ESD "
            f"{LD5_ESD} V HBM, solder {LD5_FLOOR}. LD0: ESD {LD0_ESD} V HBM. U1, U2: authorized distributors only, name part "
            "number and source in the quote.",
        "Other special request":
            f"Two-step HDI, 2+2+2, six layers, stack-up as in {RC.FAB_NOTES}. Laser vias: copper-filled by plating (no paste, no "
            f"resin); in pads flat, dimple {RC.LASER_DIMPLE_MAX_UM} um or less. Buried vias: resin-filled, copper-capped under laser vias. "
            f"Through vias: plugged with solder-mask ink, covered on both sides. {RC.USB_PAIR['ohm']} ohm differential pair. Green mask: "
            f"keep the {RC.MASK_BRIDGE:.2f} mm bridges. No marks "
            "of yours on the board, rails only. All edges routed, no V-cut. Do not start before we have approved your stack-up, "
            "your panel drawing and your answers to the questions in the notes.",
    }
    out = [f"{RC.RELEASE_NAME}: texts for PCBWay's order form ({RC.RELEASE_DATE}). Do not commit this file.", "",
           "FILES", f"  Bare board: {RC.FAB_ZIP}", f"  Assembly:   {RC.ASM_ZIP}", "",
           "SETTINGS", "  Assembly service: turnkey. Sides: both.",
           f"  Unique parts: {len(placed) + len(LOOSE_PARTS)} ({len(placed)} placed, {len(LOOSE_PARTS)} shipped loose).",
           f"  SMD parts: {len(m['fitted'])} ({m['side']['Top']} Top, {m['side']['Bottom']} Bottom). BGA/QFN parts: {len(large)} "
           f"({', '.join(large)}). Through-hole parts: 0.",
           "  Panel: tab route. Assembly board type: panelized PCBs. Depanel the boards to delivery: yes.",
           "  Alternatives made in China: no (only the alternates named in the BOM remarks).",
           "  Number of X-ray test: 2 (U1 and U8 on both assembled boards, U2 on the first). Function test, firmware loading: no.", ""]
    for box in RC.FORM_LIMITS:
        text = RC.form_text(box, texts[box])
        out += [f"{box.upper()} ({len(text)} of {RC.FORM_LIMITS[box]} characters)", text, ""]
    text = "\n".join(out)
    refuse(RC.leak_problems("order form texts", text), "order form")
    with open(path, "w", encoding="ascii", newline="\n") as handle:
        handle.write(text)
    return {box: len(texts[box]) for box in RC.FORM_LIMITS}


# ---- validation of the written files -----------------------------------------------------------------------------------------
def loose_notes_problems(notes):
    """Sentences of the notes that ask to solder or fit a loose part, other than in the words of its own rule."""
    allowed = re.compile(r"do not solder|soldering|not placed|we solder", re.I)
    flat = re.sub(r"\s*\n\s*", " ", notes)
    return [s for s in re.split(r"(?<=[.:;])\s+", flat)
            if re.search(r"\b(?:J1|X2)\b(?!-)", s) and FIT_WORDS.search(s) and not allowed.search(s)]


def pdf_leaks(path):
    """leak_problems() on a drawing: its bytes, its text and its metadata."""
    name = os.path.basename(path)
    with open(path, "rb") as handle:
        out = RC.leak_problems(name, handle.read(), text=False)
    with fitz.open(path) as document:
        text = "\n".join(page.get_text() for page in document) + "\n".join(str(v) for v in document.metadata.values() if v)
    return out + RC.leak_problems(name, text)


def validate(paths, parts, geometry, drawn, panel):
    """Read every written file back and refuse the release on any fault. paths: file name -> path; drawn: designators per side; panel:
    the lines of the shared panel text."""
    bad = [f"{name} is missing or empty" for name, path in paths.items() if not os.path.isfile(path) or not os.path.getsize(path)]
    refuse(bad, "assembly package")
    fitted, dns = fitted_refs(parts), dns_refs(parts)
    with open(paths[RC.ASM_BOM], "rb") as handle:
        rows = RC.read_csv(handle.read())
    with open(paths[RC.ASM_CPL], "rb") as handle:
        cpl = RC.read_csv(handle.read())
    if list(rows[0]) != PCBWAY_COLUMNS or list(cpl[0]) != ["Designator", "Mid X", "Mid Y", "Layer", "Rotation"]:
        bad.append("the columns of the BOM or the CPL changed")
    by_type = {kind: [row for row in rows if row["Type"] == kind] for kind in ("SMD", LOOSE_TYPE, "DNS")}
    if sum(map(len, by_type.values())) != len(rows):
        bad.append(f"BOM line with an unknown Type: {[row['Type'] for row in rows if row['Type'] not in by_type]}")
    refs = {kind: [ref for row in lines for ref in row["Designator"].split(",")] for kind, lines in by_type.items()}
    for kind, want in (("SMD", fitted), (LOOSE_TYPE, set(LOOSE_PARTS)), ("DNS", dns)):
        if sorted(refs[kind]) != sorted(want):
            bad.append(f"BOM lines of type {kind}: missing {by_ref(want - set(refs[kind]))}, extra or double "
                       f"{by_ref(set(refs[kind]) - want) or by_ref({r for r in refs[kind] if refs[kind].count(r) > 1})}")
    for row in by_type["SMD"]:
        count = len(row["Designator"].split(","))
        if row["Qty"] != str(count) or not row["Mfg Part #"] or not row["Manufacturer"]:
            bad.append(f"BOM line {row['Item #']}: quantity {row['Qty']} for {count} designators, or no maker or part number")
    for row in by_type[LOOSE_TYPE]:
        mpn, maker, qty, *_ = LOOSE_PARTS[row["Designator"]]
        note = row["Your Instructions / Notes"]
        if (row["Mfg Part #"], row["Manufacturer"], row["Qty"]) != (mpn, maker, str(qty)) \
                or any(words not in note for words in ("SHIP LOOSE - do not solder", "stay EMPTY", "Not in the CPL.")):
            bad.append(f"the loose line of {row['Designator']} lacks its part, quantity or instruction")
    if sorted(row["Designator"] for row in cpl) != sorted(fitted):
        bad.append("the CPL does not list exactly the placed parts")
    for row in cpl:
        item = geometry.get(row["Designator"])
        if not item or not RC.same_place((float(row["Mid "
                                                    "X"][:-2]), float(row["Mid Y"][:-2]), row["Layer"], float(row["Rotation"])),
                                         (item["x"], item["y"], item["layer"], float(item["rotation"]))):
            bad.append(f"CPL row {row['Designator']} is not the place on the board")
    for check in (lambda: RC.check_bom(rows), lambda: RC.check_cpl(cpl)):
        try:
            check()
        except ValueError as exc:
            bad.append(str(exc))
    with open(paths[RC.ASM_NOTES], encoding="utf-8") as handle:
        notes = handle.read()
    bad += RC.note_problems(notes, "assembly", panel)
    bad += [f"the notes have a line over {NOTE_WIDTH} characters: {line[:40]}..."
            for line in notes.splitlines() if len(line) > NOTE_WIDTH]
    bad += [f"the notes ask to fit a loose part: {s}" for s in loose_notes_problems(notes)]
    for name in (RC.FAB_ZIP, RC.FAB_NOTES) + RC.ASM_ENTRIES[:2] + RC.ASM_ENTRIES[3:]:
        if name not in RC.fold(notes) and name not in notes:
            bad.append(f"the notes do not name {name}")
    for name in (RC.ASM_BOM, RC.ASM_CPL):
        with open(paths[name], "rb") as handle:
            bad += RC.leak_problems(name, handle.read())
    for side, name in (("Top", RC.ASM_TOP), ("Bottom", RC.ASM_BOTTOM)):
        want = {ref for ref in parts if geometry[ref]["layer"] == side}
        if drawn[side] != want:
            bad.append(f"{side} drawing shows {by_ref(want - drawn[side])} on no detail page whole")
        with fitz.open(paths[name]) as document:
            pages = [page.get_text() for page in document]
        words = " ".join(" ".join(pages).split())
        missing = [ref for ref in by_ref(want) if not re.search(rf"(?<![A-Za-z0-9$]){re.escape(ref)}(?![A-Za-z0-9])", words)]
        # the line under the title names the fiducials too, so a drawn label is the second mention
        missing += [mark for mark, v in RC.FIDUCIALS.items() if v[0] == side and len(re.findall(rf"\b{mark}\b", pages[0])) < 2]
        if missing:
            bad.append(f"{side} drawing without the label of {', '.join(missing)}")
        if len(pages) != 3 or words.count(LOOSE_LEGEND) != 3 or side == "Top" and pages[0].count("card opening") != 2:
            bad.append(f"{side} drawing: not three pages, or without the legend or the card opening of X3")
        for ref in set(LOOSE_PARTS) & want:
            if f"{ref} holes left empty" not in words:
                bad.append(f"{side} drawing does not say that {ref}'s holes stay empty")
        clashes = drawing_clash_problems(paths[name])
        if clashes:
            bad.append(f"{side} drawing has {len(clashes)} overlaps: " + "; ".join(clashes[:6]))
        bad += pdf_leaks(paths[name])
    refuse(bad, "assembly package")


def write_zip(paths):
    """The five release files in the order of ASM_ENTRIES with a fixed time stamp."""
    path = os.path.join(ASSEMBLY, RC.ASM_ZIP)
    stamp = tuple(int(v) for v in RC.RELEASE_DATE.split("-")) + (0, 0, 0)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in RC.ASM_ENTRIES:
            info = zipfile.ZipInfo(name, date_time=stamp)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 0
            info.external_attr = 0
            with open(paths[name], "rb") as handle:
                archive.writestr(info, handle.read())
    with zipfile.ZipFile(path) as archive:
        if archive.testzip() is not None or tuple(archive.namelist()) != RC.ASM_ENTRIES:
            raise ValueError(f"{RC.ASM_ZIP} is damaged")
    return path


# ---- main ----------------------------------------------------------------------------------------------------------------------
def gate(call):
    """call() with a RuntimeError of a gate turned into a ValueError, so that main() reports it."""
    try:
        return call()
    except RuntimeError as exc:
        raise ValueError(str(exc)) from None


def build(target, form):
    """The whole release into `target` (moved there only after validation) and the order form texts into `form`."""
    global ASSEMBLY
    RC.check_board()
    with tempfile.TemporaryDirectory(prefix="fab_b_gates_") as scratch:   # the gates write models there, not into the repository
        gate(lambda: release_body_gate.gate(RC.PCB, out=scratch))
        MATING.clear()
        MATING.update(gate(lambda: mating_gate.gate(RC.PCB, out=scratch)))
        model = []
        for name in ("model.json", "comps.json"):
            with open(os.path.join(scratch, name), encoding="utf-8") as handle:
                model.append(json.load(handle))
        BODIES.clear()
        BODIES.update(body_check.build(*model))
    unsynced = param_sync_gate.refusal(RC.PROJECT, RC.PCB)
    if unsynced:
        raise ValueError(unsynced)
    components, pads, dots = read_board()
    parts = schematic_parts()
    refs = set(components) - ARTWORK_REFS
    if refs != set(parts):
        raise ValueError(f"schematic and board disagree: only in the schematic {by_ref(set(parts) - refs)}, only on the board "
                         f"{by_ref(refs - set(parts))}")
    geometry = component_geometry(components, pads)
    check_parts(parts, geometry)
    check_mpns(parts)
    facts, plots = load_facts(), fab_package()
    rows, cpl = bom_rows(parts, geometry), cpl_rows(geometry, fitted_refs(parts))
    changes = RC.check_bom([{k: v for k, v in row.items() if k != "_refs"} for row in rows]), RC.check_cpl(cpl)
    measured = measure(parts, geometry, dots, facts, plots, changes)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".assembly_staging_", dir=os.path.dirname(target)) as staging:
        ASSEMBLY = staging
        paths = {RC.ASM_BOM: write_csv(RC.ASM_BOM, PCBWAY_COLUMNS, rows),
                 RC.ASM_CPL: write_csv(RC.ASM_CPL, ["Designator", "Mid X", "Mid Y", "Layer", "Rotation"], cpl),
                 RC.ASM_NOTES: write_notes(measured, rows)}
        drawn = {}
        for side, name in (("Top", RC.ASM_TOP), ("Bottom", RC.ASM_BOTTOM)):
            paths[name], drawn[side] = write_drawing(side, parts, geometry)
        validate(paths, parts, geometry, drawn, measured["panel"])
        paths[RC.ASM_ZIP] = write_zip(paths)
        lengths = write_form(form, measured, rows)
        RC.check_board()                         # the board did not change while this ran
        os.makedirs(target, exist_ok=True)
        for name in RC.ASM_ENTRIES + (RC.ASM_ZIP,):
            os.replace(paths[name], os.path.join(target, name))
    return rows, cpl, lengths


def main():
    target, form = configure()
    try:
        rows, cpl, lengths = build(target, form)
    except ValueError as exc:
        print(f"ASSEMBLY_RELEASE REFUSED: {exc}")
        return 1
    print("ASSEMBLY_RELEASE PASS")
    print(f"{len(rows)} BOM lines, {len(cpl)} CPL rows")
    print("order form file "
          f"{os.path.basename(form)}: " + ", ".join(f"{box} {n}/{RC.FORM_LIMITS[box]}" for box, n in lengths.items()))
    for name in RC.ASM_ENTRIES + (RC.ASM_ZIP,):
        path = os.path.join(target, name)
        print(f"{name} | {os.path.getsize(path)} bytes | SHA-256 {RC.digests(path)[1]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
