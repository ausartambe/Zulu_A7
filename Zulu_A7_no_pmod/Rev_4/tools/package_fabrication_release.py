# -*- coding: utf-8 -*-
"""Build and validate the Zulu A7 no-PMOD Rev 4 PCBWay fabrication ZIP.

    python tools/package_fabrication_release.py

Adapted from Zulu_Altium_VS_Code_HDI_Optimized/tools/package_fabrication_release.py,
then from Fab B Rev 1's copy (Rev_1/tools, export of 2026-11-11 08:46).
Every expected number below was taken from the Rev 2 Altium export of
2026-11-11 (Gerbers 23:34, NC drill 23:35:44: Zulu_a7_no_pmod.DRR / .LDP /
-SlotHoles.TXT), re-exported 2026-11-12 00:17 after the silkscreen title became
ZULU A7 2.2 (only GTO changed), of the board saved 2026-11-12 00:16:55
(MD5 33023787), and cross-checked
against the PcbDoc by tools/fab_facts.py (tools/fab_facts.json: drill_vs_board
0 missing / 0 extra in every drill file).  The script never regenerates outputs;
it fails if any input is missing, empty, older than the PcbDoc, or does not match.

NO-PMOD REV 2 (2026-11-19): retargeted to the accepted notchless board: U2 is the FT2232HQ QFN-64, X4 the
side-entry S2B-PH-SM4-TB, saved 2026-11-19 09:01:27 (MD5 79a68932, SHA-256 62312183...), Altium DRC 09:00:50
(22 violations, none electrical: 4 mask slivers at U2's corners, 13 legend items, 5 net antennae), Gerbers
09:31:23, NC drill 09:32:48 (G85 slots). Every expected number below was re-read from that export and equals
tools/fab_facts.json (drill_vs_board 0 missing / 0 extra). The outline is still 60.96 x 25.40 mm. The note is
written by tools/fab_notes.py from fab_facts.json.

NO-PMOD REV 3 (2026-11-21): Rev 2 plus the STEMMA QT connector X5 (JST SM04B-SRSS-TB, Top, east edge), the
22 uF caps C141/C142/C144/C145 moved to the Bottom, 23 connections re-routed and the silkscreen title ZULU A7 2.4.
Board saved 2026-11-21 13:55:37 (MD5 8ba56533, SHA-256 346D121C...), DRC 13:55:47 0/0 with Component Clearance.
Every expected number below was re-read from the Rev 3 DRR and equals tools/fab_facts.json (drill_vs_board
0 missing / 0 extra). Rev 2 (2026-11-20, MD5 87414427): TXT T02 318, TX3 398, TX6 337, TX7 302, TX9 300,
TX10 321, 1,260 microvias.

NO-PMOD REV 3 SILKSCREEN RE-ISSUE (2026-11-24): supersedes the 2026-11-21 package of the same revision. Top
Overlay only: the X2 pin numbers are gone and the X2 pin names sit in their row ('2 CLK' -> 'CLK', '30 C20' -> 'C20',
pin 21 now prints 'GND'), the title moved 1.23 mm south, and free 'U1' / 'U4' labels were added (U1's designator is
hidden). Board saved 2026-11-24 09:47:44 (MD5 2b655383, SHA-256 746DDC71...), DRC 09:48 0/0 with Component Clearance,
then R4's label moved off the X2 pin-name row to a free 'R4' under the R4 array (designator hidden): board saved
12:47:45 (MD5 66148256, SHA-256 511482C3...), DRC 12:47:58 0/0, Gerbers 12:51:44, NC drill 12:52:17;
the earlier figures:
Gerbers 09:49:35, NC drill 09:51:22 (G85 slots). Against the 2026-11-21 package every Gerber and drill file is
identical apart from comment lines, except the GTO (tools/fab_notes.py checks this before writing the note); the
DRR differs only in its date line. RELEASE_DATE, the expected PCB hashes and this paragraph changed; every drill
expectation below is unchanged and still equals tools/fab_facts.json (re-measured on the new board).

NO-PMOD REV 4 (2026-11-27): Rev 3 plus the 3M 2908-05WB-MG microSD socket X3 at the west edge, the JTAG holes
JP3/JP4 in one row under X2, LD5/R135 (DONE LED) and LD6/R136 (UART LED), the LED labels and the title ZULU A7 2.5.
Board saved 2026-11-27 08:49:18 (MD5 1214130c, SHA-256 8B29AE3E...), DRC 08:57:27 0/0 with Component Clearance,
Gerbers 08:58:13, NC drill 08:58:52 (G85 slots, unsplit). Every expected number below was re-read from the Rev 4
DRR and equals tools/fab_facts.json (drill_vs_board 0 missing / 0 extra). Rev 3 (2026-11-24, MD5 66148256): TXT T02
315, TX3 402, TX6 351, TX7 311, TX9 296, TX10 317, 1,275 microvias. Slot centres, tool sizes, layer map and
entry count are unchanged.
Re-issued the same day after the routing clean-up (docs/routing_cleanup.md): board saved 12:29:40 (MD5 64aee8b3,
SHA-256 C0CB80CA...), DRC 12:29:50 0/0 with Component Clearance, Gerbers 12:31:11, NC drill 12:31:48 (G85). The
1214130c board above had TXT T02 312, TX3 409, TX6 363, TX7 325, TX9 310, TX10 331 and 1,329 microvias.
Re-issued again the same day after R4's SPEC/NOTE parameters were corrected (G+H are the DONE pull-up, not spare;
parameters only, copper identical): board saved 19:41:16 after the NOTE's second pass (MD5 f13a8769, SHA-256
716B51AD...), DRC 19:41:37 0/0 with Component Clearance, Gerbers 19:42:32, NC drill 19:43:15 (G85). First pass:
19:28:00, MD5 40fb4480. Drill expectations unchanged.

Earlier no-PMOD Rev 2 release (2026-11-13): board 24de4472, LQFP U2, top-entry X4, TXT T02 339, TX6 319,
TX7 304, TX3 403, TX9 282, TX10 301, 1,206 microvias.

MATING GATE (2026-12-03, ported from Zulu_A7_Fab_B/Rev_2/tools at master 39411a8): main() runs tools/mating_gate.py
right after the body gate; a connector whose mating face is not at a board edge pointing out of the board (the
DM3D-SF X3 card mouth faced east into the board on Fab B and the HDI boards), or whose card/plug envelope overlaps
another part, stops the package before anything is written. When this paragraph was written the PCB hashes, drill
table and microvia total below were still those of the 2026-11-27 release (f13a8769); the X3 keep-out issue
(2026-12-03, docs/x3_keepouts.md) set them to board fe2af4f7 and 1285 microvias.
"""

