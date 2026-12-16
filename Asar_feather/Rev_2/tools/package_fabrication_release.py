# -*- coding: utf-8 -*-
"""Write the notes and via-in-pad CSV, then build and validate the PROVISIONAL
Asar A7 Feather PCBWay fabrication ZIP.

    python tools/package_fabrication_release.py

Adapted from Zulu_A7_Fab_B/tools/package_fabrication_release.py.  The expected
drill counts below are the Rev 2 Altium export of 2026-12-11 14:53:01
(asar_feather.DRR / .LDP: series R R119-R134, NPTH clearance, 1080 outer prepreg,
Level 1 mounting-hole keepout, X3 turned to face the right board edge, U2's
exposed pad on GND with nine Top-L2 lasers; the 2026-12-06 export was 21:23:54,
the 2026-12-02 one 15:01:49);
every other figure in the notes is measured from the
PcbDoc, the drill files and the mask Gerbers by tools/fab_facts.py (and, for the
non-plated hole pad gap, the offset-drill census and the edge distances of the
PANEL note, by this script; X3's card-mouth distance by tools/mating_gate.py) at
run time,
except the release-history sentences (the "replaces" paragraph with its "was"
figures and Q8's "earlier releases" figure), which describe the pinned board and
are updated by hand. 2026-12-06 review (Rev 1's finding, ported): the 2026-12-02
figures among them (change entry (5)'s "was" values and the fixed text of entry
(4)) are pinned in WAS_2026_12_02 and re-read from the superseded board and
fab_facts.json in backups/ by check_was_2026_12_02() before anything is written.
2026-12-07 verify (as Rev 1): the offset-drill census is pinned in
OFFSET_PAIRS_2026_12_06, and change entry (5) counts the new offset sites from
NEW_OFFSET_SITES instead of typing "One".
2026-12-11 tape-out fixes (docs/tapeout_fixes_2026-12-11.md): change entry (6)
(U2-EP on GND with nine 0.15/0.30 Top-L2 lasers, the REV2 silkscreen mark, the
Q2 dielectric cap and the PANEL rewrite). Entry (5) now prints its 2026-12-06
figures from WAS_2026_12_06 (it printed the live counts while it was the newest
entry); check_was_2026_12_06() re-reads them from the superseded board and
fab_facts.json in backups/. The packaged file names carry "Rev2".
2026-12-16 blue DONE LED (docs/ld5_blue.md): change entry (7). Only text parameters
of the PcbDoc changed (LD5, R135, R4), so the CAM files are those of the
2026-12-11 board: parameters_only_base() proves, stream by stream, that the
PcbDoc is that board apart from those strings and the CAM freshness check then
uses that board's save time; the DRC report is of the edited file (2026-12-16); cam_identical_to_2026_12_11() proves that every
packaged CAM file is byte-identical to the 2026-12-11 package.
The script never regenerates CAM outputs and never touches Altium; it fails if
any input is missing, empty, older than the PcbDoc (see above), or does not match.

MATING GATE (2026-12-06, ported from Zulu_A7_Fab_B 2026-12-03): main() runs
tools/mating_gate.py right after the body gate; a connector whose mating face is
not at a board edge pointing out of the board (the 2026-12-02 board's X3 card
mouth faced west, into the board), or whose card/plug envelope overlaps another
part, stops the package before anything is written (docs/x3_rotation.md).

The release is PROVISIONAL until PCBWay confirms the numbered items on this
data (docs/pcbway_vip_enquiry.md; they answered the enquiry on 2026-11-16 and
the follow-up on 2026-11-30, docs/npth_fix.md and docs/outer_prepreg.md).
"""

import argparse
import csv
import datetime
import hashlib
import io
import json
import math
import os
import re
import sys
import tempfile
import zipfile
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fab_facts  # noqa: E402

ROOT = os.path.dirname(HERE)
PROJECT = os.path.join(ROOT, "Asar_feather.PrjPcb")
OUTPUTS = os.path.join(PROJECT, "Project Outputs for asar_feather")
FABRICATION = os.path.join(ROOT, "fabrication")
PCB = os.path.join(PROJECT, "asar_feather.PcbDoc")
DRC = os.path.join(OUTPUTS, "Design Rule Check - asar_feather.drc")
# 2026-12-11: "Rev2" in every packaged name (was Asar_Feather_PCBWay_FAB_NOTES.txt, Asar_Feather_VIA_IN_PAD.csv and
# Asar_Feather_PCBWay_Fabrication_<date>_PROVISIONAL.zip, the names Rev 1's package also uses)
DEFAULT_NOTE = os.path.join(FABRICATION, "Asar_Feather_Rev2_PCBWay_FAB_NOTES.txt")
DEFAULT_CSV = os.path.join(FABRICATION, "Asar_Feather_Rev2_VIA_IN_PAD.csv")
# Rev 2 (2026-12-16): LD5 (DONE) orange -> blue, R135 1K -> 140R: text parameters and two hidden Comment strings of
# the 2026-12-11 board below (1eee72ef -> 9f45232b), written by tools/route/ld5_blue/ld5_blue.py (docs/ld5_blue.md);
# opened in Altium and batch DRC 0/0 at 06:51:02 (36 rules), not saved (docs/drc_ld5_blue.drc).
# Rev 2 (2026-12-11): the tape-out fixes (docs/tapeout_fixes_2026-12-11.md, tools/route/tapeout_fix/): C165's and
# U2's PcbDoc parameters patched (pcb_params.py, e9c20db0 -> ee7ee9ae, copper identical), then in Altium
# AsarTapeoutFix.pas (U2-EP on GND, nine 0.30/0.15 Top-L2 GND lasers in it at x 12.60/13.90/15.15, y 5.70/6.85/9.00,
# Top Overlay text REV2 0.8/0.15 mm) and AsarRev2Nudge.pas (REV2 0.10 mm north: the first DRC found its text box 0.221
# mm from U2's pin-1 arc), Repour All, RebuildConnections (0 left), DRC (9 hole-size hits on the unmarked lasers,
# nothing else), saved 14:49:46 (cfae1d5f), mark_microvias 9 of 1377 (440932fa), reopened, batch DRC 0/0 at 14:50:42
# (36 rules, Component Clearance), saved 2026-12-11 14:51:41 (see DRC_BEFORE_SAVE). Before it, the 2026-12-06 Rev 2
# release board below (MD5 e9c20db0).
# Rev 2 (2026-12-06): asar_feather.PcbDoc with X3 (Hirose DM3D-SF, Bottom) turned rot 90 -> 270 at (44.075, 11.455)
# so that its card opening faces the right board edge, and R80 0.10 mm south (docs/x3_rotation.md,
# tools/route/x3_rot/README.md), 1368 microvias marked and verified, batch DRC 0/0 at 21:05:26 (36 rules, Component
# Clearance) on the reopened board, then saved 2026-12-06 21:06:31 (see DRC_BEFORE_SAVE). Before it, the 2026-12-02
# Rev 2 release board:
# the Level 1 mounting-hole keepout (docs/mounting_holes.md,
# tools/route/mount_fix/README.md: 11 parts moved, R80/R82 to the Bottom, 82 tracks / 42 vias removed, 52 / 37 added),
# 1354 microvias marked and verified, batch DRC 0/0 at 14:58:22 (36 rules, Component Clearance) on the reopened board,
# then saved 2026-12-02 14:59:41 (SHA-256 78619B4F...5A92A79, MD5 d341acbe; DRC_BEFORE_SAVE was ("12/2/2026",
# "2:58:22 PM")). Before it, the 2026-12-01 Rev 2 release board:
# the 1080 outer prepreg and the USB pair at 0.10 mm
# (docs/outer_prepreg.md), saved 2026-12-01 17:23:25 (SHA-256 34BB7BCD...0BD774, MD5 9909beed), DRC 0/0 at 17:24:06
# (36 rules), 1357 microvias. Before it on
# Rev 2: the NPTH clearance fix (docs/npth_fix.md) saved 11:02:05, MD5 f1e83dd5; the SDRAM DQ series resistors
# R119-R134 (docs/dq_series_resistors.md) saved 2026-11-30 18:46:59, MD5 267a1388; both started from the 2026-11-28
# Rev 1 release board below (MD5 6169774b).
# Rev 1: asar_feather.PcbDoc with the Top silkscreen labels DONE (above LD5) and RXTX (west of LD6) at 0.8 / 0.15 mm
# (docs/led_labels.md; top silkscreen only, copper identical), saved 2026-11-28 09:10:42, DRC 0/0 at 09:10:57.
# Before it: the DONE LED LD5 + R135 and the UART activity LED LD6 + R136 (docs/led_port.md) and R4's
# SPEC/NOTE parameters corrected (G+H are the DONE pull-up, not spare; no geometry change; NOTE second pass after
# review wf_9127feb0-c1f), saved 2026-11-27 19:45:18, DRC 0/0 at 19:45:36 (first pass: 19:19:15, MD5 3dce1706).
# Before it: the same copper saved 15:50:28 (SHA-256 B897B49A...0790A5E3, MD5 d1127c45), 1369
# microvias verified. Before that: no through via in or
# near an SMD pad (docs/thru_via_noplug.md; plan final5c), saved 2026-11-23 21:32:21 (SHA-256 CD3E56C7...BCD983,
# MD5 2d0736f2), 1359 microvias verified. Before that: the six JTAG test pads in one 2x3 block
# (docs/jtag_block.md), saved 2026-11-21 16:21:41 (SHA-256 7EEBABAA...67080EF1, MD5 682cd9d3)
# after the clean DRC (the 15:54:49 save, MD5 7490c9ef, still held the first DRC's JP3/JP4 marker), 1174 microvias verified (pin-1 / LED-cathode silkscreen dots, U7's under its body, stale ratsnest line cleared
# (docs/pin1_silk_dots.md) 2026-11-21 08:38:08: SHA-256 C7A5AB32...B5CC698, MD5 9be75ad9; top-side dots only, 2026-11-20
# 21:15:10: SHA-256 64C179D1...7F40BDA0, MD5 35871b35; U2's pin-1 silk mark restored (docs/u2_pin1_mark.md) 2026-11-20 07:07:20: SHA-256
# 11C361CC...0E91E, MD5 c304041a; body-collision fixes, 3D bodies and Component Clearance rules (docs/body_fixes.md) 2026-11-19
# 21:51:49: SHA-256 EF32A488...E802BD, MD5 091a3b6e;
#  C11 move 2026-11-17 19:07:18: SHA-256 E356AB95...785BEB, MD5 c4bf0b71;
#  X1 micro-B conversion 2026-11-17 13:53:43: SHA-256 2B762CD8...76FB, MD5 295cdfc5;
#  X4 side-entry conversion 2026-11-16 15:31:03: SHA-256 2029B59E...6BA, MD5 5a39625c;
#  NPTH clearance fix 2026-11-16 09:32:36: SHA-256 0B547312...98D3, MD5 f8dba4ec;
#  2026-11-11 release: SHA-256 4A9A9714...BBA1D, MD5 d22906e1; 2026-11-11 15:16 save: MD5 e214e57b)
EXPECTED_PCB_SHA256 = "18615981925A35A16E6516B0CF73A31ECE624C17DF43FC245D3E705BD983DF65"   # 2026-12-11: DC8D43EE...DD14FEAD
EXPECTED_PCB_MD5 = "9f45232b1807c608c17f15b4a2eac0c8"   # 2026-12-11: 1eee72ef34d6ee3b6072f69336c3bd52
# 2026-12-16: the 2026-12-11 release board the CAM files were made from (the copy ld5_blue.py took
# before its edit, save time kept), and the only streams in which this board may differ from it.
PARAMS_BASE = os.path.join(ROOT, "backups", "asar_feather.PcbDoc.pre-ld5-blue")
PARAMS_BASE_MD5 = "1eee72ef34d6ee3b6072f69336c3bd52"
PARAMS_STREAMS = {"PrimitiveParameters/Data", "Texts6/Data", "WideStrings6/Data"}
PARAMS_COMMENTS = {"LD5": ("orange", "blue"), "R135": ("1K", "140")}   # the two hidden Comment strings
PARAMS_VALUES = {("LD5", "MANF#"), ("LD5", "NOTE"), ("LD5", "SPEC"), ("R135", "MANF#"), ("R135", "NOTE"), ("R4", "NOTE")}
REVISION = "Asar A7 Feather Rev 2"
RELEASE_DATE = "2026-12-16"   # 2026-12-11 before the blue DONE LED, 2026-12-06 before the tape-out fixes, 2026-12-02 before the X3 turn
# 2026-12-11: the release DRC ran on the board reopened after mark_microvias (440932fa) and before the final save, 58 s
# older than the PcbDoc (DRC report 14:50:43, PcbDoc 14:51:41); the reopened board is the mark_microvias output, which
# Altium only re-saved.
# 2026-12-06: ("12/6/2026", "9:05:26 PM"), 63 s before the save. As on 2026-12-02, the release DRC ran on the board reopened after mark_microvias and before Altium's
# final save (tools/route/x3_rot/README.md apply order: reopen, DRC, save), so its report is 63 s older than the
# PcbDoc (file times 21:05:27.999 / 21:06:31.060). Only this pinned run may predate the PcbDoc, by at most
# DRC_BEFORE_SAVE_S. The Altium History copy of the file it ran on (History ~(10), MD5 37df1494, the mark_microvias
# output) has the saved board's pads, tracks and vias (route_model + compare_saved MATCH: 880 / 4803 / 1790;
# docs/release_2026-12-06.md).
# 2026-12-02: ("12/2/2026", "2:58:22 PM"), 77 s before the save; History copy MD5 edbfb12e (docs/release_2026-12-02.md).
DRC_BEFORE_SAVE = ("12/11/2026", "2:50:42 PM")
DRC_BEFORE_SAVE_S = 180
DEFAULT_ARCHIVE = os.path.join(FABRICATION, "Asar_Feather_Rev2_PCBWay_Fabrication_%s_PROVISIONAL.zip" % RELEASE_DATE)
# order/quote numbers never go into a packaged file name or the note (public repo). The number itself stays out of
# this file: SHA-256 of each order number, matched against every token that looks like a PCBWay order number
# (W + 7 digits + 4-6 letters/digits), as in Zulu_A7_no_pmod/Rev_2/tools/package_fabrication_release.py.
ORDER_SHA256 = {"4b77802bdde723a747a12d3526f308f0a84011df15acdd400fb8eeb3018f1674"}
# Overlapping lookahead, and every 12-14 character prefix of each candidate is hashed, so the number is still found
# when letters or digits run straight into it (a greedy, non-overlapping findall missed those cases).
ORDER_TOKEN = re.compile(rb"(?=(W\d{7}[A-Z0-9]{4,6}))", re.I)
LOCAL_PATH = re.compile(rb"[A-Za-z]:[\\/]|[\\/]Users[\\/]")  # no packaged file may name a local path


def names_order(data):
    if isinstance(data, str):
        data = data.encode("latin-1", "replace")
    for m in ORDER_TOKEN.finditer(data):
        t = m.group(1).upper()
        if any(hashlib.sha256(t[:n]).hexdigest() in ORDER_SHA256 for n in range(12, len(t) + 1)):
            return True
    return False


BASE = "asar_feather"
OUTLINE = (0.0, 0.0, 50.80, 22.86)  # GM profile, mm
CORNER_R = 2.54
GERBER_EXTENSIONS = ["GTL", "G1", "G2", "G3", "G4", "GBL", "GTS", "GBS", "GTO", "GBO", "GTP", "GBP", "GM"]
# file suffix -> {tool: (diameter mm, hits)}, from the Rev 2 asar_feather.DRR 2026-12-11 14:53:01 (tape-out fixes:
# Top-L2 0.15 218 -> 227, the nine U2-EP lasers; every other drill file byte-identical to 2026-12-06, the LDP too).
# Before: Rev 2 asar_feather.DRR 2026-12-06 21:23:54 (X3 turned to face
# the right edge, docs/x3_rotation.md: through 109 -> 107, buried L3-L4 313 -> 315, Top-L2 0.15 216 -> 218, L2-L3
# 0.15 197 -> 199, L4-L5 0.15 239 -> 244, L5-Bot 0.15 287 -> 292; the 0.10 tools unchanged; non-plated and slot files
# byte-identical to 2026-12-02). Before: Rev 2 asar_feather.DRR 2026-12-02 15:01:49 (Level 1
# mounting-hole keepout: through 109 (seven moved), buried L3-L4 315 -> 313, Top-L2 177/221 -> 180/216, L2-L3
# 125/202 -> 128/197, L4-L5 63/240 -> 63/239, L5-Bot 45/284 -> 44/287; non-plated and slot files byte-identical).
# Before: Rev 2 asar_feather.DRR 2026-12-01 17:26:32 (series R +
# NPTH fix: through 110 -> 109, buried L3-L4 315, Top-L2 0.15 224 -> 221, L2-L3 0.15 205 -> 202, L4-L5 64/242 ->
# 63/240, L5-Bot 46/286 -> 45/284). Before: Rev 1 asar_feather.DRR 2026-11-27 15:52:40 (DONE / UART LED port,
# docs/led_port.md: through 109 -> 110, buried L3-L4 311 -> 315, Top-L2 0.15 219 -> 224, L2-L3 0.15 201 -> 205,
# L4-L5 0.15 241 -> 242). Before: asar_feather.DRR 2026-11-23 21:33:53 (no through via in a pad,
# docs/thru_via_noplug.md: through 153 -> 109, buried L3-L4 254 -> 311, Top-L2 173/210 -> 177/219, L2-L3 105/174 ->
# 125/201, L4-L5 47/199 -> 64/241, L5-Bot 23/243 -> 46/286). Before: asar_feather.DRR 2026-11-21 15:56:06 (JTAG 2x3
# block, docs/jtag_block.md: through 155 -> 153, buried L3-L4 252 -> 254, Top-L2 0.15 209 -> 210, L2-L3 0.15
# 173 -> 174, L4-L5 0.15 197 -> 199, L5-Bot 0.15 241 -> 243)
EXPECTED_DRILLS = {
    "RoundHoles-Plated.TXT": {"03": (0.20, 107), "05": (1.00, 28)},
    "RoundHoles-NonPlated.TXT": {"06": (2.50, 4)},
    "SlotHoles-Plated.TXT": {"04": (0.50, 2)},
    "RoundHoles-Plated.TX3": {"02": (0.15, 315)},
    "RoundHoles-Plated.TX6": {"01": (0.10, 180), "02": (0.15, 227)},
    "RoundHoles-Plated.TX7": {"01": (0.10, 128), "02": (0.15, 199)},
    "RoundHoles-Plated.TX9": {"01": (0.10, 63), "02": (0.15, 244)},
    "RoundHoles-Plated.TX10": {"01": (0.10, 44), "02": (0.15, 292)},
}
FILE_TYPE = {"RoundHoles-NonPlated.TXT": "NON_PLATED"}
MICROVIA_FILES = ("RoundHoles-Plated.TX6", "RoundHoles-Plated.TX7", "RoundHoles-Plated.TX9", "RoundHoles-Plated.TX10")
EXPECTED_MICROVIA_TOTAL = 1377  # Rev 2 tape-out fixes (2026-12-11); 1368 after the X3 turn (2026-12-06); 1354 on the 2026-12-02 Rev 2 board (mounting-hole keepout); 1357 on the 2026-12-01 Rev 2 board (series R); Rev 1: 1369, 1359 before the 2026-11-27 LED port, 1174 before the 2026-11-23 no-plug via plan, 1168 before the 2026-11-21 JTAG block, 1187 before the X1 micro-B conversion, 1176 before the X4 side-entry conversion
EXPECTED_LAYER_MAP = {
    "RoundHoles-Plated.TXT": "gtl,g1,g2,g3,g4,gbl",
    "SlotHoles-Plated.TXT": "gtl,g1,g2,g3,g4,gbl",
    "RoundHoles-NonPlated.TXT": "gtl,g1,g2,g3,g4,gbl",
    "RoundHoles-Plated.TX3": "g2,g3",
    "RoundHoles-Plated.TX6": "gtl,g1",
    "RoundHoles-Plated.TX7": "g1,g2",
    "RoundHoles-Plated.TX9": "g3,g4",
    "RoundHoles-Plated.TX10": "g4,gbl",
}
DRILL_ORDER = ["RoundHoles-Plated.TXT", "RoundHoles-NonPlated.TXT", "SlotHoles-Plated.TXT",
               "RoundHoles-Plated.TX3", "RoundHoles-Plated.TX6", "RoundHoles-Plated.TX7",
               "RoundHoles-Plated.TX9", "RoundHoles-Plated.TX10"]
