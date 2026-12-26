# -*- coding: utf-8 -*-
"""Generate and validate the Asar Feather PCBWay assembly release (PROVISIONAL; date in RELEASE_DATE).

The BOM is read from the Asar schematics (asar_a7_0..6.SchDoc). Component locations, rotations, layers and
pad geometry are read from asar_feather.PcbDoc. Via-in-pad counts come from tools/fab_facts.json (the
fabrication release's own census of the same PcbDoc), cross-checked here against the board's via totals.

    python tools/generate_pcbway_assembly.py

Writes into assembly/: Asar_Feather_PCBWay_BOM.csv (PCBWay BOM template columns), _CPL.csv (SMT parts
only, both sides), _Assembly_Notes.txt, _Assembly_Drawing_Top.pdf / _Bottom.pdf and
Asar_Feather_PCBWay_Assembly_<RELEASE_DATE>_PROVISIONAL.zip, then validates them and prints every MPN problem.
2026-11-16: re-issued for the NPTH clearance fix (board MD5 f8dba4ec); BOM, CPL and drawings do not depend on
the moved tracks. 2026-11-16 15:31: re-issued again for the X4 side-entry conversion (board MD5 5a39625c):
X4 is now JST S2B-PH-SM4-TB at the Adafruit Feather position and U10 moved to (5.45, 19.0).
2026-11-17: re-issued for the X1 USB-C -> micro-B conversion (board MD5 295cdfc5): X1 is now an Amphenol ICC
10118193-0001LF micro-USB B (LCSC C132562, two shell legs in plated 0.50 x 1.20 mm slots, no pegs), R27/R28 (the
USB-C CC pull-downs) are gone, Q1 moved 1.46 mm east (clear of X4's rear leg).
2026-12-01: Rev 2 release (board MD5 9909beed): the SDRAM DQ series resistors R119-R134 (22 ohm 0201, Yageo
RC0201FR-0722RL; R83 moved for them), R80 and C168 moved 0.04 mm for PCBWay's non-plated hole limits, and the
1080 outer prepreg.
2026-12-02: Rev 2 re-issued for the Level 1 mounting-hole keepout (board MD5 d341acbe; docs/mounting_holes.md,
tools/route/mount_fix/README.md). BOM unchanged (same lines, MPNs and quantities; only the LED polarity notes' X
positions follow LD3-LD5). CPL: R80 and R82 moved from the Top to the Bottom (64 top / 130 bottom fitted, was
66 / 128); R136 turned 90 -> 180 and U10 0 -> 90; LD3, LD4, LD5 (+0.86 x), U4 (-0.55 x), C11 (top), C168 and C161
(bottom) moved. MOVED_2026_12_02 pins their saved positions. The PANEL notes give the left-edge stretch for C168 /
C161 and C11's new edge distance, and the X1 note names C168 beside MH1.
2026-12-02 review: X1's shell legs are pin-in-paste by preference (top-stencil apertures, overprint kept off U10-8
and LD6-A), with the iron as the fallback (the BOM X1 line note follows); the bottom-side soak bullet is generic and
names C161, R80, R82 and C168; the drawings' random PDF /ID is pinned (pin_pdf_id), so a re-run is byte-identical.
2026-12-02 post-release fix (corrected re-issue of the same release): pad_gap measures the obround X1 slot lands as
obrounds (pad_core, ported from Rev 1), so the X1 note's C168-2 / C149-2 gaps are 0.61 / 0.73 mm (were 0.41 / 0.54,
a rectangle bound); the flat-side gaps (U10-8, LD6-A, C168-1, C149-1) are unchanged.
2026-12-02 review of the post-release fixes (nit N1): the pin-in-paste overprint keep-off distance counts the
filled and capped via-in-pad lands as part of their pad (fab_facts via_in_pad), so U10-8 is 0.58 mm from MH1's land
(its 0.30 mm Top-L2 laser land pokes 0.025 mm past the pad's long edges; the pad alone is 0.59 mm).
2026-12-06: Rev 2 re-issued for the X3 turn (board MD5 e9c20db0; docs/x3_rotation.md, tools/route/x3_rot/README.md).
The 2026-12-02 notes TYPED "per our placement record the card opening faces the right board edge" while that
board's X3 (Hirose DM3D-SF, bottom side, rot 90) had its card mouth facing west, into the board. X3 is now Bottom
rot 270 at (44.075, 11.455): mouth 1.00 mm and contact tails 0.50 mm inside the right short edge, an inserted card
3.35 mm past it; R80 moved 0.10 mm south (MOVED_2026_12_06 pins both). MATING GATE (ported from Zulu_A7_Fab_B,
2026-12-03): main() runs tools/mating_gate.py right after the body gate (FAIL stops before anything is written) and
keeps its per-connector result in MATING; the X3 sentence is built whole by x3_card_note() (part, side, opening,
edge in top view and in the mirrored bottom drawing), and the X3 / X4 BOM line notes moved to EDGE_LINE_NOTES with
their edge words from mating_edge(). X1, X2 and X5 are EXEMPT from the gate (tools/mating.json, owner decision
2026-12-04): their typed edge words stay, tied by check_exempt_words() to the exempted placement and to the board
edge nearest their pads. REFLOW_LIMITS carries Hirose's DM3D rating (peak 250 C, 2 reflow cycles maximum;
check_reflow_limits() re-reads the catalogue page when Datasheet/ is present); the bottom-side X3 uses both cycles,
so the notes forbid a third pass and hot-air rework of X3. PANEL: the whole right short edge is tab-free.
2026-12-06 review: pin_pdf_id() also accepts a trailer /ID entry that MuPDF wrote as a (literal) string instead of
<hex> (about 1.8 % of saves; the run used to stop with BOM, CPL, notes and an unpinned drawing already written), and
main() writes, validates and zips every output in a staging folder and moves them into assembly/ only after that
passed, so a failed run leaves assembly/ untouched. The outputs are byte-identical to the 22:02 run's.
2026-12-06 review, Rev 1's findings ported the same night: NO_WASH: Hirose's Precautions 1 on the same catalogue
page ("Do not immerse or clean the entire connector with cleaning solutions") goes into X3's BOM line, the
sensitive-parts box and the reflow section; REFLOW_LIMITS' regex now matches that sentence too. validate() re-reads
the CPL of the superseded 2026-12-02 zip in backups/ (when present, SHA-256 pinned): CPL_2026_12_02 must equal its
X3 / R80 rows, and X3 and R80 must be the only rows that changed.
2026-12-07 verify (both Revs): REFLOW_LIMITS' printed limit is built from REFLOW_PROFILES, and check_reflow_limits()
captures each of its numbers (preheat 150-200 C, 90-120 s, about 50 s soldering, 230 C min., peak 250 C, 2 cycles)
from the datasheet page in a named regex group and asserts it equals the profile. The outputs are unchanged.
2026-12-16: Rev 2 re-issued for the blue DONE LED (docs/ld5_blue.md; board MD5 9f45232b, parameters only): LD5
LTST-C191KFKT (orange) -> LTST-C191TBKT-5A (blue), R135 1K -> 140R (joins R12/R16's BOM line). CPL and drawings'
placement unchanged. check_against_2026_12_11() compares with the superseded 2026-12-11 zip in backups/;
check_against_2026_12_06() now checks that zip, not this release, against the 2026-12-06 one.

REV 3 (2026-12-16): X3 is the push-push Molex 503398-1892 instead of the push-pull Hirose DM3D-SF (owner decision
2026-12-16; tools/route/x3_molex/SPEC.md). What differs from the Rev 2 script:
  * names Asar_Feather_Rev3_..., STALE_MPNS refuses DM3D-SF, X3_MPN must be on the BOM as X3;
  * the CHANGES section says only what changed from Rev 2's released 2026-12-16 package, read from its zip in
    ../Rev_2/assembly: moved_parts() lists every CPL row that differs, with both values, and stops unless those are the
    parts pinned in REV3_MOVED (names of the Rev 3 script);
    check_against_rev2() stopped if any BOM line but X3's changed. The earlier Rev 2 tables (MOVED_2026_12_02,
    MOVED_2026_12_06, CPL_2026_12_02) and their three zip checks stay in Rev 2's script;
  * the X3 sentences are for a housing that stands PAST the edge (x3_card_note(), the PANEL bullet): front, pads and
    the ejected / locked / pushed card end come from the mating gate's result and tools/mating.json card_out; the
    bottom drawing shows the housing (dashed, past the edge) and the card-opening arrow (draw_x3_housing());
  * Hirose's reflow rating is gone with the part. Molex's is in PS-503398-002-001, which is not in Datasheet/: PROCESS_SPEC
    names that document in the BOM line, the notes and the order review, and prints its limits as read on 2026-12-16
    (review of the saved board: without them the notes gave PCBWay no number, and the stencil bullet's house reductions
    worked against Molex's 0.12 mm of paste). No tool re-reads them, because the PDF is not in the repository;
  * the fastener and support-pin diameters at the four mounting holes are printed from release_body_gate's Level 1
    check (3.7 mm on the bottom side at holes C and D, owner-accepted exception of 2026-12-16).

REV 4 (2026-12-25): routing redrawn (docs/rev4_layout.md) and the finishing pass (docs/finishing_pass.md: GND fill on
Top and Bottom, C38 to the top side beside Q1, fiducials FD1-FD6). What differs from the Rev 3 script:
  * names Asar_Feather_Rev4_..., RELEASE_DATE 2026-12-25;
  * the CHANGES section compares with Rev 3's released 2026-12-16 package, read from its zip in ../Rev_3/assembly
    (rev3_release(); the Rev 3 script's comparison with Rev 2 stays there): check_moved() stops unless only the parts
    of REV4_MOVED ({"C38"}) moved, check_against_rev3() unless the BOM lines that changed are REV4_BOM_CHANGES's (none);
  * FIDUCIALS / check_fiducials() / fiducial_lines(): the six fiducials, checked against the saved board, listed under
    PANEL and drawn on both drawings (draw_fiducials());
  * the GND pads joined to the fill directly come from package_fabrication_release.solid_gnd_text(), which checks rule
    PolygonConnect_GND_SOLID on the PcbDoc (release review 2026-12-25: the notes had named only U2 and U8); X3's shell
    tabs G1-G4 are among them, so the first-article profiles ask for a thermocouple on one and the iron touch-up allowance
    is for X3's contact joints only;
  * UNEQUAL_0201: the 0201 parts whose two ends still wet 0.20 pad areas or more differently after the neck-down of
    the release review's DFM-1 (board 97dc5fc4), listed with the tombstone-exposed parts. check_unequal_0201() measures
    the exported Gerbers with tools/route/neck/neck_wet.py on every run and stops if the list differs. R113 stays under
    QUALITY AND TEST for its consequence (an open R113 drives VCC1V8 toward the input), not for its wetting.

ORIGIN: copied 2026-11-11 from Zulu_A7_Fab_B/tools/generate_jlcpcb_assembly.py (PCBWay mode only) and
retargeted to the Asar Feather. Changes from Fab B: the board constants; the Asar parts (micro-USB B X1 with
plated shell slots, FT2232HQ QFN-64, AS4C32M16SB-7BIN FBGA, W25Q128JVPIQ WSON, 93LC46BT-I/MNY TDFN, STEMMA QT X5,
RESET button, SMD test pads JP3/JP4); X2 (the Feather 1x16 + 1x12 headers) is bought by PCBWay and SHIPPED
LOOSE, not soldered (LOOSE_PARTS, user decision 2026-11-11: two BOM purchase lines, X2 not in the CPL, its
holes left empty); LED polarity per LED (LD1/LD2 face the opposite way to LD3-LD6 here);
the panel is left to PCBWay's proposal; MPN sanity checks (package vs footprint, value code vs Comment);
the PROVISIONAL banner tied to docs/pcbway_vip_enquiry.md. Fab B's JLCPCB/neutral modes and LCSC table are
not carried over. Helpers are in tools/pcbway_inputs.py (cut-down copies of Fab B's bom_audit.py,
route_inputs.py and fix_text_orientation.py).
"""

import argparse
import csv
import hashlib
import json
import math
import os
import re
import struct
import subprocess
import sys
import tempfile
import textwrap
import zipfile
from collections import defaultdict

import olefile
import pymupdf as fitz

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pcbway_inputs as bom_audit                 # natkey, load_components (Asar sheets)
from pcbway_inputs import LAYER, U, kvs

# ---- Asar Feather board-specific constants (2026-11-11) ----
# Every packaged name and title carries the revision (since 2026-12-11; Rev 1's release has no revision in its names)
RELEASE_PREFIX = "Asar_Feather_Rev4"
RELEASE_NAME = "Asar Feather Rev 4"
# Rev 4: re-route + finishing pass. Set this and package_fabrication_release.py's RELEASE_DATE to the day of the release
# run (both must be the same: the notes name the fabrication zip, and validate() looks for it).
RELEASE_DATE = "2026-12-25"
BOARD_WIDTH = 50.80            # Feather outline 2000 x 900 mil, 2.54 mm corner radius
BOARD_HEIGHT = 22.86
CORNER_RADIUS = 2.54
# Rev 4 finishing pass (2026-12-24, docs/finishing_pass.md): six board fiducials, free pads FD1-FD6 (no designator, so in
# neither the CPL nor the BOM): name -> (side, x mm, y mm from the board's lower-left corner, as in the CPL, mask opening mm).
# Each is a 1.0 mm round copper dot with no paste. check_fiducials() compares this table with the saved PcbDoc: side, centre,
# the 1.0 mm round dot without hole, the manual mask expansion (opening - 1.0) / 2 and the paste expansion -0.5 or less (none).
FIDUCIALS = {"FD1": ("Top", 40.60, 8.30, 2.0), "FD2": ("Top", 16.56, 18.00, 1.6), "FD3": ("Top", 6.82, 9.54, 1.6),
             "FD4": ("Bottom", 3.15, 6.35, 2.0), "FD5": ("Bottom", 27.94, 3.88, 2.0), "FD6": ("Bottom", 43.18, 19.78, 2.0)}
FAB_ARCHIVE = f"{RELEASE_PREFIX}_PCBWay_Fabrication_{RELEASE_DATE}_PROVISIONAL.zip"
FAB_NOTES = f"{RELEASE_PREFIX}_PCBWay_FAB_NOTES.txt"
ASSEMBLY_ARCHIVE = f"{RELEASE_PREFIX}_PCBWay_Assembly_{RELEASE_DATE}_PROVISIONAL.zip"
FINISHED_THICKNESS = "about 1.55 mm (1.60 +/- 0.16 mm class)"   # 2026-12-01: 1080 outer prepregs (PCBWay 0.8:1 laser rule)
ENQUIRY = "docs/pcbway_vip_enquiry.md"

ROOT = os.path.dirname(HERE)
PROJECT = os.path.join(ROOT, "Asar_feather.PrjPcb")
PCB = os.path.join(PROJECT, "asar_feather.PcbDoc")
FAB_FACTS = os.path.join(HERE, "fab_facts.json")
ASSEMBLY = os.path.join(ROOT, "assembly")
BOM_FILENAME = f"{RELEASE_PREFIX}_PCBWay_BOM.csv"
CPL_FILENAME = f"{RELEASE_PREFIX}_PCBWay_CPL.csv"
NOTES_FILENAME = f"{RELEASE_PREFIX}_PCBWay_Assembly_Notes.txt"
DRAWING_FILENAME = f"{RELEASE_PREFIX}_PCBWay_Assembly_Drawing_{{side}}.pdf"
FORBIDDEN_TEXT = ("JLCPCB", "LCSC")   # never in a deliverable
# Connector mating directions (tools/mating_gate.py, 2026-12-06, as Zulu_A7_Fab_B 2026-12-03): main() runs the gate on
# PCB before anything is written and keeps its per-connector result here; the notes take their connector-opening words
# from it (mating_edge(); check_exempt_words() for the exempt X1 and X5).
MATING = {}
# The earlier PCBWay order number must never be in a deliverable either (public repo). The number itself stays out
# of this file: SHA-256 of each order number, matched against every token that looks like a PCBWay order number.
ORDER_SHA256 = {"4b77802bdde723a747a12d3526f308f0a84011df15acdd400fb8eeb3018f1674"}
# Overlapping lookahead, and every 12-14 character prefix of each candidate is hashed, so the number is still found
# when letters or digits run straight into it (a greedy, non-overlapping findall missed those cases).
ORDER_TOKEN = re.compile(rb"(?=(W\d{7}[A-Z0-9]{4,6}))", re.I)


def names_order(data):
    if isinstance(data, str):
        data = data.encode("latin-1", "replace")
    for m in ORDER_TOKEN.finditer(data):
        t = m.group(1).upper()
        if any(hashlib.sha256(t[:n]).hexdigest() in ORDER_SHA256 for n in range(12, len(t) + 1)):
            return True
    return False


ARTWORK_REFS = {"U$2", "U$3", "U$4", "U$5"}
NON_PART_LIBS = {"DOCFIELD", "CC_BY", "CC_CC", "CC_SA", "CC_COPYRIGHT"}

# Parts PCBWay buys but does NOT solder: packed loose with each board (user decision 2026-11-11). Each entry is
# one BOM purchase line: (MPN, maker, qty per board, description). The designator is not placed, not in the
# CPL and not DNS; main() checks that the schematic's MANF# / MANF name exactly these parts.
LOOSE_PARTS = {
    "X2": [
        ("PRPC016SAAN-RC", "Sullins", 1,
         "Feather header 1x16: 0.1 in (2.54 mm) male single-row strip, straight (vertical), through-hole, "
         "0.64 mm square gold-flash pins"),
        ("PRPC012SAAN-RC", "Sullins", 1,
         "Feather header 1x12: 0.1 in (2.54 mm) male single-row strip, straight (vertical), through-hole, "
         "0.64 mm square gold-flash pins"),
    ],
}
LOOSE_TYPE = "Ship loose"          # BOM Type of a loose line: bought, not placed
LOOSE_NOTE = ("SHIP LOOSE - do not solder, pack with each board. Buy {qty} per board and pack {qty} with each "
              "finished board; X2's 28 plated holes stay EMPTY at assembly (we solder the headers ourselves). "
              "Not in the CPL.")

# The maker each MPN prefix belongs to (as Fab B). The LTC3556-block edit wrote MANF=Samsung on Murata GRM
# parts and MANF=Yageo on the Panasonic ERA part; the BOM takes the maker from the MPN and prints each fix.
MPN_MANUFACTURER = {
    "GRM": "Murata",
    "DFE": "Murata",
    "BLM": "Murata",
    "CL05": "Samsung",
    "CL10": "Samsung",
    "CL21": "Samsung",
    "RC0201": "Yageo",
    "RC0402": "Yageo",
    "ERA-": "Panasonic",
}
MANUFACTURER_FIXES = []        # (ref, schematic MANF, MPN, maker used), filled by make_bom
MPN_PROBLEMS = []              # (refs, text), filled by check_mpns / make_bom

# MPN prefixes that fit each footprint (a mismatch is reported as a doubtful MPN, not fixed).
FOOTPRINT_MPN_PREFIX = {
    "C0201": ("GRM033", "GRM0335"),
    "C0402": ("GRM155", "CL05", "MSASJ105"),
    "C0603": ("GRM188", "CL10"),
    "C0805": ("GRM21", "CL21"),
    "R0201": ("RC0201", "ERA-1A"),
    "R0402": ("RC0402",),
    "IND2520": ("DFE2520",),
    "IND0603": ("BLM18",),
}

# Zulu A7 parts that the Feather replaced or removed: validate() fails if one reaches the BOM.
STALE_MPNS = {
    "105017-0001", "PPTC062LFBN-RC", "FT2232HL-REEL", "AS4C32M16SB-7TCN", "W25Q128JVSIQ", "93LC46BT-I/SN",
    "BQ24232RGTR", "TPS63802DLAR", "SC189ZSKTRT", "SC189LSKTRT", "PRPC009SAAN-RC", "PRPC011SAAN-RC",
    "TYPE-C-31-M-12",
    "DM3D-SF",                 # Rev 1 / Rev 2's X3; Rev 3 fits X3_MPN
}
# Rev 3's microSD socket, as the schematic's MANF# must spell it, its footprint and the second source (same pads)
X3_MPN = "503398-1892"
X3_PATTERN = "MOLEX-503398-1892"
X3_SECOND_SOURCE = ("GCT", "MEM2080-00-128-00-A")
# LD5 was the Zulu charger LED; the designator is reused since 2026-11-27 for the DONE LED (docs/led_port.md).
STALE_REFS = {"J1", "R29", "R30", "R31", "R32", "R33", "U5", "U6", "R78", "C162", "R27", "R28"}

LD0_NUMBERING = {
    "19-337/R6GHBHC-A01/2T": [
        "  Its datasheet's pin numbers depend on the revision: Rev.4 (DSE-0002657)",
        "  numbers the cathodes 1-3 and the anodes 4-6, Rev.6 numbers them like the",
        "  footprint. Follow the cathode mark, not the pad numbers.",
    ],
}


def clean(value):
    return " ".join((value or "").split())


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def md5(path):
    digest = hashlib.md5()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def git(*args):
    return subprocess.run(["git", "-C", ROOT, *args], check=True, capture_output=True, text=True).stdout.strip()


def source_line():
    tracked = subprocess.run(
        ["git", "-C", os.path.dirname(PCB), "ls-files", "--error-unmatch", "--", os.path.basename(PCB)],
        capture_output=True, text=True,
    ).returncode == 0
    if not tracked:
        return "Source: untracked working copy (the PCB SHA-256 below identifies it)"
    dirty = subprocess.run(
        ["git", "-C", os.path.dirname(PCB), "status", "--porcelain", "--", os.path.basename(PCB)],
        check=True, capture_output=True, text=True,
    ).stdout.strip()
    head = git("rev-parse", "HEAD")
    if dirty:
        return f"Source: working copy after commit {head[:7]} (the PCB SHA-256 below identifies it)"
    return f"Source commit: {head}"


def configure():
    global PCB, ASSEMBLY, FAB_FACTS
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--pcb", default=PCB, help="PcbDoc used for placement data")
    parser.add_argument("--assembly-dir", default=ASSEMBLY, help="directory for generated outputs")
    parser.add_argument("--fab-facts", default=FAB_FACTS, help="fab_facts.json of the same PcbDoc")
    args = parser.parse_args()
    PCB = os.path.abspath(args.pcb)
    ASSEMBLY = os.path.abspath(args.assembly_dir)
    FAB_FACTS = os.path.abspath(args.fab_facts)
    if not os.path.isfile(PCB):
        parser.error(f"PCB does not exist: {PCB}")