import argparse
import hashlib
import os
import re
import sys
import zipfile


HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PROJECT = os.path.join(ROOT, "Imported zulu_a7.PrjPcb")
OUTPUTS = os.path.join(PROJECT, "Project Outputs for Zulu_a7_no_pmod")
FABRICATION = os.path.join(ROOT, "fabrication")
PCB = os.path.join(PROJECT, "Zulu_a7_no_pmod.PcbDoc")
RELEASE_PREFIX = "Zulu_A7_no_pmod_Rev_4"
RELEASE_NAME = "Zulu A7 no-PMOD Rev 4"
RELEASE_DATE = "2026-12-03"
DEFAULT_NOTE = os.path.join(FABRICATION, f"{RELEASE_PREFIX}_PCBWay_FAB_NOTES.txt")
DEFAULT_ARCHIVE = os.path.join(
    FABRICATION, f"{RELEASE_PREFIX}_PCBWay_Fabrication_{RELEASE_DATE}.zip"
)
# order/quote numbers never go into a packaged file name or the note (public repo)
# (the number itself stays out of this public file: SHA-256 of each order number, matched against every token
# that looks like a PCBWay order number, W + 7 digits + 4-6 letters/digits)
ORDER_SHA256 = {"4b77802bdde723a747a12d3526f308f0a84011df15acdd400fb8eeb3018f1674"}
ORDER_TOKEN = re.compile(rb"W\d{7}[A-Z0-9]{4,6}", re.I)