EXPECTED_ENTRIES = 13 + 8 + 2 + 2  # Gerbers, drills, LDP + DRR, notes + CSV


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def md5(path):
    with open(path, "rb") as handle:
        return hashlib.md5(handle.read()).hexdigest()


def out(name):
    return os.path.join(OUTPUTS, name)


def drill_name(suffix):
    return "%s-%s" % (BASE, suffix)


# ---- validation of the CAM files ---------------------------------------------
def read_excellon(path, kind):
    with open(path, encoding="ascii") as handle:
        lines = [line.strip() for line in handle]
    for header in (";FILE_FORMAT=4:4", "METRIC,LZ", ";TYPE=" + kind):
        if header not in lines:
            raise ValueError("%s lacks header %s" % (os.path.basename(path), header))
    tools, hits = {}, {}
    tool = None
    x = y = None
    in_header = True
    for line in lines:
        if in_header:
            m = re.fullmatch(r"T(\d{2})F\d+S\d+C(\d+\.\d+)", line)
            if m:
                tools[m.group(1)] = float(m.group(2))
            elif line == "%":
                in_header = False
            continue
        m = re.fullmatch(r"T(\d{2})", line)
        if m:
            tool = m.group(1)
            if tool not in tools:
                raise ValueError("%s selects undefined tool T%s" % (os.path.basename(path), tool))
            hits.setdefault(tool, [])
            continue
        m = re.fullmatch(r"(?:X([-+]?\d+))?(?:Y([-+]?\d+))?(?:G85(?:X([-+]?\d+))?(?:Y([-+]?\d+))?)?", line)
        if m and (m.group(1) or m.group(2)):
            if tool is None:
                raise ValueError("%s has a hit before a tool" % os.path.basename(path))
            if m.group(1):
                x = fab_facts.coord(m.group(1))
            if m.group(2):
                y = fab_facts.coord(m.group(2))
            if x is None or y is None:
                raise ValueError("%s modal coordinate unset: %s" % (os.path.basename(path), line))
            if "G85" in line:
                hits[tool].append((x, y, fab_facts.coord(m.group(3)) if m.group(3) else x,
                                   fab_facts.coord(m.group(4)) if m.group(4) else y))
            else:
                hits[tool].append((x, y))
            continue
        if line in ("G90", "G05", "M30", "") or line.startswith(";"):
            continue
        raise ValueError("%s: unexpected line %r" % (os.path.basename(path), line))
    return tools, hits


def inside_outline(x, y):
    x0, y0, x1, y1 = OUTLINE
    if not (x0 < x < x1 and y0 < y < y1):
        return False
    cx = min(max(x, x0 + CORNER_R), x1 - CORNER_R)
    cy = min(max(y, y0 + CORNER_R), y1 - CORNER_R)
    return math.hypot(x - cx, y - cy) < CORNER_R


def validate_drills():
    found = {}
    for suffix, expected in EXPECTED_DRILLS.items():
        path = out(drill_name(suffix))
        tools, hits = read_excellon(path, FILE_TYPE.get(suffix, "PLATED"))
        actual = {t: (tools[t], len(h)) for t, h in hits.items()}
        if set(actual) != set(expected) or any(abs(actual[t][0] - expected[t][0]) > 0.0015 or actual[t][1] != expected[t][1] for t in expected):
            raise ValueError("%s changed: %s != %s" % (suffix, actual, expected))
        for t, pts in hits.items():
            for p in pts:
                for x, y in ((p[0], p[1]),) + (((p[2], p[3]),) if len(p) == 4 else ()):
                    if not inside_outline(x, y):
                        raise ValueError("%s T%s hit outside the rounded outline: %s" % (suffix, t, p))
        found[suffix] = (tools, hits)
    total = sum(len(h) for s in MICROVIA_FILES for h in found[s][1].values())
    if total != EXPECTED_MICROVIA_TOTAL:
        raise ValueError("microvia total %d != %d" % (total, EXPECTED_MICROVIA_TOTAL))
    # slots: X1 micro-B shell legs, horizontal, 0.50 tool (0.70 route + 0.50 tool = 1.20 mm slot)
    slots = found["SlotHoles-Plated.TXT"][1]["04"]
    for x1, y1, x2, y2 in slots:
        if abs(y1 - y2) > 1e-4:
            raise ValueError("slot is not horizontal")
        if round(abs(x2 - x1), 4) != 0.7:
            raise ValueError("slot route length changed: %s" % abs(x2 - x1))
    return found


def validate_drr(found):
    text = open(out(BASE + ".DRR"), encoding="ascii").read()
    sections = []
    for line in text.splitlines():
        if line.startswith(("Layer Pair :", "MicroVia :")):
            sections.append(dict(files=[], rows=[]))
            continue
        m = re.match(r"ASCII (?:Plated|Non-Plated) (?:RoundHoles|SlotHoles) File : (\S+)", line)
        if m:
            sections[-1]["files"].append(m.group(1))
            continue
        m = re.match(r"T(\d+)\s+(\d+(?:\.\d+)?)mm.*?\s(Round|Slot)\s+(\d+)\s+(PTH|NPTH)", line)
        if m:
            sections[-1]["rows"].append((m.group(1).zfill(2), float(m.group(2)), m.group(3), int(m.group(4)), m.group(5)))
    report = defaultdict(dict)
    for sec in sections:
        for tool, size, shape, count, plated in sec["rows"]:
            owners = []
            for name in sec["files"]:
                suffix = name[len(BASE) + 1:]
                tools = found[suffix][0]
                if tool in tools and abs(tools[tool] - size) < 0.0015:
                    owners.append(suffix)
            if len(owners) != 1:
                raise ValueError("DRR row T%s %.2f maps to %s" % (tool, size, owners))
            suffix = owners[0]
            if (plated == "NPTH") != (suffix in FILE_TYPE) or (shape == "Slot") != suffix.startswith("Slot"):
                raise ValueError("DRR row T%s type %s/%s does not fit %s" % (tool, shape, plated, suffix))
            report[suffix][tool] = (size, count)
    if dict(report) != EXPECTED_DRILLS:
        raise ValueError("DRR differs: %s != %s" % (dict(report), EXPECTED_DRILLS))
    m = re.search(r"MicroVia Totals\s+(\d+)", text)
    if not m or int(m.group(1)) != EXPECTED_MICROVIA_TOTAL:
        raise ValueError("DRR microvia total changed")


def validate_ldp():
    text = open(out(BASE + ".LDP"), encoding="ascii").read().lower()
    for suffix, layers in EXPECTED_LAYER_MAP.items():
        pattern = r"drillfile=%s\|drilllayers=%s(?:\r?\n|$)" % (re.escape(drill_name(suffix).lower()), re.escape(layers))
        if not re.search(pattern, text):
            raise ValueError("LDP lacks %s -> %s" % (suffix, layers))
    if text.count("drillfile=") != len(EXPECTED_LAYER_MAP):
        raise ValueError("LDP lists an unexpected drill file")


def read_outline():
    """Rounded rectangle from GM: (bbox, [(centre, radius)], line count)."""
    text = open(out(BASE + ".GM"), encoding="ascii").read()
    if "%MOMM*%" not in text or "%FSLAX44Y44*%" not in text:
        raise ValueError("GM is not metric 4.4")
    x = y = 0
    mode = "G01"
    pts, arcs, lines = [], [], 0
    for raw in text.splitlines():
        s = raw.strip()
        if s in ("G01*", "G02*", "G03*"):
            mode = s[:3]
            continue
        m = re.fullmatch(r"(?:X(-?\d+))?(?:Y(-?\d+))?(?:I(-?\d+)J(-?\d+))?D0([12])\*", s)
        if not m:
            continue
        nx = int(m.group(1)) if m.group(1) else x
        ny = int(m.group(2)) if m.group(2) else y
        if m.group(5) == "1":
            if mode == "G01":
                lines += 1
            else:
                cx, cy = x + int(m.group(3)), y + int(m.group(4))
                r0, r1 = math.hypot(x - cx, y - cy), math.hypot(nx - cx, ny - cy)
                if abs(r0 - r1) > 1:
                    raise ValueError("GM arc is not circular")
                arcs.append(((cx / 1e4, cy / 1e4), r0 / 1e4, mode))
        x, y = nx, ny
        pts.append((x / 1e4, y / 1e4))
    box = (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))
    return box, arcs, lines


def validate_outline():
    box, arcs, lines = read_outline()
    if box != OUTLINE:
        raise ValueError("outline changed: %s != %s" % (box, OUTLINE))
    want = sorted([(CORNER_R, CORNER_R), (CORNER_R, OUTLINE[3] - CORNER_R), (OUTLINE[2] - CORNER_R, CORNER_R),
                   (OUTLINE[2] - CORNER_R, OUTLINE[3] - CORNER_R)])
    got = sorted((round(c[0], 4), round(c[1], 4)) for c, r, m in arcs)
    if got != [(round(a, 4), round(b, 4)) for a, b in want] or any(abs(r - CORNER_R) > 1e-4 for c, r, m in arcs) or lines != 4:
        raise ValueError("outline corners changed: %s, %d lines" % (arcs, lines))
    return box, arcs, lines


def read_drc():
    text = open(DRC, encoding="latin-1").read()
    date = re.search(r"Date\s*:\s*(\S+)", text).group(1)
    time = re.search(r"Time\s*:\s*([\d:]+ [AP]M)", text).group(1)
    viol = int(re.search(r"Violations Detected : (\d+)", text).group(1))
    waived = int(re.search(r"Waived Violations : (\d+)", text).group(1))
    rules = len(re.findall(r"Processing Rule :", text))
    if not re.search(r"PCB File : .*asar_feather\.PcbDoc", text):
        raise ValueError("DRC report is not for asar_feather.PcbDoc")
    # 2026-11-19: the board carries 3D bodies; a release DRC must have run Component Clearance (ticked for batch)
    if not re.search(r"Processing Rule : Component Clearance Constraint .*\(All\),\(All\)", text):
        raise ValueError("DRC report did not run Component Clearance: tick it for batch DRC and re-run")
    html = re.sub(r"<[^>]+>", " ", open(DRC[:-4] + ".html", encoding="utf-8", errors="replace").read())
    warn = re.search(r"Warnings:\s*(\d+)", html)
    return dict(date=date, time=time, violations=viol, waived=waived, rules=rules, warnings=int(warn.group(1)) if warn else None)


# ---- notes ---------------------------------------------------------------------
def centred_where(F):
    """Which pads hold the centred vias, counted from the measured via-in-pad table (the phrase used to be fixed text,
    'U1 balls and one resistor pad', and went stale when R19-1 got a laser stack on 2026-11-19)."""
    c = [e for e in F["via_in_pad"] if e["position"] == "centred"]
    u1 = sum(1 for e in c if e["ref"] == "U1")
    rest = sorted("%s-%s" % (e["ref"], e["pad"]) for e in c if e["ref"] != "U1")
    return "%d U1 balls" % u1 + ("" if not rest else ", " + ", ".join(rest))


# ---- measured here (2026-12-02, mounting-hole keepout) ---------------------------
def npth_pad_gap(B, F):
    """(gap, 'ref-pad') of the pad copper nearest a non-plated hole wall, on any layer (fab_facts measures tracks
    and via lands only)."""
    holes = [(n["x"], n["y"], n["hole"] / 2, (n["ref"], n["pad"])) for n in F["npth"]]
    best = (9.0, None)
    for p in B["pads"]:
        if any((p["ref"], p["pad"]) == h[3] for h in holes):
            continue
        layers = ("Top", "Bottom", "Mid") if p["layer"] == "Multi" else (p["layer"],)
        for lay in layers:
            q = fab_facts.pad_view(p, lay)
            if q["sx"] <= 0 or q["sy"] <= 0:
                continue
            for hx, hy, r, _ in holes:
                d = fab_facts.pad_point_dist(q, hx, hy) - r
                if d < best[0]:
                    best = (d, "%s-%s" % (p["ref"], p["pad"]))
    if best[1] is None:
        raise ValueError("no pad found for the non-plated hole clearance")
    return best


def offset_drill_pairs(B, limit=0.24):
    """Via drills whose spans share no copper layer (different laminations) and whose hole edges come closer than
    `limit` in plan view; Q5's hole-to-hole figure covers only holes that meet on a common layer. Coincident XY pairs
    are the stacks of Q3 and are not counted. [(gap, via a, via b)]"""
    S = fab_facts.STACK
    V = [dict(v, lo=S.index(v["span"][0]), hi=S.index(v["span"][1])) for v in B["vias"]]
    cells = defaultdict(list)
    for i, v in enumerate(V):
        cells[(int(v["x"]), int(v["y"]))].append(i)
    out = []
    for i, a in enumerate(V):
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for j in cells.get((int(a["x"]) + dx, int(a["y"]) + dy), ()):
                    if j <= i:
                        continue
                    b = V[j]
                    if not (a["hi"] < b["lo"] or b["hi"] < a["lo"]):
                        continue
                    cd = math.hypot(a["x"] - b["x"], a["y"] - b["y"])
                    if cd < 1e-4:
                        continue
                    g = cd - a["hole"] / 2 - b["hole"] / 2
                    if g < limit:
                        out.append((g, a, b))
    return sorted(out, key=lambda t: t[0])


def site_text(B, x, y):
    """'NET span + span 0.15' for the via column at (x, y)."""
    col = [v for v in B["vias"] if abs(v["x"] - x) < 0.002 and abs(v["y"] - y) < 0.002]
    if not col:
        raise ValueError("no via at (%.3f, %.3f)" % (x, y))
    nets = {v["net"] for v in col}
    if len(nets) != 1:
        raise ValueError("mixed-net via column at (%.3f, %.3f)" % (x, y))
    col = sorted(col, key=lambda v: fab_facts.STACK.index(v["span"][0]))
    holes = {round(v["hole"], 2) for v in col}
    name = lambda v: fab_facts.SPAN_SHORT[v["span"]].replace("Bot", "Bottom")  # noqa: E731
    if len(holes) == 1:
        spans = " + ".join(name(v) for v in col) + " %.2f" % holes.pop()
    else:
        spans = " + ".join("%s %.2f" % (name(v), v["hole"]) for v in col)
    return "%s %s (%.3f, %.3f)" % (nets.pop(), spans, x, y)


# Offset drill site added by the 2026-12-06 X3 turn (census of offset_drill_pairs on the saved board against
# backups/asar_feather.PcbDoc.pre-x3-rot: 234 -> 238 via pairs under 0.24 mm, all four at one new XY pair, 46
# overlapping before and after): the SD-CLK L4-L5 + L5-Bot column of the new X3 fan-out beside the A5 Top-L2 + L2-L3
# stack, 0.151 mm.
# 2026-12-02 (mounting-hole keepout, tools/route/mount_fix/final_check/fc_Rev_2.json): EE-CS Top-L2 + L2-L3 beside
# PWR_CLPROG L4-L5 + L5-Bot (hole B), 0.075 mm, and R82-1's VCC3V3 L5-Bot laser beside the LED0_G Top-L2 + L2-L3
# stack, 0.080 mm: [((4.850, 15.950), (4.650, 15.950)), ((37.750, 3.950), (37.925, 4.100))]; both still on the board.
NEW_OFFSET_SITES = [((38.625, 8.225), (38.925, 8.250))]
# 2026-12-07 verify (as Rev 1): the census above is pinned, so a re-route that adds or removes an offset pair stops the
# package until NEW_OFFSET_SITES and Q3 are re-checked (re-measured 2026-12-07 with offset_drill_pairs() on e9c20db0:
# 238 pairs, 46 overlapping, 111 XY sites; on d341acbe: 234, 46, 110; the one new XY site is NEW_OFFSET_SITES, none
# gone). Change entry (5) counts len(NEW_OFFSET_SITES) instead of typing "One".
OFFSET_PAIRS_2026_12_06 = (238, 46)   # (pairs under 0.24 mm, overlapping); 2026-12-02: (234, 46)
# 2026-12-06 review (Rev 1's finding, ported the same night): the 2026-12-02 figures that change entry (5) gives as its
# "was" values, and that entry (4) carries as fixed text, were typed with nothing checking them. Both entries take them
# from here, and check_was_2026_12_02() re-reads them, before anything is written, from the superseded data in
# backups/ (git-ignored: checked when the files are there, and the run says which): the 2026-12-02 board itself (MD5
# pinned; via counts by span and its pads for the non-plated hole gap) and backups/fab_facts.json.pre-x3-rot (SHA-256
# pinned; fab_facts.py's output on that board: via-in-pad, four-drill sites, NPTH-to-track and via-land gaps).
WAS_2026_12_02 = {"laser_total": 1354, "through_total": 109, "buried_total": 313, "four_drill_sites": 59,
                  "via_in_pad": 507, "np_min": 1.266, "x3_vip": ("1", "2", "3", "4", "7"),
                  "u10_vip": ("1", "2", "3", "4", "5", "8"), "r80_laser": (40.85, 3.25)}