# ------------------------------------------------------------------ board --
def read_board():
    board_file = olefile.OleFileIO(PCB)
    indexed_components = dict(kvs(board_file, "Components6/Data", "SOURCEDESIGNATOR=").items())
    components = {record["SOURCEDESIGNATOR"]: record for record in indexed_components.values()}

    data = board_file.openstream("Pads6/Data").read()
    pads = []
    offset = 0
    while offset + 5 <= len(data):
        record_type = data[offset]
        record_length = struct.unpack("<I", data[offset + 1: offset + 5])[0]
        if record_type != 2:
            break
        name = data[offset + 6: offset + 6 + data[offset + 5]].decode("latin-1")
        offset += 5 + record_length
        for _ in range(3):
            block_length = struct.unpack("<I", data[offset: offset + 4])[0]
            offset += 4 + block_length
        block_length = struct.unpack("<I", data[offset: offset + 4])[0]
        body = data[offset + 4: offset + 4 + block_length]
        offset += 4 + block_length
        block_length = struct.unpack("<I", data[offset: offset + 4])[0]
        offset += 4 + block_length
        if len(body) < 60:
            continue
        component_index = struct.unpack("<h", body[7:9])[0]
        ref = indexed_components.get(component_index, {}).get("SOURCEDESIGNATOR")
        if not ref:
            continue
        x = struct.unpack("<i", body[13:17])[0] * U
        y = struct.unpack("<i", body[17:21])[0] * U
        size_x = struct.unpack("<i", body[21:25])[0] * U
        size_y = struct.unpack("<i", body[25:29])[0] * U
        hole = struct.unpack("<i", body[45:49])[0] * U
        rotation = struct.unpack("<d", body[52:60])[0]
        if round(rotation) % 180 == 90:
            size_x, size_y = size_y, size_x
        pads.append({
            "ref": ref, "pad": name, "layer": LAYER.get(body[0], str(body[0])),
            "x": x, "y": y, "sx": size_x, "sy": size_y, "hole": hole,
            "round": body[49] == body[50] == body[51] == 1,
        })
    board_file.close()
    return components, pads


def check_fiducials():
    """The free pads FD1-FD6 of the saved PcbDoc against FIDUCIALS: side, centre (within 0.005 mm), 1.0 mm round copper without
    hole, manual mask expansion = (opening - 1.0) / 2 (within 0.005 mm) and manual paste expansion of -0.5 mm or less (no paste on
    a 1.0 mm dot). read_board() skips pads without a part, so this reads Pads6 again. Raises on any difference."""
    board_file = olefile.OleFileIO(PCB)
    data = board_file.openstream("Pads6/Data").read()
    board_file.close()
    found = {}
    offset = 0
    while offset + 5 <= len(data):
        record_length = struct.unpack("<I", data[offset + 1: offset + 5])[0]
        if data[offset] != 2:
            break
        name = data[offset + 6: offset + 6 + data[offset + 5]].decode("latin-1")
        offset += 5 + record_length
        for _ in range(3):
            offset += 4 + struct.unpack("<I", data[offset: offset + 4])[0]
        block_length = struct.unpack("<I", data[offset: offset + 4])[0]
        body = data[offset + 4: offset + 4 + block_length]
        offset += 4 + block_length
        offset += 4 + struct.unpack("<I", data[offset: offset + 4])[0]
        if len(body) < 103 or struct.unpack("<H", body[7:9])[0] != 0xFFFF or not name.startswith("FD"):
            continue
        found[name] = (LAYER.get(body[0], str(body[0])), struct.unpack("<i", body[13:17])[0] * U,
                       struct.unpack("<i", body[17:21])[0] * U, struct.unpack("<i", body[21:25])[0] * U,
                       struct.unpack("<i", body[25:29])[0] * U, struct.unpack("<i", body[45:49])[0] * U, body[49],
                       struct.unpack("<i", body[86:90])[0] * U, struct.unpack("<i", body[90:94])[0] * U, (body[101], body[102]))
    if sorted(found) != sorted(FIDUCIALS):
        raise ValueError(f"fiducials on the board {sorted(found)} differ from FIDUCIALS {sorted(FIDUCIALS)}")
    for name, (side, x, y, opening) in FIDUCIALS.items():
        layer, bx, by, sx, sy, hole, shape, paste, mask, modes = found[name]
        if layer != side or abs(bx - x) > 0.005 or abs(by - y) > 0.005 or abs(sx - 1.0) > 0.001 or abs(sy - 1.0) > 0.001 \
                or hole > 1e-6 or shape != 1 or modes != (2, 2) or abs(mask - (opening - 1.0) / 2) > 0.005 or paste > -0.5:
            raise ValueError(f"{name} on the board ({layer}, {bx:.3f}, {by:.3f}, {sx:.3f} x {sy:.3f}, hole {hole:.3f}, "
                             f"shape {shape}, mask {mask:.3f}, paste {paste:.3f}, modes {modes}) is not "
                             f"FIDUCIALS[{name!r}] = {FIDUCIALS[name]}")
    return found


def fiducial_lines(geometry):
    """The assembly-note lines that list the board fiducials (FIDUCIALS, checked against the board by check_fiducials()),
    and where the look-alike JP3/JP4 test pads are (measured on the board)."""
    tp = [p for ref in ("JP3", "JP4") for p in geometry[ref]["pads"]]
    if len(tp) != 6 or {p["layer"] for p in tp} != {"Bottom"} or any(abs(p["sx"] - 1.0) > 0.01 or not p["round"] for p in tp):
        raise ValueError("JP3/JP4 are no longer six 1.0 mm round bottom pads: rewrite the fiducial look-alike line")
    jp = (min(p["x"] for p in tp), max(p["x"] for p in tp), min(p["y"] for p in tp), max(p["y"] for p in tp))
    where = {side: ", ".join(f"{n} X {x:.2f} Y {y:.2f}" for n, (s, x, y, _) in FIDUCIALS.items() if s == side)
             for side in ("Top", "Bottom")}
    small = [n for n, v in FIDUCIALS.items() if v[3] < 2.0]
    return [
        "- The board has three fiducials per side: a round 1.0 mm copper dot, no paste,",
        f"  in a 2.0 mm mask opening ({' and '.join(small)}: 1.6 mm). They are free pads, so they",
        "  are in neither the CPL nor the BOM. Millimetres from the board's lower-left corner, as in the CPL:",
        f"  Top: {where['Top']}.",
        f"  Bottom (X not mirrored): {where['Bottom']}.",
        "  Both drawings show them (purple). FD2 has 0201 pads 1.03 mm from its centre",
        "  (outside its 1.6 mm opening): if your camera needs a wider clear zone, use FD1",
        "  and FD3 on the top side.",
        f"  The 2 x 3 group of 1.0 mm round pads on the bottom side at X {jp[0]:.1f}-{jp[1]:.1f},",
        f"  Y {jp[2]:.1f}-{jp[3]:.1f} is the DNS test pads JP3/JP4, not fiducials.",
        "  Please put global fiducials on the rails as well (top and bottom), placed so",
        "  that a turned panel does not match.",
    ]


def component_geometry(components, pads):
    grouped = defaultdict(list)
    for pad in pads:
        grouped[pad["ref"]].append(pad)
    geometry = {}
    for ref, component in components.items():
        if ref in ARTWORK_REFS:
            continue
        component_pads = grouped.get(ref, [])
        if not component_pads:
            raise ValueError(f"{ref} has no PCB pads")
        x0 = min(pad["x"] - pad["sx"] / 2 for pad in component_pads)
        x1 = max(pad["x"] + pad["sx"] / 2 for pad in component_pads)
        y0 = min(pad["y"] - pad["sy"] / 2 for pad in component_pads)
        y1 = max(pad["y"] + pad["sy"] / 2 for pad in component_pads)
        layer = "Bottom" if component.get("LAYER") == "BOTTOM" else "Top"
        geometry[ref] = {
            "ref": ref, "footprint": component.get("PATTERN", ""), "layer": layer,
            "rotation": int(round(float(component.get("ROTATION", "0")))) % 360,
            "x": (x0 + x1) / 2, "y": (y0 + y1) / 2, "bbox": (x0, y0, x1, y1), "pads": component_pads,
            "has_smd": any(pad["hole"] <= 1e-6 for pad in component_pads),
            "has_th": any(pad["hole"] > 1e-6 for pad in component_pads),
        }
    return geometry


def board_via_totals():
    """{(span, hole mm): count} straight from the PcbDoc, to check fab_facts.json against."""
    from altium_monkey import AltiumPcbDoc
    names = {1: "Top", 4: "L2", 2: "L3", 3: "L4", 5: "L5", 32: "Bot"}
    totals = defaultdict(int)
    for via in AltiumPcbDoc.from_file(PCB).vias:
        totals[(f"{names[via.layer_start]}-{names[via.layer_end]}", round(via.hole_size_mils * 0.0254, 2))] += 1
    return dict(totals)


def load_fab_facts():
    """fab_facts.json, refused if it is older than the PcbDoc or its via totals differ from the board's."""
    if not os.path.isfile(FAB_FACTS):
        raise ValueError(f"missing {FAB_FACTS}: run tools/fab_facts.py first")
    if os.path.getmtime(FAB_FACTS) < os.path.getmtime(PCB):
        raise ValueError("fab_facts.json is older than the PcbDoc: re-run tools/fab_facts.py")
    facts = json.load(open(FAB_FACTS, encoding="utf-8"))
    totals = board_via_totals()
    via_total = sum(totals.values())
    through = sum(n for (span, _), n in totals.items() if span == "Top-Bot")
    buried = sum(n for (span, _), n in totals.items() if span == "L3-L4")
    if (facts["via_total"], facts["through_total"], facts["buried_total"], facts["laser_total"]) != \
            (via_total, through, buried, via_total - through - buried):
        raise ValueError("fab_facts.json via totals differ from the PcbDoc")
    return facts, totals


# ------------------------------------------------------------- schematic --
def schematic_parts():
    return {ref: c for ref, c in bom_audit.load_components().items() if c["lib"] not in NON_PART_LIBS}


def is_fitted(ref, parts):
    """Placed (soldered) by the assembler: not DNS and not a ship-loose part."""
    return parts[ref]["params"].get("DNS") != "Yes" and ref not in LOOSE_PARTS


def fitted_refs(parts):
    return {ref for ref in parts if is_fitted(ref, parts)}


def loose_refs(parts):
    """Bought by the assembler and shipped loose: neither fitted nor DNS."""
    return {ref for ref in parts if ref in LOOSE_PARTS and parts[ref]["params"].get("DNS") != "Yes"}


def dns_refs_of(parts):
    return set(parts) - fitted_refs(parts) - loose_refs(parts)


def check_loose(parts):
    """The schematic must name exactly the loose lines' MPNs (joined by ' + ') and their maker."""
    for ref, lines in LOOSE_PARTS.items():
        if ref not in parts:
            raise ValueError(f"loose part {ref} is not in the schematic")
        params = parts[ref]["params"]
        want_mpn = " + ".join(mpn for mpn, _, _, _ in lines)
        if clean(params.get("MANF#")) != want_mpn:
            raise ValueError(f"{ref} schematic MANF# '{clean(params.get('MANF#'))}' != loose lines '{want_mpn}'")
        makers = {maker for _, maker, _, _ in lines}
        if makers != {clean(params.get("MANF"))}:
            raise ValueError(f"{ref} schematic MANF '{clean(params.get('MANF'))}' != loose makers {sorted(makers)}")


def value_in_ohms(text):
    """'4.7K' / '5.1k' / '845' / '12K 1%' / '104K' -> ohms."""
    m = re.match(r"\s*([\d.]+)\s*([kKmM]?)", text or "")
    if not m:
        return None
    return float(m.group(1)) * {"": 1, "k": 1e3, "K": 1e3, "m": 1e6, "M": 1e6}[m.group(2)]


def value_in_farads(text):
    m = re.match(r"\s*([\d.]+)\s*([pnu])F", text or "")
    if not m:
        return None
    return float(m.group(1)) * {"p": 1e-12, "n": 1e-9, "u": 1e-6}[m.group(2)]


def code3(code, unit):
    """3-character EIA value code ('104', '4R7', '100') -> value, in pF for caps or ohms for resistors."""
    if "R" in code:
        return float(code.replace("R", "."))
    return float(code[:2]) * 10 ** int(code[2])


def mpn_value(mpn):
    """(kind, value) the MPN itself encodes, or None when the pattern is not one checked here."""
    m = re.match(r"RC0[24]0[12]FR-07(\d+)([RK])(\d*)L$", mpn)
    if m:
        return ("R", float(f"{m.group(1)}.{m.group(3) or 0}") * (1e3 if m.group(2) == "K" else 1))
    m = re.match(r"ERA-1AEB(\d{3})(\d)C$", mpn)
    if m:
        return ("R", float(m.group(1)) * 10 ** int(m.group(2)))
    m = re.match(r"742C\d{3}(\d{3})JP$", mpn)
    if m:
        return ("R", code3(m.group(1), "ohm"))
    m = re.match(r"GRM(?:03|15|18|21|31|32)\w\w\w\d\w(\d\d[\dR])", mpn)   # size, height, TC, voltage, value
    if m:
        return ("C", code3(m.group(1), "pF") * 1e-12)
    m = re.match(r"CL\d\d\w(\d\d\d)", mpn)
    if m:
        return ("C", code3(m.group(1), "pF") * 1e-12)
    m = re.match(r"MSASJ105\w{3}(\d{3})", mpn)
    if m:
        return ("C", code3(m.group(1), "pF") * 1e-12)
    m = re.match(r"DFE\d{6}\w-(\d)R(\d)M", mpn)
    if m:
        return ("L", float(f"{m.group(1)}.{m.group(2)}") * 1e-6)
    return None


def check_mpns(parts):
    """Doubtful MPNs: package prefix vs footprint, encoded value vs the schematic Comment."""
    for ref in sorted(fitted_refs(parts), key=bom_audit.natkey):
        params = parts[ref]["params"]
        mpn = clean(params.get("MANF#"))
        comment = clean(params.get("Comment"))
        fp = parts[ref]["fp"]
        if not mpn:
            MPN_PROBLEMS.append(([ref], "no MANF# (MPN) on the schematic part"))
            continue
        if not clean(params.get("MANF")):
            MPN_PROBLEMS.append(([ref], f"{mpn}: no MANF (manufacturer) on the schematic part"))
        prefixes = FOOTPRINT_MPN_PREFIX.get(fp)
        if prefixes and not mpn.startswith(prefixes):
            MPN_PROBLEMS.append(([ref], f"{mpn} does not look like a {fp} part"))
        encoded = mpn_value(mpn)
        if encoded is None:
            continue
        kind, value = encoded
        if kind == "R":
            stated = value_in_ohms(comment)
        elif kind == "C":
            stated = value_in_farads(comment)
        else:
            m = re.match(r"([\d.]+)uH", comment)
            stated = float(m.group(1)) * 1e-6 if m else None
        if stated is None or abs(stated - value) > 1e-3 * value:
            MPN_PROBLEMS.append(([ref], f"{mpn} encodes {value:g} but the Comment says '{comment}'"))


def make_bom(parts, geometry):
    groups = {}
    for ref in fitted_refs(parts):
        params = parts[ref]["params"]
        mpn = clean(params.get("MANF#")) or clean(params.get("Comment"))
        manufacturer = clean(params.get("MANF"))
        maker = next((m for prefix, m in MPN_MANUFACTURER.items() if mpn.startswith(prefix)), None)
        if maker and maker != manufacturer:
            MANUFACTURER_FIXES.append((ref, manufacturer, mpn, maker))
            manufacturer = maker
        footprint = parts[ref]["fp"] or geometry[ref]["footprint"]
        groups.setdefault((mpn, manufacturer, footprint), []).append(ref)

    rows = []
    for (mpn, manufacturer, footprint), refs in groups.items():
        refs = sorted(refs, key=bom_audit.natkey)
        comments = sorted({clean(parts[r]["params"].get("Comment")) for r in refs
                           if clean(parts[r]["params"].get("Comment"))})
        kinds = {"Mixed" if geometry[r]["has_smd"] and geometry[r]["has_th"]
                 else "THT" if geometry[r]["has_th"] else "SMT" for r in refs}
        if len(kinds) != 1:
            raise ValueError(f"mixed assembly types in BOM group {refs}")
        rows.append({"Comment": " / ".join(comments) or mpn, "Designator": ",".join(refs),
                     "Footprint": footprint, "Manufacturer": manufacturer, "Manufacturer Part Number": mpn,
                     "Qty per PCB": str(len(refs)), "Assembly Type": next(iter(kinds)), "_refs": refs})
    rows.sort(key=lambda row: bom_audit.natkey(row["_refs"][0]))
    return rows


PCBWAY_COLUMNS = ["Item #", "Designator", "Qty", "Manufacturer", "Mfg Part #", "Description / Value",
                  "Package/Footprint", "Type", "Your Instructions / Notes"]

PACKAGE_NAMES = {
    "742C043": "CTS 742C043: 2-element concave resistor array, 1.6 x 1.6 mm, 0.8 mm pitch",
    "742C083": "CTS 742C083: 4-element concave resistor array, 3.2 x 1.6 mm, 0.8 mm pitch",
    "742C163": "CTS 742C163: 8-element concave resistor array, 6.4 x 1.6 mm, 0.8 mm pitch",
    "32X25": "3.2 x 2.5 mm SMD oscillator",
    "IND2520": "2520 SMD inductor, 2.5 x 2.0 mm",
    "IND0603": "0603 SMD ferrite bead",
    "LED0603": "0603 SMD LED",
    "EVERLIGHT-19-337": "1.6 x 1.6 mm SMD RGB LED (Everlight 19-337 land)",
    "XC7A35T-CPG236": "CPG236 BGA, 10 x 10 mm, 0.5 mm pitch, 238 balls",
    "QFN-64-9X9-P0.5-EP4.35": "QFN-64 (VQFN), 9 x 9 mm, 0.5 mm pitch, 4.35 mm exposed pad",
    "FBGA-54-8X8-P0.8": "54-ball FBGA, 8 x 8 mm, 0.8 mm pitch",
    "WSON-8-6X5-P1.27": "WSON-8, 6 x 5 mm, 1.27 mm pitch, exposed pad",
    "TDFN-8-2X3-P0.5": "TDFN-8 (Microchip MN), 2 x 3 mm, 0.5 mm pitch, exposed pad",
    "QFN28-UFD-4X5": "QFN-28 (ADI UFD), 4 x 5 mm, 0.5 mm pitch, exposed pad (pin 29)",
    "SOT23-5": "SOT-23-5",
    "AMPHENOL-10118193-0001LF": "micro-USB B receptacle, flanged: 5 SMT contacts, 4 SMT shell pads, 2 shell legs in plated slots",
    "JST-S2B-PH-SM4-TB": "JST PH 2-pin side-entry SMT header",
    "JST-SM04B-SRSS-TB": "JST SH 1.0 mm 4-pin side-entry SMT header",
    "MOLEX-503398-1892": "Molex 503398 microSD push-push socket, SMT, 13.1 x 14.05 x 1.28 mm",
    "PTS810": "C&K PTS810 SMT tactile switch, 4.2 x 3.2 mm",
    "FEATHER-28": "Feather header holes, 1x16 + 1x12, 2.54 mm pitch, 1.0 mm plated",
    "TP-1X03-SMD": "three 1.0 mm round SMD test pads, 1.27 mm pitch",
}

PCBWAY_LINE_NOTES = {
    # 2026-12-11 tape-out fixes: the approved alternates, in order (U1_ALTERNATES); 2026-12-06 text: "the approved
    # substitute for XC7A35T-1CPG236C (same die, package and pinout)"
    "XC7A35T-2CPG236I": (
        "Speed grade -2, industrial temperature. Approved alternates, only if this part cannot be bought from an "
        "AMD-authorized distributor, in this order: XC7A35T-2CPG236C, then XC7A35T-1CPG236I, then "
        "XC7A35T-1CPG236C (same die, package and pinout); one part number for the whole order (no mixed "
        "grades), named in the quote. Every one from an "
        "AMD-authorized distributor only (e.g. Digi-Key, Mouser, Avnet); no local, broker or open-market stock. "
        "0.5 mm BGA on 0.25 mm lands with filled, capped microvias in the lands: X-ray every board. Moisture "
        "sensitive: follow the MSL label."
    ),
    # 2026-12-11 tape-out fixes: U2's exposed pad is on GND (FTDI DS_FT2232H 8.1 note 2); 2026-12-06 text: "Exposed
    # pad: the land has no net (the datasheet says the pad is not internally grounded); solder it with reduced paste."
    "FT2232HQ-REEL": (
        "QFN-64 9 x 9 mm (the HQ, not the LQFP HL); FT2232HQ-TRAY is the same part in trays (packaging code "
        "only). Buy only from an FTDI-authorized distributor (FTDI clones exist); no broker stock. Exposed pad "
        "on GND, with nine filled and capped laser vias in it: reduced, windowpane paste; solder it. X-ray the "
        "exposed-pad joint on the first article (voiding about 30 % or less). Moisture sensitive: follow the MSL "
        "label."
    ),
    "AS4C32M16SB-7BIN": (
        "54-ball FBGA 8 x 8 mm, 0.8 mm pitch, 0.40 mm lands (the -7BIN, not the TSOP -7TCN). X-ray every "
        "board. Moisture sensitive: follow the MSL label."
    ),
    "W25Q128JVPIQ": ("WSON-8 6 x 5 mm (the JVPIQ, not the SOIC JVSIQ). Exposed pad land has no net: solder it "
                     "with reduced paste. Moisture sensitive: follow the MSL label."),
    "93LC46BT-I/MNY": "TDFN-8 2 x 3 mm, top side. Exposed pad land has no net: solder it with reduced paste.",
    "LTC3556EUFD#PBF": (
        "Bottom side. Exposed pad (pin 29) is GND: windowpane paste, about 50-60 % coverage, X-ray on the first article (voiding about 30 % or less). The tape-and-reel "
        "ordering code LTC3556EUFD#TRPBF is the same part. Follow the MSL label."
    ),
    "SC189ASKTRT": "U7 = 1.0 V FPGA core (the only SOT-23-5 on the board).",
    "DFE252012F-2R2M=P2": (
        "L1, L2, L9 = 2.2 uH. Look-alike 2520 bodies: L3 is 1.5 uH (DFE252010P-1R5M=P2) and L8 "
        "3.3 uH (DFE252012F-3R3M=P2). Load each position from its own reel."
    ),
    "DFE252010P-1R5M=P2": "L3 = 1.5 uH (U7 buck). Look-alike of L1/L2/L8/L9: load from its own reel.",
    "DFE252012F-3R3M=P2": "L8 = 3.3 uH (U8 PowerPath). Look-alike of L1/L2/L3/L9: load from its own reel.",
    "19-337/R6GHBHC-A01/2T": (
        "Water-clear lens. Polarity: cathodes = the cathode-mark column (board footprint pads 2, 4, 6; "
        "datasheet Rev.4 numbers them 1, 2, 3, Rev.6 like the footprint). The drawing's red bar and the "
        "silkscreen dot mark the cathode column."
    ),
    "10118193-0001LF": (
        "Top side, mouth overhanging the left (USB) board edge by 0.70 mm (flange 1.30 mm). "
        "Place in the LAST (top) reflow. The two shell legs in plated 0.50 x 1.20 mm slots (MH1, MH2): "
        "pin-in-paste preferred (add their apertures to the top stencil), hand soldering only as the fallback; "
        "no selective mini-wave (see notes)."
    ),
    # X1 above and X5 here: EXEMPT from the mating gate (tools/mating.json, owner decision 2026-12-04), so their edge
    # words stay typed; check_exempt_words() ties them to the exempted placement and the board edge nearest the pads
    "SM04B-SRSS-TB(LF)(SN)": "STEMMA QT. Top side, mouth toward the right board edge. Pin 1 = GND.",
    "PTS810SJM250SMTR LFS": "BTN (user) and RESET (FPGA reload): same part, top side.",
    # S2B-PH-SM4-TB(LF)(SN) (X4) and X3: see EDGE_LINE_NOTES (2026-12-06, edge words from the mating gate).
}