def names_order(data):
    if isinstance(data, str):
        data = data.encode("latin-1", "replace")
    return any(hashlib.sha256(t.upper()).hexdigest() in ORDER_SHA256 for t in ORDER_TOKEN.findall(data))
# no-PMOD Rev 4 X3 keep-out issue (2026-12-03, docs/x3_keepouts.md): 9 Top keep-outs over X3's spring slots and
# flange strip, 8 nets re-routed (tools/route/x3_ko/final_plan.json), saved 22:03:35, microvias marked (1285),
# DRC 0/0 22:05:37 with Component Clearance: SHA-256 55DAA08B..., MD5 fe2af4f7.
# Before it: no-PMOD Rev 4 Zulu_a7_no_pmod.PcbDoc with R4's SPEC/NOTE parameters corrected (G+H are the DONE pull-up, not
# spare; no geometry change; NOTE second pass after review wf_9127feb0-c1f), saved 2026-11-27 19:41:16, DRC 0/0
# 19:41:37 with Component Clearance (first pass: 19:28:00, SHA-256 54A79262..., MD5 40fb4480). Copper as the
# routing clean-up board saved 12:29:40 (SHA-256 C0CB80CA..., MD5 64aee8b3; before it: 08:49:18, title ZULU A7 2.5,
# SHA-256 8B29AE3E..., MD5 1214130c).
# Rev 3 final: SHA-256 511482C3..., MD5 66148256.
# no-PMOD Rev 3 Zulu_a7_no_pmod.PcbDoc, saved 2026-11-24 09:47:44 after the X2 / U1 / U4 silkscreen change, DRC 0 with
# Component Clearance (2026-11-21 13:55:37 board: SHA-256 346D121C..., MD5 8ba56533).
# no-PMOD Rev 3 Zulu_a7_no_pmod.PcbDoc, saved 2026-11-21 13:55:37 (STEMMA QT X5, title ZULU A7 2.4), DRC 0 with
# Component Clearance. Rev 2: SHA-256 B2E9716F..., MD5 87414427.
# no-PMOD Rev 2 Zulu_a7_no_pmod.PcbDoc, saved 2026-11-20 20:16:22 with the pin-1 silkscreen dots, DRC 0 with
# 3D bodies (before the dots: saved 2026-11-19 20:18:57, SHA-256 B2BA5E19..., MD5 9b0341ba) (09:01:27 board: SHA-256
# 62312183..., MD5 79a68932; earlier: 2026-11-13 21:12:43, SHA-256
# CD502C40..., MD5 24de4472; Fab B Rev 2: 2026-11-12 00:16:55, title ZULU A7 2.2)
# (Rev 1: SHA-256 C439E0F5...0382, MD5 830b1744)
EXPECTED_PCB_SHA256 = (
    "55DAA08B433EE50B8AE7BFCC9FFA11ACA3E5F57D8E546023E4AD70631960CC30"
)
EXPECTED_PCB_MD5 = "fe2af4f7d7e0307c632c470115b44772"
BASE = "Zulu_a7_no_pmod"
OUTLINE = (0.0, 0.0, 60.96, 25.40)  # GM profile, mm
GERBER_EXTENSIONS = [
    "GTL",
    "G1",
    "G2",
    "G3",
    "G4",
    "GBL",
    "GTS",
    "GBS",
    "GTO",
    "GBO",
    "GTP",
    "GBP",
    "GM",
]
ROUND_DRILL_EXTENSIONS = ["TXT", "TX3", "TX6", "TX7", "TX9", "TX10"]
# no-PMOD Rev 4 X3 keep-out issue (2026-12-03 22:12:04 DRR, G85): TXT T02 308, TX3 383, TX6 347, TX7 307, TX9 305,
# TX10 326 (= fab_facts.json drill_hits_per_tool, 0 missing / 0 extra).
# no-PMOD Rev 4 after the routing clean-up (2026-11-27 12:31:48 DRR): TXT T02 313, TX3 383, TX6 350, TX7 313, TX9 303,
# TX10 324. Before it (08:58:52 DRR): TXT T02 312, TX3 409, TX6 363, TX7 325, TX9 310, TX10 331.
# no-PMOD Rev 3 (2026-11-21 DRR): TXT T02 315, TX3 402, TX6 351, TX7 311, TX9 296, TX10 317.
# hits per tool, from the no-PMOD Rev 2 Zulu_a7_no_pmod.DRR (2026-11-19 20:21:29; 09:32:48 export: TXT T02 322, TX3 400,
# TX6 336, TX9 301), equal to
# fab_facts.json drill_hits_per_tool and to the PcbDoc via counts per span
# (2026-11-13: TXT T02 339 / T05 46, TX3 403, TX6 319, TX7 304, TX9 282, TX10 301)
EXPECTED_ROUND_DRILLS = {
    "TXT": {"02": 308, "04": 2, "05": 46},
    "TX3": {"01": 383},
    "TX6": {"01": 347},
    "TX7": {"01": 307},
    "TX9": {"01": 305},
    "TX10": {"01": 326},
}
EXPECTED_TOOL_SIZES = {
    "TXT": {"02": 0.20, "04": 0.85, "05": 1.016},
    "TX3": {"01": 0.15},
    "TX6": {"01": 0.15},
    "TX7": {"01": 0.15},
    "TX9": {"01": 0.15},
    "TX10": {"01": 0.15},
}
# no-PMOD Rev 4 X3 keep-out issue (2026-12-03): 347 + 307 + 305 + 326 = 1285 (mark_microvias --expect 1285).
# no-PMOD Rev 4 after the clean-up: 350 + 313 + 303 + 324 = 1290 (before it: 363 + 325 + 310 + 331 = 1329).
# no-PMOD Rev 3: 351 + 311 + 296 + 317 = 1275.
# no-PMOD Rev 2: TX6 + TX7 + TX9 + TX10 = 337 + 302 + 300 + 321 = 1260 (2026-11-13: 1206; Fab B Rev 2: 321 + 307 + 281 + 295);
# the DRR's "MicroVia Totals" agrees.  Rev 1: 1161.
EXPECTED_MICROVIA_TOTAL = 1285
# The .LDP (2026-11-19 09:32:48) maps the same seven drill files to the same layers as
# Fab B's; only its header path changed.  So do EXPECTED_ENTRIES and the extensions.
EXPECTED_LAYER_MAP = {
    f"{BASE}-RoundHoles.TXT": "gtl,g1,g2,g3,g4,gbl",
    f"{BASE}-SlotHoles.TXT": "gtl,g1,g2,g3,g4,gbl",
    f"{BASE}-RoundHoles.TX3": "g2,g3",
    f"{BASE}-RoundHoles.TX6": "gtl,g1",
    f"{BASE}-RoundHoles.TX7": "g1,g2",
    f"{BASE}-RoundHoles.TX9": "g3,g4",
    f"{BASE}-RoundHoles.TX10": "g4,gbl",
}
SLOT_DRILL_FILENAME = f"{BASE}-SlotHoles.TXT"
# X1-MS1 / X1-MS2 from the -SlotHoles.TXT (2026-11-19 09:32:48, G85), equal to the PcbDoc pad
# records (fab_facts.json x1_hole_pads): Rev 1's (29.5199, 23.9585) and
# (36.5201, 23.9585) moved 2.54 mm west with X1.  Tool, route and length unchanged.
EXPECTED_SLOT_CENTERS = [(26.9799, 23.9585), (33.9801, 23.9585)]
EXPECTED_ENTRIES = 23


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def output_path(filename):
    return os.path.join(OUTPUTS, filename)