WAS_PCB = os.path.join(ROOT, "backups", "asar_feather.PcbDoc.pre-x3-rot")
WAS_PCB_MD5 = "d341acbe4150a2edb4f8f946449a4aa2"
WAS_FACTS = os.path.join(ROOT, "backups", "fab_facts.json.pre-x3-rot")
WAS_FACTS_SHA256 = "3B78590266FD10A8510069429CD05DB84A4B900B025836530A4F43C4FE77483B"


def edge_gap(B, ref, edge):
    """Pad copper of `ref` to a straight board edge (mm), and the y (or x) span of its pads, for the PANEL note.
    The parts measured here sit at 0/90/180/270 degrees."""
    best, along = 9.0, []
    for p in B["pads"]:
        if p["ref"] != ref:
            continue
        q = fab_facts.pad_view(p, p["layer"] if p["layer"] in ("Top", "Bottom") else "Top")
        if abs(p["rot"] % 90) > 1e-6:
            raise ValueError("%s-%s is not at a right angle" % (ref, p["pad"]))
        hx, hy = (q["sx"] / 2, q["sy"] / 2) if round(p["rot"]) % 180 == 0 else (q["sy"] / 2, q["sx"] / 2)
        best = min(best, {"left": p["x"] - hx, "right": OUTLINE[2] - p["x"] - hx,
                          "bottom": p["y"] - hy, "top": OUTLINE[3] - p["y"] - hy}[edge])
        along.append(p["y"] if edge in ("left", "right") else p["x"])
    if not along:
        raise ValueError("%s has no pads" % ref)
    return best, along


def pad_runs(pads):
    """'1-4 and 7' for ('1', '2', '3', '4', '7'): three or more consecutive numbers as a range (2026-12-06 review)."""
    n = sorted(int(p) for p in pads)
    parts, i = [], 0
    while i < len(n):
        j = i
        while j + 1 < len(n) and n[j + 1] == n[j] + 1:
            j += 1
        parts += ["%d-%d" % (n[i], n[j])] if j - i >= 2 else [str(v) for v in n[i:j + 1]]
        i = j + 1
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]


def check_was_2026_12_02():
    """2026-12-06 review: WAS_2026_12_02 against the superseded 2026-12-02 data in backups/ (see there)."""
    if not (os.path.isfile(WAS_PCB) and os.path.isfile(WAS_FACTS)):
        print("WARNING: backups/%s or backups/%s not found; the 2026-12-02 figures of change entries (4) and (5) "
              "not re-read" % (os.path.basename(WAS_PCB), os.path.basename(WAS_FACTS)))
        return
    if md5(WAS_PCB) != WAS_PCB_MD5 or sha256(WAS_FACTS) != WAS_FACTS_SHA256:
        raise ValueError("backups/ no longer holds the 2026-12-02 board %s and its fab_facts.json" % WAS_PCB_MD5[:8])
    W = json.load(open(WAS_FACTS))
    B = fab_facts.read_board(WAS_PCB)
    spans = Counter(v["span"] for v in B["vias"])
    lasers = sum(spans[s] for s in (fab_facts.T12, fab_facts.T23, fab_facts.T45, fab_facts.T56))
    if (lasers, spans[fab_facts.THRU], spans[fab_facts.T34]) != (W["laser_total"], W["through_total"],
                                                                  W["buried_total"]):
        raise ValueError("backups/%s does not describe board %s" % (os.path.basename(WAS_FACTS), WAS_PCB_MD5[:8]))
    vip = defaultdict(set)
    for e in W["via_in_pad"]:
        vip[e["ref"]].add((e["pad"], e["side"], e["span"]))
    msd = W["stacked"]["max_stack_depth_sites"]
    got = {"laser_total": lasers, "through_total": spans[fab_facts.THRU], "buried_total": spans[fab_facts.T34],
           "four_drill_sites": msd.get(4, msd.get("4")), "via_in_pad": W["via_in_pad_summary"]["entries"],
           "np_min": round(min(W["npth_to_track"]["gap"], W["npth_to_via_land"], npth_pad_gap(B, W)[0]), 3),
           "x3_vip": tuple(sorted((p for p, s, sp in vip["X3"] if (s, sp) == ("Bottom", "L5-Bot")), key=natural)),
           "u10_vip": tuple(sorted((p for p, s, sp in vip["U10"] if (s, sp) == ("Top", "Top-L2")), key=natural)),
           "r80_laser": tuple((e["via_x"], e["via_y"]) for e in W["via_in_pad"] if e["ref"] == "R80")[0]}
    if (got != WAS_2026_12_02 or len(vip["X3"]) != len(got["x3_vip"]) or len(vip["U10"]) != len(got["u10_vip"])
            or vip["C161"] or vip["R80"] != {("1", "Bottom", "L5-Bot")} or vip["R82"] != {("1", "Bottom", "L5-Bot")}):
        raise ValueError("WAS_2026_12_02 %s != the 2026-12-02 data %s" % (WAS_2026_12_02, got))
    print("WAS_2026_12_02 re-read from backups/ (board %s and its fab_facts.json): %s" % (WAS_PCB_MD5[:8], got))


# 2026-12-11 tape-out fixes: change entry (5) prints its 2026-12-06 figures from here (while it was the newest entry it
# printed the live counts, which now include (6)'s nine lasers), and entry (6) its "was" values. check_was_2026_12_06()
# re-reads them, before anything is written, from the superseded 2026-12-06 board and its fab_facts.json in backups/
# (git-ignored: checked when the files are there, and the run says which). The board backup is the 2026-12-06 release
# file itself (MD5 e9c20db0, copied before pcb_params.py patched C165's and U2's parameters); the fab_facts.json is
# that release's, as committed on master in 0947adc.
WAS_2026_12_06 = {"laser_total": 1368, "through_total": 107, "buried_total": 315, "four_drill_sites": 59,
                  "via_in_pad": 509, "lasers_015": 953, "x3_vip": ("1", "2", "3", "4", "5", "7", "8"),
                  "stack_sites": {"2": 395, "3": 98, "4": 59, "5": 5}, "u2_ep_vias": 0}
WAS06_PCB = os.path.join(ROOT, "backups", "asar_feather.PcbDoc.pre-tapeout-fix")
WAS06_PCB_MD5 = "e9c20db0f5a9b5d4a6c516d41db688b7"
WAS06_FACTS = os.path.join(ROOT, "backups", "fab_facts.json.pre-tapeout-fix")
WAS06_FACTS_SHA256 = "6A61D45B46316938225251D1A3148018299B6FBABED8DF5887B30DB5B9213CD8"


def stack_sites(msd):
    """Sites by number of stacked drills, two or more (fab_facts max_stack_depth_sites; str or int keys)."""
    return {str(k): v for k, v in sorted(msd.items(), key=lambda kv: int(kv[0])) if int(k) >= 2}


def check_was_2026_12_06():
    """2026-12-11: WAS_2026_12_06 against the superseded 2026-12-06 data in backups/ (see there)."""
    if not (os.path.isfile(WAS06_PCB) and os.path.isfile(WAS06_FACTS)):
        print("WARNING: backups/%s or backups/%s not found; the 2026-12-06 figures of change entries (5) and (6) "
              "not re-read" % (os.path.basename(WAS06_PCB), os.path.basename(WAS06_FACTS)))
        return
    if md5(WAS06_PCB) != WAS06_PCB_MD5 or sha256(WAS06_FACTS) != WAS06_FACTS_SHA256:
        raise ValueError("backups/ no longer holds the 2026-12-06 board %s and its fab_facts.json" % WAS06_PCB_MD5[:8])
    W = json.load(open(WAS06_FACTS))
    B = fab_facts.read_board(WAS06_PCB)
    spans = Counter(v["span"] for v in B["vias"])
    lasers = sum(spans[s] for s in (fab_facts.T12, fab_facts.T23, fab_facts.T45, fab_facts.T56))
    if (lasers, spans[fab_facts.THRU], spans[fab_facts.T34]) != (W["laser_total"], W["through_total"],
                                                                  W["buried_total"]):
        raise ValueError("backups/%s does not describe board %s" % (os.path.basename(WAS06_FACTS), WAS06_PCB_MD5[:8]))
    msd = W["stacked"]["max_stack_depth_sites"]
    got = {"laser_total": lasers, "through_total": spans[fab_facts.THRU], "buried_total": spans[fab_facts.T34],
           "four_drill_sites": msd.get(4, msd.get("4")), "via_in_pad": W["via_in_pad_summary"]["entries"],
           "lasers_015": W["lasers_015"],
           "x3_vip": tuple(sorted({e["pad"] for e in W["via_in_pad"] if (e["ref"], e["side"], e["span"])
                                   == ("X3", "Bottom", "L5-Bot")}, key=natural)),
           "stack_sites": stack_sites(msd),
           "u2_ep_vias": sum(1 for e in W["via_in_pad"] if (e["ref"], e["pad"]) == ("U2", "EP"))}
    if got != WAS_2026_12_06:
        raise ValueError("WAS_2026_12_06 %s != the 2026-12-06 data %s" % (WAS_2026_12_06, got))
    print("WAS_2026_12_06 re-read from backups/ (board %s and its fab_facts.json): %s" % (WAS06_PCB_MD5[:8], got))


# 2026-12-11: the "Against the 2026-12-06 package" paragraph, checked here against the superseded zip in backups/
# (released SHA-256 as docs/release_2026-12-06.md). A Gerber's image is its multiset of operations with each D-code
# replaced by its aperture definition (Altium renumbered the D-codes of all six copper layers in this export) and the
# per-export G04 lines dropped; drill files, LDP and DRR compare byte for byte (the LDP after packaged()'s path strip).
ZIP_2026_12_06 = os.path.join(ROOT, "backups", "Asar_Feather_PCBWay_Fabrication_2026-12-06_PROVISIONAL_tapeout-fix_superseded.zip")
ZIP_2026_12_06_SHA256 = "6AF9DC77D3B01D29B14705BDB62DF976271A7C6E5A171990E41230B39C405152"
CHANGED_SINCE_2026_12_06 = {"GTL", "G1", "GTO", "TX6", "DRR"}
# the REV2 text's bounding box on the board (Altium, after AsarRev2Nudge.pas): GTO's additions must lie inside it
REV2_BOX = (5.300, 12.100, 8.532, 13.200)


def gerber_image(data):
    """2026-12-11 review (finding F3): a Gerber's image as a multiset of primitives, keyed by polarity BLOCK (the
    n-th run of one LPD/LPC polarity: dark and clear layers stack in that order, so a land moved from after an LPC block
    to before it changes the key; fix check F1), independent of the order inside a block and of the D-code numbers.
    ('F', block, polarity, aperture, x, y) is a flash, ('D', block, polarity, aperture, mode, x0, y0, x1, y1, i, j) a
    draw, ('R', block, polarity, contour) one region contour (the ordered tuple of its segments). An aperture is its
    standard template and parameters, or for a macro its %AM body and parameters without the macro's name (Altium names
    macros after their D-code, ROUNDEDRECTD21; fix check F2); coordinates are in mm. Only the %FS, %MO, %AD, %AM and
    %LP commands Altium writes are accepted (every other % command, e.g. SR, AB, LM/LR/LS, IP, MI, SF, OF, IR, AS, is
    refused; fix check F3), and so is G74 or any word this parser does not know. (The first version dropped polarity,
    macro bodies, arc offsets and draw start points.)"""
    txt = data.decode("ascii")
    fs = re.search(r"%FSLAX(\d)(\d)Y(\d)(\d)\*%", txt)
    if not fs or "%MOMM*%" not in txt:
        raise ValueError("Gerber not in the expected LA mm format")
    xd, yd = 10 ** int(fs.group(2)), 10 ** int(fs.group(4))
    macros = {m.group(1): re.sub(r"\s+", "", m.group(2)) for m in re.finditer(r"%AM([^*%]+)\*(.*?)%", txt, re.S)}
    ad = {}
    for m in re.finditer(r"%ADD(\d+)([^,*%]+)(?:,([^*%]*))?\*%", txt):
        params = tuple(float(v) for v in (m.group(3) or "").split("X") if v)
        ad[int(m.group(1))] = ("AM", macros[m.group(2)], params) if m.group(2) in macros else (m.group(2), params)
    prims = Counter()
    pol, blk, ap, mode, region, last_d = "D", 0, None, "G01", False, None
    x = y = 0
    contour = []

    def close():
        if contour:
            prims[("R", blk, pol, tuple(contour))] += 1
            contour.clear()
    for tok in re.findall(r"%[^%]*%|[^%*]+\*", txt):
        if tok.startswith("%"):
            body = tok[1:-1].strip()
            if body in ("LPD*", "LPC*"):
                if body[2] != pol:
                    pol, blk = body[2], blk + 1
            elif not body.startswith(("FS", "MO", "AD", "AM")):
                raise ValueError("unsupported Gerber command %%%s" % body[:6])
            continue
        w = re.sub(r"\s+", "", tok[:-1])
        if not w or w.startswith("G04"):
            continue
        m = re.fullmatch(r"(?:G54)?D(\d+)", w)
        if m and int(m.group(1)) >= 10:
            if int(m.group(1)) not in ad:
                raise ValueError("undefined aperture D%s" % m.group(1))
            ap = ad[int(m.group(1))]
            continue
        if w in ("G36", "G37"):
            close()
            region = w == "G36"
            continue
        if w in ("G75", "M02", "G71", "G90"):
            continue
        m = re.fullmatch(r"(G0?[123])?(?:X(-?\d+))?(?:Y(-?\d+))?(?:I(-?\d+))?(?:J(-?\d+))?(D0?[123])?", w)
        if not m or not any(m.groups()):
            raise ValueError("unknown Gerber word %r" % w)
        if m.group(1):
            mode = "G0" + m.group(1)[-1]
        if not any(m.group(k) for k in (2, 3, 4, 5, 6)):
            continue   # a bare G01/G02/G03
        d = m.group(6)[-1] if m.group(6) else last_d
        if d is None:
            raise ValueError("coordinate without an operation: %r" % w)
        last_d = d
        nx = int(m.group(2)) / xd if m.group(2) else x
        ny = int(m.group(3)) / yd if m.group(3) else y
        i = int(m.group(4)) / xd if m.group(4) else 0.0
        j = int(m.group(5)) / yd if m.group(5) else 0.0
        if d == "1":
            seg = (mode, round(x, 4), round(y, 4), round(nx, 4), round(ny, 4)) + \
                  ((round(i, 4), round(j, 4)) if mode != "G01" else (None, None))
            if region:
                contour.append(seg)
            else:
                prims[("D", blk, pol, ap) + seg] += 1
        elif d == "2":
            if region:
                close()
        else:
            if region:
                raise ValueError("flash inside a region")
            prims[("F", blk, pol, ap, round(nx, 4), round(ny, 4))] += 1
        x, y = nx, ny
    close()
    return prims


def excellon_bytes(data, kind):
    """read_excellon() on bytes (via a temporary file): ({tool: diameter}, {tool: hits})."""
    with tempfile.NamedTemporaryFile("wb", suffix=".drl", delete=False) as handle:
        handle.write(data)
    try:
        return read_excellon(handle.name, kind)
    finally:
        os.remove(handle.name)