# Edge connectors (2026-12-06, as Zulu_A7_Fab_B 2026-12-03): (designator, BOM line note) whose {edge} / {compass} /
# {span} / {side} / {front} (the mating face past the edge, mm) come from the mating gate's result for that designator
# (mating_edge(); it refuses unless the opening is at a board edge, pointing out of the board). A REFLOW_LIMITS part
# gets its rating appended, a PROCESS_SPEC part the document to follow.
EDGE_LINE_NOTES = {
    X3_MPN: ("X3", (
        "microSD push-push socket, {side} side: the card opening faces the {edge} ({compass}) {span} board edge and "
        "the housing front stands {front:.2f} mm past it; align the part to its pads, flat on the board. "
        + " ".join(X3_SECOND_SOURCE) + " has the same pads: quote it as the second source if you need it, but do not "
        "fit it without our written approval. It sees the second (top-side) reflow upside down: support or glue if "
        "your process needs it, no glue under its housing or in its card slot."
    )),
    "S2B-PH-SM4-TB(LF)(SN)": ("X4", "Side entry, {side} side, mouth toward the {edge} board edge. Pin 1 = battery + "
                                    "(see notes)."),
}


def edge_line_note(mpn):
    """The BOM line note of an edge connector, its edge words from the mating gate; '' for other MPNs."""
    if mpn not in EDGE_LINE_NOTES:
        return ""
    ref, text = EDGE_LINE_NOTES[mpn]
    word, r = mating_edge(ref)
    note = text.format(edge=word, compass=r["edge_compass"], span=r["edge_span"], side=r["side"].lower(),
                       front=max(r["face_out"]))
    if mpn in REFLOW_LIMITS:
        _, limit, cycles, _, _, _ = REFLOW_LIMITS[mpn]
        note += (f" Reflow: {limit}, {cycles} reflow cycles maximum (datasheet). "
                 + (f"On the bottom side it goes through both reflows: no third pass and no hot-air rework at or near "
                    f"{ref}." if r["side"] == "Bottom" else "One reflow (top side, last)."))
    if mpn in PROCESS_SPEC:     # Rev 3
        _, maker, spec, limits, paste = PROCESS_SPEC[mpn]
        note += (f" Reflow: per {maker} product specification {spec}: {limits}. "
                 + (f"On the bottom side it goes through both reflows: no third pass and no hot-air rework at or near "
                    f"{ref}." if r["side"] == "Bottom" else "One reflow (top side, last).")
                 + f" Never reflow with a card in it. Stencil: {paste}.")
    if mpn in NO_WASH:     # 2026-12-06 review
        note += " " + NO_WASH[mpn][1]
    return note


# Reflow limits stricter than the J-STD-020 260 C class (2026-12-06, after Zulu_A7_Fab_B's 2026-12-03 review): MPN ->
# (designator, limit, maximum reflow cycles, datasheet file in the repository's Datasheet/ folder, PDF page index,
# regex that page's text must match). They go into the sensitive-parts box, the reflow paragraph, the part's BOM line
# and REQUIRED ORDER REVIEW; check_reflow_limits() re-reads the datasheet. Fab B's version refused bottom-side parts; here
# a bottom-side part is allowed when its rating allows the two reflows of a double-sided build.
# Rev 3 (2026-12-16): no entry. Rev 2's only one was the Hirose DM3D-SF at X3 (peak 250 C, 2 cycles); see PROCESS_SPEC.
DATASHEETS = os.path.normpath(os.path.join(HERE, "..", "..", "..", "Datasheet"))
# 2026-12-07 verify (both Revs): every number of the printed limit comes from REFLOW_PROFILES (MPN -> peak, minimum,
# zone_s, pre_lo, pre_hi, pre_t_lo, pre_t_hi, cycles) through REFLOW_TEXT, the regex captures each of them in a named
# group of the same name, and check_reflow_limits() asserts group == profile value for every one. Rev 2's script has a
# worked example (DM3D-SF).
REFLOW_PROFILES = {}
REFLOW_TEXT = ("peak {peak} C maximum and {minimum} C minimum, about {zone_s} s in the soldering zone, preheat "
               "{pre_lo}-{pre_hi} C for {pre_t_lo}-{pre_t_hi} s")
REFLOW_LIMITS = {}
# Rev 3: parts whose process limits are in a manufacturer specification that is not in Datasheet/, so that nothing here
# can re-read it: MPN -> (designator, maker, document, limits, paste). The limits were read on sheets 11, 12, 15 and 18 of
# PS-503398-002 on 2026-12-16 (tools/route/x3_molex/drawing_check.md, read again by two reviewers of the saved board). The
# soldering-heat test is two reflows, then two iron touches of 350 C for 3 s. The drawing allows the leads 0.10 mm out of
# plane, so paste thinner than Molex's 0.12 mm can leave a contact open. In the top pass X3's 50 s above 220 C pulls
# against U1's 60 s above 217 C (AMD UG475, table 5-2): X3_TOP_PASS says which limit rules, and the first article has to
# show the measured profiles. Molex's 240 C minimum peak is for making the joint, which happens in the first pass; the
# release review of 2026-12-16 found it asked for in the top pass too, against "run the lower zones cooler".
PROCESS_SPEC = {
    X3_MPN: ("X3", "Molex", "PS-503398-002-001",
             "first (bottom) pass: peak 240-255 C and 20-50 s above 220 C at its solder joints, preheat 150-190 C for "
             "60-120 s; second (top) pass: upper limits only, never above 255 C and never more than 50 s above 220 C; two "
             "reflow passes at most",
             "0.12 mm paste, 100 % apertures, no house reduction"),
}
X3_TOP_PASS = ("Top pass: U1 decides: its balls need at least 60 s above 217 C and a peak of 235 C or more (AMD UG475, table "
               "5-2). X3's joints may stay below 240 C there, but never above 255 C and never more than 50 s above 220 C. "
               "Run the lower zones cooler. If your planned profile cannot meet both, ask us before building.")
X3_REWORK = ("The top-side parts right of X = 36 mm (U3, U4, X5, BTN, LD0, C11 and the small parts between them) sit on the "
             "other side of the board behind X3: ask us before any hot-air rework of them, of X3 or of a part beside it, and "
             "before any rework of U1, whose preheating would heat X3 once more.")
PROFILE_PROOF = ("the measured profiles of both passes, with thermocouples at U1's outer balls, at one of X3's contact "
                 "joints and on X3's rear shell pad G3 (or G4), its joints most tied into the bottom GND fill")
NO_CLEAN = ("Lead-free SAC305, no-clean process only: solder paste, cored wire and any flux ROL0 or ROL1 (J-STD-004), on both "
            "sides, for X1's legs and for touch-up. No water-soluble flux anywhere: the boards cannot be washed.")
# What else the notes must say about X3 (fact check of 2026-12-16: validate() did not notice when one of these was lost).
X3_PHRASES = (X3_TOP_PASS, X3_REWORK, "no third reflow pass and no hot-air rework at or near X3", "(350 C, 3 s, at most twice)",
              "Never reflow with a card in X3 or its slider locked", "never pull a locked card",
              "To rework U3, ask us first", PROFILE_PROOF, NO_CLEAN, "no-clean paste and flux only")
# No batch washing: MPN -> (designator, BOM line sentence). Our own instruction for X3 (and Molex's, as the drawing check
# above read it): a push-push socket is open at the card slot, the eject cam and spring and the detect switch. Flux or
# cleaning solution left there gums the mechanism, or dries on the contacts: such a socket tests good at the factory and
# later contacts the card intermittently. It goes into the BOM line, the sensitive-parts box and a bullet of the reflow
# section.
NO_WASH = {
    X3_MPN: ("X3", "No washing: no immersion, spray or ultrasonic cleaning with X3 fitted. Keep flux and cleaning "
                   "solution out of its card slot and eject mechanism; if flux must be removed near X3, clean its "
                   "joints locally only. No-clean paste and flux only, on both sides of the board."),
}


def check_reflow_limits(bom_rows, geometry):
    """Fail unless every REFLOW_LIMITS part is on the BOM under its designator, its side's reflow count fits its rating
    (bottom side first, top side last: a bottom-side part goes through both reflows), its printed limit is REFLOW_TEXT
    filled from its REFLOW_PROFILES entry and its regex has one named group per profile number, and its datasheet
    (when the folder is present: Datasheet/ is not in git) still states every one of those numbers. Rev 3: the same
    designator check for PROCESS_SPEC, whose parts must not be in REFLOW_LIMITS as well, and for X3's footprint."""
    if geometry["X3"]["footprint"] != X3_PATTERN:
        raise ValueError(f"X3's footprint is {geometry['X3']['footprint']}, Rev 3 needs {X3_PATTERN}")
    for mpn, (ref, maker, spec, _, _) in PROCESS_SPEC.items():
        refs = next((row["_refs"] for row in bom_rows if row["Manufacturer Part Number"] == mpn), None)
        if refs != [ref] or mpn in REFLOW_LIMITS:
            raise ValueError(f"PROCESS_SPEC: {mpn} is not on the BOM as {ref} only (refs {refs}), or it has verified "
                             "REFLOW_LIMITS too: the schematic's MANF# must read exactly that")
        print(f"NOTE: {ref} ({mpn}): the limits of {maker} {spec} were read by hand on 2026-12-16 "
              "(tools/route/x3_molex/drawing_check.md); no tool re-reads them, the PDF is not in Datasheet/")
    for mpn, (ref, limit, cycles, pdf, page, rx) in REFLOW_LIMITS.items():
        refs = next((row["_refs"] for row in bom_rows if row["Manufacturer Part Number"] == mpn), None)
        if refs is None or ref not in refs:
            raise ValueError(f"REFLOW_LIMITS: {mpn} is not on the BOM as {ref} (refs {refs})")
        needed = 2 if geometry[ref]["layer"] == "Bottom" else 1
        if cycles < needed:
            raise ValueError(f"REFLOW_LIMITS: {ref} is on the {geometry[ref]['layer']} side and sees {needed} reflows, "
                             f"but {mpn} is rated for {cycles}")
        # 2026-12-07 verify: the printed text and cycle count are the profile's, and the regex captures every number
        want = REFLOW_PROFILES.get(mpn)
        if (want is None or limit != REFLOW_TEXT.format(**want) or cycles != want["cycles"]
                or set(re.compile(rx).groupindex) != set(want)):
            raise ValueError(f"REFLOW_LIMITS: {mpn}'s limit text, cycle count or regex groups are not those of its "
                             f"REFLOW_PROFILES entry {want}")
        path = os.path.join(DATASHEETS, pdf)
        if not os.path.exists(path):
            print(f"WARNING: {pdf} not found in Datasheet/; {mpn}'s reflow limit not re-read from the datasheet")
            continue
        with fitz.open(path) as doc:
            m = re.search(rx, doc[page].get_text())
        if not m:
            raise ValueError(f"REFLOW_LIMITS: {pdf} page {page + 1} no longer matches {rx!r}")
        got = {k: int(v) for k, v in m.groupdict().items()}
        if got != want:
            raise ValueError(f"REFLOW_LIMITS: {mpn}'s profile {want} != {pdf} page {page + 1} {got}")
        print(f"REFLOW_LIMITS {mpn} ({ref}) re-read from {pdf} page {page + 1}: "
              + ", ".join(f"{k} {got[k]}" for k in want))
    for mpn, (ref, _) in NO_WASH.items():     # Rev 3: our own rule, so only the designator is checked
        if ref not in next((row["_refs"] for row in bom_rows if row["Manufacturer Part Number"] == mpn), []):
            raise ValueError(f"NO_WASH: {mpn} is not on the BOM as {ref}")


DESCRIPTION_OVERRIDES = {
    "ECS-3225SMV-120-FP-TR": "12 MHz HCMOS SMD oscillator, +-10 ppm, 1.62-3.63 V, 3.2 x 2.5 mm",
    "LTC3556EUFD#PBF": ("USB power manager with PowerPath, 4.2 V Li-ion charger, two 400 mA buck "
                        "regulators and a 1 A buck-boost, QFN-28 4 x 5 mm (UFD), exposed pad"),
    "SC189ASKTRT": "1.5 A synchronous buck regulator, fixed 1.0 V output, SOT-23-5",
    "LTST-C191KGKT": "green 0603 SMD indicator LED",
    "LTST-C191KRKT": "red 0603 SMD indicator LED",
    "LTST-C191TBKT-5A": "blue 0603 SMD indicator LED, 470-475 nm, VF 2.65-3.05 V at 5 mA",   # LD5 since 2026-12-16
    "LTST-C191KSKT": "yellow 0603 SMD indicator LED",
    "742C163101JP": "8 x 100 ohm +-5% isolated concave resistor array, 6.4 x 1.6 mm, 0.8 mm pitch",
    "MSASJ105BB5475MFNA01": "4.7uF X5R 6.3V +-20% 0402 MLCC, 0.65 mm max",
    "10118193-0001LF": "Micro-USB 2.0 type B receptacle, right angle, SMT, flanged, 2 through-hole shell legs",
    "FT2232HQ-REEL": "FTDI FT2232HQ dual high-speed USB to UART/FIFO/JTAG bridge, QFN-64 9 x 9 mm",
    "AS4C32M16SB-7BIN": "512 Mbit SDRAM (32M x 16), 143 MHz, industrial, 54-ball FBGA 8 x 8 mm",
    "W25Q128JVPIQ": "128 Mbit SPI/QSPI NOR flash, industrial, WSON-8 6 x 5 mm",
    "93LC46BT-I/MNY": "1 Kbit Microwire serial EEPROM, industrial, TDFN-8 2 x 3 mm",
    "SM04B-SRSS-TB(LF)(SN)": "JST SH 1.0 mm 4-pin side-entry SMT header (STEMMA QT / Qwiic)",
    "XC7A35T-2CPG236I": "AMD Artix-7 FPGA XC7A35T, speed grade -2, industrial, CPG236 BGA 0.5 mm pitch",
}


# 2026-12-16: appended to the LED's polarity note. The suffix is part of the part number (the plain LTST-C191TBKT is
# graded at 20 mA); ESD, floor life and bake from Lite-On BNS-OD-C131/A4 (HBM 300 V; 168 h at 30 C / 70 % RH; 60 C, 24 h)
LED_LINE_NOTES = {
    "LTST-C191TBKT-5A": (" Order the -5A version (graded at 5 mA), not the plain LTST-C191TBKT. ESD-sensitive (300 V "
                         "HBM): ground operators and tools. Solder within 168 h of opening the bag, else bake at 60 C "
                         "for 24 h."),
}


def led_polarity_notes(geometry):
    """For the two-pad A/K LEDs: {ref: (side of pad K, X of K, X of A)}, from the PCB."""
    notes = {}
    for ref, item in geometry.items():
        names = {pad["pad"]: pad for pad in item["pads"]}
        if set(names) == {"A", "K"}:
            side = "EAST" if names["K"]["x"] > names["A"]["x"] else "WEST"
            notes[ref] = (side, names["K"]["x"], names["A"]["x"])
    return notes


def ld0_cathode_side(geometry):
    """'WEST' / 'EAST' / 'NORTH' / 'SOUTH': where LD0's cathode column (pads 2, 4, 6) lies from its anodes."""
    pads = {p["pad"]: p for p in geometry["LD0"]["pads"]}
    k = [pads[n] for n in ("2", "4", "6")]
    a = [pads[n] for n in ("1", "3", "5")]
    dx = sum(p["x"] for p in k) / 3 - sum(p["x"] for p in a) / 3
    dy = sum(p["y"] for p in k) / 3 - sum(p["y"] for p in a) / 3
    if abs(dx) > abs(dy):
        return "EAST" if dx > 0 else "WEST"
    return "NORTH" if dy > 0 else "SOUTH"


def buyer_spec(spec):
    spec = clean(spec).split(" -- ")[0]
    kept = []
    for clause in spec.split("; "):
        if re.search(r"replace|flagged|sheet p\d|section \d|DS_|same die|typo|alias|successor|"
                     r"obsolete|catalog|on 20\d\d-\d\d|LCSC|JLC", clause):
            continue
        if kept and len("; ".join(kept + [clause])) > 160:
            break
        kept.append(clause)
    return "; ".join(kept)


def pcbway_rows(rows, parts, geometry):
    leds = led_polarity_notes(geometry)
    out = []
    for row in rows:
        refs = row["_refs"]
        mpn = row["Manufacturer Part Number"]
        spec = buyer_spec(parts[refs[0]]["params"].get("SPEC"))
        comment = row["Comment"]
        description = DESCRIPTION_OVERRIDES.get(mpn) or (
            f"{comment}: {spec}" if spec and comment != mpn else (spec or comment))
        package = PACKAGE_NAMES.get(row["Footprint"], row["Footprint"])
        kind = {"SMT": "SMD", "THT": "thru-hole", "Mixed": "SMD"}[row["Assembly Type"]]
        note = PCBWAY_LINE_NOTES.get(mpn, "") or edge_line_note(mpn)   # 2026-12-06: X3 / X4 from the mating gate
        led_refs = [ref for ref in refs if ref in leds]
        if led_refs:
            note = "Polarity: cathode = pad K; " + "; ".join(
                f"{ref} K on the {leds[ref][0]} side (X {leds[ref][1]:.2f} mm)" for ref in led_refs) + \
                ". Follow the drawings' red bar."
            note += LED_LINE_NOTES.get(mpn, "")
        out.append({
            "Designator": row["Designator"], "Qty": row["Qty per PCB"], "Manufacturer": row["Manufacturer"],
            "Mfg Part #": mpn, "Description / Value": description, "Package/Footprint": package, "Type": kind,
            "Your Instructions / Notes": note, "_refs": refs, "_qty": int(row["Qty per PCB"]),
        })
    for ref, component in sorted(parts.items(), key=lambda kv: bom_audit.natkey(kv[0])):
        if is_fitted(ref, parts):
            continue
        fp = component["fp"] or geometry[ref]["footprint"]
        if ref in loose_refs(parts):
            for mpn, maker, qty, desc in LOOSE_PARTS[ref]:
                out.append({
                    "Designator": ref, "Qty": str(qty), "Manufacturer": maker, "Mfg Part #": mpn,
                    "Description / Value": desc, "Package/Footprint": "through-hole pin header, 2.54 mm pitch "
                    "(not placed: shipped loose)", "Type": LOOSE_TYPE,
                    "Your Instructions / Notes": LOOSE_NOTE.format(qty=qty), "_refs": [ref], "_qty": qty,
                })
            continue
        note = ("DNS - do not populate, do not buy. Bare SMD test pads (JTAG): leave empty; please remove "
                "their apertures from the bottom stencil (tinned pads are acceptable if you cannot).")
        desc = buyer_spec(component["params"].get("SPEC")) or clean(component["params"].get("Comment"))
        out.append({
            "Designator": ref, "Qty": "0", "Manufacturer": "", "Mfg Part #": "none (do not populate)",
            "Description / Value": desc, "Package/Footprint": PACKAGE_NAMES.get(fp, fp), "Type": "DNS",
            "Your Instructions / Notes": note, "_refs": [ref], "_qty": 0,
        })
    for item, row in enumerate(out, 1):
        row["Item #"] = str(item)
    return out