def gerber_filename(extension):
    return f"{BASE}.{extension}"


def round_drill_filename(extension):
    return f"{BASE}-RoundHoles.{extension}"


def excellon_coord(text):
    """METRIC,LZ 4:4: leading zeros kept, trailing zeros suppressed."""
    negative = text.startswith("-")
    digits = text.lstrip("+-")
    if len(digits) > 8:
        raise ValueError(f"Excellon coordinate too long for 4:4: {text}")
    value = int(digits.ljust(8, "0")) / 10000
    return -value if negative else value


def read_excellon(path):
    """Return ({tool: diameter}, {tool: [(x, y), ...]}) with modal X/Y kept."""
    with open(path, encoding="ascii") as handle:
        lines = [line.strip() for line in handle]
    for header in (";FILE_FORMAT=4:4", "METRIC,LZ", ";TYPE=PLATED"):
        if header not in lines:
            raise ValueError(f"{os.path.basename(path)} lacks header {header}")
    tools, hits = {}, {}
    tool = None
    x = y = None
    in_header = True
    for line in lines:
        if in_header:
            definition = re.fullmatch(r"T(\d{2})F\d+S\d+C(\d+\.\d+)", line)
            if definition:
                tools[definition.group(1)] = float(definition.group(2))
            elif line == "%":
                in_header = False
            continue
        selected = re.fullmatch(r"T(\d{2})", line)
        if selected:
            tool = selected.group(1)
            if tool not in tools:
                raise ValueError(f"{os.path.basename(path)} selects undefined tool T{tool}")
            hits.setdefault(tool, [])
            continue
        hit = re.fullmatch(r"(?:X([-+]?\d+))?(?:Y([-+]?\d+))?", line)
        if hit and (hit.group(1) or hit.group(2)):
            if tool is None:
                raise ValueError(f"{os.path.basename(path)} has a hit before a tool: {line}")
            if hit.group(1):
                x = excellon_coord(hit.group(1))
            if hit.group(2):
                y = excellon_coord(hit.group(2))
            if x is None or y is None:
                raise ValueError(f"{os.path.basename(path)} modal coordinate unset: {line}")
            hits[tool].append((x, y))
            continue
        if line in ("G90", "G05", "M30", "") or line.startswith(";"):
            continue
        raise ValueError(f"{os.path.basename(path)}: unexpected line {line!r}")
    return tools, hits