def changed_since_2026_12_06(packaged, ep_xy, rev2_box):
    """2026-12-11: the packaged files whose image differs from the 2026-12-06 package (None if that zip is not in
    backups/), and (review finding F3) the exact delta: GTL and G1 each gain only nine round 0.30 mm flashes at the
    U2-EP laser points (ep_xy), GTO only strokes inside REV2's text box (rev2_box: x0, y0, x1, y1), TX6 only nine
    0.15 mm hits at those points; nothing is removed anywhere, and every other Gerber has no delta at all."""
    if not os.path.isfile(ZIP_2026_12_06):
        print("WARNING: backups/%s not found; the files-changed paragraph not checked" % os.path.basename(ZIP_2026_12_06))
        return None
    if sha256(ZIP_2026_12_06) != ZIP_2026_12_06_SHA256:
        raise ValueError("backups/%s is not the released 2026-12-06 package" % os.path.basename(ZIP_2026_12_06))
    changed = set()
    with zipfile.ZipFile(ZIP_2026_12_06) as old:
        names = [n for n in old.namelist() if n.rsplit(".", 1)[-1] not in ("txt", "csv")]
        for name in names:
            ext = name.rsplit(".", 1)[-1]
            new = packaged(out(name))
            if ext in GERBER_EXTENSIONS:
                a, b = gerber_image(old.read(name)), gerber_image(new)
                added, removed = b - a, a - b
                if not (added or removed):
                    continue
                changed.add(ext.upper())
                if removed:
                    raise ValueError("%s lost %d primitives since 2026-12-06" % (name, sum(removed.values())))
                if ext in ("GTL", "G1"):
                    ok = (sum(added.values()) == len(ep_xy) and all(
                        k[0] == "F" and k[2] == "D" and k[3] == ("C", (0.3,)) and (round(k[4], 3), round(k[5], 3))
                        in ep_xy for k in added) and {(round(k[4], 3), round(k[5], 3)) for k in added} == set(ep_xy))
                elif ext == "GTO":
                    # fix check F4: dark 0.15 mm strokes only (the legend pen), straight, with their ink (centreline
                    # +/- half the pen) inside REV2's box
                    x0, y0, x1, y1 = rev2_box
                    ok = all(k[0] == "D" and k[2] == "D" and k[3] == ("C", (0.15,)) and k[4] == "G01" and
                             all(x0 - 0.005 <= px - 0.075 and px + 0.075 <= x1 + 0.005 and
                                 y0 - 0.005 <= py - 0.075 and py + 0.075 <= y1 + 0.005
                                 for px, py in ((k[5], k[6]), (k[7], k[8]))) for k in added)
                else:
                    ok = False
                if not ok:
                    raise ValueError("%s changed beyond the U2-EP lasers / REV2 since 2026-12-06: %d primitives added"
                                     % (name, sum(added.values())))
            elif old.read(name) != new:
                changed.add(ext.upper())
                if name.endswith("RoundHoles-Plated.TX6"):
                    (t0, h0), (t1, h1) = excellon_bytes(old.read(name), "PLATED"), excellon_bytes(new, "PLATED")
                    if t0 != t1:
                        raise ValueError("TX6 tools changed since 2026-12-06")
                    for t in t1:
                        add = Counter(h1.get(t, [])) - Counter(h0.get(t, []))
                        if Counter(h0.get(t, [])) - Counter(h1.get(t, [])):
                            raise ValueError("TX6 T%s lost hits since 2026-12-06" % t)
                        pts = {(round(px, 3), round(py, 3)) for px, py in add}
                        if add and (abs(t1[t] - 0.15) > 1e-6 or sum(add.values()) != len(ep_xy) or pts != set(ep_xy)):
                            raise ValueError("TX6 T%s gained other hits than the U2-EP lasers" % t)
                elif not name.endswith(".DRR"):
                    raise ValueError("%s differs from the 2026-12-06 package" % name)
    return changed


def parameters_only_base():
    """2026-12-16: the save time of the 2026-12-11 release board (PARAMS_BASE), after proving that the PcbDoc is that
    board except for text: every OLE stream byte-identical but PARAMS_STREAMS; in Texts6 every record's geometry the
    same and only the two Comments of PARAMS_COMMENTS re-worded, both hidden; in WideStrings6 the same two strings; in
    PrimitiveParameters the same records with only PARAMS_VALUES re-valued. Copper, masks, paste, silkscreen, drills,
    placement, nets and rules all live in the other streams, so that board's CAM files still apply."""
    import olefile
    if not os.path.isfile(PARAMS_BASE) or md5(PARAMS_BASE) != PARAMS_BASE_MD5:
        raise ValueError("backups/%s (the board the CAM files were made from) is missing or changed"
                         % os.path.basename(PARAMS_BASE))
    S = []
    for p in (PARAMS_BASE, PCB):
        f = olefile.OleFileIO(p)
        try:
            S.append({"/".join(n): f.openstream(n).read() for n in f.listdir()})
        finally:
            f.close()
    a, b = S
    if set(a) != set(b) or {k for k in a if a[k] != b[k]} != PARAMS_STREAMS:
        raise ValueError("the PcbDoc differs from the 2026-12-11 board in %s, not only in %s"
                         % (sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k)), sorted(PARAMS_STREAMS)))
    comps = [dict(x.split("=", 1) for x in r.strip("|").split("|") if "=" in x)
             for r in a["Components6/Data"].decode("latin-1").split("\0") if "PATTERN=" in r]

    def texts(d):
        out, i = [], 0
        while i < len(d):
            n = int.from_bytes(d[i + 1:i + 5], "little")
            j = i + 5 + n
            m = int.from_bytes(d[j:j + 4], "little")
            out.append((d[i:i + 1] + d[i + 5:j], d[j + 5:j + 4 + m].decode("latin-1")))
            i = j + 4 + m
        return out

    def wides(d):
        out, i = {}, 0
        while i < len(d):
            n = int.from_bytes(d[i + 4:i + 8], "little")
            out[int.from_bytes(d[i:i + 4], "little")] = d[i + 8:i + 8 + n].decode("utf-16-le").rstrip("\0")
            i += 8 + n
        return out

    def params(d):
        out, i, who = [], 0, None
        while i < len(d):
            n = int.from_bytes(d[i:i + 4], "little")
            r = d[i + 4:i + 4 + n].decode("latin-1")
            i += 4 + n
            if r.startswith("|PRIMITIVEID="):
                who = r
                out.append((r, None, None))
            else:
                name, value = re.match(r"\|NAME=([^|]*)\|VALUE=([^|]*)\|", r).groups()
                out.append((who, name, r.replace("|VALUE=%s|" % value, "|VALUE=|", 1), value))
        return out

    ta, tb, wa, wb = texts(a["Texts6/Data"]), texts(b["Texts6/Data"]), wides(a["WideStrings6/Data"]), wides(b["WideStrings6/Data"])
    if [g for g, _ in ta] != [g for g, _ in tb] or set(wa) != set(wb):
        raise ValueError("a text record moved or changed its style since 2026-12-11")
    got, idx = {}, set()
    for (g, x), (_, y) in zip(ta, tb):
        if x != y:
            c = comps[int.from_bytes(g[8:10], "little")]
            if g[41] != 1 or c.get("COMMENTON") != "FALSE":     # g[0] is the record type byte: the Comment flag is at 40 + 1
                raise ValueError("a visible text changed since 2026-12-11: %r -> %r" % (x, y))
            got[c["SOURCEDESIGNATOR"]] = (x, y)
            idx.add(int.from_bytes(g[116:120], "little"))
    if got != PARAMS_COMMENTS or {k: (wa[k], wb[k]) for k in wa if wa[k] != wb[k]} != \
            {k: v for k in idx for v in PARAMS_COMMENTS.values() if v[0] == wa[k]} or len(idx) != len(got):
        raise ValueError("Comment strings changed since 2026-12-11: %s" % got)
    pa, pb = params(a["PrimitiveParameters/Data"]), params(b["PrimitiveParameters/Data"])
    if [r[:3] for r in pa] != [r[:3] for r in pb]:
        raise ValueError("a parameter was added, removed or re-ordered since 2026-12-11")
    revalued = set()
    for x, y in zip(pa, pb):
        if x != y:
            revalued.add((comps[int(re.search(r"ID=Component#(\d+)\|", x[0]).group(1))]["SOURCEDESIGNATOR"], x[1]))
    if revalued != PARAMS_VALUES:
        raise ValueError("parameters re-valued since 2026-12-11: %s" % sorted(revalued))
    print("PcbDoc = the 2026-12-11 board %s except parameters %s and the hidden Comments %s (%d of %d streams identical)"
          % (PARAMS_BASE_MD5[:8], ", ".join("%s %s" % r for r in sorted(revalued)),
             ", ".join("%s %s -> %s" % (r, x, y) for r, (x, y) in sorted(got.items())), len(a) - len(PARAMS_STREAMS), len(a)))
    return os.path.getmtime(PARAMS_BASE)


# 2026-12-16: the superseded 2026-12-11 package (released SHA-256 as docs/tapeout_fixes_2026-12-11.md)
ZIP_2026_12_11 = os.path.join(ROOT, "backups",
                              "Asar_Feather_Rev2_PCBWay_Fabrication_2026-12-11_PROVISIONAL_ld5-blue_superseded.zip")
ZIP_2026_12_11_SHA256 = "10727E255473C098FD8A5A6A8EB5636F94D390ED19A7A15CFB924432F4535994"


def cam_identical_to_2026_12_11(packaged, sources, csv_path):
    """Every file of this package except the notes against the 2026-12-11 package, byte for byte."""
    if not os.path.isfile(ZIP_2026_12_11) or sha256(ZIP_2026_12_11) != ZIP_2026_12_11_SHA256:
        raise ValueError("backups/%s (the released 2026-12-11 package) is missing or changed" % os.path.basename(ZIP_2026_12_11))
    with zipfile.ZipFile(ZIP_2026_12_11) as old:
        names = {n for n in old.namelist() if not n.endswith("_FAB_NOTES.txt")}
        mine = {os.path.basename(p): p for p in sources + [csv_path]}
        if names != set(mine):
            raise ValueError("packaged files added or removed since 2026-12-11: %s" % sorted(names ^ set(mine)))
        diff = [n for n in sorted(names) if old.read(n) != packaged(mine[n])]
    if diff:
        raise ValueError("files differ from the 2026-12-11 package: %s" % diff)
    print("all %d CAM files and the via-in-pad table are byte-identical to the 2026-12-11 package" % (len(names) - 1))


def natural(s):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", str(s))]


def wrap(text, width=78, indent=""):
    words = text.split()
    lines, cur = [], indent
    for w in words:
        if len(cur) + len(w) + (0 if cur == indent else 1) > width:
            lines.append(cur)
            cur = indent + w
        else:
            cur = cur + ("" if cur == indent else " ") + w
    if cur.strip():
        lines.append(cur)
    return lines


def vtype(e):
    return "%s %.2f/%.2f" % (e["span"], e["hole"], e["land"])