def write_bom(rows, parts, geometry):
    path = os.path.join(ASSEMBLY, BOM_FILENAME)
    with open(path, "w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=PCBWAY_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(pcbway_rows(rows, parts, geometry))
    return path


def cpl_refs(parts, geometry):
    return {ref for ref in fitted_refs(parts) if geometry[ref]["has_smd"]}


def write_cpl(parts, geometry):
    path = os.path.join(ASSEMBLY, CPL_FILENAME)
    with open(path, "w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        writer.writeheader()
        for ref in sorted(cpl_refs(parts, geometry), key=bom_audit.natkey):
            item = geometry[ref]
            writer.writerow({"Designator": ref, "Mid X": f'{item["x"]:.4f}mm', "Mid Y": f'{item["y"]:.4f}mm',
                             "Layer": item["layer"], "Rotation": item["rotation"]})
    return path


def assembly_counts(parts, geometry):
    fitted = fitted_refs(parts)
    return {side: sum(geometry[ref]["layer"] == side for ref in fitted) for side in ("Top", "Bottom")}


def edge_parts(geometry, fitted, limit=1.0):
    """Fitted parts whose pad copper comes within `limit` mm of a straight board edge, nearest first."""
    best = {}
    for ref in fitted:
        for pad in geometry[ref]["pads"]:
            for edge, dist in (("left", pad["x"] - pad["sx"] / 2),
                               ("right", BOARD_WIDTH - pad["x"] - pad["sx"] / 2),
                               ("bottom", pad["y"] - pad["sy"] / 2),
                               ("top", BOARD_HEIGHT - pad["y"] - pad["sy"] / 2)):
                if dist < limit and dist < best.get((ref, edge), 99.0):
                    best[(ref, edge)] = dist
    return sorted(((r, e, d) for (r, e), d in best.items()), key=lambda t: t[2])


def edge_distance(geometry, ref, edge):
    """(pad copper of `ref` to one straight board edge in mm, the pads' coordinates along that edge)."""
    pads = geometry[ref]["pads"]
    dist = min({"left": p["x"] - p["sx"] / 2, "right": BOARD_WIDTH - p["x"] - p["sx"] / 2,
                "bottom": p["y"] - p["sy"] / 2, "top": BOARD_HEIGHT - p["y"] - p["sy"] / 2}[edge] for p in pads)
    return dist, [p["y"] if edge in ("left", "right") else p["x"] for p in pads]


def pad_core(p):
    """(core half-x, core half-y, end radius) in board axes, as fab_facts.pad_core: a round-shape pad (Altium shape
    1 on all three layers) is a circle or an obround (stadium), every other pad a rectangle."""
    if p["round"]:
        r = min(p["sx"], p["sy"]) / 2
        return p["sx"] / 2 - r, p["sy"] / 2 - r, r
    return p["sx"] / 2, p["sy"] / 2, 0.0


def pad_gap(a, b):
    """Edge-to-edge copper gap of two pads (mm): the distance between their cores less both end radii. Exact for
    rectangles, circles and obrounds at 0/90/180/270 degrees. Post-release fix 2026-12-02 (F2/N1 of the Rev 1
    review, ported from Rev 1): the X1 slot lands are 1.71 x 1.01 mm obrounds; measured as rectangles (the old
    extent-box gap), a diagonal neighbour (C168-2, C149-2) came out about 0.2 mm too close (0.41 / 0.54 mm instead
    of 0.61 / 0.73 mm)."""
    ahx, ahy, ar = pad_core(a)
    bhx, bhy, br = pad_core(b)
    dx = max(abs(a["x"] - b["x"]) - ahx - bhx, 0.0)
    dy = max(abs(a["y"] - b["y"]) - ahy - bhy, 0.0)
    return max(math.hypot(dx, dy) - ar - br, 0.0)


def pad_of(geometry, ref, name):
    return next(p for p in geometry[ref]["pads"] if p["pad"] == name)


# ---- Rev 4 against Rev 3 (2026-12-25) -------------------------------------------------------------------------------
# What the CHANGES section compares with: the Rev 3 assembly package released 2026-12-16 (board MD5 cb7d230a; SHA-256 as
# Rev_3/docs/release_2026-12-16.md). It is read where Rev 3 keeps it, never written. It is not in git, and the script stops
# without it: the "was" values of the CHANGES section come from it. (Rev 3's own comparison with Rev 2 stays in its script.)
REV3_RELEASE_DATE = "2026-12-16"
REV3_ASM_ZIP = os.path.normpath(os.path.join(ROOT, "..", "Rev_3", "assembly",
                                             "Asar_Feather_Rev3_PCBWay_Assembly_2026-12-16_PROVISIONAL.zip"))
REV3_ASM_ZIP_SHA256 = "A626471811E3CB8150E3DB98D7191CC79478D868BE24A90F3A5AF06CD00829AD"
REV3_CPL_MEMBER = "Asar_Feather_Rev3_PCBWay_CPL.csv"
REV3_BOM_MEMBER = "Asar_Feather_Rev3_PCBWay_BOM.csv"
# The designators whose CPL row differs from Rev 3's; measured on the saved board 3e44a511 (2026-12-25) and equal to the
# finishing pass's one moved part (docs/finishing_pass.md: C38 to the Top, beside Q1). moved_parts() stops if the
# measured set differs, and prints it.
REV4_MOVED = {"C38"}
U1_ALTERNATES = ("XC7A35T-2CPG236C", "XC7A35T-1CPG236I", "XC7A35T-1CPG236C")   # in order, after XC7A35T-2CPG236I


CPL_KEY = ("Mid X", "Mid Y", "Layer", "Rotation")


def rev3_release():
    """({designator: (Mid X, Mid Y, Layer, Rotation)}, BOM rows) of Rev 3's released 2026-12-16 package, as printed."""
    where = f"Rev_3/assembly/{os.path.basename(REV3_ASM_ZIP)}"
    if not os.path.isfile(REV3_ASM_ZIP):
        raise ValueError(f"{where} not found: the notes' changes from Rev 3 are read from it")
    if sha256(REV3_ASM_ZIP) != REV3_ASM_ZIP_SHA256:
        raise ValueError(f"{where} is not the released 2026-12-16 assembly zip (SHA-256 changed)")
    with zipfile.ZipFile(REV3_ASM_ZIP) as archive:
        cpl, bom = (list(csv.DictReader(archive.read(f).decode("utf-8-sig").splitlines()))
                    for f in (REV3_CPL_MEMBER, REV3_BOM_MEMBER))
    return {row["Designator"]: tuple(row[k] for k in CPL_KEY) for row in cpl}, bom


def check_moved(now):
    """{designator: (Rev 3 row, this row)} of the CPL rows that differ from Rev 3's. ValueError unless the two CPLs
    list the same parts and the set is the one pinned in REV4_MOVED."""
    was, _ = rev3_release()
    if set(was) != set(now):
        raise ValueError(f"CPL parts added or removed since Rev 3: {sorted(set(was) ^ set(now))}; the notes say none")
    moved = {ref: (was[ref], now[ref]) for ref in sorted(was, key=bom_audit.natkey) if was[ref] != now[ref]}
    if REV4_MOVED is None or set(moved) != set(REV4_MOVED):
        raise ValueError(("REV4_MOVED is PENDING" if REV4_MOVED is None else f"REV4_MOVED is {sorted(REV4_MOVED)}")
                         + "; measured against Rev 3's CPL: "
                         + "; ".join(f"{ref} {' '.join(a)} -> {' '.join(b)}" for ref, (a, b) in moved.items())
                         + ". Compare with docs/finishing_pass.md, then pin the set in REV4_MOVED")
    return moved


def moved_parts(parts, geometry):
    """check_moved() on the board, with each value formatted as write_cpl() writes it."""
    return check_moved({ref: (f"{i['x']:.4f}mm", f"{i['y']:.4f}mm", i["layer"], str(i["rotation"]))
                        for ref, i in ((r, geometry[r]) for r in cpl_refs(parts, geometry))})


def bom_changes(bom_rows):
    """[(designator, {column: (Rev 3, this)})] of the BOM lines that differ from Rev 3's released ones. ValueError if a
    line was added, removed or re-grouped (the designator lists must be Rev 3's)."""
    old_bom = rev3_release()[1]
    if [r["Designator"] for r in old_bom] != [r["Designator"] for r in bom_rows]:
        raise ValueError("BOM lines added, removed or re-grouped since Rev 3; the notes say the parts are Rev 3's")
    return [(n["Designator"], {k: (w.get(k), n[k]) for k in n if w.get(k) != n[k]})
            for w, n in zip(old_bom, bom_rows) if w != n]


# Rev 4: the BOM lines whose text may differ from Rev 3's, {designator list: [columns]} (pinned after the first run printed
# them; check_against_rev3() stops on any other difference). The first run on 2026-12-25 found none: C38 keeps its line.
REV4_BOM_CHANGES = {}
# Release review 2026-12-25 (DFM-1): on board 3e44a511 twelve bottom 0201 parts wet 0.22-0.59 pad areas more at one
# end (R19 0.59, R113 0.55, C89 0.39, C155 0.35, C41 0.34, C156 0.34, C159 0.30, C123 0.29, C152 0.28, C117 0.25,
# C158 0.23, C91 0.22), where the re-route ran a 0.25-0.60 mm track into the pad. The neck-down (tools/route/neck/,
# board 97dc5fc4) narrowed the entries of all of them but C152 to 0.20 mm across the mask opening. Measured on the Gerbers
# of 97dc5fc4 (neck_wet.py, with the parser fixed by the neck check the same day), two parts still differ by 0.20 pad
# areas or more:
#   C152 0.28 [1.17, 1.45]: two via lands on pad 2 (a laser via 0.12 mm off-centre in x and y, hole on the pad edge,
#        and a corner via); necking would make it worse (pad 1 loses more than pad 2), and Rev 3 had the same.
#   C123 0.22 [1.30, 1.08]: its 0.20 mm VCCADC neck runs along the west side of pad 1, inside the opening, then hooks in
#        past a via land at the pad corner. An end-on entry would need that via moved (inner layers too); not worth a
#        copper pass for a 100 nF XADC decoupler with C124 (470 nF) beside it.
# R113 is 0.12 after the neck (0.55 before). The rest of the board's two-pad 0201 / 0402 parts are at 0.19 or less.
# {part: cause}, in the notes' order; check_unequal_0201 pins the parts and the 0.20-0.30 range the notes state.
UNEQUAL_0201 = {"C152": "via lands on pad 2", "C123": "a track along the side of pad 1"}
UNEQUAL_RANGE = (0.20, 0.30)   # pad areas, printed as "0.2-0.3" in the notes


def check_unequal_0201(bom_rows):
    """2026-12-25 neck check: the 0201 parts the exported Gerbers measure at 0.20 pad areas or more (neck_wet.measure,
    the release review's method) must be exactly UNEQUAL_0201; a copper change that adds or removes one stops here."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "route", "neck"))
    import neck_wet
    # fix check T2: the Gerbers beside the PcbDoc being released, exported after its last save
    gerbers = os.path.join(os.path.dirname(PCB), "Project Outputs for asar_feather")
    for ext in ("GTL", "GBL", "GTS", "GBS"):
        g = os.path.join(gerbers, "asar_feather." + ext)
        if not os.path.exists(g) or os.path.getmtime(g) < os.path.getmtime(PCB):
            raise ValueError("%s is missing or older than the PcbDoc: export the Gerbers first" % g)
    pk = neck_wet.packages([{"Designator": r["Designator"],
                             "Package/Footprint": PACKAGE_NAMES.get(r["Footprint"], r["Footprint"])} for r in bom_rows])
    n0201 = sum(v == "0201" for v in pk.values())
    if n0201 < 90:   # 97 0201 + 30 0402 parts on board 97dc5fc4: the gate must never pass on an empty list
        raise ValueError("only %d 0201 parts found in the BOM: did the package names change?" % n0201)
    res = neck_wet.measure(gerbers, neck_wet.NP.ff.read_board(PCB), pk)   # raises unless every part is measured
    found = neck_wet.unequal(res)
    out = [r[0] for r in res if r[1] in found and not UNEQUAL_RANGE[0] <= r[0] < UNEQUAL_RANGE[1]]
    if out:
        raise ValueError("unequal 0201 parts outside %s pad areas: %s; the notes say 0.2-0.3" % (UNEQUAL_RANGE, out))
    if found != sorted(UNEQUAL_0201):
        raise ValueError("0201 parts at %.2f pad areas or more on the Gerbers: %s; UNEQUAL_0201 says %s (update the list "
                         "and its causes)" % (neck_wet.CUT, [(r[1], round(r[0], 3)) for r in res if r[1] in found],
                                              sorted(UNEQUAL_0201)))
    return res


def check_against_rev3(cpl_rows, bom_rows):
    """This release's CPL and BOM (as read back by validate()) against Rev 3's released 2026-12-16 package: the CPL rows
    that differ are REV4_MOVED's, and the BOM lines that differ are REV4_BOM_CHANGES's, in those columns only."""
    moved = check_moved({row["Designator"]: tuple(row[k] for k in CPL_KEY) for row in cpl_rows})
    changes = bom_changes(bom_rows)
    got = {ref: sorted(cols) for ref, cols in changes}
    if REV4_BOM_CHANGES is None or got != REV4_BOM_CHANGES:
        raise ValueError(f"BOM against Rev 3: {changes}; REV4_BOM_CHANGES is {REV4_BOM_CHANGES}")
    print(f"against Rev_3/assembly/{os.path.basename(REV3_ASM_ZIP)}: {len(cpl_rows)} CPL rows, only {', '.join(moved)} "
          f"changed; BOM lines changed: {got or 'none'}")


def mating_edge(ref):
    """(edge word, gate result) for an edge connector, from tools/mating_gate.py's result on this PcbDoc (MATING,
    filled by main()). Refuses (ValueError) unless the gate found ref's mating face at a board edge, pointing out of
    the board: no connector-opening sentence of a gated connector is ever typed (2026-12-06, as Fab B)."""
    import mating_gate
    try:
        return mating_gate.opening_edge(MATING, ref)
    except RuntimeError as exc:
        raise ValueError(str(exc)) from None


def check_exempt_words(geometry):
    """2026-12-06: X1 and X5 are EXEMPT from the mating gate (tools/mating.json, owner decision 2026-12-04), so their
    edge words stay typed (X1 'left' and X5 'right' in PCBWAY_LINE_NOTES, the X1 / X5 bullets and PANEL). They hold
    only for the placement the exemption names (mating_gate.exempt_part refuses otherwise) and only while that edge is
    the board edge nearest the part's pads; X5's pin 1 is typed as its south contact."""
    import mating_gate
    for ref, word in (("X1", "left"), ("X5", "right")):
        try:
            mating_gate.exempt_part(MATING, ref)
        except RuntimeError as exc:
            raise ValueError(str(exc)) from None
        nearest = min(("left", "right", "bottom", "top"), key=lambda edge: edge_distance(geometry, ref, edge)[0])
        if nearest != word:
            raise ValueError(f"{ref}: the notes type the {word} board edge, but its pads are nearest the {nearest} edge")
    x5 = {p["pad"]: p for p in geometry["X5"]["pads"]}
    if min(("1", "2", "3", "4"), key=lambda n: x5[n]["y"]) != "1":
        raise ValueError("X5 pin 1 is no longer its south contact, as the notes say")


def x3_facts(geometry):
    """X3 at the card edge, every number from the mating gate's result, tools/mating.json and the board: the edge word and
    result, the housing front and the card end in its three states past the edge, the pads inside it. Rev 3: the front
    of the push-push housing must stand on or past the edge (a Rev 2 type socket, set back, is refused)."""
    import mating_gate
    word, r = mating_edge("X3")
    if r["pattern"] != X3_PATTERN:
        raise ValueError(f"X3 is {r['pattern']}; the Rev 3 notes describe {X3_PATTERN}")
    front = max(r["face_out"])
    card = {state: front + mm for state, mm in mating_gate.load_table()["footprints"][X3_PATTERN]["card_out"].items()}
    if front < 0 or r.get("grip_out") is None or abs(card["ejected"] - r["grip_out"]) > 0.002:
        raise ValueError(f"X3: front {front}, card {card}, the mating gate's ejected end {r.get('grip_out')}")
    contacts = [pad_of(geometry, "X3", str(n)) for n in range(1, 9)]
    shell = [pad_of(geometry, "X3", n) for n in ("G1", "G2")]
    return {"word": word, "gate": r, "front": front, "card": card,
            "contacts": edge_distance({"X3": {"pads": contacts}}, "X3", word)[0],
            "shell": edge_distance({"X3": {"pads": shell}}, "X3", word)[0]}


def board_pad_net(ref, pad):
    """The net of a pad, from the model of this PcbDoc that the body gate just read (read_board() has no nets)."""
    import release_body_gate
    with open(os.path.join(release_body_gate.OUT, "model.json"), encoding="utf-8") as handle:
        return next(p["net"] for p in json.load(handle)["pads"] if p["ref"] == ref and p["pad"] == pad)


def rail_points(geometry):
    """The supply rails to ohm out on the first article, each at a pad that a probe reaches, with its net checked and its
    position (nothing on the board or the drawings numbers X2's pins)."""
    def at(ref, pad):
        p = pad_of(geometry, ref, pad)
        return f"{ref}-{pad} at {p['x']:.2f} / {p['y']:.2f}" + (", bottom side" if ref != "X2" else "")
    if board_pad_net("X2", "4") != "GND":
        raise ValueError("X2-4 is not GND: update the resistance check")
    points = []
    for net, ref, pad in (("VCC3V3", "X2", "2"), ("VBATT", "X2", "17"), ("USB5V0", "X2", "19"), ("VCC1V0", "C142", "1"),
                          ("VCC1V8", "C144", "1")):
        if board_pad_net(ref, pad) != net:
            raise ValueError(f"{ref}-{pad} is not {net}: update the resistance check")
        points.append(f"{net} ({at(ref, pad)})")
    return f"GND ({at('X2', '4')}) of " + ", ".join(points[:-1]) + " and " + points[-1]


def x3_card_note(geometry):
    """The X3 sentences of the notes, built from x3_facts(). No connector-opening word is typed: on 2026-12-02 one was,
    and the copper faced the other way."""
    x3 = x3_facts(geometry)
    r, word = x3["gate"], x3["word"]
    mirrored = {"left": "right", "right": "left"}.get(word, word)   # board_to_page mirrors the bottom drawing in x
    pads = {p["pad"]: p for p in geometry["X3"]["pads"]}
    if r["edge"] in ("E", "W"):
        end = "south" if pads["1"]["y"] < pads["8"]["y"] else "north"
    else:
        end = "west" if pads["1"]["x"] < pads["8"]["x"] else "east"
    g = geometry["X3"]
    # the housing's own centre, from the body gate's model (g's x / y are the CPL's pad centre; the fix check of 2026-12-16
    # found that one printed here as the housing's)
    x0, y0, x1, y1 = x3_housing(g["layer"])
    hx, hy = (x0 + x1) / 2, (y0 + y1) / 2
    if word != "right" or abs(x1 - BOARD_WIDTH - x3["front"]) > 0.005 or abs(hx - g["x"]) < 0.1:
        raise ValueError(f"X3's housing {x0:.3f}-{x1:.3f} does not fit its front {x3['front']} past the {word} edge")
    return (f"- X3 ({r['part']}, {r['side'].lower()} side): the {r['opening']} faces the {word} board edge (top "
            f"view; the {mirrored} side of the mirrored bottom drawing). The housing front stands {x3['front']:.2f} mm "
            f"PAST that edge; its front shell pads are {x3['shell']:.2f} mm and its contact pads {x3['contacts']:.2f} mm "
            f"inside it. The card end stands {x3['card']['ejected']:.2f} mm past the edge when ejected, "
            f"{x3['card']['locked']:.2f} mm when locked and {x3['card']['pushed']:.2f} mm when fully pushed in. Contact 1 "
            f"({board_pad_net('X3', '1')}) is at the {end} end. CPL: {g['layer']}, rotation {g['rotation']}; align the "
            "part to its pads, flat on the board"
            f" (the CPL gives the centre of its pads; its housing is centred at X {hx:.3f}, Y {hy:.3f} mm, {hx - g['x']:.2f} mm "
            "nearer to that edge). On the first article check, before placing X3, that the bare board is not warped where its "
            "housing sits (Molex: 0.02 mm or less across its 13 mm; if it is more, send us the value before placing X3); then "
            "the opening; and, after the last reflow and after depanelling, that any microSD "
            "card locks when pushed in and comes out when pushed again.")


# LEDs with several dies whose cathodes share one column: the drawings bar the column instead of dotting pad 1 (an
# anode), matching the silkscreen dot (tools/route/pin1_dots, 2026-11-20; as in the no-PMOD and Fab B generators).
LED_CATHODE_PADS = {"EVERLIGHT-19-337": ("2", "4", "6")}


# 2026-12-25 layout review (stencil): L1's switch-node pads face U8's pins 9-14 across about 0.20 mm. Every U8 pad
# within 0.30 mm of an L1 pad, as (L1 pad, U8 pad, U8 pad net or "same" for L1's own net); l1_u8_paste() refuses any
# other set. Pins 10 and 13 (GND) and 11 (VU) are the ones a bridge would short to a switch node.
L1_U8_NEIGHBOURS = {("1", "9", "same"), ("1", "10", "GND"), ("1", "11", "VU"), ("2", "13", "GND"), ("2", "14", "same")}


def l1_u8_paste(geometry):
    """Measured facts of the L1 paste bullet (fix check F4 of 2026-12-25: the paste and mask figures were literals):
    {"gap": smallest L1-to-U8 copper gap, "web": smallest bottom-mask web between them, "paste_1to1": True if L1's and
    the facing U8 pins' GBP apertures equal their copper, "edge_y": the Y of L1's pad edge facing U8, "u8_y": the Y of
    the facing U8 pin ends}. Read from the board (nets via fab_facts) and from the GBS / GBP beside the PcbDoc (refused
    if older than it). Refused unless the neighbours are exactly L1_U8_NEIGHBOURS."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "route", "neck"))
    import neck_wet
    import wet_gerber
    nets = {(q["ref"], str(q["pad"])): q["net"] for q in neck_wet.NP.ff.read_board(PCB)["pads"] if q["ref"] in ("U8", "L1")}
    box = lambda q: (q["x"] - q["sx"] / 2, q["y"] - q["sy"] / 2, q["x"] + q["sx"] / 2, q["y"] + q["sy"] / 2)  # noqa: E731
    gap = lambda a, b: math.hypot(max(b[0] - a[2], a[0] - b[2], 0), max(b[1] - a[3], a[1] - b[3], 0))  # noqa: E731
    l1 = {q["pad"]: q for q in geometry["L1"]["pads"]}
    u8 = {q["pad"]: q for q in geometry["U8"]["pads"]}
    found, gaps = set(), []
    for lp, lq in l1.items():
        for up, uq in u8.items():
            g = gap(box(lq), box(uq))
            if g < 0.30:
                net = nets[("U8", up)]
                found.add((lp, up, "same" if net == nets[("L1", lp)] else net))
                gaps.append(g)
    if found != L1_U8_NEIGHBOURS or not all(nets[("L1", k)].startswith("PWR_SW") for k in ("1", "2")):
        raise ValueError(f"L1-U8 neighbours {sorted(found)} differ from L1_U8_NEIGHBOURS: rewrite the L1 paste note")
    gerbers = os.path.join(os.path.dirname(PCB), "Project Outputs for asar_feather")
    opened = {}
    for ext in ("GBS", "GBP"):
        g = os.path.join(gerbers, "asar_feather." + ext)
        if not os.path.isfile(g) or os.path.getmtime(g) < os.path.getmtime(PCB):
            raise ValueError(f"{g} is missing or older than the PcbDoc: export the Gerbers after the last save")
        prims = wet_gerber.parse(g)
        # fix check A4: the web and the 1:1 test see only the pad flashes, so nothing else may touch the L1 / U8 area
        win = (min(box(q)[0] for q in list(l1.values()) + list(u8.values())) - 0.3,
               min(box(q)[1] for q in list(l1.values()) + list(u8.values())) - 0.3,
               max(box(q)[2] for q in list(l1.values()) + list(u8.values())) + 0.3,
               max(box(q)[3] for q in list(l1.values()) + list(u8.values())) + 0.3)
        for f in prims:
            b = wet_gerber.bbox(f)
            if b[2] < win[0] or b[0] > win[2] or b[3] < win[1] or b[1] > win[3]:
                continue
            if f[0] != "flash" or not f[1]:
                raise ValueError(f"{ext}: a {'clear ' if not f[1] else ''}{f[0]} near L1 / U8; the L1 paste note "
                                 "measures pad flashes only: rewrite it")
        opened[ext] = [f for f in prims if f[0] == "flash"]
    def flash_box(ext, q):
        hit = [f for f in opened[ext] if abs(f[3] - q["x"]) < 0.005 and abs(f[4] - q["y"]) < 0.005]
        if len(hit) != 1 or hit[0][2][0] not in ("R", "C", "O"):
            raise ValueError(f"{ext}: no single plain flash at {q['x']:.3f} / {q['y']:.3f}")
        par = hit[0][2][1]
        w, h = (par[0], par[1]) if len(par) > 1 else (par[0], par[0])
        return (q["x"] - w / 2, q["y"] - h / 2, q["x"] + w / 2, q["y"] + h / 2)
    facing = sorted({up for _, up, _ in found}, key=int)
    webs = [gap(flash_box("GBS", l1[lp]), flash_box("GBS", u8[up])) for lp, up, _ in found]
    one_to_one = all(max(abs(a - b) for a, b in zip(flash_box("GBP", q), box(q))) < 0.002
                     for q in [l1["1"], l1["2"]] + [u8[k] for k in facing])
    if not one_to_one:
        raise ValueError("L1's or U8's paste apertures are no longer 1:1 with copper: rewrite the L1 paste note "
                         "(a pull-back would come on top of the board's own reduction)")
    edge_y = {round(box(l1[k])[1], 3) for k in ("1", "2")}
    u8_y = {round(box(u8[k])[3], 3) for k in facing}
    if len(edge_y) != 1 or len(u8_y) != 1 or not edge_y.pop() > u8_y.pop():
        raise ValueError("L1 no longer sits north of U8's pins 9-14 with one facing edge: rewrite the L1 paste note")
    pin11 = min(gap(box(lq), box(u8["11"])) for lq in l1.values())
    runs, run = [], [facing[0]]
    for k in facing[1:]:
        if int(k) == int(run[-1]) + 1:
            run.append(k)
        else:
            runs.append(run); run = [k]
    runs.append(run)
    pins = " and ".join(r[0] if len(r) == 1 else f"{r[0]}-{r[-1]}" for r in runs)
    return {"gap": min(gaps), "web": min(webs), "paste_1to1": one_to_one, "facing": facing, "pins": pins,
            "pin11": pin11, "edge_y": box(l1["1"])[1], "u8_y": box(u8[facing[0]])[3]}


def pin_one_parts(fitted):
    return [ref for ref in sorted(fitted, key=bom_audit.natkey)
            if re.match(r"(U|Q)[0-9]", ref) or ref in ("X4", "X5")]


def counts_line(counter):
    return ", ".join(f"{n} {k}" for k, n in sorted(counter.items(), key=lambda kv: (-kv[1], kv[0])))


def write_notes(parts, geometry, bom_rows, facts, totals):
    fitted = fitted_refs(parts)
    dnp = sorted(dns_refs_of(parts), key=bom_audit.natkey)
    counts = assembly_counts(parts, geometry)
    rows = pcbway_rows(bom_rows, parts, geometry)
    buy_rows = [row for row in rows if row["Type"] != "DNS"]
    placed_rows = [row for row in buy_rows if row["Type"] != LOOSE_TYPE]
    loose_rows = [row for row in buy_rows if row["Type"] == LOOSE_TYPE]
    loose_text = ", ".join(f"{row['Mfg Part #']} x{row['Qty']}" for row in loose_rows)
    smd = sorted(cpl_refs(parts, geometry), key=bom_audit.natkey)
    n0201 = sum(len(row["_refs"]) for row in bom_rows if row["Footprint"] in ("C0201", "R0201"))
    top0201 = sum(1 for row in bom_rows if row["Footprint"] in ("C0201", "R0201")
                  for ref in row["_refs"] if geometry[ref]["layer"] == "Top")
    u1 = geometry["U1"]["pads"]
    u1_land = max(pad["sx"] for pad in u1)
    u3 = geometry["U3"]["pads"]
    u3_land = max(pad["sx"] for pad in u3)
    mpn = {ref: clean(parts[ref]["params"].get("MANF#")) for ref in parts}
    leds = led_polarity_notes(geometry)
    led_lines = []
    for side in ("WEST", "EAST"):
        refs = sorted((r for r in leds if leds[r][0] == side), key=bom_audit.natkey)
        if refs:
            led_lines.append(f"{', '.join(refs)}: cathode (pad K) on the {side} side "
                             f"(X {', '.join(sorted({f'{leds[r][1]:.2f}' for r in refs}))} mm)")
    ld0_side = ld0_cathode_side(geometry)
    edges = edge_parts(geometry, fitted)
    edge_text = "; ".join(f"{ref} {dist:.2f} mm from the {edge} edge" for ref, edge, dist in edges) or "none"
    pin1 = pin_one_parts(fitted)
    l1u8 = l1_u8_paste(geometry)
    pin1_text = ", ".join(pin1[:-1]) + " and " + pin1[-1]
    x4 = {p["pad"]: p for p in geometry["X4"]["pads"]}
    # 2026-12-06: X4's edge from the mating gate; pin 1's side along that edge (2026-12-02: west/east, typed axis)
    x4_word, x4_gate = mating_edge("X4")
    if x4_gate["edge"] in ("N", "S"):
        x4_pin1_side = "west" if x4["1"]["x"] < x4["2"]["x"] else "east"
    else:
        x4_pin1_side = "south" if x4["1"]["y"] < x4["2"]["y"] else "north"
    x2_rows = [p for p in geometry["X2"]["pads"] if p["pad"].isdigit() and 17 <= int(p["pad"]) <= 28]
    x2_edge = {min(("left", "right", "bottom", "top"),
                   key=lambda e: edge_distance({"X2": {"pads": [p]}}, "X2", e)[0]) for p in x2_rows}
    x4_header_text = " (the edge with the BAT / EN / USB header pins)" if x2_edge == {x4_word} else ""
    side_of = {ref: geometry[ref]["layer"].lower() for ref in parts}
    # Rev 4: the moved parts of the CHANGES section, measured against Rev 3's released CPL (pinned in REV4_MOVED)
    rev3_moves = [f"- {ref}: {', '.join(new)} (was {', '.join(old)})."
                  for ref, (old, new) in moved_parts(parts, geometry).items()]
    rev3_sides = {s: sum(1 for row in rev3_release()[0].values() if row[2] == s) for s in ("Top", "Bottom")}
    from package_fabrication_release import solid_gnd_text, REV3_ZIP
    u8_ep = []                                          # lasers in U8's exposed pad, Rev 3 then this release
    with zipfile.ZipFile(REV3_ZIP) as archive:
        vip3 = archive.read(next(n for n in archive.namelist() if n.endswith("_VIA_IN_PAD.csv"))).decode("utf-8")
    vip4 = open(os.path.join(ROOT, "fabrication", f"{RELEASE_PREFIX}_VIA_IN_PAD.csv"), encoding="utf-8").read()
    for text in (vip3, vip4):
        u8_ep.append(sum(1 for r in csv.DictReader(text.splitlines()) if r["ref"] == "U8" and r["pad"] == "29"))
    from package_fabrication_release import Q6_STRIPS   # point G: checked by the packager, which must run first
    import release_body_gate
    holes = release_body_gate.mounting_holes()          # Rev 3: from the body gate that main() just ran on this PcbDoc
    # 2026-12-06: the X3 sentence and the right-edge PANEL bullet, from the mating gate (edge, housing front, card end)
    # and the board (X3's pads, X5's pads and C11 measured to that edge). X5 and C11 must sit on the edge X3 faces
    # (within 1.5 mm of it), C11 perpendicular to it, all inside the straight stretch between the corner radii.
    x3 = x3_facts(geometry)
    x3_word, x3_gate = x3["word"], x3["gate"]
    if x3_gate["edge_span"] != "short" or x3_word not in ("left", "right"):
        raise ValueError(f"X3 faces the {x3_word} ({x3_gate['edge_span']}) edge; the PANEL notes expect a short edge")
    x5_edge, x5_y = edge_distance(geometry, "X5", x3_word)
    c11_edge, c11_y = edge_distance(geometry, "C11", x3_word)
    c168_edge, c168_y = edge_distance(geometry, "C168", "left")
    c161_edge, c161_y = edge_distance(geometry, "C161", "left")
    if not (CORNER_RADIUS < min(c11_y + x5_y) <= max(c11_y + x5_y) < BOARD_HEIGHT - CORNER_RADIUS
            and max(x5_edge, c11_edge, x3["contacts"]) < 1.5 and 0 < x3["shell"] < x3["contacts"]
            and 0 <= x3["front"] <= 0.30
            and 7.3 < min(c168_y + c161_y) <= max(c168_y + c161_y) < 20.3) \
            or any(max(ys) - min(ys) > 0.001 for ys in (c11_y, c168_y, c161_y)):
        raise ValueError("X3 / X5 / C11 / C168 / C161 no longer fit the PANEL notes (edge stretch, perpendicular)")
    mh1 = pad_of(geometry, "X1", "MH1")
    c149_mh1 = pad_gap(pad_of(geometry, "C149", "1"), mh1)
    c168_mh1 = pad_gap(pad_of(geometry, "C168", "1"), mh1)
    c149_pads = pad_gap(pad_of(geometry, "C149", "1"), pad_of(geometry, "C149", "2"))
    c168_pads = pad_gap(pad_of(geometry, "C168", "1"), pad_of(geometry, "C168", "2"))
    if side_of["C149"] != "bottom" or side_of["C168"] != "bottom" or max(c149_mh1, c168_mh1) > 0.5:
        raise ValueError("C149 / C168 are no longer bottom-side parts beside X1-MH1")
    # 2026-12-02 review: pin-in-paste is the preferred X1 shell-leg process. Its top-stencil overprint must stay off
    # the nearest other-part top pads, and the iron fallback works beside C149/C168, whose GND pads (pad 1) face MH1
    # while their other pads (VU, Buck1 output) sit diagonally behind them.
    mh2 = pad_of(geometry, "X1", "MH2")
    c168_2_mh1 = pad_gap(pad_of(geometry, "C168", "2"), mh1)
    c149_2_mh1 = pad_gap(pad_of(geometry, "C149", "2"), mh1)
    # Review of the post-release fixes (2026-12-02, nit N1): a filled and capped via in a pad is exposed copper of
    # that pad, and a via land can poke past the pad's edge (U10-8: a 0.30 mm land on a 0.25 mm wide pad), so the
    # keep-off distance is to the pad or to its Top-side in-pad via lands, whichever is nearer.
    vip_lands = defaultdict(list)
    for entry in facts["via_in_pad"]:
        vip_lands[(entry["ref"], entry["pad"], entry["side"])].append(
            {"x": entry["via_x"], "y": entry["via_y"], "sx": entry["land"], "sy": entry["land"], "round": True})

    def top_copper_gap(ref, pad, slot):
        return min([pad_gap(pad, slot)] + [pad_gap(land, slot) for land in vip_lands[(ref, pad["pad"], "Top")]])

    top_near = {}
    for slot in (mh1, mh2):
        top_near[slot["pad"]] = min((top_copper_gap(ref, pad, slot), ref, pad["pad"]) for ref in fitted if ref != "X1"
                                    for pad in geometry[ref]["pads"] if pad["layer"] in ("Top", "Multi"))
    if (top_near["MH1"][1:] != ("U10", "8") or top_near["MH2"][1:] != ("LD6", "A")
            or min(top_near["MH1"][0], top_near["MH2"][0]) < 0.3
            or not c168_mh1 < c168_2_mh1 or not c149_mh1 < c149_2_mh1 or min(c168_2_mh1, c149_2_mh1) < 0.3):
        raise ValueError(f"the X1 slot neighbours changed: {top_near}, C168-2 {c168_2_mh1:.3f}, C149-2 {c149_2_mh1:.3f}")

    # 2026-12-11 tape-out fixes: U2's exposed pad (GND, nine Top-L2 lasers) and the top-edge stretch the PANEL keeps
    # free of tabs (C80, X4's fixing tabs, L1, R115, measured; all inside x 5.2-15.7 mm and within 1.0 mm of the edge)
    u2_ep = [e for e in facts["via_in_pad"] if (e["ref"], e["pad"]) == ("U2", "EP")]
    if len(u2_ep) != 9 or {(e["side"], e["span"], e["pad_net"]) for e in u2_ep} != {("Top", "Top-L2", "GND")} \
            or pad_of(geometry, "U2", "EP")["layer"] != "Top":
        raise ValueError("U2-EP no longer carries nine Top-L2 GND lasers: update the U2 notes")
    top_edge = {}
    for ref in ("C80", "X4", "L1", "R115"):
        gap, xs = edge_distance(geometry, ref, "top")
        if not 5.2 < min(xs) <= max(xs) < 15.7 or gap > 1.0:
            raise ValueError(f"{ref} left the PANEL note's top-edge stretch x 5.2-15.7 mm")
        top_edge[ref] = gap
    if len({round(p["y"], 3) for p in geometry["C80"]["pads"]}) != 2:   # C80 is a bottom-side part
        raise ValueError("C80 is no longer perpendicular to the top edge")

    vip = facts["via_in_pad_summary"]
    thr = facts["through_vias_in_smd_pads_count"]
    thr_list = facts["through_vias_in_smd_pads"]
    thr_refs = sorted({e["ref"] for e in thr_list}, key=bom_audit.natkey)
    thr_ic = [f"{e['ref']}-{e['pad']}" for e in thr_list if re.match(r"U\d", e["ref"]) or e["ref"].startswith("X")]
    lasers_non_u1 = facts["lasers_in_non_u1_smd_pads"]
    u1c = facts["u1_centred_combos"]
    u1_lasers = facts["u1_centred_lasers"]
    off = facts["u1_off_centre_overlaps"]
    l010 = facts["lasers_010"]
    stacked = facts["stacked"]
    hole_gap = facts["min_hole_to_hole"]["gap"]
    hw = facts["hole_wall_to_other_net_track"]
    track_gap = facts["min_spacing_track_to_other_copper"]["gap"]
    by_type_non_u1 = vip["non_u1"]
    exposed_top = facts["tenting"]["Top"]["vias_with_land_in_opening"]
    exposed_bot = facts["tenting"]["Bottom"]["vias_with_land_in_opening"]

    lines = [
        f"{RELEASE_NAME.upper()} - PCBWAY ASSEMBLY NOTES",
        "*** PROVISIONAL RELEASE - NOT FOR PRODUCTION UNTIL CONFIRMED ***",
        f"Release date: {RELEASE_DATE}",
        source_line(),
        f"PCB SHA-256: {sha256(PCB)}",
        "",
        "PROVISIONAL STATUS",
        "This release is provisional. You answered our enquiry about laser via-in-pad under a 0.5 mm BGA and 3/3 mil "
        "design rules on 2026-11-16 and our follow-up questions on 2026-11-30; this release applies those answers. Please "
        "quote it and raise engineering queries, but do not start production until you have confirmed the points below in "
        f"writing and we have released the order. The fabrication notes ({FAB_NOTES}) restate the full list; the counts "
        "below are this board's current counts (they supersede the counts in the enquiry).",
        f"A. Via-in-pad on U1 (0.5 mm BGA, {len(u1)} round lands of {u1_land:.2f} mm): "
        f"{facts['u1_centred_lasers_total']} laser microvias of 0.10 mm hole / 0.25 mm land centred in "
        f"ball lands ({counts_line(u1_lasers)}), {facts['u1_centred_buried']} buried L3-L4 vias stacked "
        f"under them; {u1c.get('Top-L2', 0)} balls Top-L2 only, {u1c.get('Top-L2 + L2-L3', 0)} Top-L2 + "
        f"L2-L3, {u1c.get('Top-L2 + L2-L3 + L3-L4', 0)} also on a buried via, "
        f"{u1c.get('Top-L2 + L2-L3 + L3-L4 + L4-L5', 0)} full columns to L5; {u1c.get('none', 0)} balls "
        f"have no centred via, and on {off['balls']} of them a via overlaps the land off-centre "
        f"({counts_line(off['by_type'])}). All filled with copper and capped flat.",
        f"B. 0.10 mm laser microvias (0.25 mm land), lasered at 0.10 mm through the 1080 (about 0.071 mm) "
        f"outer and inner prepregs: {l010['total']} in all, {l010['not_on_ball']} not on a U1 ball "
        f"({l010['not_on_ball_under_u1']} of them under U1). Other lasers 0.15 / 0.30 mm: "
        f"{facts['lasers_015']}. Totals: {facts['laser_total']} lasers, {facts['buried_total']} buried "
        f"L3-L4, {facts['through_total']} through vias (0.20 / 0.35 mm).",
        f"C. 3/3 mil on all six layers: 0.0762 mm tracks; smallest track-to-copper gap {track_gap:.4f} mm; "
        f"one 0.0762 mm track passes between two U1 lands on Top, with the mask opening 1:1 on the lands.",
        f"D. Via-in-pad on other parts: {lasers_non_u1['total']} laser via-to-pad contacts on SMD pads of "
        f"other parts ({counts_line({k + ' mm': v for k, v in lasers_non_u1['by_hole'].items()})} hole), "
        + (f"filled and capped; {thr['vias']} through vias (0.20 / 0.35 mm) in or on the edge of SMD pads, "
         f"{thr['entries']} via-to-pad contacts ({thr['by_position'].get('hole in pad', 0)} with the hole inside "
         f"the pad, {thr['by_position'].get('hole on pad edge', 0)} with the hole on the pad edge, "
         f"{thr['by_position'].get('land only', 0)} touching with the land only; {thr['by_side'].get('Top', 0)} on the "
         f"top side, {thr['by_side'].get('Bottom', 0)} on the bottom), to be resin-plugged and plated over (POFV). "
         f"This includes U1-W8 and U3 balls G9 and H2."
         if thr['vias'] else
         "filled and capped. No through via (0.20 / 0.35 mm) is in or touches an SMD pad: all through "
         "vias are tented, not plugged (fabrication notes Q8)."),
        f"E. Stacking: {stacked['top_l2_on_l2_l3']} Top-L2 lasers stacked on L2-L3, "
        f"{stacked['l2_l3_on_buried']} L2-L3 and {stacked['l4_l5_on_buried']} L4-L5 lasers on buried "
        f"vias, {stacked['L2_L5_sites']} L2-to-L5 columns ({stacked['L2_L5_full_top_bottom']} running "
        "Top to Bottom); no mechanical L2-L5 drill.",
        f"F. Mechanical vias as drawn (buried 0.15 / 0.27 mm, through 0.20 / 0.35 mm), not enlarged; "
        f"smallest hole-to-hole edge gap {hole_gap:.3f} mm; hole wall to other-net tracks "
        f"{hw['laser']['gap']:.3f} mm (laser), {hw['buried']['gap']:.3f} mm (buried), "
        f"{hw['through_via']['gap']:.3f} mm (through), to the L2/L5 pours at least 0.151 mm (laser) "
        f"and 0.250 mm (through); non-plated hole to track "
        f"{facts['npth_to_track']['gap']:.3f} mm.",
        "G. Plane webs: the L2 ground plane keeps copper strips of about 0.09 mm between adjacent "
        f"via-in-pad balls under U1, the narrowest {Q6_STRIPS[0]:.4f} mm; the L5 plane has a few too, the narrowest "
        f"{Q6_STRIPS[1]:.4f} mm; none is under 0.0762 mm (fabrication notes Q6). No connection depends on them: you may "
        "clear any strip on L2 or L5 below your minimum.",
        "If any of A-G changes, this assembly release is re-issued.",
        "",
        f"CHANGES FROM REV 3 (RELEASE OF {REV3_RELEASE_DATE})",
        # Rev 4: checked by check_against_rev3() (CPL rows, BOM lines), check_fiducials() and the body gate's Level 1 table
        f"Rev 4 is a new board revision with new Gerbers and drill files: the routing is redrawn and Top and Bottom "
        f"now carry a GND copper fill (fabrication notes, changes 1 and 2). This package replaces every Rev 3 package; "
        f"do not combine files of the two. The parts are Rev 3's:",
        "- BOM: " + ("every line is as in Rev 3." if not REV4_BOM_CHANGES else
                     "as in Rev 3 except the " + "; ".join(f"{', '.join(c)} column of {r}" for r, c in
                                                          sorted(REV4_BOM_CHANGES.items())) + "."),
        "- Moved (Mid X, Mid Y, Layer, Rotation in the CPL): the 10 nF bypass capacitor of the 12 MHz oscillator Q1, "
        "now beside Q1 on the top side:",
        *rev3_moves,
        f"- Every other CPL row is as in Rev 3; side counts {counts['Top']} top, {counts['Bottom']} bottom (Rev 3: "
        f"{rev3_sides['Top']} top, {rev3_sides['Bottom']} bottom).",
        f"- New: {len(FIDUCIALS)} board fiducials, {', '.join(k for k in FIDUCIALS if FIDUCIALS[k][0] == 'Top')} on the "
        f"top side and {', '.join(k for k in FIDUCIALS if FIDUCIALS[k][0] == 'Bottom')} on the bottom side; "
        "not parts, so in neither the BOM nor the CPL; listed under PANEL and shown on both drawings.",
        f"- The GND fill joins GND pads through thermal-relief spokes, except {solid_gnd_text()}, which connect "
        f"directly. U8's exposed pad now has {u8_ep[1]} filled laser vias (Rev 3: {u8_ep[0]}). These joints sink more "
        "heat than in Rev 3; this matters most at X3's shell pads G1-G4, because X3 has the narrowest profile "
        "window (240-255 C peak): see the first-article profiles (QUALITY AND TEST) and X3's touch-up limit "
        "(SPECIAL COMPONENT INSTRUCTIONS).",
        f"- {release_body_gate.hardware_text(holes)} As in Rev 3.",
        "Please use only this release's CPL and drawings.",
        "",
        "UPLOAD SET",
        "PCBWay fabricates the HDI board and assembles it, Turnkey: PCBWay buys every part.",
        f"- PCB: {FAB_ARCHIVE}",
        f"  (Gerbers incl. the GTP/GBP paste layers, drill files and {FAB_NOTES}),",
        f"  ordered as \"HDI (Buried/blind vias)\" per {FAB_NOTES}.",
        f"- BOM: {BOM_FILENAME} (PCBWay's BOM template columns). Centroid:",
        f"  {CPL_FILENAME} (SMT parts only, both sides in one file).",
        f"- Drawings: {DRAWING_FILENAME.format(side='Top')},",
        f"  {DRAWING_FILENAME.format(side='Bottom')}. These notes.",
        "- Preferred: tick Assembly Service on the HDI quote, so it is one order.",
        "Put a short pointer to this file into \"Detailed information of assembly\" (the",
        "box takes 600 characters) and email this file to Service@pcbway.com with the",
        "quote number.",
        "",
        "RECOMMENDED FORM SETTINGS (adjust if you decide otherwise)",
        "- Assembly: Service = Turnkey; Assembly side(s) = Both sides.",
        f"- Number of Unique Parts = {len({row['Mfg Part #'] for row in buy_rows})}; "
        f"Number of SMD Parts = {len(smd)};",
        "  Number of BGA/QFP Parts = 2 BGA (U1 CPG236, U3 FBGA-54); also 4 leadless",
        "  parts with exposed pads (U2 QFN-64, U8 QFN-28, U4 WSON-8, U10 TDFN-8);",
        "  Number of Through-Hole Parts = 0 (the X2 headers are shipped loose, not",
        "  soldered; X1's two shell legs in plated slots are reflowed pin-in-paste,",
        "  with hand soldering only as the fallback, see below).",
        f"- Loose parts (bought, NOT soldered, packed with each board): {len(loose_rows)} BOM lines, "
        f"X2 = {loose_text}. Put \"X2 headers {loose_text}: buy, do not solder, pack one set with each "
        "board\" in \"Detailed information of assembly\"; they are counted in Number of Unique Parts above.",
        "- Contains sensitive components/parts = Yes. Its box takes 500 characters: enter",
        "  the part numbers and \"see the assembly notes\"; the full text is:",
        f"  \"{mpn['U1']}, {mpn['U2']}, {mpn['U3']}, {mpn['U4']},",
        f"  {mpn['U8']}: moisture sensitive, follow the MSL label, bake if floor life",
        f"  is exceeded. {mpn['U1']} (0.5 mm BGA) and {mpn['U3']}",
        # 2026-12-16 review (REL-5): LD5's handling, as on its BOM line
        f"  (0.8 mm FBGA): X-ray every board. {mpn['LD5']} (LD5): ESD-sensitive, 300 V HBM; solder within 168 h of "
        "opening the bag." + "".join(   # 2026-12-06: REFLOW_LIMITS
            f" {mpn_} ({ref}, {side_of[ref]} side): {limit}, {cycles} reflow cycles maximum." for mpn_, (ref, limit,
            cycles, _, _, _) in REFLOW_LIMITS.items()) + "".join(   # Rev 3: PROCESS_SPEC
            f" {mpn_} ({ref}, {side_of[ref]} side): reflow per {maker} product specification {spec}, {limits}."
            for mpn_, (ref, maker, spec, limits, _) in PROCESS_SPEC.items()) + "".join(   # 2026-12-06 review: NO_WASH
            f" {ref}: do not wash (no immersion, spray or ultrasonic cleaning), no flux into its mechanism: no-clean "
            "paste and flux only."
            for ref, _ in NO_WASH.values()) + "\"",
        "- Do you accept alternatives/substitutes made in China = No.",
        "- Number of X-ray test = the number of boards ordered (U1 and U3 on every",
        "  board, plus the exposed pads of U2 and U8 on the first article); please",
        "  confirm what this field counts.",
        f"- PCB: surface finish ENIG ({u1_land:.2f} mm BGA lands, 0201 pads, filled via-in-pad).",
        f"- Panel (the board is only {BOARD_WIDTH:.2f} x {BOARD_HEIGHT:.2f} mm, corners rounded "
        f"{CORNER_RADIUS:.2f} mm): PCB Board type = Panel by Supplier; panel per PCBWay proposal, "
        "to be approved (see PANEL below). Assembly Board type = Panelized PCBs; Depanel the boards to "
        "delivery = Yes.",
        "",
        "ASSEMBLY SCOPE",
        f"Fitted PCB designators: {len(fitted)}",
        f"Top-side fitted designators: {counts['Top']}",
        f"Bottom-side fitted designators: {counts['Bottom']}",
        f"Physical parts placed per board: {sum(row['_qty'] for row in placed_rows)}; plus "
        f"{sum(row['_qty'] for row in loose_rows)} shipped loose (X2 headers)",
        f"BOM purchase lines: {len(buy_rows)} ({len(placed_rows)} placed + {len(loose_rows)} ship-loose); "
        f"DNS lines: {len(rows) - len(buy_rows)} ({', '.join(dnp)})",
        "Assembly is required on both sides: SMT bottom, then SMT top with X1's shell legs pin-in-paste "
        "(hand soldering of the legs only as the fallback).",
        f"BGAs (top side): U1 {mpn['U1']}, 0.5 mm pitch, {len(u1)} round lands of {u1_land:.2f} mm; "
        f"U3 {mpn['U3']}, 0.8 mm pitch, {len(u3)} round lands of {u3_land:.2f} mm.",
        f"Other 0.5 mm pitch: U2 {mpn['U2']} QFN-64 (top), U8 {mpn['U8']} QFN-28 (bottom), "
        f"U10 {mpn['U10']} TDFN-8 (top).",
        f"Smallest package 0201: {n0201} parts ({top0201} on top).",
        f"Board: {BOARD_WIDTH:.2f} x {BOARD_HEIGHT:.2f} mm (Adafruit Feather outline), six-layer two-step "
        f"sequential HDI, finished {FINISHED_THICKNESS}: the stack you agreed for the earlier Zulu A7 HDI "
        f"order, with 1080 instead of 3313 for the two outer prepregs ({FAB_NOTES}).",
        "",
        "VIA-IN-PAD AND ASSEMBLY",
        "Via-in-pad is used throughout this board, by design (see PROVISIONAL STATUS A and D):",
        f"- Mask openings on pads expose {exposed_top} via lands on the top side and {exposed_bot} on the "
        f"bottom (fabrication census). Every laser microvia in a pad must be copper-filled and capped flat"
        + (", and every through via in a pad resin-plugged and plated over, " if thr['vias'] else
           " (no through via is in a pad; through vias are tented), ")
        + "so that no via wicks solder or traps flux. Please confirm the dimple/planarity you guarantee on "
        "the capped lands.",
        (f"- {len(set(vip['by_ref']))} parts carry a via in or on a pad; through vias in pads touch "
         f"{len(thr_refs)} parts, among them {', '.join(sorted(set(thr_ic), key=bom_audit.natkey))}."
         if thr['vias'] else
         f"- {len(set(vip['by_ref']))} parts carry a laser via in or on a pad; no through via touches a pad."),
        "- If you cannot plug and cap a via in a pad, send an engineering query before",
        "  building; do not tent, mask or leave it open.",
        "",
        "PANEL",
        "Panel per PCBWay proposal, to be approved: please send the panel drawing for",
        "approval before production. Constraints for your proposal:",
        # 2026-12-11 tape-out fixes; 2026-12-06 text: "... so the board edge needs routing; tabs or V-cut where you
        # advise."
        f"- The outline has {CORNER_RADIUS:.2f} mm corner radii and four 2.50 mm non-plated holes (X2's corner",
        "  holes): routed outline only, no V-cut on any edge.",
        f"- Tabs (mouse bites) only in the corner windows: bottom edge (y = 0) x 2.6-5.2 and 45.6-48.2 mm; top "
        f"edge (y = {BOARD_HEIGHT:.2f}) x 2.6-5.2 and 45.6-48.2 mm; if more support is needed, the left edge "
        "(x = 0) y 2.6-5.2 mm. Put the perforations entirely outside the outline, so that no bite or nub "
        "reaches into the board (the inner ground and power planes run to 0.25 mm of the edge).",
        f"- No tab, rail or break-off residue on the top edge from x 5.2 to 15.7 mm: C80 (0805 22 uF ceramic, "
        f"{side_of['C80']} side) sits {top_edge['C80']:.2f} mm inside it with its long axis perpendicular to the "
        f"edge (flex-crack risk), X4's fixing tabs {top_edge['X4']:.2f} mm, the inductor L1 "
        f"{top_edge['L1']:.2f} mm and R115 {top_edge['R115']:.2f} mm.",
        "- X1 (micro-USB B) overhangs the left short edge by 0.70 mm (flange 1.30 mm)",
        "  between y 7.3 and 15.6 mm: keep its mouth clear of rails, tabs and break-off",
        "  residue (a routed gap of at least 2 mm along X1).",
        # 2026-12-06: the whole right short edge. Rev 3: X3's housing stands past it, so the edge must be routed free
        # before assembly and the rail or the next board must keep away from it.
        f"- The {side_of['X3']}-side microSD socket X3 overhangs the {x3_word} short edge (x = "
        f"{BOARD_WIDTH if x3_word == 'right' else 0.0:.2f}): its housing front stands {x3['front']:.2f} mm past the "
        f"routed edge, up to {x3['front'] + 0.30:.2f} mm with the housing's tolerance, over 13.1 mm of it. Route that "
        "edge free before "
        f"assembly, with no tab, rail, mouse bite or V-cut anywhere on it (y {CORNER_RADIUS:.2f} to "
        f"{BOARD_HEIGHT - CORNER_RADIUS:.2f} mm, between the corner radii), leave it smooth, and keep the rail or the "
        "next board at least 2 mm away from it, so that the housing cannot touch either.",
        f"- The same edge carries X3's front shell pads {x3['shell']:.2f} mm and contact pads {x3['contacts']:.2f} mm "
        f"inside it (a break-off there flexes their joints); a card stands up to {x3['card']['ejected']:.2f} mm past it; "
        f"the mouth of the STEMMA QT connector X5 ({side_of['X5']} side) faces it too, its pads {x5_edge:.2f} mm inside "
        f"it; and C11, an 0402 ceramic capacitor ({side_of['C11']} side), sits {c11_edge:.2f} mm inside it with its "
        "long axis perpendicular to the edge (flex-crack risk at a break-off point).",
        "- No tab or rail on the left short edge from y 7.3 mm to the corner at y 20.3 mm:",
        f"  the ceramic capacitors C168 (0603) and C161 (0402, both bottom side) sit {c168_edge:.2f} and "
        f"{c161_edge:.2f} mm inside it, both with their long axis perpendicular to the edge (flex-crack risk "
        "at a break-off point).",
        f"- Parts whose pad copper is within 1.0 mm of a straight edge: {edge_text}. Confirm the "
        "depanelizer and support fixture cannot touch them, nor X3's housing.",
        f"- Support pins or spacers at the mounting holes on the {side_of['X3']} side: at most "
        f"{holes['C']['Bottom']['dia']:.1f} mm in diameter at C and D, beside X3 (all four holes: see CHANGES).",
        "- X2's 28 header holes run along both long edges: no tab residue over them.",
        "- Depanel with a supported router or punch, not by hand-snapping.",
        *fiducial_lines(geometry),   # Rev 4 finishing pass, 2026-12-24 (before: "The board has no fiducials. ...")
        "",
        "CPL AND ORIENTATION",
        f"{CPL_FILENAME}: Designator, Mid X, Mid Y, Layer (Top/Bottom), Rotation.",
        "It lists every fitted part with SMD pads (X1 included); X2 (shipped loose) and the DNS test pads "
        "are not in it.",
        "If your line needs one file per side, please split it by the Layer column.",
        "- Units are millimetres (\"mm\" suffix). Origin: the board's lower-left",
        f"  corner; the outline runs from 0,0 to {BOARD_WIDTH:.2f},{BOARD_HEIGHT:.2f}.",
        "- Coordinates on both sides are as viewed from the top. Bottom-side X",
        "  values are NOT mirrored.",
        "- Mid X/Y is the centre of each part's pad extents, not the footprint",
        "  origin. For connectors (X1, X3, X4, X5) align the part to its pads in CAM.",
        "- Rotations are the values stored in the final Altium PCB, in degrees",
        "  (0/90/180/270), not converted for bottom-side parts. Please confirm your",
        "  bottom-side convention against the bottom drawing before programming.",
        "- The top drawing is viewed from the top; the bottom drawing is mirrored,",
        "  viewed from the bottom. Red dot = pin 1/A1 (none on two-pad R, C and L);",
        "  red bar = LED cathode (K);",
        "  dashed red label = DNP. Most designators are hidden on the silkscreen.",
        "  The silkscreen marks polarity with a dot beside pin 1 (A1 on U1 and U3)",
        "  of U1, U2, U3, U4, Q1, BTN, RESET, X4 and X5 and beside each LED cathode;",
        "  X3's dot (bottom side) is at the contact-1 end, beside its shell pad G1;",
        "  U7's dot is under its body (bottom side), between its pad rows at the pin-1",
        "  end, so it is hidden once U7 is placed; U8 and U10 have a tick beside pin 1.",
        "  The drawings and this file remain the orientation reference.",
        "If the CPL and a drawing disagree, please send an engineering query.",
        "",
        "SPECIAL COMPONENT INSTRUCTIONS",
        "- Reflow order: bottom side FIRST, top side LAST, so U1, U3 and X1 (all on top)",
        "  see one reflow. The bottom side then rides the second reflow upside down:",
        f"  its heaviest parts are X3 (microSD socket), U8 and the 2520 inductors; support",
        "  or glue them if your process needs it, but no glue under X3's housing or in its card slot.",
        # Rev 3: PROCESS_SPEC (X3's limits, from the Molex specification)
        *[f"- {ref} ({mpn_}, {side_of[ref]} side): keep both profiles within {maker} product specification {spec}: "
          f"{limits}. " + (
              f"On the bottom side it goes through both reflows, which uses up its rating: no third reflow pass and "
              f"no hot-air rework at or near {ref}. A contact joint of {ref} may be touched up with an iron (350 C, "
              f"3 s, at most twice). Its shell pads G1-G4 join the bottom GND fill directly, so an iron within that "
              f"limit may not melt their joints fully: do not touch them up; if one is open, ask us." if side_of[ref] == "bottom" else
              "It is on the top side: one reflow (top side, last).")
          + f" Never reflow with a card in {ref} or its slider locked; check the card lock and eject only after the "
            f"last reflow, and never pull a locked card. {X3_TOP_PASS} {X3_REWORK}"
          for mpn_, (ref, maker, spec, limits, _) in PROCESS_SPEC.items()],
        # 2026-12-06: REFLOW_LIMITS (verified datasheet ratings; none on Rev 3)
        *[f"- {ref} ({mpn_}, {side_of[ref]} side) is rated {limit}, {cycles} reflow cycles maximum (datasheet). "
          + (f"On the bottom side it goes through both reflows, which uses up its rating: set both profiles within "
             f"it, measured at {ref}; no third reflow pass and no hot-air rework at or near {ref} (ask us first if "
             f"{ref} or a part beside it needs rework)." if side_of[ref] == "bottom" else
             f"It is on the top side: one reflow (top side, last); set that profile within it, measured at {ref}.")
          for mpn_, (ref, limit, cycles, _, _, _) in REFLOW_LIMITS.items()],
        # 2026-12-06 review: NO_WASH (Rev 3: our own rule for the push-push mechanism)
        *[f"- {ref} ({mpn_}) must not be washed: no immersion, in-line spray or ultrasonic cleaning of boards with "
          f"{ref} fitted. Keep flux and cleaning solution out of its card slot, eject mechanism and detect switch: no "
          f"spray or liquid flux near it, no paste overprint beyond its pads. If flux has to be removed near {ref}, "
          f"clean its solder joints locally only." for mpn_, (ref, _) in NO_WASH.items()],
        # 2026-11-23 no-plug via plan (docs/thru_via_noplug.md): on these parts the GND pad reaches L2 through a
        # filled laser chain or a dog-bone while the VCC3V3 pad has a direct laser into the L5 plane. The list is
        # that board's (tools/route/thru_vip_noplug/README.md); it does not apply to a board with through vias
        # in pads, where those GND pads had direct in-pad vias. 2026-12-02 review: the wording is generic, and the
        # mounting-hole fix adds C161 (GND dog-bone vs a 3 mil CLPROG track), R80 and R82 (in-pad L5 laser vs a
        # 3 mil track) and C168 (GND dog-bone vs 5.3 mm of 3 mil PWR_FB1).
        *([] if thr['vias'] else [
            "- Reflow profile, bottom side: please use a ramp-soak-spike profile with a soak",
            "  of 60-120 s below liquidus. On many small bottom-side passives one pad is",
            "  tied to a plane (a direct laser via, a filled laser-via chain or a short",
            "  dog-bone to a plane via) while the other has a different plane path or only",
            "  a thin track, so the two ends heat at different rates; the soak evens them",
            "  out against tombstoning. Most exposed: 0201: C111, C117, C119, C120,",
            "  C121, C122, C133-C138, C155, C157, C158, C159; 0402: C3-C9, C12,",
            "  C161, R80, R82; 0603: C13, C168. Also exposed, because one end wets",
            *["  " + w for w in textwrap.wrap(
                "0.2-0.3 pad areas more than the other (" + "; ".join(f"{k}: {v}" for k, v in UNEQUAL_0201.items())
                + "): 0201 " + ", ".join(UNEQUAL_0201) + ".", 74)]]),
        "- Top side, new in Rev 4: C38 (0201, 10 nF beside the oscillator Q1) has its",
        "  GND pad strapped to a plane via and its supply pad on a short track: use the",
        "  same soak in the top pass, and check it at AOI like the bottom-side 0201 parts.",
        f"- X1 ({parts['X1']['params'].get('MANF')} {mpn['X1']}, micro-USB B receptacle, top side): the",
        "  mouth overhangs the left (USB) board edge by 0.70 mm and the",
        "  flange by 1.30 mm; the maker's PCB-end line is on the board edge. Please",
        "  apply Amphenol's published reflow profile (customer drawing 10118193); the",
        "  limits of U1 and X3 in the same pass come first (see X3 above). The",
        "  five contacts and the four SMT shell tabs MP1-MP4 are reflowed. The two",
        "  shell legs go into plated 0.50 x 1.20 mm slots MH1/MH2 (GND); the GTP paste",
        "  layer has no aperture on them.",
        "  Preferred: pin-in-paste. Please add an aperture over each of the MH1 and MH2 lands to the top "
        "stencil, overprinted as your stencil needs for barrel fill, and reflow the legs with the top side. "
        "Keep the overprint off other parts' pads (their filled in-pad vias included): the nearest are "
        f"{top_near['MH1'][1]}-{top_near['MH1'][2]} (VCC3V3), {top_near['MH1'][0]:.2f} mm "
        f"{'north' if pad_of(geometry, 'U10', '8')['y'] > mh1['y'] else 'south'} of MH1's land, and "
        f"{top_near['MH2'][1]}-{top_near['MH2'][2]}, {top_near['MH2'][0]:.2f} mm "
        f"{'north' if pad_of(geometry, 'LD6', 'A')['y'] > mh2['y'] else 'south'} of MH2's; overprint "
        "toward X1's own MP1/MP2 tabs (GND) instead.",
        "  Fallback, only if the paste cannot give the barrel fill: hand-solder the legs from the bottom "
        "after reflow, fine tip, short dwell. MH1's bottom land has GND pads beside it: "
        f"C168-1 {c168_mh1:.2f} mm and C149-1 {c149_mh1:.2f} mm away. A bridge to them is GND to GND and "
        "harmless; the risk is re-melting their joints, so check that C168 and C149 are still flat and "
        f"centred afterwards. Their other pads are not GND: C168-2 (Buck1 output) {c168_2_mh1:.2f} mm and "
        f"C149-2 (VU) {c149_2_mh1:.2f} mm from the land, so no excess solder on it. No selective mini-wave: "
        f"it would re-melt C149 (0805, pads {c149_pads:.2f} mm apart) and C168 (0603, {c168_pads:.2f} mm) "
        "and bridge their pads.",
        f"- X2 (Feather headers, 1x16 + 1x12, 2.54 mm): SHIPPED LOOSE. Buy {loose_text} (Sullins, "
        "straight male, gold) per the BOM, do NOT solder them, and pack one set with each finished board. "
        "Leave X2's 28 plated holes empty (no paste, no solder, no masking residue in the holes): we solder "
        "the headers ourselves.",
        f"- X5 ({mpn['X5']}, STEMMA QT, top side): the mouth faces the right board",
        "  edge. Pin 1 (GND) is the south contact; check against the top drawing.",
        # 2026-12-06: X4's side and edge from the mating gate (2026-12-02, typed: "top side ... facing the top board
        # edge (the edge with the BAT / EN / USB header pins)"); the header-pin parenthesis only while X2's pads
        # 17-28 (BAT, EN, USB ...) run along that same edge
        f"- X4 (JST {mpn['X4']}, side entry, {x4_gate['side'].lower()} side): it lies flat with the mouth "
        f"facing the {x4_word} board edge{x4_header_text}; the two fixing tabs sit at that edge. Pin 1 (the "
        f"{x4_pin1_side} contact) is battery positive, pin 2 is GND.",
        x3_card_note(geometry),   # 2026-12-06: built from the mating gate and the board
        # 2026-12-11 tape-out fixes: U2's pad on GND; 2026-12-06 text: "U2 (...), U4 (...) and U10 (...): their
        # exposed-pad lands have no net; the paste layer prints them 1:1. Please apply your windowpane reduction."
        f"- U2 ({mpn['U2']}, QFN-64, top side): the exposed pad is GND and carries {len(u2_ep)} copper-filled, "
        "capped laser vias. The paste layer prints it 1:1: please apply a windowpane reduction (about 50-60 % "
        "coverage) so the QFN does not float. X-ray U2 on the first article and send the image: total voiding "
        "under the exposed pad about 30 % or less, no bridge to and no open on the 0.5 mm perimeter pads. "
        "FT2232HQ-TRAY is the same part as FT2232HQ-REEL (packaging code only).",
        f"- U4 ({mpn['U4']}, WSON-8) and U10 ({mpn['U10']}, TDFN-8): their exposed-pad lands have no net; "
        "the paste layer prints them 1:1. Please apply your windowpane reduction.",
        "- R119-R134 (22 ohm 0201, top side): the SDRAM data series resistors, around",
        "  U3 (rows north and south, three to the west); the closest pad edges are",
        "  0.14-0.15 mm from U3's body. Their",
        "  designators are hidden on the silkscreen; the top drawing and the CPL give",
        "  their positions. U3 may shadow their U3-side fillets from AOI: inspect",
        "  them by X-ray with U3 or by angled AOI. To rework U3, ask us first (X3 is",
        "  behind it, see X3 above); the neighbouring 0201s come off first.",
        f"- U8 ({mpn['U8']}, Analog Devices, bottom side): QFN-28 4 x 5 mm, 0.5 mm",
        "  pitch. Pin 1 per the drawing's red dot and the silkscreen tick west of pad 1.",
        "  Its exposed pad (pin 29, GND) is its only power ground and its heat path: windowpane paste, about 50-60 % "
        "coverage (the paste layer prints it 1:1), and an X-ray on the first article with the same limits as U2.",
        f"- U7 (Semtech {mpn['U7']}, SOT-23-5, bottom side): 1.0 V FPGA core buck. Pin 1 per the drawing's "
        "red dot and the silkscreen dot under the body, between the pad rows at the pin-1 end.",
        f"- L1 next to U8 (bottom side): L1's switch-node pads 1 and 2 face U8's pins {l1u8['pins']} across a "
        f"{l1u8['gap']:.2f} mm copper gap ({l1u8['pin11']:.2f} mm corner to corner at pin 11; pins 10 and 13 are GND, "
        f"11 is VU), with a {l1u8['web']:.2f} mm mask web and the paste layer at 1:1 on both parts. "
        f"Please pull back the south edge of both L1 paste apertures (the edge at Y {l1u8['edge_y']:.2f} mm, facing "
        f"U8's pin ends at Y {l1u8['u8_y']:.2f} mm) by 0.10-0.15 mm, so the paste cannot bridge to U8; a bridge there "
        "would short a buck-boost switch node to GND or VU. Do not shrink U8's pin apertures for this; U8's exposed pad keeps "
        "its windowpane reduction (see U8 above).",
        "- Inductors L1, L2, L3, L8, L9 (bottom side) share one 2.5 x 2.0 mm body and",
        "  are usually unmarked: L1, L2, L9 = DFE252012F-2R2M=P2 (2.2 uH), L3 =",
        "  DFE252010P-1R5M=P2 (1.5 uH), L8 = DFE252012F-3R3M=P2 (3.3 uH). Load each",
        "  position from its own reel and check the reels on the first article.",
        "- 0603 LEDs: " + "; ".join(led_lines) + ". The two groups face opposite ways; the drawings mark "
        "each cathode with a red bar, the silkscreen with a dot beside pad K.",
        f"- LD0 ({parts['LD0']['params'].get('MANF')} {mpn['LD0']}, 1.6 x 1.6 mm): cathodes are on the "
        f"{ld0_side} side, the cathode-mark column (board footprint pads 2, 4, 6), anodes opposite "
        "(pads 1, 3, 5). The drawing's red bar and the silkscreen dot mark that cathode column. The land is symmetric, so "
        "a part turned 180 degrees fits but stays dark.",
        *LD0_NUMBERING.get(mpn["LD0"], []),
        f"- BTN and RESET ({mpn['BTN']}, top side): same part twice; pin 1 per the drawing's red dot "
        "and the silkscreen dot.",
        "- JP3 and JP4 are intentional DNS JTAG test-pad positions (three 1.0 mm SMD",
        "  pads each, bottom side): no part. Please remove their six apertures from",
        "  the bottom stencil (tinned pads are acceptable if you cannot).",
        f"- Verify pin 1/A1 against the drawings on {pin1_text}.",
        "- Stencil from the GTP/GBP layers, whose apertures are 1:1 with copper, plus",
        "  the two X1 pin-in-paste apertures on the top stencil (see X1 above).",
        "  Please apply your house reductions (not on X3, see the next item), in",
        "  particular: U1 0.25 mm round apertures (suggested: top stencil 0.10 mm, stepped down to 0.08 mm around U1, "
        "the 0201s beside it inside the step, and paste that releases them reliably); U3 0.40 mm lands; the exposed pads "
        "of U2, U4, U8 and U10; and L1's pull-back toward U8 (see L1 next to U8 above).",
        *[f"- {ref} ({mpn_}, {side_of[ref]} side) is the exception: {paste} ({maker} {spec}; its leads may be up to "
          f"0.10 mm out of plane). Please step the {side_of[ref]} stencil up from 0.10 to 0.12 mm around {ref}, or "
          f"use 0.12 mm for the whole {side_of[ref]} side if your process releases the 0.30 mm 0201 apertures."
          for mpn_, (ref, maker, spec, _, paste) in PROCESS_SPEC.items()],
        "",
        "SOURCING",
        "Please buy by the Manufacturer and Mfg Part # columns; every purchase line",
        "carries an exact manufacturer part number. Nothing is consigned.",
        "- Make no substitution without our written approval. Report any line with",
        "  no stock, a lifecycle problem or an ambiguous MPN as an engineering query.",
        f"- U1 {mpn['U1']}: AMD-authorized distributors only (e.g. Digi-Key, Mouser, Avnet); no local, "
        f"broker or open-market stock. Approved alternates, only if it cannot be bought that way, in this order: "
        f"{', then '.join(U1_ALTERNATES)} (same die, package and pinout), from authorized distributors "
        "only; one part number for the whole order (no mixed grades), named in the quote. Ask us first if "
        "none can be supplied.",
        f"- U2 {mpn['U2']} (FT2232HQ-TRAY is the same part): FTDI-authorized distributors only (FTDI "
        "clones exist).",
        f"  It and U3 {mpn['U3']} have had thin stock: please report availability",
        "  with the quote.",
        f"- X3 {mpn['X3']} ({parts['X3']['params'].get('MANF')}): {' '.join(X3_SECOND_SOURCE)} has the same land "
        "pattern and is our intended second source, but it is NOT approved yet: quote it if you need it, and do not "
        "buy or fit it without our written approval.",
        "- The BOM's last column carries per-line instructions; please follow them.",
        "",
        "QUALITY AND TEST",
        f"- {NO_CLEAN}",
        "- Moisture-sensitive parts: U1, U2, U3, U4, U8 and LD5 (and any reel with an MSL",
        "  label). Follow their MSL labels for storage, floor life and bake (LD5: see its BOM line).",
        "- X-ray U1 and U3 on every board, and the exposed pads of U2 and U8 on the first article; include it in the "
        "quotation.",
        "- AOI on both sides; workmanship to IPC-A-610 Class 2.",
        "- Packing: each board in its own antistatic (ESD) bag, its loose X2 headers in a separate small bag, boards not "
        "stacked on each other, nothing pressing on X3 (it stands past the board edge), no card fitted.",
        "- No firmware programming or functional test is included unless separately",
        "  quoted and supplied with a test procedure and programming image.",
        "- AOI on every board: R113 (150k, VCC1V8 feedback, bottom side) must sit on both pads. If it lifts, "
        "VCC1V8 rises toward the input at the first power-up.",
        "- First article: inspect X3's eight contact joints by eye or angled AOI (they are visible in front of its shell; "
        "no card fitted) and the gap between X3's housing and C98 / C142.",
        f"- First article: with no power applied, measure the resistance to {rail_points(geometry)} (positions in mm, X / Y, "
        "top view as in the CPL). Do not power the board.",
        f"- First article (the first panel through both passes): please send photos of BOTH sides, the X-ray images of U1, "
        f"U3, U2 and U8, {PROFILE_PROOF}, and the resistance values, and wait for our approval before building the rest. "
        "If you need an extra board as a profile board, say so in the quote.",
        "",
        "REQUIRED ORDER REVIEW",
        "Before releasing the order, please confirm in writing:",
        "- the answers to the PROVISIONAL STATUS points A-G;",
        "- the HDI fabrication quote, with turnkey assembly on the same order;",
        *(["- filling/capping of every via in a pad (lasers) and plugging/plating over of",
           "  the through vias in pads;"] if thr['vias'] else
          ["- filling/capping of every laser via in a pad (no through via is in a pad);"]),
        "- the panel drawing and rail fiducials;",
        *[f"- that both reflow profiles, measured at {ref}, stay within {ref}'s rating ({limit}, {cycles} cycles), "
          f"with no third pass and no hot-air rework at or near {ref};" if side_of[ref] == "bottom" else
          f"- that the top-side reflow profile, measured at {ref}, stays within {ref}'s rating ({limit});"
          for mpn_, (ref, limit, cycles, _, _, _) in REFLOW_LIMITS.items()],   # 2026-12-06
        *[f"- that your {'two reflow passes' if side_of[ref] == 'bottom' else 'reflow pass'} at {ref} ({mpn_}) "
          f"stay within {maker} product specification {spec} ({limits}), with no third pass, no hot-air rework at or "
          f"near {ref} and no washing, and the stencil you will use for {ref} ({paste});"
          for mpn_, (ref, maker, spec, limits, paste) in PROCESS_SPEC.items()],   # Rev 3
        "- your planned profiles for both passes, and that you will measure them at U1's outer balls, an X3 contact "
        "joint and X3's shell pad G3 on the first article (limits: see X3);",
        "- the no-clean paste and flux you will use on both sides;",
        "- that the board is flat enough under X3 (fabrication notes Q11);",
        f"- that the {x3_word} short edge is routed free before assembly and nothing in the panel stands closer than "
        "2 mm to it (X3's housing overhangs it);",
        "- your bottom-side CPL rotation convention;",
        f"- X3's card opening toward the {x3_word} board edge (CPL {geometry['X3']['layer']}, rotation "
        f"{geometry['X3']['rotation']}) in your CAM and on the first article;",   # 2026-12-06
        "- authorized sourcing for U1 and U2 (which one U1 part number you buy), and any lines with no stock;",
        "- pin-in-paste of X1's two shell legs (or the hand-soldering fallback); X2",
        "  holes left empty, X2 headers bought and shipped loose with each board;",
        "- the stencil apertures for U1, U3, the exposed pads (the windowpane you will cut for U2's 4.20 mm "
        "land; the package pad is 4.35 mm), the X1 pin-in-paste slots and L1's pull-back toward U8 (see L1 next to U8), "
        "and X-ray of U1 and U3 (and of U2 and U8 on the first article; what the "
        "Number of X-ray test field counts);",
        "- polarity and pin 1 against both drawings, then first-article approval.",
    ]
    wrapped = []
    for line in lines:
        if len(line) <= 86:
            wrapped.append(line)
            continue
        lead = len(line) - len(line.lstrip(" "))
        stripped = line.lstrip()
        follow = " " * (lead + (2 if stripped.startswith("- ") else 3 if re.match(r"[A-G]\. ", stripped) else 0))
        wrapped += textwrap.wrap(line, 86, initial_indent="", subsequent_indent=follow, break_on_hyphens=False)
    path = os.path.join(ASSEMBLY, NOTES_FILENAME)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(wrapped) + "\n")
    return path


# --------------------------------------------------------------- drawings --
def board_to_page(x, y, region, plot, side):
    x0, y0, x1, y1 = region
    scale = min(plot.width / (x1 - x0), plot.height / (y1 - y0))
    left = plot.x0 + (plot.width - (x1 - x0) * scale) / 2
    top = plot.y0 + (plot.height - (y1 - y0) * scale) / 2
    source_x = x1 - (x - x0) if side == "Bottom" else x
    return left + (source_x - x0) * scale, top + (y1 - y) * scale, scale


def label_rect(centre, text, font_size):
    width = fitz.get_text_length(text, fontname="helv", fontsize=font_size)
    return fitz.Rect(centre[0] - width / 2 - 1.2, centre[1] - font_size * 0.75,
                     centre[0] + width / 2 + 1.2, centre[1] + font_size * 0.55)


PAGE_LABELS = []    # (text, rect) of every label drawn on the current page; draw_assembly_page() checks them (fix check A5)


def label(page, centre, text, font_size, colour, opacity=0.82):
    rect = label_rect(centre, text, font_size)
    PAGE_LABELS.append((text, rect))
    page.draw_rect(rect, color=None, fill=(1, 1, 1), fill_opacity=opacity)
    page.insert_text((rect.x0 + 1.2, centre[1] + font_size * 0.30), text, fontsize=font_size,
                     fontname="helv", color=colour)
    return rect


def part_label_centre(box, text, font_size, placed, others):
    """2026-12-25 layout review S8: the part's centre, or, if that label would touch one already placed (R118 / C166
    on the Bottom overview), a spot just above, below, right or left of the part's box. A moved label must touch no
    label placed so far (part and X2 labels); among those spots the one that overlaps the other parts' boxes least wins,
    so that a moved label is not read as the neighbour's (fix check F3: R123 / R125 sat on R35). Labels drawn later
    (fiducials, X3) are checked against all others when the page is finished."""
    h = font_size * 1.3
    w = label_rect((0, 0), text, font_size).width
    mid = ((box.x0 + box.x1) / 2, (box.y0 + box.y1) / 2)
    if not any(label_rect(mid, text, font_size).intersects(q) for q in placed):
        return mid, False
    best = None
    for k, c in enumerate(((mid[0], box.y0 - h / 2 - 0.4), (mid[0], box.y1 + h / 2 + 0.4),
                           (box.x1 + w / 2 + 0.4, mid[1]), (box.x0 - w / 2 - 0.4, mid[1]))):
        r = label_rect(c, text, font_size)
        if any(r.intersects(q) for q in placed):
            continue
        cover = sum((r & q).get_area() for q in others if r.intersects(q))
        if best is None or (cover, k) < best[:2]:
            best = (cover, k, c)
    if best is None:
        raise ValueError(f"no free spot for the drawing label {text}")
    return best[2], True


def x3_housing(side):
    """X3's nominal housing (x0, y0, x1, y1) from the body gate's model of this PcbDoc, or None if X3 is not on side."""
    import body_check
    import release_body_gate
    M, D = (json.load(open(os.path.join(release_body_gate.OUT, n), encoding="utf-8")) for n in ("model.json", "comps.json"))
    return next(iter(body_check.build(M, D)[side].get("X3", {}).get("body", [])), None)


def draw_x3_housing(page, side, region, plot, font_size):
    """Rev 3: the housing overhangs the board edge and is larger than the pads, which is all the part boxes show: its
    outline, dashed, and an arrow for the card opening (toward the edge that the mating gate found)."""
    x0, y0, x1, y1 = x3_housing(side)
    word = mating_edge("X3")[0]
    if word not in ("left", "right"):
        raise ValueError(f"X3 faces the {word} edge; the drawing's arrow is for a short edge")
    front, out = (x1, 1) if word == "right" else (x0, -1)
    a, b = (board_to_page(x, y, region, plot, side) for x, y in ((x0, y0), (x1, y1)))
    colour = (0.72, 0.36, 0.02)
    page.draw_rect(fitz.Rect(min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])), color=colour,
                   width=0.9, dashes="[4 2]")
    y = (y0 + y1) / 2
    tail, tip = (board_to_page(front + out * d, y, region, plot, side) for d in (-3.2, 0.9))
    page.draw_line(tail[:2], tip[:2], color=colour, width=1.4)
    back = 5 if tail[0] > tip[0] else -5
    page.draw_polyline([(tip[0] + back, tip[1] - 3.5), tip[:2], (tip[0] + back, tip[1] + 3.5)], color=colour, width=1.4)
    label(page, board_to_page(front - out * 5.2, y - 1.5, region, plot, side)[:2], "card opening (housing dashed)",
          font_size, colour)


def draw_fiducials(page, side, region, plot, font_size):
    """Rev 4: the fiducials of this side (FIDUCIALS, checked against the board by check_fiducials()): the 1.0 mm dot in
    its mask opening (dashed ring), named."""
    colour = (0.45, 0.15, 0.62)
    for name, (s, x, y, opening) in FIDUCIALS.items():
        if s != side or not (region[0] <= x <= region[2] and region[1] <= y <= region[3]):
            continue
        cx, cy, scale = board_to_page(x, y, region, plot, side)
        page.draw_circle((cx, cy), opening * scale / 2, color=colour, width=0.6, dashes="[2 1.5]")
        page.draw_circle((cx, cy), 0.5 * scale, color=colour, fill=colour, width=0.3)
        label(page, (cx, cy - opening * scale / 2 - font_size * 0.9), name, font_size, colour)


LABELS_MOVED = []   # (side, region, ref) of the part labels part_label_centre() moved off their part's centre


def non_polar(ref, item):
    """2026-12-25 layout review S8: a two-pad resistor, capacitor or inductor has no pin 1, so the drawings give it no red
    dot (the dot hid the last digit of 0201 labels)."""
    return bool(re.fullmatch(r"(R|C|L)\d+", ref)) and len([p for p in item["pads"] if p["pad"]]) == 2


def draw_assembly_page(doc, side, region, title, parts, geometry):
    page = doc.new_page(width=1190.55, height=841.89)
    page.insert_text((42, 37), f"{RELEASE_NAME} - {side} Assembly Drawing - {title} - PROVISIONAL",
                     fontsize=18, fontname="hebo", color=(0.08, 0.10, 0.14))
    view_note = "MIRRORED - viewed from bottom" if side == "Bottom" else "Viewed from top"
    page.insert_text((42, 57), f"{view_note}; dimensions and coordinate grid in millimetres; "
                     f"release {RELEASE_DATE}, provisional pending PCBWay's written confirmation of the assembly notes' points A-G",
                     fontsize=9, color=(0.25, 0.28, 0.32))
    plot = fitz.Rect(52, 78, page.rect.width - 42, page.rect.height - 58)
    x0, y0, x1, y1 = region

    p0 = board_to_page(x0, y0, region, plot, side)
    p1 = board_to_page(x1, y1, region, plot, side)
    board_rect = fitz.Rect(min(p0[0], p1[0]), min(p0[1], p1[1]), max(p0[0], p1[0]), max(p0[1], p1[1]))
    page.draw_rect(board_rect, color=(0.08, 0.10, 0.14), fill=(0.97, 0.98, 0.98), width=1.2)

    for grid_x in range(int(x0 // 5) * 5, int(x1) + 1, 5):
        if grid_x < x0:
            continue
        a = board_to_page(grid_x, y0, region, plot, side)
        b = board_to_page(grid_x, y1, region, plot, side)
        page.draw_line((a[0], a[1]), (b[0], b[1]), color=(0.87, 0.88, 0.89), width=0.35)
        page.insert_text((a[0] - 7, board_rect.y1 + 13), str(grid_x), fontsize=6.5)
    for grid_y in range(int(y0 // 5) * 5, int(y1) + 1, 5):
        if grid_y < y0:
            continue
        a = board_to_page(x0, grid_y, region, plot, side)
        b = board_to_page(x1, grid_y, region, plot, side)
        page.draw_line((a[0], a[1]), (b[0], b[1]), color=(0.87, 0.88, 0.89), width=0.35)
        page.insert_text((board_rect.x0 - 23, a[1] + 2), str(grid_y), fontsize=6.5)

    side_refs = [ref for ref in parts if geometry[ref]["layer"] == side
                 and x0 <= geometry[ref]["x"] <= x1 and y0 <= geometry[ref]["y"] <= y1]
    if side == geometry["X2"]["layer"] and "X2" not in side_refs:
        side_refs.append("X2")               # X2's centre is the board centre: show it on both detail pages
    side_ref_set = set(side_refs)

    for item in geometry.values():
        for pad in item["pads"]:
            through_hole = pad["hole"] > 1e-6
            if not through_hole and (item["ref"] not in side_ref_set or pad["layer"] != side):
                continue
            if not (x0 <= pad["x"] <= x1 and y0 <= pad["y"] <= y1):
                continue
            cx, cy, scale = board_to_page(pad["x"], pad["y"], region, plot, side)
            width = max(pad["sx"] * scale, 0.8)
            height = max(pad["sy"] * scale, 0.8)
            fill = (0.72, 0.77, 0.82) if through_hole else (0.42, 0.62, 0.78)
            if pad["round"] and abs(width - height) < 0.25:
                page.draw_circle((cx, cy), width / 2, color=(0.22, 0.30, 0.38), fill=fill, width=0.35)
            else:
                page.draw_rect(fitz.Rect(cx - width / 2, cy - height / 2, cx + width / 2, cy + height / 2),
                               color=(0.22, 0.30, 0.38), fill=fill, width=0.35)
            if through_hole:
                page.draw_circle((cx, cy), max(min(pad["hole"], pad["sx"], pad["sy"]) * scale / 2, 0.45),
                                 color=(0.2, 0.2, 0.2), fill=(1, 1, 1), width=0.3)

    detail = (x1 - x0) < BOARD_WIDTH - 1
    font_size = 7.0 if detail else 5.2
    placed = []
    PAGE_LABELS.clear()
    part_boxes = {}
    for ref in side_refs:
        if ref == "X2":
            continue
        q0 = board_to_page(geometry[ref]["bbox"][0], geometry[ref]["bbox"][1], region, plot, side)
        q1 = board_to_page(geometry[ref]["bbox"][2], geometry[ref]["bbox"][3], region, plot, side)
        part_boxes[ref] = fitz.Rect(min(q0[0], q1[0]), min(q0[1], q1[1]), max(q0[0], q1[0]), max(q0[1], q1[1]))
    for ref in sorted(side_refs, key=bom_audit.natkey):
        item = geometry[ref]
        dnp = not is_fitted(ref, parts)
        if ref == "X2":
            rows = sorted({round(p["y"], 2) for p in item["pads"] if p["hole"] > 1e-6 and p["pad"]})
            for row_y in rows:
                xs = [p["x"] for p in item["pads"] if p["pad"] and round(p["y"], 2) == row_y]
                n = len(xs)
                cx = min(max(sum(xs) / n, x0 + 6), x1 - 6)
                # on the detail pages the 16-pin row's text goes into the gap above the pins: 1.6 mm up it covered R86
                ly = row_y + ((1.08 if x1 - x0 < 30 else 1.6) if row_y < BOARD_HEIGHT / 2 else -1.6)
                pos = board_to_page(cx, ly, region, plot, side)
                placed.append(label(page, pos, f"X2 holes left empty - headers shipped loose ({n}-pin row)", font_size,
                                    (0.55, 0.12, 0.10), 0.86))
            continue
        bx0, by0, bx1, by1 = item["bbox"]
        c0 = board_to_page(bx0, by0, region, plot, side)
        c1 = board_to_page(bx1, by1, region, plot, side)
        box = fitz.Rect(min(c0[0], c1[0]), min(c0[1], c1[1]), max(c0[0], c1[0]), max(c0[1], c1[1]))
        page.draw_rect(box, color=(0.60, 0.60, 0.60) if dnp else (0.10, 0.40, 0.24), width=0.55,
                       dashes="[2 2]" if dnp else None)
        text = f"DNP {ref}" if dnp else ref
        others = [b for r, b in part_boxes.items() if r != ref]
        centre, shifted = part_label_centre(box, text, font_size, placed, others)
        placed.append(label(page, centre, text, font_size, (0.55, 0.12, 0.10) if dnp else (0.05, 0.07, 0.09)))
        if shifted:
            LABELS_MOVED.append((side, region, ref))
        cathode_column = [p for p in item["pads"] if p["pad"] in LED_CATHODE_PADS.get(item["footprint"], ())]
        if cathode_column and not dnp:
            # multi-die LED (LD0): a red bar over the cathode column, where the silkscreen dot is (2026-11-20)
            corners = [board_to_page(p["x"] + sx * p["sx"] / 2, p["y"] + sy * p["sy"] / 2, region, plot, side)
                       for p in cathode_column for sx in (-1, 1) for sy in (-1, 1)]
            mid = sum(c[0] for c in corners) / len(corners)
            half_w = 1.0 if detail else 0.7
            page.draw_rect(fitz.Rect(mid - half_w, min(c[1] for c in corners), mid + half_w, max(c[1] for c in corners)),
                           color=(0.78, 0.08, 0.08), fill=(0.92, 0.15, 0.12), width=0.3)
            continue
        pin_one = next((p for p in item["pads"] if p["pad"] == "1"),
                       next((p for p in item["pads"] if p["pad"] == "A1"), None))
        if pin_one is not None and not dnp and not non_polar(ref, item):
            mx, my, _ = board_to_page(pin_one["x"], pin_one["y"], region, plot, side)
            page.draw_circle((mx, my), 2.1 if detail else 1.35, color=(0.78, 0.08, 0.08),
                             fill=(0.92, 0.15, 0.12), width=0.4)
        cathode = next((p for p in item["pads"] if p["pad"] == "K"), None)
        if pin_one is None and cathode is not None:
            mx, my, scale = board_to_page(cathode["x"], cathode["y"], region, plot, side)
            half_w = 1.0 if detail else 0.7
            half_h = max(cathode["sy"] * scale / 2, 2.0 if detail else 1.3)
            page.draw_rect(fitz.Rect(mx - half_w, my - half_h, mx + half_w, my + half_h),
                           color=(0.78, 0.08, 0.08), fill=(0.92, 0.15, 0.12), width=0.3)

    if "X3" in side_refs:
        draw_x3_housing(page, side, region, plot, font_size)
    draw_fiducials(page, side, region, plot, font_size)
    for i, (ta, ra) in enumerate(PAGE_LABELS):
        for tb, rb in PAGE_LABELS[i + 1:]:
            if (ra & rb).get_area() > 0.01:
                raise ValueError(f"{side} drawing: labels {ta!r} and {tb!r} overlap")
    page.insert_text((52, page.rect.height - 28),
                     "Red dot = pin 1/A1 (none on two-pad R, C and L). "
                     "Red bar = LED cathode (pad K; LD0's cathode column). Dashed red label = DNP. "
                     "Purple = fiducial (dot in its mask opening). "
                     "Verify every rotation and polarity in PCBWay's engineering review.",
                     fontsize=8, color=(0.24, 0.27, 0.31))
    return set(side_refs)


def write_drawing(side, parts, geometry):
    output = os.path.join(ASSEMBLY, DRAWING_FILENAME.format(side=side))
    document = fitz.open()
    regions = [
        ((0.0, 0.0, BOARD_WIDTH, BOARD_HEIGHT), "Overview"),
        ((0.0, 0.0, 27.5, BOARD_HEIGHT), "West Detail"),
        ((23.3, 0.0, BOARD_WIDTH, BOARD_HEIGHT), "East Detail"),
    ]
    shown = set()
    for region, title in regions:
        shown.update(draw_assembly_page(document, side, region, title, parts, geometry))
    document.set_metadata({
        "title": f"{RELEASE_NAME} {side} Assembly Drawing (provisional)",
        "author": "Asar Feather project", "subject": "PCBWay assembly reference",
        "keywords": "Asar Feather, PCBWay, assembly, pick and place",
        "creator": "Asar Feather assembly generator", "producer": "PyMuPDF",
        "creationDate": f"D:{RELEASE_DATE.replace('-', '')}000000-07'00'",
    })
    document.save(output, garbage=4, deflate=True)
    document.close()
    pin_pdf_id(output)
    return output, shown


def pdf_string_end(blob, i):
    """End offset of the PDF string object that starts at blob[i]: <hex> or (literal, with backslash escapes and
    balanced parentheses); -1 if there is none (2026-12-06 review, for pin_pdf_id)."""
    if blob[i:i + 1] == b"<":
        j = blob.find(b">", i)
        return j + 1 if j > i and re.fullmatch(rb"[0-9A-Fa-f\s]*", blob[i + 1:j]) else -1
    if blob[i:i + 1] != b"(":
        return -1
    depth, j = 0, i
    while j < len(blob):
        c = blob[j:j + 1]
        if c == b"\\":
            j += 2
            continue
        if c == b"(":
            depth += 1
        elif c == b")":
            depth -= 1
            if depth == 0:
                return j + 1
        j += 1
    return -1


def pin_pdf_id(path):
    """Replace PyMuPDF's random trailer /ID with the MD5 of the file's own bytes (with the /ID zeroed), as the PDF
    spec suggests, so that a re-run writes byte-identical drawings and therefore a byte-identical assembly ZIP
    (2026-12-02 review: the random /ID was the only difference between runs). Both entries get the same value, as
    for a newly written file.
    2026-12-06 review: MuPDF writes each /ID entry as <hex> or as an escaped (literal) string, whichever is shorter,
    and the random second entry came out literal in 11 of 600 test saves (PyMuPDF 1.28.2; about 1.8 % per drawing);
    the old hex-only match then stopped the release after the BOM, CPL, notes and an unpinned drawing were written.
    Either form is accepted now, and the whole /ID array is rewritten as [<MD5><MD5>]. The trailer follows the xref
    table, which startxref points to (checked), so a change in the trailer's length moves no offset; and since only
    the /ID array differs between saves, the pinned file is the same whichever form MuPDF chose."""
    name = os.path.basename(path)
    with open(path, "rb") as handle:
        blob = handle.read()
    tail = blob.rfind(b"trailer")
    xref = re.search(rb"startxref\s+(\d+)\s+%%EOF\s*$", blob)
    found = list(re.finditer(rb"/ID\s*\[", blob[tail:])) if tail >= 0 else []
    if not xref or int(xref.group(1)) >= tail or len(found) != 1:
        raise ValueError(f"{name}: expected one trailer /ID after the xref table")
    start, pos = tail + found[0].start(), tail + found[0].end()
    for _ in range(2):
        while blob[pos:pos + 1].isspace():
            pos += 1
        pos = pdf_string_end(blob, pos)
        if pos < 0:
            raise ValueError(f"{name}: the trailer /ID is not two PDF strings")
    while blob[pos:pos + 1].isspace():
        pos += 1
    if blob[pos:pos + 1] != b"]":
        raise ValueError(f"{name}: the trailer /ID is not two PDF strings")
    end = pos + 1
    zeroed = blob[:start] + b"/ID[<" + b"0" * 32 + b"><" + b"0" * 32 + b">]" + blob[end:]
    digest = hashlib.md5(zeroed).hexdigest().upper().encode("ascii")
    pinned = blob[:start] + b"/ID[<" + digest + b"><" + digest + b">]" + blob[end:]
    with open(path, "wb") as handle:
        handle.write(pinned)
    document = fitz.open(path)
    good = (document.page_count == 3 and not document.is_repaired
            and document.xref_get_key(-1, "ID")[1].upper().count(digest.decode("ascii")) == 2)
    document.close()
    if not good:
        raise ValueError(f"{name}: unreadable after /ID pinning")


# ------------------------------------------------------------- validation --
def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def validate(outputs, parts, geometry, bom_rows, drawing_refs):
    fitted = fitted_refs(parts)
    loose = loose_refs(parts)
    dnp = dns_refs_of(parts)
    if fitted & loose or dnp & loose or fitted | loose | dnp != set(parts):
        raise ValueError("fitted / loose / DNS sets overlap or miss a part")
    bom_all = read_csv(outputs["bom"])
    if list(bom_all[0].keys()) != PCBWAY_COLUMNS:
        raise ValueError(f"PCBWay BOM columns changed: {list(bom_all[0].keys())}")
    loose_rows = [row for row in bom_all if row["Type"] == LOOSE_TYPE]
    buy = [row for row in bom_all if row["Type"] not in ("DNS", LOOSE_TYPE)]
    dns_refs = {row["Designator"] for row in bom_all if row["Type"] == "DNS"}
    if dns_refs != dnp:
        raise ValueError(f"BOM DNS rows {sorted(dns_refs)} != DNP parts {sorted(dnp)}")
    want_loose = sorted((ref, mpn, maker, str(qty)) for ref, lines in LOOSE_PARTS.items() if ref in loose
                        for mpn, maker, qty, _ in lines)
    got_loose = sorted((row["Designator"], row["Mfg Part #"], row["Manufacturer"], row["Qty"]) for row in loose_rows)
    if got_loose != want_loose:
        raise ValueError(f"ship-loose BOM lines {got_loose} != LOOSE_PARTS {want_loose}")
    for row in loose_rows:
        if int(row["Qty"]) < 1 or "SHIP LOOSE - do not solder, pack with each board" not in \
                row["Your Instructions / Notes"]:
            raise ValueError(f"ship-loose line without quantity or instruction: {row}")
    for row in buy:
        refs = row["Designator"].split(",")
        if not row["Mfg Part #"] or not row["Manufacturer"]:
            raise ValueError(f"PCBWay BOM line without manufacturer or MPN: {row}")
        if row["Type"] not in ("SMD", "thru-hole"):
            raise ValueError(f"invalid PCBWay Type: {row}")
        if int(row["Qty"]) != len(refs) or len(set(refs)) != len(refs):
            raise ValueError(f"PCBWay BOM quantity != designator count: {row}")
    bom_refs = [ref for row in buy for ref in row["Designator"].split(",")]
    if len(bom_refs) != len(set(bom_refs)):
        raise ValueError("a designator is on two BOM lines")
    if set(bom_refs) != fitted:
        raise ValueError(f"BOM designator mismatch: missing={sorted(fitted - set(bom_refs))} "
                         f"extra={sorted(set(bom_refs) - fitted)}")

    cpl_rows = read_csv(outputs["cpl"])
    cpl_seen = [row["Designator"] for row in cpl_rows]
    expected = cpl_refs(parts, geometry)
    if len(cpl_seen) != len(set(cpl_seen)):
        raise ValueError("duplicate CPL designators")
    if set(cpl_seen) != expected:
        raise ValueError(f"CPL designator mismatch: missing={sorted(expected - set(cpl_seen))} "
                         f"extra={sorted(set(cpl_seen) - expected)}")
    smd_fitted = {ref for ref in fitted if geometry[ref]["has_smd"]}
    if smd_fitted - set(cpl_seen):
        raise ValueError(f"fitted SMD parts missing from the CPL: {sorted(smd_fitted - set(cpl_seen))}")
    if dnp & set(cpl_seen):
        raise ValueError("DNP designators leaked into the CPL")
    if loose & set(cpl_seen):
        raise ValueError("ship-loose designators leaked into the CPL")
    for row in cpl_rows:
        ref = row["Designator"]
        x = float(row["Mid X"].removesuffix("mm"))
        y = float(row["Mid Y"].removesuffix("mm"))
        if not (0 <= x <= BOARD_WIDTH and 0 <= y <= BOARD_HEIGHT):
            raise ValueError(f"CPL coordinate is outside the board: {row}")
        if abs(x - geometry[ref]["x"]) > 5e-5 or abs(y - geometry[ref]["y"]) > 5e-5:
            raise ValueError(f"CPL position differs from the PcbDoc: {row}")
        if row["Layer"] != geometry[ref]["layer"] or int(row["Rotation"]) != geometry[ref]["rotation"]:
            raise ValueError(f"CPL row differs from the PcbDoc: {row}")
        if int(row["Rotation"]) not in {0, 90, 180, 270}:
            raise ValueError(f"invalid CPL rotation: {row}")
    check_against_rev3(cpl_rows, bom_all)   # Rev 4: the CHANGES section against Rev 3's released CPL and BOM
    cpl_set = set(cpl_seen)
    for row in buy:
        refs = row["Designator"].split(",")
        if row["Type"] == "SMD" and not set(refs) <= cpl_set:
            raise ValueError(f"BOM line does not match its CPL rows: {row}")
        if row["Type"] == "thru-hole" and set(refs) & cpl_set:
            raise ValueError(f"through-hole part in the CPL: {row}")

    expected_by_side = {side: {ref for ref in parts if geometry[ref]["layer"] == side} for side in ("Top", "Bottom")}
    for side in ("Top", "Bottom"):
        if drawing_refs[side] != expected_by_side[side]:
            raise ValueError(f"{side} drawing coverage mismatch: "
                             f"missing={sorted(expected_by_side[side] - drawing_refs[side])}")
        document = fitz.open(outputs[side.lower()])
        if document.page_count != 3:
            raise ValueError(f"{side} drawing has {document.page_count} pages, expected 3")
        text = "\n".join(page.get_text() for page in document)
        document.close()
        for ref in expected_by_side[side]:
            if re.search(rf"(?<![A-Za-z0-9$]){re.escape(ref)}(?![A-Za-z0-9])", text) is None:
                raise ValueError(f"{ref} is missing from {side} drawing text")

    stale = {row["Mfg Part #"] for row in bom_all} & STALE_MPNS
    if stale or STALE_REFS & set(parts):
        raise ValueError(f"removed parts reached the release: {sorted(stale)} {sorted(STALE_REFS & set(parts))}")
    old_text = [row["Designator"] for row in bom_all if re.search(r"DM3D|Hirose|push-pull", " ".join(row.values()))]
    if old_text:     # Rev 3: the schematic's Comment / SPEC of X3 must describe the Molex, not only its MANF#
        raise ValueError(f"the BOM still describes Rev 2's Hirose socket on {old_text}: update Comment and SPEC too")
    if len(pcbway_rows(bom_rows, parts, geometry)) != len(bom_all):
        raise ValueError("BOM row count changed during serialization")

    with open(outputs["notes"], encoding="utf-8") as handle:
        notes = handle.read()
    if max(map(len, notes.splitlines())) > 88:
        raise ValueError("a notes line is over 88 characters")
    for mpn, (ref, text) in NO_WASH.items():     # 2026-12-06 review: the no-wash rule reached the BOM line and notes
        row = next((r for r in bom_all if r["Mfg Part #"] == mpn), None)
        if row is None or text not in row["Your Instructions / Notes"] or \
                not re.search(rf"- {re.escape(ref)} \({re.escape(mpn)}\) must not be washed", notes) or \
                f"{ref}: do not wash" not in " ".join(notes.split()):
            raise ValueError(f"NO_WASH: {ref}'s no-wash rule is missing from the BOM line or the notes")
    flat = " ".join(notes.split())
    for mpn, (ref, maker, spec, limits, paste) in PROCESS_SPEC.items():     # Rev 3: document and limits wherever needed
        row = next((r for r in bom_all if r["Mfg Part #"] == mpn), None)
        line = row["Your Instructions / Notes"] if row else ""
        if any(t not in line for t in (spec, limits, paste)) or flat.count(spec) < 3 or flat.count(limits) < 3 or \
                flat.count(paste) < 2:
            raise ValueError(f"PROCESS_SPEC: {spec}, its limits or its paste for {ref} are missing from the BOM line or "
                             "the notes")
    lost = [t for t in X3_PHRASES if t.lower() not in flat.lower()]
    if lost or not re.search(r"route (that|the) [^.]*edge free before assembly", flat, re.I):
        raise ValueError(f"the notes lost what PCBWay must know about X3: {lost or 'the edge routed free before assembly'}")
    if X3_SECOND_SOURCE[1] not in flat or "NOT approved yet" not in flat:
        raise ValueError("the notes do not say that X3's second source needs approval")
    if "PROVISIONAL" not in notes.splitlines()[1]:
        raise ValueError("the notes do not open with the PROVISIONAL banner")
    # the notes name the fabrication ZIP: it must exist, carry the current FAB notes, and describe this PcbDoc
    fab_zip = os.path.join(ROOT, "fabrication", FAB_ARCHIVE)
    fab_notes = os.path.join(ROOT, "fabrication", FAB_NOTES)
    if not os.path.isfile(fab_zip) or not os.path.isfile(fab_notes):
        raise ValueError(f"the notes name {FAB_ARCHIVE} / {FAB_NOTES}, which do not exist; run the packager first")
    with zipfile.ZipFile(fab_zip) as archive, open(fab_notes, "rb") as handle:
        if archive.read(FAB_NOTES) != handle.read():
            raise ValueError(f"{FAB_ARCHIVE} does not carry the current {FAB_NOTES}")
    m = re.search(r"PCB SHA-256: ([0-9A-F]{64})", open(fab_notes, encoding="ascii").read())
    if not m or m.group(1) != sha256(PCB):
        raise ValueError(f"{FAB_NOTES} describes a different PcbDoc")
    for path in outputs.values():
        if not os.path.isfile(path) or os.path.getsize(path) == 0:
            raise ValueError(f"missing or empty output: {path}")
        with open(path, "rb") as handle:
            blob = handle.read()
        if path.endswith(".pdf"):
            document = fitz.open(path)
            blob = "\n".join(page.get_text() for page in document).encode()
            document.close()
        for word in FORBIDDEN_TEXT:
            if word.encode() in blob:
                raise ValueError(f"{os.path.basename(path)} contains '{word}'")
        if names_order(blob) or names_order(os.path.basename(path)):
            raise ValueError(f"{os.path.basename(path)} names the earlier order number")


def write_zip(outputs):
    path = os.path.join(ASSEMBLY, ASSEMBLY_ARCHIVE)
    stamp = tuple(int(v) for v in RELEASE_DATE.split("-")) + (0, 0, 0)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for key in ("bom", "cpl", "notes", "top", "bottom"):
            info = zipfile.ZipInfo(os.path.basename(outputs[key]), date_time=stamp)
            info.compress_type = zipfile.ZIP_DEFLATED
            with open(outputs[key], "rb") as handle:
                archive.writestr(info, handle.read())
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        if (archive.testzip() is not None or len(names) != 5 or any(w in n for n in names for w in FORBIDDEN_TEXT)
                or any(names_order(n) for n in names + [os.path.basename(path)])):
            raise ValueError(f"bad assembly ZIP: {path}")
    return path


def main():
    global ASSEMBLY
    configure()
    # release gate (2026-11-19): no component body may sit on another part or its pads; the DRC does not check this
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import release_body_gate
    try:
        release_body_gate.gate(PCB)
    except RuntimeError as exc:
        raise ValueError(str(exc)) from None
    # release gate (2026-12-06, ported from Zulu_A7_Fab_B 2026-12-03): every connector mates out of the board at an
    # edge and its card/plug envelope is clear of other parts (X1, X2, X5 dated exemptions, tools/mating.json); a FAIL
    # stops here, before anything is written. The notes take the connector-opening words from this result.
    import mating_gate
    try:
        MATING.clear()
        MATING.update(mating_gate.gate(PCB))
    except RuntimeError as exc:
        raise ValueError(str(exc)) from None
    # release gate (2026-12-16, ported from Zulu_A7_Fab_B): the board must carry the schematic's component parameters
    import param_sync_gate
    stale = param_sync_gate.refusal(os.path.dirname(PCB), PCB)
    if stale:
        raise ValueError(stale)
    os.makedirs(ASSEMBLY, exist_ok=True)
    board_components, pads = read_board()
    check_fiducials()   # Rev 4: the fiducial lines of the notes come from FIDUCIALS
    board_refs = set(board_components) - ARTWORK_REFS
    parts = schematic_parts()
    if board_refs != set(parts):
        raise ValueError(f"schematic/PCB mismatch: missing PCB={sorted(set(parts) - board_refs)}, "
                         f"extra PCB={sorted(board_refs - set(parts))}")
    geometry = component_geometry(board_components, pads)
    check_exempt_words(geometry)   # 2026-12-06: X1 / X5 typed edge words against the exempted placement
    moved_parts(parts, geometry)   # Rev 4: REV4_MOVED pinned and right, before anything is written
    facts, totals = load_fab_facts()
    check_mpns(parts)
    check_loose(parts)
    bom_rows = make_bom(parts, geometry)
    check_reflow_limits(bom_rows, geometry)   # Rev 3: X3 is the Molex, its limits in PROCESS_SPEC
    check_unequal_0201(bom_rows)              # 2026-12-25 neck check: the notes' unequal-wetting list is measured

    # 2026-12-06 review: every output is written, validated and zipped in a staging folder beside assembly/ (same
    # volume), and moved into assembly/ only after all of that passed, so a failed run leaves assembly/ as it was
    # (before, a failure after write_bom left loose files that no longer matched the zip). The staging folder is
    # removed on exit, pass or fail.
    final_dir = ASSEMBLY
    with tempfile.TemporaryDirectory(prefix=".assembly_staging_", dir=os.path.dirname(final_dir),
                                     ignore_cleanup_errors=True) as staging:
        ASSEMBLY = staging
        try:
            outputs = {
                "bom": write_bom(bom_rows, parts, geometry),
                "cpl": write_cpl(parts, geometry),
                "notes": write_notes(parts, geometry, bom_rows, facts, totals),
            }
            outputs["top"], top_refs = write_drawing("Top", parts, geometry)
            outputs["bottom"], bottom_refs = write_drawing("Bottom", parts, geometry)
            validate(outputs, parts, geometry, bom_rows, {"Top": top_refs, "Bottom": bottom_refs})
            outputs["zip"] = write_zip(outputs)
        finally:
            ASSEMBLY = final_dir
        for key in ("bom", "cpl", "notes", "top", "bottom", "zip"):   # the zip last
            target = os.path.join(final_dir, os.path.basename(outputs[key]))
            os.replace(outputs[key], target)
            outputs[key] = target

    fitted = fitted_refs(parts)
    counts = assembly_counts(parts, geometry)
    buy = [r for r in read_csv(outputs["bom"]) if r["Type"] != "DNS"]
    loose = [r for r in buy if r["Type"] == LOOSE_TYPE]
    dnp = sorted(dns_refs_of(parts), key=bom_audit.natkey)
    print("ASSEMBLY_RELEASE PASS (PROVISIONAL)")
    print(f"PCB md5 {md5(PCB)}")
    print(f"{len(buy)} BOM purchase lines ({len(buy) - len(loose)} placed + {len(loose)} ship-loose: "
          f"{', '.join(r['Designator'] + ' ' + r['Mfg Part #'] + ' x' + r['Qty'] for r in loose)}), "
          f"{len(dnp)} DNS ({', '.join(dnp)}), "
          f"{len(fitted)} fitted designators ({counts['Top']} top / {counts['Bottom']} bottom), "
          f"{len(read_csv(outputs['cpl']))} CPL rows")
    for ref, was, mpn, maker in sorted(MANUFACTURER_FIXES, key=lambda t: bom_audit.natkey(t[0])):
        print(f"MANF corrected from the MPN: {ref} {mpn}: schematic '{was}' -> '{maker}'")
    for refs, text in MPN_PROBLEMS:
        print(f"MPN PROBLEM: {','.join(refs)}: {text}")
    for key in ("bom", "cpl", "notes", "top", "bottom", "zip"):
        path = outputs[key]
        print(f"{os.path.basename(path)} | {os.path.getsize(path)} bytes | SHA256 {sha256(path)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