def inside_outline(x, y):
    x0, y0, x1, y1 = OUTLINE
    return x0 < x < x1 and y0 < y < y1


def validate_round_drills():
    microvias = 0
    for extension, expected in EXPECTED_ROUND_DRILLS.items():
        path = output_path(round_drill_filename(extension))
        tools, hits = read_excellon(path)
        actual = {tool: len(points) for tool, points in hits.items()}
        if actual != expected:
            raise ValueError(
                f"RoundHoles.{extension} drill counts changed: {actual} != {expected}"
            )
        for tool, size in EXPECTED_TOOL_SIZES[extension].items():
            if abs(tools[tool] - size) > 0.0015:
                raise ValueError(
                    f"RoundHoles.{extension} T{tool} is {tools[tool]} mm, expected {size}"
                )
        outside = [p for points in hits.values() for p in points if not inside_outline(*p)]
        if outside:
            raise ValueError(f"RoundHoles.{extension} hits outside the outline: {outside[:5]}")
        if extension in ("TX6", "TX7", "TX9", "TX10"):
            microvias += sum(actual.values())
    if microvias != EXPECTED_MICROVIA_TOTAL:
        raise ValueError(f"microvia total {microvias} != {EXPECTED_MICROVIA_TOTAL}")


def validate_drr():
    """The DRR must report the same per-file tool counts the drill files hold."""
    with open(output_path(f"{BASE}.DRR"), encoding="ascii") as handle:
        text = handle.read()
    report = {}
    current = None
    for line in text.splitlines():
        named = re.match(r"ASCII RoundHoles File : (\S+)", line)
        if named:
            current = named.group(1)
            continue
        row = re.match(r"T(\d+)\s+(\d+(?:\.\d+)?)mm.*?\s(Round|Slot)\s+(\d+)\s+PTH", line)
        if row and row.group(3) == "Round" and current:
            report.setdefault(current, {})[row.group(1).zfill(2)] = int(row.group(4))
    expected = {
        round_drill_filename(ext): counts for ext, counts in EXPECTED_ROUND_DRILLS.items()
    }
    if report != expected:
        raise ValueError(f"DRR counts differ from expected: {report} != {expected}")
    total = re.search(r"MicroVia Totals\s+(\d+)", text)
    if not total or int(total.group(1)) != EXPECTED_MICROVIA_TOTAL:
        raise ValueError("DRR microvia total changed")