def build_notes(F, drc, sha, pcb_md5, csv_name, mating):
    L = []
    P = L.append

    def para(text, indent=""):
        L.extend(wrap(text, indent=indent))

    vg = {(g["span"], g["hole"], g["land"]): g["count"] for g in F["via_geometry"]}
    st = F["stacked"]
    vs = F["via_in_pad_summary"]
    tv = F["through_vias_in_smd_pads"]
    tvc = F["through_vias_in_smd_pads_count"]
    off = F["u1_off_centre_overlaps"]
    combos = F["u1_centred_combos"]
    nets = F["u1_centred_combo_nets"]
    l10 = F["lasers_010"]
    sp = F["min_spacing_track_to_other_copper"]
    hh = F["min_hole_to_hole"]
    hw = F["hole_wall_to_other_net_track"]
    tent = F["tenting"]
    usb = F
    box, arcs, nlines = read_outline()
    dv = F["drill_vs_board"]
    thru_sites = sorted({(e["via_x"], e["via_y"]) for e in tv})
    n_thru_vip = len(thru_sites)
    l5_tracks = F.get("track_count_by_layer", {}).get("L5-VCC3V3", 0)
    thru_land_exposed = sum(tent[s]["exposed_by_span"].get("Top-Bot", {}).get("vias", 0) for s in ("Top", "Bottom"))
    lasers_np = F["lasers_in_non_u1_smd_pads"]
    u1_lasers = F["u1_centred_lasers"]
    pos_tv = tvc["by_position"]

    # 2026-12-02: measured here for the mounting-hole keepout entry, Q3, Q5 and PANEL
    B = fab_facts.read_board(PCB)
    if F["npth_to_track"]["where"] is None:
        raise ValueError("fab_facts found no track near the non-plated holes (start value %s)" % F["npth_to_track"]["gap"])
    np_pad, np_pad_ref = npth_pad_gap(B, F)
    np_min = min(F["npth_to_track"]["gap"], F["npth_to_via_land"], np_pad)
    if np_min < 0.25:
        raise ValueError("copper %.3f mm from a non-plated hole wall" % np_min)
    offs = offset_drill_pairs(B)
    # 2026-12-07 verify (as Rev 1): the pair census is pinned (OFFSET_PAIRS_2026_12_06), and entry (5) and Q3 name
    # NEW_OFFSET_SITES, each still found on the board
    census = (len(offs), sum(1 for g, _, _ in offs if g < 0))
    if census != OFFSET_PAIRS_2026_12_06:
        raise ValueError("offset drill census changed %s -> %s: re-measure the new and gone offset sites against "
                         "backups/asar_feather.PcbDoc.pre-x3-rot and update NEW_OFFSET_SITES, OFFSET_PAIRS_2026_12_06 "
                         "and Q3" % (OFFSET_PAIRS_2026_12_06, census))
    new_offs = []
    for (ax, ay), (bx, by) in NEW_OFFSET_SITES:
        gaps = [g for g, a, b in offs if {(round(a["x"], 3), round(a["y"], 3)), (round(b["x"], 3), round(b["y"], 3))}
                == {(ax, ay), (bx, by)}]
        if not gaps:
            raise ValueError("offset drill site (%.3f, %.3f) / (%.3f, %.3f) not found" % (ax, ay, bx, by))
        new_offs.append("%s beside %s, %.3f mm" % (site_text(B, ax, ay), site_text(B, bx, by), min(gaps)))
    # 2026-12-07 verify: entry (5)'s count of new offset sites is len(new_offs) (2026-12-06 text: typed "One new offset
    # drill site in different laminations (Q3).")
    n_new = len(new_offs)
    new_offs_words = ("No new offset drill site" if not n_new else "%s new offset drill site%s" % (
        ("One", "Two", "Three", "Four", "Five")[n_new - 1] if n_new <= 5 else "%d" % n_new, "" if n_new == 1 else "s"))
    msd = F["stacked"]["max_stack_depth_sites"]
    four_drill_sites = msd.get(4, msd.get("4"))   # int keys live, str keys in fab_facts.json
    if not four_drill_sites:
        raise ValueError("no four-drill stacked sites measured: %s" % msd)
    off_min = offs[0]
    if off_min[0] >= 0:
        raise ValueError("no offset drill pair overlaps in plan view any more: update Q3's wording")
    # the change entry's via-in-pad sentence (hand-written history) must still describe the board
    vip_by = defaultdict(set)
    for e in F["via_in_pad"]:
        vip_by[e["ref"]].add((e["pad"], e["side"], e["span"]))
    if ({p for p, _, _ in vip_by["U10"]} != set(WAS_2026_12_02["u10_vip"]) or vip_by["C161"]
            or vip_by["R80"] != {("1", "Bottom", "L5-Bot")} or vip_by["R82"] != {("1", "Bottom", "L5-Bot")}):
        raise ValueError("via-in-pad on U10/C161/R80/R82 changed; update change entry (4)")
    # 2026-12-06 X3 turn: change entry (5) types X3's in-pad laser set (2026-12-02: pads 1-4 and 7) and R80's 0.10 mm
    # move (2026-12-02 CPL Mid Y 3.90); entry (4) keeps its 2026-12-02 figures as fixed text, and its "now at least
    # 1.266 mm" must stay true.
    if vip_by["X3"] != {(p, "Bottom", "L5-Bot") for p in ("1", "2", "3", "4", "5", "7", "8")}:
        raise ValueError("via-in-pad on X3 changed: %s; update change entry (5)" % sorted(vip_by["X3"]))
    r80_y = [p["y"] for p in B["pads"] if p["ref"] == "R80"]
    r80_laser = [(e["via_x"], e["via_y"]) for e in F["via_in_pad"] if e["ref"] == "R80"]
    if (len(r80_y) != 2 or abs(sum(r80_y) / 2 - 3.80) > 5e-4
            # 2026-12-06 review (ported from Rev 1): and its laser 0.10 mm south of its 2026-12-02 laser
            # (WAS_2026_12_02, re-read from backups/)
            or len(r80_laser) != 1 or abs(r80_laser[0][0] - WAS_2026_12_02["r80_laser"][0])
            + abs(WAS_2026_12_02["r80_laser"][1] - 0.10 - r80_laser[0][1]) > 5e-4):
        raise ValueError("R80 is no longer 0.10 mm south of its 2026-12-02 place with its laser: %s, %s; update "
                         "change entry (5)" % (r80_y, r80_laser))
    if np_min < WAS_2026_12_02["np_min"] - 5e-4:
        raise ValueError("copper %.3f mm from a non-plated hole wall, below change entry (4)'s %.3f mm"
                         % (np_min, WAS_2026_12_02["np_min"]))
    # PANEL: the parts beside the left and right edges. 2026-12-06: the whole right short edge stays free of tabs
    # (owner decision 2026-12-04): X3's card opening and the side it faces come from the mating gate, the X3 contact
    # tails, X5 and C11 from their pads.
    import mating_gate
    try:
        x3_word, x3_gate = mating_gate.opening_edge(mating, "X3")
    except RuntimeError as exc:
        raise ValueError(str(exc)) from None
    if x3_gate["edge"] != "E" or x3_gate["edge_span"] != "short" or x3_gate["side"] != "Bottom":
        raise ValueError("X3 no longer opens toward the right short edge from the Bottom: rewrite entry (5) and PANEL")
    x3_mouth = -max(x3_gate["face_out"])
    x3_tails, x3_y = edge_gap(B, "X3", "right")
    x5, x5_y = edge_gap(B, "X5", "right")
    c11, c11_y = edge_gap(B, "C11", "right")
    c168, c168_y = edge_gap(B, "C168", "left")
    c161, c161_y = edge_gap(B, "C161", "left")
    if not (CORNER_R < min(c11_y + x3_y + x5_y) <= max(c11_y + x3_y + x5_y) < OUTLINE[3] - CORNER_R
            and 7.3 < min(c168_y + c161_y) <= max(c168_y + c161_y) < 20.3) or not 0 < x3_tails < x3_mouth:
        raise ValueError("C11 / X3 / X5 / C168 / C161 left the PANEL note's edge stretches")
    for ys in (c11_y, c168_y, c161_y):
        if max(ys) - min(ys) > 0.001:
            raise ValueError("C11 / C168 / C161 no longer perpendicular to the edge")
    # 2026-12-11 tape-out fixes, change entry (6): U2's exposed pad and its lasers, measured
    ep = [e for e in F["via_in_pad"] if (e["ref"], e["pad"]) == ("U2", "EP")]
    if (len(ep) != 9 or {(e["side"], e["span"], e["hole"], e["land"], e["pad_net"], e["via_net"], e["position"])
                         for e in ep} != {("Top", "Top-L2", 0.15, 0.3, "GND", "GND", "hole in pad")}):
        raise ValueError("U2-EP no longer carries nine 0.15/0.30 Top-L2 GND lasers: update change entry (6)")
    ep_xy = {(round(e["via_x"], 3), round(e["via_y"], 3)) for e in ep}
    # 2026-12-11 review (finding F4): to every other hole, via or pad (plated, non-plated, slot width), the new hole's
    # radius from its own record
    ep_r = ep[0]["hole"] / 2
    holes = [(v["x"], v["y"], v["hole"] / 2) for v in B["vias"]
             if (round(v["x"], 3), round(v["y"], 3)) not in ep_xy] + \
            [(p["x"], p["y"], p["hole"] / 2) for p in B["pads"] if p["hole"] > 0]
    ep_gap = min(math.hypot(hx - x, hy - y) - hr - ep_r for hx, hy, hr in holes for x, y in ep_xy)
    if ep_gap < 0.24:
        raise ValueError("a U2-EP laser is %.3f mm from another hole in plan view: re-check Q3 / Q5" % ep_gap)
    if (stack_sites(F["stacked"]["max_stack_depth_sites"]) != WAS_2026_12_06["stack_sites"]
            or F["laser_total"] - WAS_2026_12_06["laser_total"] != len(ep)
            or F["via_in_pad_summary"]["entries"] - WAS_2026_12_06["via_in_pad"] != len(ep)
            or (F["through_total"], F["buried_total"]) != (WAS_2026_12_06["through_total"],
                                                          WAS_2026_12_06["buried_total"])):
        raise ValueError("the board changed beyond the nine U2-EP lasers since 2026-12-06: update change entry (6)")
    if os.path.isfile(WAS06_PCB):   # fix check F6: verified here too (check_was_2026_12_06 may have skipped)
        if md5(WAS06_PCB) != WAS06_PCB_MD5:
            raise ValueError("backups/%s is not the 2026-12-06 board" % os.path.basename(WAS06_PCB))
        def site_key(pairs):
            return Counter(frozenset(((round(a["x"], 3), round(a["y"], 3), a["span"]),
                                      (round(b["x"], 3), round(b["y"], 3), b["span"]))) for _, a, b in pairs)
        if site_key(offset_drill_pairs(fab_facts.read_board(WAS06_PCB))) != site_key(offs):
            raise ValueError("the offset drill pairs changed since 2026-12-06: Q3 says this issue adds none")
    else:
        print("WARNING: backups/%s not found; Q3's 'this issue adds none' not checked" % os.path.basename(WAS06_PCB))
    import olefile
    with olefile.OleFileIO(PCB) as ole:
        if ole.openstream("Texts6/Data").read().count(b"REV2") != 1:
            raise ValueError("the REV2 silkscreen text is not on the board once: update change entry (6)")
    # PANEL (2026-12-11): the top-edge stretch kept free of tabs, measured, and the corner tab windows kept clear
    top_parts = {}
    for ref in ("C80", "X4", "L1", "R115"):
        g, xs = edge_gap(B, ref, "top")
        if not 6.0 < min(xs) <= max(xs) < 15.7 or g > 1.0:
            raise ValueError("%s left the PANEL note's top-edge stretch x 6.0-15.7 mm" % ref)
        top_parts[ref] = g
    c80_y = [p["y"] for p in B["pads"] if p["ref"] == "C80"]
    if len(c80_y) != 2 or abs(c80_y[0] - c80_y[1]) < 0.5:
        raise ValueError("C80 is no longer perpendicular to the top edge")
    windows = {"bottom": ((2.6, 5.2), (45.6, 48.2)), "top": ((2.6, 6.0), (45.6, 48.2)), "left": ((2.6, 5.2),)}
    for edge, spans_ in windows.items():
        for lo, hi in spans_:
            for p in B["pads"]:
                if p["ref"] == "X2" and not p["pad"]:
                    continue   # the 2.50 mm non-plated holes (their Gerber flash is the hole itself)
                q = fab_facts.pad_view(p, p["layer"] if p["layer"] in ("Top", "Bottom") else "Top")
                hx, hy = (q["sx"] / 2, q["sy"] / 2) if round(p["rot"]) % 180 == 0 else (q["sy"] / 2, q["sx"] / 2)
                a0, a1, d = ((p["x"] - hx, p["x"] + hx, p["y"] - hy) if edge == "bottom" else
                             (p["x"] - hx, p["x"] + hx, OUTLINE[3] - p["y"] - hy) if edge == "top" else
                             (p["y"] - hy, p["y"] + hy, p["x"] - hx))
                if a1 > lo and a0 < hi and d < 1.0:
                    raise ValueError("%s-%s is %.2f mm from the %s edge inside the tab window %.1f-%.1f mm"
                                     % (p["ref"], p["pad"], d, edge, lo, hi))
            # 2026-12-11 review (finding F4): via lands and free tracks on every layer as well (the board has no
            # copper arcs; the L2/L5 pours are regions and run to 0.25 mm of every edge, which PANEL states)
            if B["arcs"]:   # read_board keeps copper arcs only
                raise ValueError("copper arcs on the board: extend the tab-window check to them")
            items = [(v["x"] - v["size"] / 2, v["x"] + v["size"] / 2, v["y"] - v["size"] / 2, v["y"] + v["size"] / 2,
                      "via %s" % v["net"]) for v in B["vias"]] + \
                    [(min(t["x1"], t["x2"]) - t["width"] / 2, max(t["x1"], t["x2"]) + t["width"] / 2,
                      min(t["y1"], t["y2"]) - t["width"] / 2, max(t["y1"], t["y2"]) + t["width"] / 2,
                      "%s track %s" % (t["layer"], t["net"])) for t in B["tracks"] if t["poly"] == -1]
            for x0_, x1_, y0_, y1_, what in items:
                a0, a1, d = ((x0_, x1_, y0_) if edge == "bottom" else (x0_, x1_, OUTLINE[3] - y1_) if edge == "top"
                             else (y0_, y1_, x0_))
                if a1 > lo and a0 < hi and d < 1.0:
                    raise ValueError("%s is %.2f mm from the %s edge inside the tab window %.1f-%.1f mm"
                                     % (what, d, edge, lo, hi))

    P("ASAR A7 FEATHER REV 2 - PCBWAY FABRICATION NOTES - *** PROVISIONAL ***")   # 2026-12-11: REV 2 added
    P("Revision: %s  (silkscreen \"ASAR A7\" and \"REV2\")" % REVISION)
    P("Release date: %s" % RELEASE_DATE)
    P("PCB SHA-256: %s" % sha)
    P("Source: asar_feather.PcbDoc (MD5 %s)" % pcb_md5)
    P("")
    P("*** PROVISIONAL RELEASE - DO NOT START PRODUCTION ***")
    para("This data set is released for quotation and CAM/engineering review only. It "
         "depends on PCBWay's answers to our engineering enquiry about 0.10 mm laser "
         "via-in-pad on the 0.5 mm-pitch BGA lands, 3/3 mil, resin-plugged through vias "
         "in SMD pads" + ("" if n_thru_vip else " (none left now, see Q8)") + ", stacking and hole spacing. "
         "PCBWay answered it on 2026-11-16 and answered our follow-up on 2026-11-30; "
         "this data set applies those answers: the 0.8:1 laser depth : diameter rule "
         "(Q2), the buried 0.15 / 0.27 mm vias as drawn (Q4), hole pairs of 0.241-0.249 "
         "mm (Q5), the non-plated hole clearances (Q5) and your +/-0.035 mm mask "
         "registration (SOLDER MASK). Every "
         "assumption that enquiry asks about is restated in the next section with the "
         "counts of THIS board, for your confirmation on this data. The enquiry quoted counts of an older layout (before "
         "the LTC3556 power-block change); where they differ, the enquiry's figure is "
         "shown in brackets and the figure in these notes is the one that applies. "
         "Please answer each numbered item, or confirm it, before fabrication is "
         "released.")
    P("")
    para("This data set is Rev 2 of the board, re-issued on %s. It replaces the "
         "2026-12-11, 2026-12-06, 2026-12-02 and 2026-12-01 Rev 2 packages and the 2026-11-28 "
         "(Rev 1) Asar packages; do not mix files of different packages. The zip, "
         "these notes and the via-in-pad table of this package are named "
         "Asar_Feather_Rev2_...; Rev 1's files are not. Changes from 2026-11-28 "
         "((1) to (3) were in the 2026-12-01 issue, (4) in the 2026-12-02 issue, (5) "
         "in the 2026-12-06 issue, (6) in the 2026-12-11 issue, (7) is new):" % RELEASE_DATE)
    para("(1) Sixteen 22 ohm 0201 series resistors, R119-R134, on the SDRAM data "
         "lines beside U3 (top side), with new laser via-in-pad contacts on their "
         "lands, on U3 balls and on R35 and C143 (VIA-IN-PAD, Q9); U1 ball V2 lost its "
         "centred via and U3 balls A2, B1, C1, C8 and J7 their via-in-pad contacts (Q1, "
         "VIA-IN-PAD); two reduced solder-mask openings, "
         "R130 and R133 (SOLDER MASK); R83 moved to make room, and the U3 top "
         "silkscreen outline is trimmed around the new pads. Laser microvias 1369 -> 1357, through vias "
         "110 -> 109, buried L3-L4 vias 315 (count unchanged); still no through via "
         "in or on an SMD pad (Q8).", "  ")
    para("(2) Your non-plated hole limits of 2026-11-30: tracks, vias and pads at "
         "least 0.25 mm and the L2/L5 pours 0.40 mm from the four 2.5 mm holes "
         "(Q5); R80 and C168 moved 0.04 mm for it (both moved again in (4), R80 "
         "once more in (5)).", "  ")
    para("(3) The 1080 outer prepreg for your 0.8:1 laser rule (Q2, STACK) and the "
         "USB pair narrowed to 0.10 mm for it (CONTROLLED IMPEDANCE).", "  ")
    para("(4) A fastener keepout at the four 2.5 mm mounting holes: copper and parts "
         "moved out of a 2.5 mm radius around each hole centre on Top and Bottom, so "
         "that M2.5 heads, washers and spacers (5 mm across) seat on solder mask "
         # post-release fix 2026-12-02 (F1/T1 of the Rev 1 review, shared here): np_min covers tracks, vias and pads
         # only; the L2/L5 pours keep the 0.40 mm Clearance_Plane_NPTH pull-back of (2), asserted in the rule list.
         # The first 2026-12-02 notes said "Copper on every layer is now at least ..." and left the pours out.
         # 2026-12-06: the figures of (4) are its 2026-12-02 ones, fixed text (they were measured at run time on the
         # 2026-12-02 board: np_min 1.266, lasers 1354, through 109, buried 313, four-drill sites 59, via-in-pad 507);
         # (5) carries the live counts. np_min >= 1.266 and the U10/R80/R82/C161 sets are asserted above.
         # 2026-12-06 review (Rev 1's finding, ported): those 2026-12-02 figures come from WAS_2026_12_02 (re-read from
         # backups/ by check_was_2026_12_02); the "was" figures of (4) stay the pinned 2026-12-01 history.
         "with no copper or part under them. Tracks, vias and pads on every layer are now "
         "at least %.3f mm from a non-plated hole wall (was 0.271 mm); the L2/L5 pours "
         "stay 0.40 mm from it (Q5). Parts moved: LD3, LD4, LD5, R136, "
         "U10, U4 and C11 on Top, C168 and C161 on Bottom, and R80 and R82 from Top "
         "to Bottom (assembly CPL; the BOM is unchanged). Laser microvias 1357 -> %d, "
         "through vias %d (count unchanged, seven re-placed), buried L3-L4 vias 315 "
         "-> %d; sites with four stacked drills 61 -> %d (Q3); via-in-pad contacts "
         "508 -> %d: U10 now has lasers in pads %s (was 2-5 and 8), R80-1 "
         "and R82-1 now on the Bottom (L5-Bottom), none left in C161, and the LD3, "
         "LD4, LD5 and R136 lasers moved with their pads (VIA-IN-PAD). Two new offset drill sites in different "
         "laminations (Q3). Keep the left board edge free of tabs from y 7.3 mm to "
         "the corner (PANEL)."
         % (WAS_2026_12_02["np_min"], WAS_2026_12_02["laser_total"], WAS_2026_12_02["through_total"],
            WAS_2026_12_02["buried_total"], WAS_2026_12_02["four_drill_sites"], WAS_2026_12_02["via_in_pad"],
            pad_runs(WAS_2026_12_02["u10_vip"])), "  ")
    # 2026-12-06: the X3 turn (docs/x3_rotation.md). The 2026-12-02 figures ("was", "1354 ->", ...) are fixed text;
    # the opening edge and the mouth distance come from the mating gate, the rest is measured. 2026-12-06 review (Rev
    # 1's finding, ported): the 2026-12-02 figures come from WAS_2026_12_02 (re-read from backups/ by
    # check_was_2026_12_02).
    para("(5) The microSD socket X3 (Hirose DM3D-SF, bottom side) is turned so that "
         "its card opening faces the %s board edge; in the 2026-12-02 data it faced "
         "into the board. The card mouth is now %.2f mm and X3's contact tails %.2f mm "
         "inside that short edge: keep the whole edge free of tabs, rails and V-cuts "
         "(PANEL). R80 (bottom side) moved 0.10 mm south for it (assembly CPL; the BOM "
         "is unchanged). The SD lines and the copper around X3 are re-routed: laser "
         "microvias %d -> %d, through vias %d -> %d, buried L3-L4 vias %d -> %d; "
         "sites with four stacked drills %s (Q3); via-in-pad contacts %d -> %d: X3 "
         "now has L5-Bottom lasers in pads 1-5, 7 and 8 (was %s), and R80-1's "
         "laser moved with its pad (VIA-IN-PAD). %s in "
         "different laminations (Q3)."
         # 2026-12-11: the "now" figures of (5) are its 2026-12-06 ones (WAS_2026_12_06, re-read from backups/ by
         # check_was_2026_12_06); (6) carries the live counts. The 2026-12-06 text printed F's live values here.
         % (x3_word, x3_mouth, x3_tails, WAS_2026_12_02["laser_total"], WAS_2026_12_06["laser_total"],
            WAS_2026_12_02["through_total"], WAS_2026_12_06["through_total"], WAS_2026_12_02["buried_total"],
            WAS_2026_12_06["buried_total"],
            "%d, unchanged" % WAS_2026_12_06["four_drill_sites"]
            if WAS_2026_12_06["four_drill_sites"] == WAS_2026_12_02["four_drill_sites"] else
            "%d -> %d" % (WAS_2026_12_02["four_drill_sites"], WAS_2026_12_06["four_drill_sites"]),
            WAS_2026_12_02["via_in_pad"], WAS_2026_12_06["via_in_pad"], pad_runs(WAS_2026_12_02["x3_vip"]),
            new_offs_words),
         "  ")
    # 2026-12-11 tape-out fixes (docs/tapeout_fixes_2026-12-11.md): counts measured above against WAS_2026_12_06
    para("(6) The exposed pad of the USB bridge U2 (FT2232HQ, QFN-64, 4.20 mm square "
         "land on Top) is now on GND, as FTDI's datasheet requires, with %d new %.2f / "
         "%.2f mm Top-L2 laser vias in it to the L2 ground plane, copper-filled and "
         "capped flat like every via-in-pad (VIA-IN-PAD; they sit inside the pad's "
         "solder-mask opening). Every new hole is at least %.3f mm (edge to edge, plan "
         "view) from any other hole: no new stacked site and no new offset drill site "
         "(Q3). Laser microvias %d -> %d (0.15 mm: %d -> %d), via-in-pad contacts %d "
         "-> %d; through and buried vias unchanged. A top silkscreen revision mark "
         "\"REV2\" (0.8 mm) is added beside U2's pin-1 corner. Q2 now caps every "
         "pressed 1080 dielectric at 0.080 mm, and PANEL asks for a routed "
         "outline with corner tabs only (no V-cut)."
         % (len(ep), ep[0]["hole"], ep[0]["land"], ep_gap, WAS_2026_12_06["laser_total"], F["laser_total"],
            WAS_2026_12_06["lasers_015"], F["lasers_015"], WAS_2026_12_06["via_in_pad"],
            F["via_in_pad_summary"]["entries"]), "  ")
    # 2026-12-16 (docs/ld5_blue.md): checked by parameters_only_base() and cam_identical_to_2026_12_11() in main()
    para("(7) Assembly only: the DONE LED LD5 is now blue and its series resistor R135 "
         "140 ohm, on the same footprints (assembly BOM). In the PcbDoc only text "
         "belonging to LD5, R135 and R4 changed (part parameters and two hidden "
         "comments), which is why its SHA-256 and MD5 above are "
         "new. If you already have the 2026-12-11 package: no board data has changed "
         "since. Every Gerber, every drill file, the LDP, the DRR and the via-in-pad "
         "table are byte-identical to it; only these notes are new.", "  ")
    # 2026-12-06: checked file by file against the three earlier zips (docs/release_2026-12-06.md, "Checks run");
    # "do not change" is about the image: GTS, GTO, GBO, GTP and GM differ from 2026-12-02 only in Altium's per-export
    # G04 TF.SameCoordinates GUID line. 2026-12-02 text: "Against both earlier packages, copper on all six layers, both
    # solder masks, both paste layers, the top silkscreen and the plated drill files TXT, TX3, TX6, TX7, TX9 and TX10
    # change; the bottom silkscreen, the non-plated and slot drill files and the board outline do not."
    # 2026-12-11: checked by changed_since_2026_12_06() in main() (CHANGED_SINCE_2026_12_06). 2026-12-06 text:
    # "Against the 2026-12-02 package, copper on all six layers, the bottom solder mask, the bottom paste layer and the
    # plated drill files TXT, TX3, TX6, TX7, TX9 and TX10 change; the top solder mask, the top paste layer, both
    # silkscreens, the non-plated and slot drill files and the board outline do not. Against the 2026-12-01 and
    # 2026-11-28 packages the top solder mask, the top paste layer and the top silkscreen change as well; the bottom
    # silkscreen, the non-plated and slot drill files and the board outline do not."
    para("Against the 2026-12-06 package, only the Top copper (GTL) and the L2 "
         "copper (G1) change, each by the nine new via lands in U2's exposed pad, "
         "the top silkscreen (GTO) by REV2, the Top-L2 drill file (TX6) by the nine "
         "0.15 mm holes, and the drill report (DRR). Every other Gerber shows the "
         "same image (Altium renumbered the aperture codes in all six copper "
         "layers, and each export carries a new G04 identifier line); the other "
         "drill files and the LDP are byte-identical. Against the earlier packages "
         "the changes of their issues, listed above, apply as well.")
    P("")
    P("ASSUMPTIONS PENDING PCBWAY CONFIRMATION (one per enquiry question)")
    P("")
    P("Q1  Laser via-in-pad in the BGA lands (U1, XC7A35T CPG236, 0.5 mm pitch).")
    para("A 0.10 mm laser via in a 0.25 mm land (0.075 mm ring) sits at the centre "
         "of %d of the %d ball lands, copper-filled and capped flat, on Top and on the "
         "inner lands L2 to L5. The U1 lands cannot grow: above about 0.27 mm a 3 mil "
         "track no longer fits between two balls. Centred vias per ball:"
         % (F["u1_lands"]["count"] - combos.get("none", 0), F["u1_lands"]["count"]), "    ")
    label = {"Top-L2": "Top-L2 only", "Top-L2 + L2-L3": "Top-L2 + L2-L3 stacked",
             "Top-L2 + L2-L3 + L3-L4": "Top-L2 + L2-L3 on a buried L3-L4 (0.15/0.27)",
             "Top-L2 + L2-L3 + L3-L4 + L4-L5": "Top-L2 + L2-L3 + buried L3-L4 + L4-L5 column"}
    for k in ("Top-L2", "Top-L2 + L2-L3", "Top-L2 + L2-L3 + L3-L4", "Top-L2 + L2-L3 + L3-L4 + L4-L5"):
        n = nets.get(k, {})
        P("      %3d balls  %-46s (%s)" % (combos.get(k, 0), label[k], ", ".join("%s %d" % (a, b) for a, b in sorted(n.items()))))
    other = {k: v for k, v in combos.items() if k not in label and k != "none"}
    for k, v in sorted(other.items()):
        P("      %3d balls  %s" % (v, k))
    P("      %3d balls  no centred via" % combos.get("none", 0))
    para("Totals in the U1 lands: %d laser vias of 0.10/0.25 (Top-L2 %d, L2-L3 %d, "
         "L4-L5 %d) and %d buried vias under them [enquiry: 258 = 149/81/28, 54]; no "
         "0.15 laser and no through via is centred on a U1 land."
         % (F["u1_centred_lasers_total"], u1_lasers.get("Top-L2 0.10/0.25", 0), u1_lasers.get("L2-L3 0.10/0.25", 0),
            u1_lasers.get("L4-L5 0.10/0.25", 0), F["u1_centred_buried"]), "    ")
    para("Off-centre: on %d of the balls without a centred via, a via overlaps the "
         "land off-centre: %s [enquiry: 9 balls, 8 lasers + 1 through via]. They are "
         "listed in %s and must be filled and capped like the centred ones."
         % (off["balls"], ", ".join("%d x %s" % (c, k) for k, c in off["by_type"].items()), csv_name), "    ")
    for s in off["list"]:
        P("      " + s)
    P("")
    P("Q2  Laser hole size.")
    para("The 0.10 mm laser holes are to be lasered at 0.10 mm (not 0.127 mm): %d holes "
         "(TX6 %d, TX7 %d, TX9 %d, TX10 %d) [enquiry: 349]. PCBWay answered that a laser "
         "hole must keep a dielectric-depth : diameter ratio of 0.8:1 or less, so 0.10 mm "
         "through the earlier 0.1016 mm 3313 outer prepreg (1.02:1) is not feasible. This "
         "board therefore uses 1080 (about 0.071 mm) for the outer prepregs too (STACK "
         "below): every laser span is then nominally 0.071 / 0.10 = 0.71:1, and the 0.25 mm "
         "land keeps its 0.075 mm ring. Do not substitute 3313 on L1-L2 or L5-L6. "
         # 2026-12-11 tape-out fixes: the cap (readiness review: a resin-rich 1080 can press to about 0.09 mm)
         "Hold every pressed 1080 dielectric, L1-L2, L2-L3, L4-L5 and L5-L6, at "
         "0.080 mm or less (1080 at about 65 %% resin or less, or 106 on L1-L2 and "
         "L5-L6): all 415 0.10 mm lasers cross one of them, and at 0.080 mm a 0.10 mm "
         "laser is exactly at the 0.8:1 limit, so a resin-rich 1080 that presses "
         "thicker breaks it. Please state the pressed thickness of each prepreg in the "
         "stack-up file."
         % (l10["total"], vg.get(("Top-L2", 0.1, 0.25), 0), vg.get(("L2-L3", 0.1, 0.25), 0),
            vg.get(("L4-L5", 0.1, 0.25), 0), vg.get(("L5-Bot", 0.1, 0.25), 0)), "    ")
    para("%d of them are centred in U1 lands (Q1); the other %d are not on a ball "
         "(Top-L2 %d, L2-L3 %d, L4-L5 %d, L5-Bottom %d), %d of those inside the U1 land "
         "field, where a 0.30 mm land does not fit [enquiry: 91, 43 under the FPGA]. "
         "All other %d laser vias are 0.15/0.30 [enquiry: 764]."
         % (l10["centred_on_u1_ball"], l10["not_on_ball"], l10["not_on_ball_by_span"].get("Top-L2", 0),
            l10["not_on_ball_by_span"].get("L2-L3", 0), l10["not_on_ball_by_span"].get("L4-L5", 0),
            l10["not_on_ball_by_span"].get("L5-Bot", 0), l10["not_on_ball_under_u1"], F["lasers_015"]), "    ")
    P("")
    P("Q3  Stacking, with no mechanical L2-L5 drill.")
    para("All stacks are separate drills at one XY, on filled and capped vias, as "
         "drawn. There is no L2-L5 drill in the data; do not merge stacks into one. "
         "Counts of coincident sites:", "    ")
    P("      (a) Top-L2 on L2-L3 laser:                %4d  (0.10/0.10 %d, 0.15/0.15 %d)"
      % (st["top_l2_on_l2_l3"], st["top_l2_on_l2_l3_by_holes"].get("0.1/0.1", 0), st["top_l2_on_l2_l3_by_holes"].get("0.15/0.15", 0)))
    P("      (b) L2-L3 laser on a buried L3-L4 via:    %4d  (0.10 laser %d, 0.15 laser %d)"
      % (st["l2_l3_on_buried"], st["l2_l3_on_buried_by_laser_hole"].get("0.1", 0), st["l2_l3_on_buried_by_laser_hole"].get("0.15", 0)))
    P("          L4-L5 laser on a buried L3-L4 via:    %4d  (0.10 laser %d, 0.15 laser %d)"
      % (st["l4_l5_on_buried"], st["l4_l5_on_buried_by_laser_hole"].get("0.1", 0), st["l4_l5_on_buried_by_laser_hole"].get("0.15", 0)))
    P("      (c) L2-L3 + L3-L4 + L4-L5 coincident:     %4d  (with Top-L2 too: %d)"
      % (st["L2_L5_sites"], st["L2_L5_plus_top"] + st["L2_L5_full_top_bottom"]))
    P("      (d) full Top-to-Bottom column (5 drills): %4d  [enquiry: 4]; %d mix 0.10 and 0.15"
      % (st["L2_L5_full_top_bottom"], st["full_columns_mixed_laser_sizes"]))
    for c in F["full_columns"]:
        P("            (%.3f, %.3f) %-10s %s" % (c["x"], c["y"], c["net"],
                                              " ".join("%s %.2f" % (k, c["holes"][k]) for k in ("Top-L2", "L2-L3", "L3-L4", "L4-L5", "L5-Bot"))))
    P("          L4-L5 on L5-Bottom laser:             %4d  (0.10/0.10 %d, 0.15/0.15 %d)"
      % (st["l5_bot_on_l4_l5"], st["l4_l5_on_l5_bot_by_holes"].get("0.1/0.1", 0), st["l4_l5_on_l5_bot_by_holes"].get("0.15/0.15", 0)))
    para("Physical blind/buried XY sites: %d; none coincides with a through via. "
         "Sites by number of stacked drills: %s."
         % (st["hdi_sites"], ", ".join("%s: %d" % (k, v) for k, v in sorted(st["max_stack_depth_sites"].items()))), "    ")
    para("Offset drills in different laminations: drills whose spans share no copper "
         "layer (for example a Top-L2 / L2-L3 stack beside an L4-L5 / L5-Bottom stack, "
         "with the core between them) are not held to the 0.24 mm hole-to-hole rule "
         "of Q5 and never meet in the board. In plan view %d such pairs come closer "
         "than 0.24 mm edge to edge, %d of them overlapping (by up to %.3f mm: %s over "
         "%s). Added in the 2026-12-06 issue: %s; the 2026-12-11 issue and this one add none (changes (6), (7)). "
         "Please confirm that your CAM accepts these as "
         "drawn, as for the stacks above, or say what plan-view spacing you need."
         % (len(offs), sum(1 for g, _, _ in offs if g < 0), -off_min[0],
            site_text(B, off_min[1]["x"], off_min[1]["y"]), site_text(B, off_min[2]["x"], off_min[2]["y"]),
            "; ".join(new_offs) or "none"), "    ")   # 2026-12-07 verify: "none" if NEW_OFFSET_SITES is emptied
    # 2026-12-11 review (finding F1): Q3 printed the 2026-12-06 site as "New in this issue"; the "adds none" is checked
    # in build_notes (site_key, offset pairs as an (x, y, span) set) against the 2026-12-06 board.
    P("")
    P("Q4  Mechanical vias built as drawn, lands not enlarged.")
    para("Buried L3-L4: 0.15 mm drill in a 0.27 mm land, %d vias, plus %d in a 0.30 mm "
         "land (%s) = %d [enquiry: 230]. Through: 0.20 mm drill in a 0.35 mm land, %d "
         "vias [enquiry: 169]. %d buried vias sit under U1 balls. The clearance rule to "
         "these lands is 0.0762 mm and tracks run close to it, so the finished hole and "
         "the land cannot be enlarged. PCBWay accepted the buried 0.15 / 0.27 mm as "
         "drawn on 2026-11-30: keep the 0.15 mm finished hole and the 0.27 mm land (the "
         "drill-bit plating allowance is yours). Please confirm both via types on this "
         "data."
         % (vg.get(("L3-L4", 0.15, 0.27), 0), len(F["buried_non_027"]),
            ", ".join("%s (%.3f, %.3f)" % (b["net"], b["x"], b["y"]) for b in F["buried_non_027"]),
            F["buried_total"], F["through_total"], F["u1_centred_buried"]), "    ")
    P("")
    P("Q5  Hole spacing (measured on this board).")
    P("      Minimum hole edge to hole edge, holes meeting on a common layer: %.3f mm"
      % hh["gap"])
    P("      (DRC Hole To Hole rule 0.24 mm; you accepted 0.241-0.249 mm on 2026-11-30).")
    P("      By pair of hole types:")
    pairs = list(hh["by_pair"].items())
    for i in range(0, len(pairs), 2):
        P("      " + "   ".join("%-24s %.3f" % (k, v) for k, v in pairs[i:i + 2]))
    para("Hole wall to the nearest other-net TRACK on a layer the hole passes: laser "
         "%.3f mm, buried %.3f mm, through via %.3f mm. Hole wall to PLANE copper (L2 "
         "GND and L5 VCC3V3 pours): at least 0.151 mm for laser vias (land-edge rule "
         "0.0762 mm plus the 0.075 mm ring) and at least 0.250 mm for through vias "
         "(land-edge rule 0.175 mm plus the 0.075 mm ring); buried L3-L4 vias do not "
         "reach L2 or L5, and L3/L4 carry no pour; all pass DRC [enquiry: 0.15 / 0.136 "
         "/ 0.151 mm, laser / buried / through, from the earlier layout]. Non-plated holes (your 2026-11-30 limits: 0.25 mm to "
         "traces, 0.4 mm to copper pours): %.3f mm to the nearest track, %.3f mm to "
         "the nearest via land and %.3f mm to the nearest pad (rule Clearance_NPTH_Track "
         "0.25 mm, tracks, vias and pads), 0.40 mm to the plane pours (rule "
         "Clearance_Plane_NPTH); all pass DRC [enquiry: 0.086 / 0.25]."
         % (hw["laser"]["gap"], hw["buried"]["gap"], hw["through_via"]["gap"], F["npth_to_track"]["gap"],
            F["npth_to_via_land"], np_pad), "    ")
    P("")
    P("Q6  Plane copper between clearance holes.")
    para("Between adjacent via-in-pad balls of U1 the L2 GND plane keeps strips of "
         "about 0.085-0.09 mm, none under 0.0762 mm (necks were removed at 3 mil). "
         "This was measured on the saved pours of 2026-11-05; a check of this data's L2 "
         "Gerber (G1) found none under 0.0762 mm in the U1 field, the narrowest 0.0764 mm. No connection depends on these strips: PCBWay may clear any "
         "strip below its minimum.", "    ")
    P("")
    P("Q7  3/3 mil on all six layers at the stack's copper weights.")
    para(("Minimum track width 0.0762 mm on Top, L3, L4 and Bottom (L2 and L5 carry "
          "only plane pours). " if not l5_tracks else
          "Minimum track width 0.0762 mm on Top, L3, L4 and Bottom. L2 carries only the GND "
          "pour; L5 carries the VCC3V3 pour plus %d short tracks (minimum width %.2f mm). "
          % (l5_tracks, F["track_min_width_by_layer"]["L5-VCC3V3"]))
         + "Global clearance rule 0.0762 mm (3 mil). Measured "
         "minimum track to other-net copper: %s. (a) One 3 mil track between two "
         "0.25 mm U1 lands on Top: track-to-land minimum %.4f mm [enquiry: "
         "0.082-0.087]; the U1 mask openings are drawn 1:1 (%d openings of 0.25 mm in "
         "GTS) - please keep the track under mask. (b) Track to laser via land: L3 "
         "%.4f mm, L4 %.4f mm. If any layer needs thinner copper for 3/3 mil, say "
         "which."
         % (", ".join("%s %.4f mm" % (k, v) for k, v in sp["by_layer"].items() if v < 9),
            F["track_to_u1_land_min"], sum(tent["Top"]["u1_openings"].values()),
            F["track_to_laser_land_min"]["L3-SIG"], F["track_to_laser_land_min"]["L4-SIG"]), "    ")
    P("")
    if n_thru_vip:
        P("Q8  Through vias in SMD pads: resin-plugged and plated over.")
        para("%d through vias (0.20/0.35) touch an SMD pad (%d pad contacts: hole inside "
             "the pad %d, hole on the pad edge %d, land only %d) [enquiry: 114], "
             "including U1 balls W8 and A13 and SDRAM U3 balls G9, H2 and H8. They stay in "
             "the pads by design. Please resin-plug them and plate over flat (IPC-4761 "
             "type VII, VIPPO), and say whether this changes your minimum hole or land. "
             "Full list under THROUGH VIAS IN SMD PADS below."
             % (n_thru_vip, tvc["entries"], pos_tv.get("hole in pad", 0), pos_tv.get("hole on pad edge", 0),
                pos_tv.get("land only", 0)), "    ")
    else:
        if thru_land_exposed:
            raise ValueError("no through via is in a pad, but %d through-via lands reach a mask opening; "
                             "the 'tent, do not plug' text would be wrong" % thru_land_exposed)
        P("Q8  Through vias in SMD pads: NONE - please tent, do not plug.")
        para("No through via (0.20/0.35) touches an SMD pad any more [enquiry: 114; "
             "earlier releases: 102]: every one was moved out of its pad or replaced by "
             "a laser via in the pad. No through-via land reaches a solder-mask opening "
             "on either side (hole edge at least 0.075 mm from every opening), so all %d through vias can be "
             "tented with solder mask (IPC-4761 type I/II). Please do NOT resin-plug or "
             "plate over any through via, and confirm that the through-via resin-plugging "
             "step drops out of the quote; the buried-via fill and cap of the HDI build "
             "stay (HDI CONSTRUCTION)." % F["through_total"], "    ")
    P("")
    P("Q9  Planarity of the filled lasers in the U1 field and in 0201 lands.")
    bx = F["u1_box"]
    off10_in = sum(1 for e in F["via_in_pad"] if e["ref"] == "U1" and not e["centred"] and e["hole"] < 0.12
                   and bx[0] <= e["via_x"] <= bx[2] and bx[1] <= e["via_y"] <= bx[3])
    para("%d U1 lands carry a centred filled 0.10 mm laser; %d more vias overlap U1 "
         "lands off-centre (Q1); %d 0.10 mm lasers inside the U1 land field (ball "
         "centres +/-0.25 mm) are not centred on a ball, %d of them among the "
         "off-centre ones. Please state any DFM concern (dimple depth, planarity) "
         "[enquiry: 149 + about 30]."
         % (combos.get("Top-L2", 0) + combos.get("Top-L2 + L2-L3", 0) + combos.get("Top-L2 + L2-L3 + L3-L4", 0)
            + combos.get("Top-L2 + L2-L3 + L3-L4 + L4-L5", 0), off["vias"], l10["not_on_ball_under_u1"], off10_in), "    ")
    small = [e for e in F["via_in_pad"] if e["pad_size"] == "0.300 x 0.300" and e["span"] != "Top-Bot"]
    para("The same applies to the %d laser contacts on 0.30 x 0.30 mm 0201 lands (%d "
         "parts, including the new series resistors R122-R126 beside U3): an open or "
         "dimpled laser there takes a large share of the paste and invites voids and "
         "tombstoning. Please keep the fill dimple at about 15 um or less on these "
         "lands too." % (len(small), len({e["ref"] for e in small})), "    ")
    P("")
    P("Q10 Price and lead time: pending.")
    para(("Price and lead time for 5 and 10 pieces, with and without the plugged "
          "through vias, " if n_thru_vip else
          "Price and lead time for 5 and 10 pieces with the through vias tented (no "
          "resin plug), ")
         + "for each of three builds. Builds (b) and (c) are a price question only: "
         "please fabricate the data as drawn (Q3). We ask so that we can see what the "
         "stacking and the second build-up cost before any layout change.", "    ")
    para("(a) As drawn: two-step HDI (1+1+N+1+1), stacked microvias filled and capped "
         "(%d laser-on-laser and %d laser-on-buried interfaces, Q3)."
         % (st["top_l2_on_l2_l3"] + st["l5_bot_on_l4_l5"], st["l2_l3_on_buried"] + st["l4_l5_on_buried"]),
         "      ")
    para("(b) As (a), but priced as if no microvia were stacked (all staggered): the "
         "inner L2-L3 and L4-L5 lasers need no copper fill for stacking and no laser "
         "lands on a buried via. The outer via-in-pad lasers stay copper-filled and "
         "capped.", "      ")
    para("(c) One-step HDI (1+N+1): Top-L2 and L5-Bottom lasers only, with a "
         "mechanical L2-L5 buried via in place of each L2-L3 / L3-L4 / L4-L5 via; "
         "please give the minimum L2-L5 drill and land.", "      ")
    P("")
    P("Other laser via-in-pad (not U1), also copper-filled and capped flat:")
    para("%d laser vias touch non-U1 SMD pads (%d of 0.15/0.30, %d of 0.10/0.25) "
         "[enquiry: about 270, 256 of them 0.15/0.30]."
         % (lasers_np["total"], lasers_np["by_hole"].get("0.15", 0), lasers_np["by_hole"].get("0.1", 0)), "    ")
    P("")
    P("ORDER AND CAM GATE")
    para("Bare board, six layers, two-step sequential HDI (build (a) of Q10), in the "
         "same family as the earlier Zulu A7 HDI order: same layer use and via classes "
         "plus a 0.10 mm laser class. The stack is that order's stack-up file of "
         "2026-10-27 with 1080 (about 0.071 mm) in place of 3313 on L1-L2 and L5-L6 "
         "(Q2, STACK): do not reuse the earlier stack-up file unchanged. Route it to "
         "PCBWay HDI engineering/CAM review. Do not release fabrication as a standard "
         "six-layer prototype and do not start production until the items above are "
         "answered in writing.")
    P("")
    P("BOARD")
    P("Finished outline: %.2f mm x %.2f mm, rectangle with four %.2f mm corner radii"
      % (box[2] - box[0], box[3] - box[1], CORNER_R))
    P("  (from the GM profile: %d straight edges, %d arcs centred %.2f mm in from each"
      % (nlines, len(arcs), CORNER_R))
    P("  corner; Adafruit Feather form factor)")
    P("Finished thickness: about 1.55 mm (1.60 mm class, +/-0.16 mm): the 1080 outer")
    P("  prepregs are about 0.06 mm thinner in all than 3313; keep the 1.065 mm core")
    P("Material: Shengyi S1000-2M, Tg 180")
    P("Surface finish: ENIG")
    P("Solder mask: green;  Silkscreen: white")
    P("Layer order (PcbDoc layer names):")
    use = ["signal/components", "GND plane polygon", "signal", "signal",
           "VCC3V3 plane polygon" + (" + %d short tracks" % l5_tracks if l5_tracks else ""), "signal/components"]
    for i, (name, u) in enumerate(zip(F["layer_order"], use), 1):
        P("  L%d  %-13s %s" % (i, name, u))
    para("The L2 and L5 Gerbers are positive signal-layer polygon plots, not negative "
         "plane files.")
    P("")
    P("STACK (PCBWAY'S STACK FOR THE EARLIER ZULU A7 HDI ORDER, STACKUP FILE OF 2026-10-27,")
    P("WITH 1080 INSTEAD OF 3313 FOR THE TWO OUTER PREPREGS: SEE Q2)")
    P("  Layer/material                     Thickness")
    P("  L1 copper                          0.5 oz base, plated to 1 oz")
    P("  1080 (or 106) prepreg, L1-L2       about 0.071 mm, 0.080 mm max (Q2; was 3313)")
    P("  L2 copper                          0.5 oz")
    P("  1080 prepreg, L2-L3                0.071 mm, 0.080 mm max (Q2)")
    P("  L3 copper                          0.5 oz")
    P("  Core, L3-L4                        1.065 mm")
    P("  L4 copper                          0.5 oz")
    P("  1080 prepreg, L4-L5                0.071 mm, 0.080 mm max (Q2)")
    P("  L5 copper                          0.5 oz")
    P("  1080 (or 106) prepreg, L5-L6       about 0.071 mm, 0.080 mm max (Q2; was 3313)")
    P("  L6 copper                          0.5 oz base, plated to 1 oz")
    para("Inner copper is 0.5 oz; do not substitute 1 oz without confirming 3/3 mil "
         "(Q7). The core stays 1.065 mm, so the 0.15 mm L3-L4 buried drill keeps the "
         "aspect ratio PCBWay accepted on 2026-11-30 (Q4). Please return the pressed thickness of each "
         "prepreg in the stack-up file; none may exceed 0.080 mm (Q2). Any other change to the construction needs "
         "our written approval.")
    P("")
    P("HDI CONSTRUCTION, VIA TYPES AND DRILL COUNTS (PcbDoc and drill files agree)")
    P("  Span           Type                Hole   Land   Ring    Count  File, tool")
    rows = [("Top-L2", "laser microvia", 0.10, 0.25, "TX6", "T01"), ("Top-L2", "laser microvia", 0.15, 0.30, "TX6", "T02"),
            ("L2-L3", "laser microvia", 0.10, 0.25, "TX7", "T01"), ("L2-L3", "laser microvia", 0.15, 0.30, "TX7", "T02"),
            ("L3-L4", "buried, mechanical", 0.15, 0.27, "TX3", "T02"), ("L3-L4", "buried, mechanical", 0.15, 0.30, "TX3", "T02"),
            ("L4-L5", "laser microvia", 0.10, 0.25, "TX9", "T01"), ("L4-L5", "laser microvia", 0.15, 0.30, "TX9", "T02"),
            ("L5-Bot", "laser microvia", 0.10, 0.25, "TX10", "T01"), ("L5-Bot", "laser microvia", 0.15, 0.30, "TX10", "T02"),
            ("Top-Bot", "plated through via", 0.20, 0.35, "TXT", "T03")]
    total_rows = 0
    for span, kind, h, land, f, t in rows:
        n = vg.get((span, h, land), 0)
        total_rows += n
        P("  %-14s %-19s %.2f   %.2f   %.3f  %5d  %s, %s" % (span.replace("Bot", "Bottom") if span != "Top-Bot" else "Top-Bottom",
                                                            kind, h, land, (land - h) / 2, n, f, t))
    if total_rows != F["via_total"]:
        raise ValueError("via table %d != %d vias" % (total_rows, F["via_total"]))
    P("  Laser microvias %d (0.10 mm: %d, 0.15 mm: %d), buried %d, through %d;"
      % (F["laser_total"], F["laser_by_hole"].get("0.1", 0), F["laser_by_hole"].get("0.15", 0), F["buried_total"], F["through_total"]))
    P("  %d via objects in all." % F["via_total"])
    para("Drill-file hit counts per tool equal the PcbDoc via counts above, matched "
         "one-to-one by position and hole size. The L3-L4 buried via is a 0.15 mm "
         "mechanical drill through the 1.065 mm core (aspect ratio about 7.1:1), "
         "accepted as drawn on 2026-11-30: keep the 0.15 mm finished hole and do not "
         "enlarge the lands (Q4). Fill and planarize every receiving microvia "
         "and buried via before the next build-up step; confirm the lamination and "
         "fill/cap sequence in the CAM response.")
    P("")
    P("PLATED HOLES, PLATED SLOTS AND NON-PLATED HOLES (Top-Bottom)")
    for ph in F["pad_holes"]:
        P("  %.2f mm plated round x%-3d %s Feather header pins (0.1 in), %.2f mm lands"
          % (ph["hole"], ph["count"], ph["ref"], ph["land"]))
    P("  0.50 mm plated slots x%d    X1 micro-USB B receptacle (Amphenol 10118193-0001LF) shell legs:"
      % len(F["plated_slots"]))
    for s in F["plated_slots"]:
        P("    X1-%s  %.2f x %.2f mm, %s, centre (%.4f, %.4f), land %s mm, net %s"
          % (s["pad"], s["tool"], s["length"], s["orientation"], s["x"], s["y"], s["land_top"], s["net"]))
    para("The slots are in %s as G85 routes of a 0.50 mm tool (route length + tool = "
         "overall length). Do not convert them to round holes or make them non-plated."
         % drill_name("SlotHoles-Plated.TXT"), "    ")
    P("  Non-plated holes (%s):" % drill_name("RoundHoles-NonPlated.TXT"))
    for n in F["npth"]:
        what = "Feather mounting hole" if n["hole"] > 2 else "non-plated hole"
        P("    %.2f mm  (%7.3f, %7.3f)  %s" % (n["hole"], n["x"], n["y"], what))
    para("The plane pours are pulled back 0.40 mm, and tracks, vias and pads at least "
         "0.25 mm, from all %d non-plated holes (Q5). In "
         "the Gerbers each non-plated hole is also a copper flash of exactly the hole "
         "size on all six copper layers (no annular ring); drilling the hole non-plated "
         "removes it." % len(F["npth"]), "    ")
    P("")
    P("TRACK AND SPACE")
    P("  Minimum designed track: %.4f mm (3 mil), used on Top, L3, L4 and Bottom." % F["track_min_width_routed"])
    P("  Clearance rules (all pass DRC):")
    gaps = {"Clearance": "0.0762 mm  all copper, all layers (global)",
            "Clearance_SDRAM_INNER": "0.10 mm    SDRAM data/address/control nets on L3/L4",
            "Clearance_SDRAM_CLK": "0.20 mm    SDRAM-CLK on L3/L4",
            "Clearance_Plane_ThruVia": "0.175 mm   L2/L5 plane pours to through vias",
            "Clearance_Plane_NPTH": "0.40 mm    L2/L5 plane pours to the non-plated holes",
            "Clearance_NPTH_Track": "0.25 mm    tracks, vias and pads to the non-plated holes"}
    for r in F["clearance_rules"]:
        text = gaps.get(r["name"])
        if text is not None:
            # the text must state the rule's own value (Rules6 stores mm or mil)
            g = r["gap"]
            g_mm = float(g[:-2]) if g.endswith("mm") else float(g[:-3] if g.endswith("mil") else g) * 0.0254
            if abs(g_mm - float(text.split()[0])) > 0.0006:
                raise ValueError("rule %s is %s, the notes say %s" % (r["name"], g, text))
        P("    " + (text or "%s %s" % (r["name"], r["gap"])))
    P("  Measured minimum track to other-net copper: %.4f mm (%s, %s to %s %s-%s)."
      % (sp["gap"], sp["where"]["layer"], sp["where"]["a"], sp["where"]["kind"], sp["where"]["ref"], sp["where"]["pad"]))
    P("  Do not globally resize copper without approval.")
    P("")
    P("BGA U1")
    para("U1 is an XC7A35T in CPG236 (0.5 mm pitch, %d balls) on Top, with %s lands "
         "on this board (the earlier Zulu A7 HDI order had 0.225 mm). Mask openings "
         "are 1:1 (%s in GTS); minimum mask web (DRC rule) 0.10 mm. Do not enlarge the "
         "U1 mask openings without approval. Via-in-pad on U1: Q1."
         % (F["u1_lands"]["count"], ", ".join(F["u1_lands"]["sizes"]).replace("0.250 round Top", "0.25 mm round"),
            ", ".join("%d x %s" % (v, k.split(" r")[0]) for k, v in tent["Top"]["u1_openings"].items())))
    P("")
    P("VIA-IN-PAD (FILL AND CAP REQUIRED)")
    para(("%d vias have a land that overlaps an SMD pad (%d pad contacts; %d vias touch "
          "two pads of the same net). By via type: %s. Position of the hole: centred in "
          "the pad %d (%s), inside the pad %d, on the pad edge %d, land only %d (counted per "
          "pad contact). Every microvia in a pad is copper-filled and capped flat"
          + ("; every through via in a pad is resin-plugged and plated over (Q8)" if n_thru_vip
             else "; no through via is in a pad (Q8)") + ". The complete "
          "table (ref, pad, net, side, via type, hole, land, XY, position) is in %s, "
          "which is part of this package; its pad_size_mm is in the footprint frame, "
          "before the part's rotation.")
         % (vs["vias"], vs["entries"], vs["vias_touching_two_pads"],
            ", ".join("%s %d" % (k, v) for k, v in vs["by_type"].items()),
            vs["by_position"].get("centred", 0), centred_where(F), vs["by_position"].get("hole in pad", 0),
            vs["by_position"].get("hole on pad edge", 0), vs["by_position"].get("land only", 0), csv_name))
    P("  Pad contacts per part (type: L=laser 0.15/0.30, l=laser 0.10/0.25, T=through):")
    per = defaultdict(Counter)
    for e in F["via_in_pad"]:
        per[e["ref"]]["T" if e["span"] == "Top-Bot" else ("l" if e["hole"] < 0.12 else "L")] += 1
    items = ["%s %s" % (r, "+".join("%d%s" % (c[k], k) for k in ("l", "L", "T") if c[k])) for r, c in sorted(per.items(), key=lambda kv: natural(kv[0]))]
    line = "   "
    for it in items:
        if len(line) + len(it) + 3 > 78:
            P(line)
            line = "   "
        line += "  " + it + ";"
    P(line)
    P("")
    if n_thru_vip:
        P("THROUGH VIAS IN SMD PADS (resin plug + plate over; %d vias, %d pad contacts)" % (n_thru_vip, len(tv)))
        P("  Ref-pad     Side    Net             Hole vs pad       Via centre (mm)")
        for e in sorted(tv, key=lambda e: (natural(e["ref"]), natural(e["pad"]), e["via_x"])):
            P("  %-11s %-7s %-15s %-17s (%7.3f, %7.3f)" % ("%s-%s" % (e["ref"], e["pad"]), e["side"], e["via_net"],
                                                           e["position"], e["via_x"], e["via_y"]))
    else:
        P("THROUGH VIAS IN SMD PADS: none (0 of %d through vias touch an SMD pad)." % F["through_total"])
    P("")
    P("SOLDER MASK AND VIA TENTING (checked against GTS/GBS)")
    import pad_gate
    exp, sliver, _ = pad_gate.mask_rules(pad_gate.read_rules(PCB))
    exp_mm = {tuple(sorted(refs)) if refs else "All": round(e, 3) for _, refs, e in exp}
    if exp_mm != {("R130", "R133"): 0.035, ("C3",): 0.02, ("U2",): 0.035, ("U1",): 0.0, ("X3",): 0.04, "All": 0.05} \
            or abs(sliver - 0.1) > 0.0006:
        raise ValueError("solder-mask rules changed, update the notes: %s, sliver %.4f" % (exp_mm, sliver))
    para("Mask openings are the pad plus 0.05 mm per side, except U1 1:1 (BGA U1), "
         "C3 0.02 mm, U2 0.035 mm, X3 0.04 mm, and R130 and R133 0.035 mm; minimum "
         "mask web 0.10 mm (DRC rule, passes). R130 and R133 are 0201 series "
         "resistors beside U3 whose openings are reduced so that the webs R130-2 / "
         "R133-1 (0.105 mm) and R132-2 / R133-1 (0.108 mm) stay: keep these webs, do not "
         "gang or remove them. With your +/-0.035 mm mask registration the mask may "
         "cover up to 0.035 mm of a land edge on one side where the opening is 1:1 or "
         "reduced (U1, C3, U2, X3, R130, R133); that is acceptable. Do not enlarge the "
         "U1 openings.")
    t_open, b_open = tent["Top"], tent["Bottom"]
    para("Every mask opening sits on a pad (%d Top, %d Bottom; none on a bare via). "
         "Vias whose land reaches into a mask opening: Top %d (%s), Bottom %d (%s); "
         "all of them are via-in-pad vias listed above except the %d below (%d "
         "openings). Every other via is tented on both sides."
         % (t_open["openings"], b_open["openings"], t_open["vias_with_land_in_opening"],
            ", ".join("%s %d, hole exposed %d" % (k, v["vias"], v["hole_reached"]) for k, v in t_open["exposed_by_span"].items()),
            b_open["vias_with_land_in_opening"],
            ", ".join("%s %d, hole exposed %d" % (k, v["vias"], v["hole_reached"]) for k, v in b_open["exposed_by_span"].items()),
            len({(e["x"], e["y"]) for s in ("Top", "Bottom") for e in tent[s]["not_in_vip_list"]}),
            sum(len(tent[s]["not_in_vip_list"]) for s in ("Top", "Bottom"))))
    for s in ("Top", "Bottom"):
        for e in tent[s]["not_in_vip_list"]:
            P("  %-6s %-7s %-7s (%7.3f, %7.3f) land overlapped %.3f mm by the opening of %s"
              % (s, e["span"], e["net"], e["x"], e["y"], e["land_overlap"], e["opening"]))
            P("                  (same net), hole not exposed (hole edge %.3f mm from the opening)" % e["hole_margin"])
    exposed_thru = sum(tent[s]["exposed_by_span"].get("Top-Bot", {}).get("vias", 0) for s in ("Top", "Bottom"))
    exposed_thru_holes = sum(tent[s]["exposed_by_span"].get("Top-Bot", {}).get("hole_reached", 0) for s in ("Top", "Bottom"))
    if n_thru_vip:
        para("The %d through vias that are not in pads are tented. PLEASE PLUG ALL %d "
             "THROUGH VIAS (the %d in pads resin-plugged and plated over, the rest at "
             "least resin-plugged, IPC-4761 type VI or VII) so that mask registration "
             "cannot leave an open hole beside a pad, and state the method in the CAM "
             "response. All microvias and buried vias are filled anyway for the stacking."
             % (F["through_total"] - n_thru_vip, F["through_total"], n_thru_vip))
    else:
        if exposed_thru or exposed_thru_holes:
            raise ValueError("no through via is in a pad, but %d through-via lands (%d holes) reach a mask "
                             "opening; tenting would leave them open" % (exposed_thru, exposed_thru_holes))
        para("All %d through vias are tented on both sides (IPC-4761 type I/II): none is in "
             "or touches an SMD pad and no through-via hole is exposed by a mask opening. "
             "Please do NOT plug them. Every laser microvia is copper-filled and every "
             "buried via resin-filled (capped where a laser lands on it), so no via "
             "above is open under a mask opening." % F["through_total"])
    P("")
    P("CONTROLLED IMPEDANCE")
    para("None requested. The only high-speed pair, USB 2.0 D+/D- between the "
         "micro-USB B receptacle X1 (Amphenol 10118193-0001LF) and the FT2232HQ U2, "
         "runs on Top over the L2 GND plane, %s mm wide, %d vias: USB_D_P %.2f mm, "
         "USB_D_N %.2f mm, coupled at a 0.20 mm gap for %.2f mm of it. The width was "
         "set for the 1080 outer prepreg (0.10 mm lines at 0.20 mm gap over about "
         "0.071 mm are about 90 ohm differential; the earlier 0.15 / 0.15 mm geometry "
         "would be about 70 ohm there). With 106 on L1-L2 (Q2) it is about 81-88 ohm, "
         "still inside USB's 90 ohm +/- 15 %%. It is electrically short; do not adjust it."
         % ("/".join("%.2f" % w for w in usb["usb_widths"].get("Top", [])), len(usb["usb_vias"]),
            usb["usb_track_length"]["USB_D_P"], usb["usb_track_length"]["USB_D_N"],
            usb["usb_coupled_length_by_gap"].get("Top 0.2000", 0.0)))
    P("")
    P("PANEL")
    # 2026-12-11 tape-out fixes: routed outline only, corner tab windows, the top-edge stretch (C80, X4, L1, R115
    # measured above), perforations outside the outline, supported depanel. 2026-12-06 text: "Please propose a panel
    # for approval. The outline has %.2f mm corner radii, so the boards must be routed out (tabs/mouse bites), not V-cut
    # through the corners. The micro-USB ..."
    para("Please propose a panel for approval: routed outline only, no V-cut on any "
         "edge (the outline has %.2f mm corner radii, and copper and parts sit close "
         "to every edge). Tabs (mouse bites) only in the corner windows: bottom edge "
         "(y = 0) x 2.6-5.2 and 45.6-48.2 mm; top edge (y = %.2f) x 2.6-6.0 and "
         "45.6-48.2 mm; if more support is needed, the left edge (x = 0) y 2.6-5.2 mm. "
         "Put the perforations entirely outside the outline, so that no bite or "
         "break-off nub reaches into the board: the L2 GND and L5 VCC3V3 planes run to "
         "0.25 mm of the edge. No tab, rail or break-off residue on the top edge from "
         "x 6.0 to 15.7 mm: the 0805 22 uF ceramic capacitor C80 sits %.2f mm inside it "
         "with its long axis perpendicular to the edge, the fixing tabs of the "
         "side-entry battery connector X4 %.2f mm, the power inductor L1 %.2f mm and "
         "the resistor R115 %.2f mm. Depanel with a supported router or punch, not by "
         "hand-snapping: bending the board cracks ceramic capacitors near the break "
         "line. "
         "The micro-USB receptacle X1 overhangs the left (x = 0) edge by "
         "0.70 mm (body) and 1.30 mm (flange) between y 7.3 and 15.6 mm: keep that "
         "stretch of edge free of tabs and rails (routed gap, at least 2 mm). "
         # 2026-12-06 X3 turn (owner decision 2026-12-04): the whole right short edge, not y 15.5-20.3 only. The
         # 2026-12-02 text: "No tab or V-cut on the right short edge between y 15.5 and 20.3 mm either: the 0402
         # ceramic capacitor C11 sits %.2f mm inside it, perpendicular to the edge."
         "No tab, rail, mouse bite or V-cut anywhere on the %s short edge (x = %.2f, "
         "y %.2f to %.2f mm, between the corner radii) either: the card opening of the "
         "bottom-side microSD socket X3 faces it, %.2f mm inside it, with X3's contact "
         "tails %.2f mm inside it; the pads of the STEMMA QT connector X5 are %.2f mm "
         "and the 0402 ceramic capacitor C11 %.2f mm inside it, C11 perpendicular to "
         "the edge. "
         # 2026-12-02: tools/route/mount_fix/holeB/fab_notes_panel_rev2.diff, with the distances measured
         "Keep the rest of the left edge free too: no tab or rail on the left edge "
         "from y 7.3 mm to the corner at y 20.3 mm. The 0603 ceramic capacitor C168 "
         "sits %.2f mm and the 0402 ceramic capacitor C161 %.2f mm inside it, both "
         "perpendicular to the edge (moved there out of the top-left mounting-hole "
         "washer area)." % (CORNER_R, OUTLINE[3], top_parts["C80"], top_parts["X4"], top_parts["L1"],
                            top_parts["R115"], x3_word, OUTLINE[2], CORNER_R, OUTLINE[3] - CORNER_R, x3_mouth,
                            x3_tails, x5, c11, c168, c161))
    P("")
    P("FILE MAP")
    fm = [("GTL", "L1 Top copper"), ("G1", "L2 GND"), ("G2", "L3 signal"), ("G3", "L4 signal"), ("G4", "L5 VCC3V3"),
          ("GBL", "L6 Bottom copper"), ("GTS", "Top solder mask"), ("GBS", "Bottom solder mask"),
          ("GTO", "Top silkscreen"), ("GBO", "Bottom silkscreen"), ("GTP", "Top paste"), ("GBP", "Bottom paste"),
          ("GM", "Board profile (rounded corners)")]
    for ext, what in fm:
        P("  %-38s %s" % ("%s.%s" % (BASE, ext), what))
    dm = {"RoundHoles-Plated.TXT": "Top-Bottom plated: through vias, X2 pins",
          "RoundHoles-NonPlated.TXT": "Top-Bottom non-plated holes",
          "SlotHoles-Plated.TXT": "Top-Bottom plated X1 slots (G85)",
          "RoundHoles-Plated.TX3": "L3-L4 buried vias",
          "RoundHoles-Plated.TX6": "Top-L2 microvias (0.10 + 0.15)",
          "RoundHoles-Plated.TX7": "L2-L3 microvias (0.10 + 0.15)",
          "RoundHoles-Plated.TX9": "L4-L5 microvias (0.10 + 0.15)",
          "RoundHoles-Plated.TX10": "L5-Bottom microvias (0.10 + 0.15)"}
    for suffix in DRILL_ORDER:
        P("  %-38s %s" % (drill_name(suffix), dm[suffix]))
    P("  %-38s %s" % (BASE + ".LDP", "Drill-pair layer map"))
    P("  %-38s %s" % (BASE + ".DRR", "Drill sizes and counts"))
    P("  %-38s %s" % (csv_name, "Complete via-in-pad table"))
    P("")
    P("FINAL VERIFICATION")
    P("Altium DRC %s %s on asar_feather.PcbDoc:" % (drc["date"], drc["time"]))
    P("%s warnings, %d rule violations, %d waived (%d rules checked)."
      % (drc["warnings"], drc["violations"], drc["waived"], drc["rules"]))
    if drc.get("before_save"):
        P("The DRC ran on the final copper; the board was then saved, with the same pads,")
        P("tracks and vias, at %s." % drc["before_save"])
    # 2026-12-16: parameters_only_base()
    P("The Gerbers and drill files were exported on 2026-12-11. Since then only text of LD5, R135")
    P("and R4 was changed in that file (part parameters and two hidden comments; everything else")
    P("is byte-identical), so they still describe the board.")
    P("Component Clearance was checked against 3D bodies on every part, and the component-body")
    P("gate passed (no body over another body, or over another part's pad at nominal size).")
    P("Gerbers: metric RS-274X, 0.0001 mm coordinate resolution")
    P("NC drill: metric Excellon 4:4, separate plated / non-plated / slot files")
    per_file = ", ".join("%s %s" % (s.split(".")[-1] if s.startswith("RoundHoles-Plated") else s.split("-")[0] + ("-NP" if "Non" in s else ""),
                                    "/".join(str(v["file"]) for v in dv[s].values())) for s in DRILL_ORDER)
    para("Every drill hit was matched one-to-one against the PcbDoc via and pad "
         "positions by tool size (0 missing, 0 extra in every file): " + per_file + ".")
    P("")
    para("This ZIP contains fabrication data only. Assembly BOM, CPL and assembly "
         "instructions are supplied separately if assembly is quoted.")
    return L