def validate_slots(path):
    with open(path, encoding="ascii") as handle:
        lines = [line.strip() for line in handle]
    required_headers = {";FILE_FORMAT=4:4", "METRIC,LZ", ";TYPE=PLATED"}
    missing_headers = required_headers - set(lines)
    if missing_headers:
        raise ValueError(
            f"slot drill headers missing from {os.path.basename(path)}: "
            f"{sorted(missing_headers)}"
        )

    tools = {}
    active_tool = None
    slots = []
    for line in lines:
        definition = re.fullmatch(r"T(\d{2})F\d+S\d+C(\d+\.\d+)", line)
        if definition:
            tools[definition.group(1)] = float(definition.group(2))
            continue
        selected = re.fullmatch(r"T(\d{2})", line)
        if selected:
            active_tool = selected.group(1)
            continue
        command = re.fullmatch(
            r"X(\d+)Y(\d+)G85(?:X(\d+))?(?:Y(\d+))?", line
        )
        if command:
            if active_tool not in tools:
                raise ValueError(f"slot command has no defined tool: {line}")
            start_x = excellon_coord(command.group(1))
            start_y = excellon_coord(command.group(2))
            end_x = excellon_coord(command.group(3)) if command.group(3) else start_x
            end_y = excellon_coord(command.group(4)) if command.group(4) else start_y
            slots.append((start_x, start_y, end_x, end_y, tools[active_tool]))

    if len(slots) != 2:
        raise ValueError(f"plated slot count changed: {len(slots)} != 2")

    actual_centers = []
    for start_x, start_y, end_x, end_y, tool_diameter in slots:
        route_length = ((end_x - start_x) ** 2 + (end_y - start_y) ** 2) ** 0.5
        overall_length = route_length + tool_diameter
        if abs(tool_diameter - 0.60) > 0.0001:
            raise ValueError(f"slot tool diameter changed: {tool_diameter} != 0.60")
        if abs(start_x - end_x) > 0.0001:
            raise ValueError("X1 slot orientation changed from vertical")
        if abs(route_length - 0.70) > 0.0001:
            raise ValueError(f"slot route length changed: {route_length} != 0.70")
        if abs(overall_length - 1.30) > 0.0001:
            raise ValueError(f"slot overall length changed: {overall_length} != 1.30")
        actual_centers.append(
            (round((start_x + end_x) / 2, 4), round((start_y + end_y) / 2, 4))
        )
    if actual_centers != EXPECTED_SLOT_CENTERS:
        raise ValueError(
            f"slot centers changed: {actual_centers} != {EXPECTED_SLOT_CENTERS}"
        )


def validate_outline():
    with open(output_path(gerber_filename("GM")), encoding="ascii") as handle:
        text = handle.read()
    if "%MOMM*%" not in text or "%FSLAX44Y44*%" not in text:
        raise ValueError("GM is not metric 4.4 RS-274X")
    x = y = 0
    points = []
    for x_text, y_text in re.findall(r"(?:X(-?\d+))?(?:Y(-?\d+))?D0[12]\*", text):
        if x_text:
            x = int(x_text)
        if y_text:
            y = int(y_text)
        points.append((x / 10000, y / 10000))
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    box = (min(xs), min(ys), max(xs), max(ys))
    if box != OUTLINE:
        raise ValueError(f"board outline changed: {box} != {OUTLINE}")


def validate_note(note):
    with open(note, encoding="ascii") as handle:
        text = handle.read()
    recorded = re.search(r"PCB SHA-256: ([0-9A-F]{64})", text)
    if not recorded:
        raise ValueError("fab note does not record the PCB SHA-256")
    if recorded.group(1) != EXPECTED_PCB_SHA256:
        raise ValueError(
            f"fab note records {recorded.group(1)}, board is {EXPECTED_PCB_SHA256}"
        )
    if f"Source: {BASE}.PcbDoc (MD5 {EXPECTED_PCB_MD5})" not in text:
        raise ValueError("fab note does not record the board MD5")
    if f"Revision: {RELEASE_NAME} " not in text:
        raise ValueError("fab note does not name the revision")
    if f"Release date: {RELEASE_DATE}" not in text:
        raise ValueError("fab note does not carry the release date")
    if names_order(text):
        raise ValueError("fab note names an order number")
    # the note's drill table, plug request and slot centres must match the files
    stated = {
        "TXT": r"Top -> Bottom signal through vias:\s+(\d+)\s+\(RoundHoles\.TXT, T02\)",
        "TX6": r"Top -> L2 microvias:\s+(\d+)\s+\(RoundHoles\.TX6\)",
        "TX7": r"L2 -> L3 microvias:\s+(\d+)\s+\(RoundHoles\.TX7\)",
        "TX3": r"L3 -> L4 buried vias:\s+(\d+)\s+\(RoundHoles\.TX3\)",
        "TX9": r"L4 -> L5 microvias:\s+(\d+)\s+\(RoundHoles\.TX9\)",
        "TX10": r"L5 -> Bottom microvias:\s+(\d+)\s+\(RoundHoles\.TX10\)",
    }
    for extension, pattern in stated.items():
        found = re.search(pattern, text)
        (expected,) = [
            count
            for tool, count in EXPECTED_ROUND_DRILLS[extension].items()
            if extension != "TXT" or tool == "02"
        ]
        if not found or int(found.group(1)) != expected:
            raise ValueError(f"fab note's {extension} count is not {expected}")
    total = re.search(r"Total laser-microvia records:\s+([\d,]+)", text)
    if not total or int(total.group(1).replace(",", "")) != EXPECTED_MICROVIA_TOTAL:
        raise ValueError(f"fab note's microvia total is not {EXPECTED_MICROVIA_TOTAL}")
    plug = re.search(r"PLEASE PLUG ALL (\d+) THROUGH VIAS", text)
    if not plug or int(plug.group(1)) != EXPECTED_ROUND_DRILLS["TXT"]["02"]:
        raise ValueError("fab note asks to plug a different number of through vias")
    for x, y in EXPECTED_SLOT_CENTERS:
        if f"({x:.4f}, {y:.4f}) mm" not in text:
            raise ValueError(f"fab note does not state the slot centre ({x}, {y})")


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--note",
        default=DEFAULT_NOTE,
        help="fabricator-specific note included in the archive",
    )
    parser.add_argument(
        "--archive",
        default=DEFAULT_ARCHIVE,
        help="output ZIP path",
    )
    parser.add_argument(
        "--pass-label",
        default="NO_PMOD_REV_4_PCBWAY_FABRICATION_RELEASE",
        help="label printed after successful validation",
    )
    return parser.parse_args()