def write_csv(F, path):
    rows = []
    for e in sorted(F["via_in_pad"], key=lambda e: (natural(e["ref"]), natural(e["pad"]), e["side"], e["span"], e["via_x"], e["via_y"])):
        rows.append([e["ref"], e["pad"], e["pad_net"], e["side"], e["span"], "%.2f" % e["hole"], "%.2f" % e["land"],
                     "%.4f" % e["via_x"], "%.4f" % e["via_y"], e["position"], "%.4f" % e["overlap"], e["pad_shape"],
                     e["pad_size"].replace(" ", ""),
                     "resin plug + plate over (VIPPO)" if e["span"] == "Top-Bot" else "copper fill + cap flat"])
    buf = io.StringIO(newline="")
    w = csv.writer(buf, lineterminator="\r\n")
    w.writerow(["ref", "pad", "net", "pad_side", "via_span", "hole_mm", "land_mm", "via_x_mm", "via_y_mm",
                "hole_vs_pad", "land_overlap_mm", "pad_shape", "pad_size_mm", "fill_request"])
    w.writerows(rows)
    data = buf.getvalue().encode("ascii")
    with open(path, "wb") as handle:
        handle.write(data)
    return len(rows)


def validate_note(path, sha):
    raw = open(path, "rb").read()
    text = raw.decode("ascii")
    if "\n" in text.replace("\r\n", "") or not text.endswith("\r\n"):
        raise ValueError("notes are not CRLF throughout")
    if names_order(text):
        raise ValueError("notes name the earlier order number")
    m = re.search(r"PCB SHA-256: ([0-9A-F]{64})", text)
    if not m or m.group(1) != sha:
        raise ValueError("notes record the wrong PCB SHA-256")
    if "PROVISIONAL" not in text.splitlines()[0] or REVISION not in text:
        raise ValueError("notes header does not say PROVISIONAL / revision")
    for q in range(1, 11):
        if not re.search(r"^Q%d\s" % q, text, re.M):
            raise ValueError("notes lack enquiry item Q%d" % q)


def packaged_bytes(p):
    # Altium writes the PcbDoc's full local path on the LDP's first line (2026-12-01 review): package the file
    # name only, as the DRR already does. Every other member is packaged byte for byte. (2026-12-11: module level, so
    # that changed_since_2026_12_06() compares what is packaged.)
    data = open(p, "rb").read()
    if os.path.basename(p) == BASE + ".LDP":
        data = re.sub(rb"^(Layer Pairs Export File for PCB: )[^\r\n]*[\\/]", rb"\1", data, count=1)
    if LOCAL_PATH.search(data):
        raise ValueError("%s names a local path" % p)
    return data


# ---- main ------------------------------------------------------------------------
def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--note", default=DEFAULT_NOTE)
    parser.add_argument("--csv", default=DEFAULT_CSV)
    parser.add_argument("--archive", default=DEFAULT_ARCHIVE)
    return parser.parse_args()


def main():
    args = parse_args()
    note, csv_path, archive_path = (os.path.abspath(p) for p in (args.note, args.csv, args.archive))
    for p in (note, csv_path, archive_path):
        if not os.path.abspath(p).startswith(os.path.abspath(ROOT)):
            raise ValueError("refusing to write outside the Asar_feather folder: %s" % p)

    sha = sha256(PCB)
    if sha != EXPECTED_PCB_SHA256 or md5(PCB) != EXPECTED_PCB_MD5:
        raise ValueError("PcbDoc changed: %s" % sha)
    # release gate (2026-11-19): no component body may sit on another part or its pads; the DRC does not check this
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import release_body_gate
    try:
        release_body_gate.gate(PCB)
    except RuntimeError as exc:
        raise ValueError(str(exc)) from None
    # release gate (2026-12-06, ported from Zulu_A7_Fab_B 2026-12-03): connector mating direction and card/plug
    # envelope (tools/mating_gate.py, tools/mating.json); the 2026-12-02 board's X3 card mouth faced into the board
    # (docs/x3_rotation.md). A FAIL stops here, before anything is written; the result gives the notes' X3 words.
    import mating_gate
    try:
        mating = mating_gate.gate(PCB)
    except RuntimeError as exc:
        raise ValueError(str(exc)) from None
    check_was_2026_12_02()   # 2026-12-06 review: the typed 2026-12-02 figures of change entries (4) and (5)
    check_was_2026_12_06()   # 2026-12-11: the 2026-12-06 figures of change entries (5) and (6)
    filenames = (["%s.%s" % (BASE, e) for e in GERBER_EXTENSIONS] + [drill_name(s) for s in DRILL_ORDER]
                 + [BASE + ".LDP", BASE + ".DRR"])
    sources = [out(f) for f in filenames]
    missing = [p for p in sources + [DRC] if not os.path.isfile(p)]
    if missing:
        raise FileNotFoundError("missing: " + ", ".join(missing))
    if any(os.path.getsize(p) == 0 for p in sources):
        raise ValueError("empty CAM file")
    pcb_mtime = parameters_only_base()   # 2026-12-16: the 2026-12-11 save (2026-12-11: os.path.getmtime(PCB))
    stale = [p for p in sources if os.path.getmtime(p) < pcb_mtime]
    if stale:
        raise ValueError("outputs predate the PcbDoc: " + ", ".join(stale))

    validate_outline()
    found = validate_drills()
    validate_drr(found)
    validate_ldp()
    drc = read_drc()
    if drc["violations"] or drc["warnings"]:
        raise ValueError("DRC is not clean: %s" % drc)
    pcb_mtime = os.path.getmtime(PCB)   # 2026-12-16: the DRC must have run on the edited file itself (06:51:02)
    if os.path.getmtime(DRC) < pcb_mtime:
        # only the pinned run made just before the final save (see DRC_BEFORE_SAVE) may predate the PcbDoc
        if (drc["date"], drc["time"]) != DRC_BEFORE_SAVE or pcb_mtime - os.path.getmtime(DRC) > DRC_BEFORE_SAVE_S:
            raise ValueError("the DRC report predates the PcbDoc: run DRC on the saved board: %s" % DRC)
        drc["before_save"] = datetime.datetime.fromtimestamp(pcb_mtime).strftime("%Y-%m-%d %H:%M:%S")

    F = fab_facts.measure(PCB)
    for suffix, tools in F["drill_vs_board"].items():
        for t, r in tools.items():
            if r["file"] != r["board"] or r["board_not_in_file"] or r["file_not_on_board"]:
                raise ValueError("drill file %s %s does not match the PcbDoc one-to-one: %s" % (suffix, t, r))
            exp = EXPECTED_DRILLS[suffix][t[1:]]
            if r["file"] != exp[1] or abs(r["size"] - exp[0]) > 0.0015:
                raise ValueError("%s %s: %s != DRR %s" % (suffix, t, r, exp))
    if F["layer_order"] != ["Top Layer", "L2-GND", "L3-SIG", "L4-SIG", "L5-VCC3V3", "Bottom Layer"]:
        raise ValueError("layer order changed: %s" % F["layer_order"])
    if F["laser_total"] != EXPECTED_MICROVIA_TOTAL:
        raise ValueError("PcbDoc laser count %d != DRR %d" % (F["laser_total"], EXPECTED_MICROVIA_TOTAL))
    if any(e["pad_net"] != e["via_net"] for e in F["via_in_pad"]):
        raise ValueError("a via sits in a pad of another net")
    if F["tenting"]["Top"]["unmatched_openings"] or F["tenting"]["Bottom"]["unmatched_openings"]:
        raise ValueError("mask opening without a pad")
    # 2026-12-11: the files-changed paragraph of the notes (typed) against the superseded 2026-12-06 package, and
    # (review finding F3) the exact delta inside the changed files
    ep_xy = {(round(e["via_x"], 3), round(e["via_y"], 3)) for e in F["via_in_pad"] if (e["ref"], e["pad"]) == ("U2", "EP")}
    if len(ep_xy) != 9:
        raise ValueError("U2-EP no longer has nine lasers")
    changed = changed_since_2026_12_06(packaged_bytes, ep_xy, REV2_BOX)
    if changed is not None and changed != CHANGED_SINCE_2026_12_06:
        raise ValueError("files changed since 2026-12-06: %s, the notes say %s" % (sorted(changed),
                                                                                 sorted(CHANGED_SINCE_2026_12_06)))
    if changed is not None:
        print("changed since the 2026-12-06 package (image): %s; every other file the same" % ", ".join(sorted(changed)))

    os.makedirs(FABRICATION, exist_ok=True)
    n_csv = write_csv(F, csv_path)
    if n_csv != len(F["via_in_pad"]):
        raise ValueError("CSV rows %d != %d" % (n_csv, len(F["via_in_pad"])))
    cam_identical_to_2026_12_11(packaged_bytes, sources, csv_path)
    lines = build_notes(F, drc, sha, md5(PCB), os.path.basename(csv_path), mating)
    with open(note, "wb") as handle:
        handle.write(("\r\n".join(lines) + "\r\n").encode("ascii"))
    validate_note(note, sha)

    sources = sources + [note, csv_path]
    if any(names_order(os.path.basename(p)) for p in sources + [archive_path]):
        raise ValueError("an order file must never be packaged")

    packaged = packaged_bytes

    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for p in sources:
            info = zipfile.ZipInfo.from_file(p, arcname=os.path.basename(p))
            archive.writestr(info, packaged(p), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(archive_path) as archive:
        if archive.testzip() is not None:
            raise ValueError("corrupt archive entry")
        names = [os.path.basename(p) for p in sources]
        if archive.namelist() != names or len(names) != EXPECTED_ENTRIES:
            raise ValueError("archive entries changed: %s" % archive.namelist())
        for p in sources:
            if archive.read(os.path.basename(p)) != packaged(p):
                raise ValueError("archive entry differs from source: %s" % p)
            if names_order(archive.read(os.path.basename(p))):
                raise ValueError("%s contains the earlier order number" % p)
    print("ASAR_FEATHER_PCBWAY_FABRICATION_RELEASE_PROVISIONAL PASS")
    print("%d flat entries; notes %d lines; via-in-pad CSV %d rows" % (len(sources), len(lines), n_csv))
    print("%s | %d bytes | SHA256 %s" % (os.path.basename(archive_path), os.path.getsize(archive_path), sha256(archive_path)))
    print("notes SHA256 %s" % sha256(note))
    print("csv   SHA256 %s" % sha256(csv_path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