def validate_sources(note):
    actual_hash = sha256(PCB)
    if actual_hash != EXPECTED_PCB_SHA256:
        raise ValueError(
            f"no-PMOD PCB hash changed: {actual_hash} != {EXPECTED_PCB_SHA256}"
        )

    filenames = (
        [gerber_filename(extension) for extension in GERBER_EXTENSIONS]
        + [
            round_drill_filename(extension)
            for extension in ROUND_DRILL_EXTENSIONS
        ]
        + [SLOT_DRILL_FILENAME, f"{BASE}.LDP", f"{BASE}.DRR"]
    )
    sources = [output_path(filename) for filename in filenames] + [note]
    if any(names_order(os.path.basename(path)) for path in sources):
        raise ValueError("an order file must never be packaged")
    missing = [path for path in sources if not os.path.isfile(path)]
    if missing:
        raise FileNotFoundError("missing release inputs: " + ", ".join(missing))
    empty = [path for path in sources if os.path.getsize(path) == 0]
    if empty:
        raise ValueError("empty release inputs: " + ", ".join(empty))

    pcb_mtime = os.path.getmtime(PCB)
    stale = [
        path
        for path in sources[:-1]
        if os.path.getmtime(path) < pcb_mtime
    ]
    if stale:
        raise ValueError(
            "fabrication outputs predate the PCB: " + ", ".join(stale)
        )

    validate_outline()
    validate_round_drills()
    validate_drr()
    validate_slots(output_path(SLOT_DRILL_FILENAME))

    with open(output_path(f"{BASE}.LDP"), encoding="ascii") as handle:
        layer_map = handle.read().lower()
    for filename, expected_layers in EXPECTED_LAYER_MAP.items():
        pattern = (
            rf"drillfile={re.escape(filename.lower())}"
            rf"\|drilllayers={re.escape(expected_layers)}(?:\r?\n|$)"
        )
        if re.search(pattern, layer_map) is None:
            raise ValueError(
                f"{filename} is missing the expected LDP map {expected_layers}"
            )
    if layer_map.count("drillfile=") != len(EXPECTED_LAYER_MAP):
        raise ValueError("LDP lists an unexpected drill file")
    validate_note(note)
    return sources


def build_archive(sources, archive_path):
    os.makedirs(os.path.dirname(archive_path), exist_ok=True)
    with zipfile.ZipFile(
        archive_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
    ) as archive:
        for source in sources:
            archive.write(source, arcname=os.path.basename(source))


def validate_archive(sources, archive_path):
    expected_names = [os.path.basename(path) for path in sources]
    with zipfile.ZipFile(archive_path) as archive:
        if archive.testzip() is not None:
            raise ValueError("fabrication archive contains a corrupt entry")
        if archive.namelist() != expected_names:
            raise ValueError(
                f"archive entries changed: {archive.namelist()} != {expected_names}"
            )
        if len(archive.infolist()) != EXPECTED_ENTRIES:
            raise ValueError(
                f"archive has {len(archive.infolist())} entries, expected {EXPECTED_ENTRIES}"
            )
        for source in sources:
            archived = archive.read(os.path.basename(source))
            if names_order(archived):
                raise ValueError(f"archive entry names an order number: {os.path.basename(source)}")
            with open(source, "rb") as handle:
                if archived != handle.read():
                    raise ValueError(
                        f"archive entry differs from source: {os.path.basename(source)}"
                    )


def main():
    args = parse_args()
    # release gate (2026-11-19): no component body may sit on another part or its pads; the DRC does not check this
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import release_body_gate
    try:
        release_body_gate.gate(PCB)
    except RuntimeError as exc:
        raise ValueError(str(exc)) from None
    # release gate (2026-12-03, Fab B port): connector mating direction and card/plug envelope (tools/mating_gate.py);
    # the DM3D-SF X3 with its card mouth facing into the board is what it was added for (Fab B docs/x3_3m.md)
    import mating_gate
    try:
        mating_gate.gate(PCB)
    except RuntimeError as exc:
        raise ValueError(str(exc)) from None
    note = os.path.abspath(args.note)
    archive_path = os.path.abspath(args.archive)
    sources = validate_sources(note)
    build_archive(sources, archive_path)
    validate_archive(sources, archive_path)
    print(f"{args.pass_label} PASS")
    print(f"{len(sources)} flat entries")
    print(
        f"{os.path.basename(archive_path)} | {os.path.getsize(archive_path)} bytes | "
        f"SHA256 {sha256(archive_path)}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
