# -*- coding: utf-8 -*-
"""Write the notes and via-in-pad CSV, then build and validate the PROVISIONAL
Asar A7 Feather Rev 4 PCBWay fabrication ZIP.

    python tools/package_fabrication_release.py

REV 4 (2026-12-25): Rev 3 with the routing redrawn on a 0/45/90 degree grid
(docs/rev4_layout.md) and the finishing pass (docs/finishing_pass.md): ground
fill on Top and Bottom, the VCC1V0 area, more GND columns under U8, teardrops,
C38 beside Q1 and six fiducials FD1-FD6. Copied from Rev 3's script; Rev 2's and
Rev 3's scripts keep the history of the earlier issues and their checks. Here the
notes describe one step only, Rev 3's released 2026-12-16 package -> this board,
and every figure of it is measured at run time against files of ../Rev_3 pinned
by their hashes: the board and its fab_facts.json (both in git) and the
fabrication zip (not in git).

PINS: the PcbDoc's hashes, the drill table and the microvia total were entered on
2026-12-25 from the saved board 3e44a511 and its drill export, after they matched
fab_facts.json and docs/finishing_pass.md (112 through, 307 buried, 1334 laser;
mark_microvias.py --verify 1334). The same day the release review's DFM-1/DFM-5 neck-down
(tools/route/neck/, AsarR4X_Neck3.pas: of 54 tracks, 47 narrowed in place and 7 shortened
with a 0.20-0.40 mm neck track added at the pad; no pad, via or part touched) gave board
97dc5fc4; its hashes replaced 3e44a511's, and its drill export matched the table unchanged. The same evening the
layout review's silkscreen fixes (tools/route/silk_fix/, AsarR4X_Silk2.pas; check_silk.py proves that only the top
silkscreen changed) gave board 4a2e0821, whose hashes replaced 97dc5fc4's; its drill files are byte-identical. Set them to None
for a new board: the script then stops before it writes anything and prints the
measured values. DRC_BEFORE_SAVE stays None unless the release DRC ran just before
the final save.

Order of a release: board saved and DRC 0/0 in Altium, Gerbers and drills
exported, RELEASE_DATE set here and in generate_pcbway_assembly.py, pins set,
this script, then the assembly script.

Every other figure in the notes is measured from the PcbDoc, the drill files and
the mask Gerbers by tools/fab_facts.py, or by this script (non-plated hole pad
gap, offset-drill census, edge distances of the PANEL note), or comes from the
two release gates: tools/release_body_gate.py (component bodies, and the
fastener keepout at the mounting holes with X3's dated exception at holes C and
D) and tools/mating_gate.py (X3's housing front and card end against the board
edge). The fiducials are checked by generate_pcbway_assembly.py. The script never regenerates CAM outputs and never touches Altium; it
fails if any input is missing, empty, older than the PcbDoc, or does not match.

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
import plane_gaps  # noqa: E402
sys.path.insert(0, os.path.join(HERE, "route", "neck"))
import neck_plan  # noqa: E402  (release review 2026-12-25 DFM-1/DFM-5: the neck-down rule and its gate)

ROOT = os.path.dirname(HERE)
PROJECT = os.path.join(ROOT, "Asar_feather.PrjPcb")
OUTPUTS = os.path.join(PROJECT, "Project Outputs for asar_feather")
FABRICATION = os.path.join(ROOT, "fabrication")
PCB = os.path.join(PROJECT, "asar_feather.PcbDoc")
DRC = os.path.join(OUTPUTS, "Design Rule Check - asar_feather.drc")
RELEASE_PREFIX = "Asar_Feather_Rev4"     # as in generate_pcbway_assembly.py
DEFAULT_NOTE = os.path.join(FABRICATION, RELEASE_PREFIX + "_PCBWay_FAB_NOTES.txt")
DEFAULT_CSV = os.path.join(FABRICATION, RELEASE_PREFIX + "_VIA_IN_PAD.csv")
# Saved 2026-12-25 19:58:40 after the silkscreen fixes (tools/route/silk_fix/, check_silk.py proves only the planned
# silk changed against the 97dc5fc4 board). None makes check_pins() print the measured values. Rev 2's history of pins
# is in its own script. The SHA-256 is printed in the notes.
EXPECTED_PCB_SHA256 = "D41224DDE7EA03120B79E529799B47A687DC59A7F23FD9BF8D90E15C81B10585"
EXPECTED_PCB_MD5 = "4a2e0821eefa297eb6b26e59b00cb664"
REVISION = "Asar A7 Feather Rev 4"
SILK_REVISION, OLD_SILK_REVISION = "REV4", "REV3"   # Top Overlay mark beside U2's pin-1 corner
# 2026-12-25 silkscreen fixes (layout review S7): the header labels lose their "D", each re-centred on its pin, and SCL
# moves west into the room freed beside "5"
SILK_RELABEL = {"D13": "13", "D12": "12", "D11": "11", "D10": "10", "D9": "9", "D6": "6", "D5": "5", "D4": "4"}
# header pin X (mm) under each relabelled text and SCL, and SCL's ink-centre offset west of its pin (fix check F4: the
# gate measures the printed ink centre of each label against its pin, to 0.01 mm)
SILK_PIN_X = {"13": 24.13, "12": 26.67, "11": 29.21, "10": 31.75, "9": 34.29, "6": 36.83, "5": 39.37, "4": 44.45,
              "SCL": 41.91}
SCL_INK_WEST = 0.25
RELEASE_DATE = "2026-12-25"   # the day the packages are built; the same date in generate_pcbway_assembly.py
# None: the DRC report must be newer than the PcbDoc. Only if the release DRC ran on the reopened board just before
# Altium's final save (as on Rev 2): that run's ("M/D/YYYY", "h:mm:ss AM") from the report, at most DRC_BEFORE_SAVE_S
# older than the PcbDoc.
DRC_BEFORE_SAVE = None
DRC_BEFORE_SAVE_S = 180
DEFAULT_ARCHIVE = os.path.join(FABRICATION, "%s_PCBWay_Fabrication_%s_PROVISIONAL.zip" % (RELEASE_PREFIX, RELEASE_DATE))
# Rev 3 as released on 2026-12-16, the reference of every "was" figure and of the files-changed paragraph (read only)
REV3 = os.path.normpath(os.path.join(ROOT, "..", "Rev_3"))
REV3_RELEASE_DATE = "2026-12-16"
REV3_PCB = os.path.join(REV3, "Asar_feather.PrjPcb", "asar_feather.PcbDoc")
REV3_PCB_MD5 = "cb7d230ac1dd933e5c51a880638880d2"
REV3_FACTS = os.path.join(REV3, "tools", "fab_facts.json")
REV3_FACTS_SHA256 = "08AC3056913638DA8255226ECC69B332D29F23C7CC5B16B4B93D46E89DD24C78"   # with LF line ends (= git blob)
REV3_ZIP = os.path.join(REV3, "fabrication", "Asar_Feather_Rev3_PCBWay_Fabrication_2026-12-16_PROVISIONAL.zip")
REV3_ZIP_SHA256 = "95F1CF3033C3F816EECED4A4029D44F0E0EEDF2623F16860A4A51963C2A91999"
X3_PATTERN = "MOLEX-503398-1892"
# Q6 (and point G of the assembly notes, which takes it from here): the narrowest copper strip between clearance holes in
# mm, of the L2 pour in the U1 field and of the L5 pour anywhere. plane_gaps.py measures both on this data's G1 and G4 on
# every run, and q6_strips() stops if they differ. (Until the 2026-12-16 release review Q6 quoted Rev 2's G1 and left
# L5 out.)
Q6_STRIPS = (0.0764, 0.0777)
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
# file suffix -> {tool: (diameter mm, hits)} from asar_feather.DRR, exported 2026-12-25 06:27:55.
# Rev 3's released table (asar_feather.DRR 2026-12-16 10:59:15), for comparison: plated TXT {"03": (0.20, 102), "05":
# (1.00, 28)}, non-plated TXT {"06": (2.50, 4)}, slots {"04": (0.50, 2)}, TX3 {"02": (0.15, 321)}, TX6 {"01": (0.10,
# 180), "02": (0.15, 230)}, TX7 {"01": (0.10, 128), "02": (0.15, 205)}, TX9 {"01": (0.10, 62), "02": (0.15, 246)},
# TX10 {"01": (0.10, 41), "02": (0.15, 294)}; 1386 microvias.
EXPECTED_DRILLS = {
    "RoundHoles-Plated.TXT": {"03": (0.20, 112), "05": (1.00, 28)},
    "RoundHoles-NonPlated.TXT": {"06": (2.50, 4)},
    "SlotHoles-Plated.TXT": {"04": (0.50, 2)},
    "RoundHoles-Plated.TX3": {"02": (0.15, 307)},
    "RoundHoles-Plated.TX6": {"01": (0.10, 173), "02": (0.15, 223)},
    "RoundHoles-Plated.TX7": {"01": (0.10, 121), "02": (0.15, 199)},
    "RoundHoles-Plated.TX9": {"01": (0.10, 59), "02": (0.15, 237)},
    "RoundHoles-Plated.TX10": {"01": (0.10, 38), "02": (0.15, 284)},
}
FILE_TYPE = {"RoundHoles-NonPlated.TXT": "NON_PLATED"}
MICROVIA_FILES = ("RoundHoles-Plated.TX6", "RoundHoles-Plated.TX7", "RoundHoles-Plated.TX9", "RoundHoles-Plated.TX10")
EXPECTED_MICROVIA_TOTAL = 1334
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


def check_pins():
    """Stop, before anything is written, while a pin is PENDING or the PcbDoc is not the pinned one; print what to
    compare with the applied routing plan and then enter."""
    sha, pcb_md5 = sha256(PCB), md5(PCB)
    if pcb_md5 == REV3_PCB_MD5:
        raise ValueError("Rev_4's PcbDoc is still Rev 3's board (MD5 %s): nothing to release" % pcb_md5[:8])
    pending = [n for n in ("EXPECTED_PCB_SHA256", "EXPECTED_PCB_MD5", "EXPECTED_DRILLS", "EXPECTED_MICROVIA_TOTAL")
               if globals()[n] is None]
    if pending:
        print('EXPECTED_PCB_SHA256 = "%s"\nEXPECTED_PCB_MD5 = "%s"' % (sha, pcb_md5))
        paths = {s: out(drill_name(s)) for s in DRILL_ORDER}
        if all(os.path.isfile(p) for p in paths.values()):
            total = 0
            print("EXPECTED_DRILLS = {")
            for s in DRILL_ORDER:
                tools, hits = read_excellon(paths[s], FILE_TYPE.get(s, "PLATED"))
                total += sum(len(h) for h in hits.values()) if s in MICROVIA_FILES else 0
                print('    "%s": {%s},' % (s, ", ".join('"%s": (%.2f, %d)' % (t, tools[t], len(hits[t])) for t in sorted(hits))))
            print("}\nEXPECTED_MICROVIA_TOTAL = %d" % total)
        else:
            print("EXPECTED_DRILLS / EXPECTED_MICROVIA_TOTAL: export the NC drill files first")
        raise ValueError("pins PENDING: %s; the measured values are printed above" % ", ".join(pending))
    if sha != EXPECTED_PCB_SHA256 or pcb_md5 != EXPECTED_PCB_MD5:
        raise ValueError("PcbDoc changed: %s" % sha)
    return sha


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


# Rev 4 finishing pass: the GND pads that join the Top / Bottom GND fill directly (no thermal relief), as rule
# PolygonConnect_GND_SOLID scopes them; solid_gnd_text() checks the rule on the PcbDoc and both notes print its text
# (release review 2026-12-25: the assembly notes had named only U2 and U8).
SOLID_GND_SCOPE = ("(Name = 'U2-EP') Or (Name = 'U8-29') Or (Name = 'X1-MP1') Or (Name = 'X1-MP2') Or (Name = 'X1-MP3') "
                   "Or (Name = 'X1-MP4') Or (Name = 'X5-MP1') Or (Name = 'X5-MP2') Or (Name = 'X3-G1') Or (Name = 'X3-G2') "
                   "Or (Name = 'X3-G3') Or (Name = 'X3-G4') Or (IsPad And InNet('GND') And (InComponent('C149') Or "
                   "InComponent('C78') Or InComponent('C85') Or InComponent('C86')))")
SOLID_GND_TEXT = ("the exposed pads of U2 (top) and U8 (bottom), the shell tabs of X1 (MP1-MP4, top) and X5 (MP1/MP2, top), "
                  "and the shell pads G1-G4 of X3 (bottom), and the GND pads of the 0805 capacitors C78, C85, C86 and C149 "
                  "(bottom)")


def solid_gnd_text():
    """SOLID_GND_TEXT, after checking that rule PolygonConnect_GND_SOLID of the PcbDoc is enabled, Direct and scoped
    exactly as SOLID_GND_SCOPE."""
    import pad_gate
    rules = [r for r in pad_gate.read_rules(PCB) if r.get("NAME") == "PolygonConnect_GND_SOLID"]
    if len(rules) != 1 or rules[0].get("ENABLED") != "TRUE" or rules[0].get("CONNECTSTYLE") != "Direct" or \
            rules[0].get("SCOPE1EXPRESSION") != SOLID_GND_SCOPE or rules[0].get("SCOPE2EXPRESSION") != "All":
        raise ValueError("rule PolygonConnect_GND_SOLID changed: %s; update SOLID_GND_SCOPE / SOLID_GND_TEXT" % rules)
    return SOLID_GND_TEXT


TAB_WINDOWS = {"bottom": ((2.6, 5.2), (45.6, 48.2)), "top": ((2.6, 5.2), (45.6, 48.2)), "left": ((2.6, 5.2),)}


def outer_copper_edge(ext, npth=(), step=0.02):
    """Rev 4 (ground fill on Top and Bottom): {"fill": (gap, x, y), "all": (gap, x, y), "window": (gap, x, y)} of the
    dark copper of the outer layer `ext` (GTL / GBL) to the board outline (straight edges and corner arcs), in mm.
    "fill" counts the G36 regions (the pours), "all" also the flashes and draws, "window" any dark copper in the panel
    tab windows (TAB_WINDOWS: copper whose position along the edge is inside a window's span, measured square to the
    edge; past a window's end the general edge gap applies), "npth" the pours to the nearest of the `npth` hole centres
    (ValueError if a centre lies inside a dark region). Draws, region edges and rectangle flashes are sampled every `step` mm; clear (LPC)
    objects are ignored, which can only make the gaps smaller. Altium writes no arcs on these layers (checked)."""
    text = open(out("%s.%s" % (BASE, ext)), encoding="ascii").read()
    if "%MOMM*%" not in text or "%FSLAX44Y44*%" not in text:
        raise ValueError("%s is not metric 4.4" % ext)
    W, H, R = OUTLINE[2], OUTLINE[3], CORNER_R
    ap, cur, dark, region, mode, edges = {}, None, True, None, "G01", []
    for m in re.finditer(r"%ADD(\d+)([RCO]),([\d.]+)(?:X([\d.]+))?\*%", text):
        a, b = float(m.group(3)), float(m.group(4) or m.group(3))
        ap[int(m.group(1))] = (m.group(2), a / 2, b / 2)
    for m in re.finditer(r"AMPARAMS\|DCode=(\d+)\|XSize=([\d.]+)mm\|YSize=([\d.]+)mm\|.*?\|Rotation=([\d.]+)\|", text):
        hx, hy, rot = float(m.group(2)) / 2, float(m.group(3)) / 2, float(m.group(4)) % 180
        if rot not in (0.0, 90.0):
            raise ValueError("%s: macro D%s turned %s degrees; outer_copper_edge() takes 0 / 90 / 180 / 270 only"
                             % (ext, m.group(1), m.group(4)))
        ap[int(m.group(1))] = ("R",) + ((hx, hy) if rot == 0 else (hy, hx))   # rounded rectangle: its (turned) box
    if text.count("%AM") != len(re.findall(r"AMPARAMS\|", text)):
        raise ValueError("%s has aperture macros without an AMPARAMS comment" % ext)
    best = {k: (9.0, None, None) for k in ("fill", "all", "window", "npth")}

    def edge_gap(x, y, r):
        if x < R and y < R:
            d = R - math.hypot(x - R, y - R)
        elif x > W - R and y < R:
            d = R - math.hypot(x - (W - R), y - R)
        elif x < R and y > H - R:
            d = R - math.hypot(x - R, y - (H - R))
        elif x > W - R and y > H - R:
            d = R - math.hypot(x - (W - R), y - (H - R))
        else:
            d = min(x, y, W - x, H - y)
        return d - r

    def window_gap(x, y, r):
        d = 9.0
        for edge, spans in TAB_WINDOWS.items():
            along, off = (x, y) if edge == "bottom" else (x, H - y) if edge == "top" else (y, x)
            if any(lo - r < along < hi + r for lo, hi in spans):
                d = min(d, off - r)
        return d

    def note(x, y, r, kind):
        g = edge_gap(x, y, r)
        if kind == "fill" and npth:
            h = min(math.hypot(x - hx, y - hy) for hx, hy in npth)
            if h < best["npth"][0]:
                best["npth"] = (h, x, y)
        for k in ((kind, "all") if kind == "fill" else ("all",)):
            if g < best[k][0]:
                best[k] = (g, x, y)
        w = window_gap(x, y, r)
        if w < best["window"][0]:
            best["window"] = (w, x, y)

    def segment(x0, y0, x1, y1, r, kind):
        n = max(1, int(math.ceil(math.hypot(x1 - x0, y1 - y0) / step)))
        for i in range(n + 1):
            note(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, r, kind)

    def inside(poly, px, py):
        hit = False
        for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
            if (ay > py) != (by > py) and px < ax + (py - ay) * (bx - ax) / (by - ay):
                hit = not hit
        return hit

    def shoelace(poly):
        return abs(sum(ax * by - bx * ay for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]))) / 2

    x = y = 0.0
    regions, big, max_area, in_macro = 0, 0, 0.0, False
    for raw in text.splitlines():
        s = raw.strip()
        if in_macro:                                   # aperture macro body, up to the closing %
            in_macro = not s.endswith("%")
            continue
        if s.startswith("%AM"):
            in_macro = not s.endswith("%")
            continue
        if s == "%LPD*%":
            dark = True
            continue
        if s == "%LPC*%":
            dark = False
            continue
        if s == "G36*":
            region, edges = [], []
            continue
        if s == "G37*":
            if dark and region and len(region) > 2:
                regions += 1
                for hx, hy in npth:
                    if inside(region, hx, hy):
                        raise ValueError("%s: a dark region covers the non-plated hole at (%.3f, %.3f)" % (ext, hx, hy))
                # fix check 2026-12-25: Altium writes every teardrop as a region too (0.6 mm2 at most here), so only
                # regions of 1 mm2 or more are pour ("fill", "npth"); the small ones count as copper ("all") only
                area = shoelace(region)
                kind = "fill" if area >= 1.0 else "small"
                if kind == "fill":
                    big += 1
                    max_area = max(max_area, area)
                for e in edges:
                    segment(*e, 0.0, kind)
            region = None
            continue
        m = re.fullmatch(r"(?:G54)?D(\d+)\*", s)
        if m and int(m.group(1)) >= 10:
            cur = int(m.group(1))
            continue
        m = re.fullmatch(r"(?:X(-?\d+))?(?:Y(-?\d+))?D0([123])\*", s)
        if not m:
            # everything else must be a comment, a header or an aperture definition; anything that could move the
            # position or draw (arcs, step-repeat, mirroring, unknown words) stops the measurement
            if not (s == "" or s.startswith("G04") or s in ("G01*", "G71*", "G75*", "M02*") or
                    re.fullmatch(r"%(MOMM|FSLAX44Y44|ADD\d+[A-Z][A-Z0-9]*(?:,[\d.X]+)?)\*%", s) or
                    re.fullmatch(r"%TF[^%]*\*%", s)):
                raise ValueError("%s: outer_copper_edge() does not handle %r" % (ext, s[:60]))
            continue
        nx = int(m.group(1)) / 1e4 if m.group(1) else x
        ny = int(m.group(2)) / 1e4 if m.group(2) else y
        op = m.group(3)
        if region is not None and op in ("1", "2"):
            region.append((nx, ny))
        if dark and op == "1":
            if region is not None:
                edges.append((x, y, nx, ny))
            else:
                kind, hx, hy = ap[cur]
                if kind != "C":
                    raise ValueError("%s draws with a non-round aperture D%d" % (ext, cur))
                segment(x, y, nx, ny, hx, "draw")
        elif dark and op == "3":
            kind, hx, hy = ap[cur]
            if kind == "C":
                note(nx, ny, hx, "flash")
            else:
                c = [(nx - hx, ny - hy), (nx + hx, ny - hy), (nx + hx, ny + hy), (nx - hx, ny + hy)]
                for (ax, ay), (bx, by) in zip(c, c[1:] + c[:1]):
                    segment(ax, ay, bx, by, 0.0, "flash")
        x, y = nx, ny
    if big < 10 or max_area < 20.0 or \
            any(best[k][1] is None for k in ("fill", "all", "window") + (("npth",) if npth else ())):
        raise ValueError("%s: %d dark regions, %d of 1 mm2 or more, the largest %.1f mm2; outer_copper_edge() measured %s, "
                         "so the fill was not seen" % (ext, regions, big, max_area, best))
    return best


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


def site_key(pairs):
    """offset_drill_pairs() as a set that can be compared between two boards: {((x, y, span), (x, y, span))}"""
    return Counter(frozenset(((round(a["x"], 3), round(a["y"], 3), a["span"]),
                              (round(b["x"], 3), round(b["y"], 3), b["span"]))) for _, a, b in pairs)


def rev3_figures():
    """Rev 3's released board (read_board) and its fab_facts.json, both pinned, and checked against each other."""
    for path, ok in ((REV3_PCB, lambda p: md5(p) == REV3_PCB_MD5), (REV3_FACTS, lambda p: hashlib.sha256(open(p, "rb").read().replace(b"\r\n", b"\n")).hexdigest().upper() == REV3_FACTS_SHA256)):
        if not os.path.isfile(path) or not ok(path):
            raise ValueError("Rev_3/%s is missing or not the released 2026-12-16 one: the notes' figures of Rev 3 come "
                             "from it" % os.path.relpath(path, REV3).replace(os.sep, "/"))
    W = json.load(open(REV3_FACTS, encoding="utf-8"))
    B = fab_facts.read_board(REV3_PCB)
    spans = Counter(v["span"] for v in B["vias"])
    lasers = sum(spans[s] for s in (fab_facts.T12, fab_facts.T23, fab_facts.T45, fab_facts.T56))
    if (lasers, spans[fab_facts.THRU], spans[fab_facts.T34]) != (W["laser_total"], W["through_total"], W["buried_total"]):
        raise ValueError("Rev_3/tools/fab_facts.json does not describe Rev 3's board %s" % REV3_PCB_MD5[:8])
    return B, W


def q6_strips(F):
    """Measure the plane strips on this data's G1 and G4; ValueError unless Q6_STRIPS holds and none is under 3 mil."""
    x0, y0, x1, y1 = F["u1_box"]
    l2, l5 = (plane_gaps.strips(out(BASE + "." + ext)) for ext in ("G1", "G4"))
    got = (min(d for d, x, y in l2 if x0 <= x <= x1 and y0 <= y <= y1), l5[0][0])
    if any(abs(a - b) > 0.0002 for a, b in zip(got, Q6_STRIPS)):
        raise ValueError("Q6_STRIPS is %s, measured %s: enter the measured values" % (Q6_STRIPS, got))
    if min(l2[0][0], l5[0][0]) < 0.0762:
        raise ValueError("a plane strip of %.4f mm is under 0.0762 mm; rewrite Q6 and the assembly notes' point G"
                         % min(l2[0][0], l5[0][0]))


def tight_mask_openings(B):
    """{side: [(gap, opening)]}: mask openings closer than PCBWay's 0.035 mm registration to a track or via land of
    another net on their side (fix check of 2026-12-16: not only on 0201 and 0402 pads)."""
    found = {}
    for side, ext in (("Top", "GTS"), ("Bottom", "GBS")):
        pads = [p for p in B["pads"] if fab_facts.pad_on_layer(p, side)]
        rows = []
        for o in fab_facts.mask_openings(out(BASE + "." + ext)):
            pad = next(p for p in pads if abs(p["x"] - o["x"]) < 0.002 and abs(p["y"] - o["y"]) < 0.002)
            hx, hy, x, y = o["hx"], o["hy"], o["x"], o["y"]
            box = [(x - hx, y - hy, x + hx, y - hy), (x + hx, y - hy, x + hx, y + hy), (x + hx, y + hy, x - hx, y + hy),
                   (x - hx, y + hy, x - hx, y - hy)]
            reach = max(hx, hy) + o["r"] + 0.1
            best = 9.0
            for t in B["tracks"]:
                if t["layer"] != side or (t["net"] == pad["net"] and t["net"]) or \
                        min(t["x1"], t["x2"]) > x + reach + 1 or max(t["x1"], t["x2"]) < x - reach - 1 or \
                        min(t["y1"], t["y2"]) > y + reach + 1 or max(t["y1"], t["y2"]) < y - reach - 1:
                    continue
                line = (t["x1"], t["y1"], t["x2"], t["y2"])
                best = min(best, min(plane_gaps._seg_seg(line, e)[0] for e in box) - o["r"] - t["width"] / 2)
            for v in B["vias"]:
                if side in v["span"] and v["net"] != pad["net"] and abs(v["x"] - x) < reach + 1 and abs(v["y"] - y) < reach + 1:
                    best = min(best, fab_facts.opening_point_dist(o, v["x"], v["y"]) - v["size"] / 2)
            if best < 0.035:
                rows.append((round(best, 4), "%s-%s" % (pad["ref"], pad["pad"])))
        found[side] = sorted(rows)
    if found["Top"][0][0] <= 0 or found["Bottom"][0][0] <= 0:
        raise ValueError("a mask opening bares copper of another net: %s %s" % (found["Top"][0], found["Bottom"][0]))
    return found


CHIP_REF = re.compile(r"(C|R|L|LD|FB)\d+$")
ARRAY_REFS = {"R1", "R4", "R34"}            # 4-resistor arrays (0402 x 4)


def tight_words(tight):
    """The parts of tight_mask_openings(): the chip classes, then every other part by its pads (fix of the release
    review 2026-12-25: a fixed list missed U4, U8 and X1)."""
    by_ref = {}
    for side in ("Top", "Bottom"):
        for _, rp in tight[side]:
            ref, pad = rp.split("-", 1)
            by_ref.setdefault(ref, []).append(pad)
    chips = sorted({r for r in by_ref if CHIP_REF.match(r) and r not in ARRAY_REFS})
    arrays = sorted((r for r in by_ref if r in ARRAY_REFS), key=lambda r: int(r[1:]))
    other = sorted(r for r in by_ref if r not in chips and r not in arrays)
    words = []
    if chips:
        words.append("chip capacitor, resistor, inductor and LED pads")
    if arrays:
        words.append("the resistor arrays " + ", ".join(arrays))
    for r in other:
        pads = sorted(set(by_ref[r]), key=lambda s: (len(s), s))
        words.append("%s %s %s" % (r, "pad" if len(pads) == 1 else "pads", ", ".join(pads)))
    return "; ".join(words)


def l5_pour_gap(B):
    """Smallest gap between an L5 track and the VCC3V3 pour it runs through (Q7)."""
    free = [t for t in B["tracks"] if t["layer"] == "L5-VCC3V3" and t["poly"] == -1]
    return min(plane_gaps.track_to_pour(out(BASE + ".G4"), free).values())


def moved_refs(a, b):
    """Parts with a pad at another place, side or name on board b than on board a; the two must hold the same parts.
    Free pads (no part, ref None: Rev 4's fiducials FD1-FD6) are left out here; free_pads() lists them."""
    P = []
    for B in (a, b):
        P.append(defaultdict(Counter))
        for p in B["pads"]:
            if p["ref"] is not None:
                P[-1][p["ref"]][(p["pad"], round(p["x"], 3), round(p["y"], 3), p["layer"])] += 1
    if set(P[0]) != set(P[1]):
        raise ValueError("parts added or removed since Rev 3: %s" % sorted(set(P[0]) ^ set(P[1])))
    return sorted((r for r in P[0] if P[0][r] != P[1][r]), key=natural)


def free_pads(B):
    """{name: (side, x, y, diameter)} of the pads that belong to no part (Rev 4: the six fiducials), copper only."""
    found = {}
    for p in B["pads"]:
        if p["ref"] is None:
            q = fab_facts.pad_view(p, p["layer"] if p["layer"] in ("Top", "Bottom") else "Top")
            found[p["pad"]] = (p["layer"], round(p["x"], 3), round(p["y"], 3), round(q["sx"], 3), round(q["sy"], 3),
                               round(p["hole"], 3))
    return found


def edge_gap(B, ref, edge, only=None):
    """Pad copper of `ref` (of its pads `only`) to a straight board edge (mm), and the y (or x) span of its pads, for
    the PANEL note. The parts measured here sit at 0/90/180/270 degrees."""
    best, along = 9.0, []
    for p in B["pads"]:
        if p["ref"] != ref or only is not None and p["pad"] not in only:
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


def mask_diff(ext):
    """(added, removed): the flashed openings of this data's mask Gerber `ext` that are not in / are only in Rev 3's
    released one, as (x, y, half x, half y, corner radius) rounded to 0.1 um."""
    key = lambda o: (round(o["x"], 4), round(o["y"], 4), round(o["hx"], 4), round(o["hy"], 4), round(o["r"], 4))  # noqa
    with zipfile.ZipFile(REV3_ZIP) as old:
        data = old.read("%s.%s" % (BASE, ext))
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "%s.%s" % (BASE, ext))
        open(path, "wb").write(data)
        was = Counter(key(o) for o in fab_facts.mask_openings(path))
    now = Counter(key(o) for o in fab_facts.mask_openings(out("%s.%s" % (BASE, ext))))
    return sorted((now - was).elements()), sorted((was - now).elements())


def check_mask_changes(B, B2, fids):
    """Rev 4's solder masks differ from Rev 3's only by the fiducial openings and C38's move (Top in, Bottom out); so
    every web the SOLDER MASK paragraph quotes (R130 / R133) is Rev 3's. Returns {side: [fiducial openings, mm]}."""
    c38 = {side: [(round(p["x"], 4), round(p["y"], 4)) for p in Bx["pads"] if p["ref"] == "C38" and p["layer"] == side]
           for side, Bx in (("Top", B), ("Bottom", B2))}
    if len(c38["Top"]) != 2 or len(c38["Bottom"]) != 2:
        raise ValueError("C38 is not a two-pad part on Top (Rev 4) and Bottom (Rev 3): %s" % c38)
    openings = {}
    for side, ext in (("Top", "GTS"), ("Bottom", "GBS")):
        added, removed = mask_diff(ext)
        fid_xy = {(round(v[1], 4), round(v[2], 4)): k for k, v in fids.items() if v[0] == side}
        new_xy = [(a[0], a[1]) for a in added]
        gone_xy = [(r[0], r[1]) for r in removed]
        want_new = set(fid_xy) | (set(c38["Top"]) if side == "Top" else set())
        want_gone = set(c38["Bottom"]) if side == "Bottom" else set()
        if sorted(new_xy) != sorted(want_new) or sorted(gone_xy) != sorted(want_gone):
            raise ValueError("%s mask against Rev 3: added %s, removed %s; expected only the fiducials %s and C38"
                             % (ext, new_xy, gone_xy, sorted(fid_xy.values())))
        for a in added:
            if (a[0], a[1]) in fid_xy:
                if a[2] or a[3]:
                    raise ValueError("fiducial %s's mask opening is not round" % fid_xy[(a[0], a[1])])
                openings[fid_xy[(a[0], a[1])]] = round(2 * a[4], 3)
    return openings


def free_texts(path):
    """Counter of (layer byte, text, x mm, y mm) of the free silkscreen texts (Top / Bottom Overlay, no owning part)
    of a PcbDoc's Texts6, as
    board_pictures.read_texts() reads the records; x / y in the file's own frame (both boards share the origin)."""
    import olefile
    import struct
    with olefile.OleFileIO(path) as ole:
        d = ole.openstream("Texts6/Data").read()
    found, i = Counter(), 0
    while i + 5 <= len(d):
        i += 1
        subs = []
        for _ in range(2):
            n = struct.unpack("<I", d[i:i + 4])[0]
            subs.append(d[i + 4:i + 4 + n])
            i += 4 + n
        b, s = subs
        txt = s[1:1 + s[0]].decode("latin-1", "replace") if s else ""
        if b[0] in (33, 34) and struct.unpack("<H", b[7:9])[0] == 0xFFFF and txt.strip():   # Top / Bottom Overlay
            found[(b[0], txt, round(struct.unpack("<i", b[13:17])[0] * 2.54e-6, 3),
                   round(struct.unpack("<i", b[17:21])[0] * 2.54e-6, 3))] += 1
    return found


def legend_minimum(path):
    """(text height, text stroke, line width) minimums in mm of the printed silkscreen (shown texts, overlay tracks
    and arcs on both overlays), read with the picture tools' overlay() (2026-12-25 layout review S16)."""
    sys.path.insert(0, os.path.join(HERE, "route", "finish", "picture"))
    import sk
    texts, lines = sk.overlay(path)
    shown = [t for t in texts if t["shown"]]
    strokes = [q["w"] for q in lines if q["kind"] == "line"]
    if not shown or not strokes:
        raise ValueError("no printed silkscreen texts or lines found")
    # the arcs (pin-1 dots) carry no width in overlay(): every round aperture of both silkscreen Gerbers counts too
    for ext in ("GTO", "GBO"):
        strokes += [float(a) for a in re.findall(r"%ADD\d+C,([\d.]+)\*%", open(out(BASE + "." + ext)).read())]
    lg = (min(t["h"] for t in shown), min(t["w"] for t in shown), min(strokes))
    if lg[0] < 0.799 or lg[1] < 0.149 or lg[2] < 0.149:
        raise ValueError("legend below PCBWay's 0.8 / 0.15 mm minimum: %s" % (lg,))
    return lg


def stack_sites(msd):
    """Sites by number of stacked drills, two or more (fab_facts max_stack_depth_sites; str or int keys)."""
    return {str(k): v for k, v in sorted(msd.items(), key=lambda kv: int(kv[0])) if int(k) >= 2}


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


# package file -> what the notes call it; FIXED ones must show Rev 3's image, MUST ones cannot
FILE_WORDS = {"GTL": "Top copper (GTL)", "G1": "L2 copper (G1)", "G2": "L3 copper (G2)", "G3": "L4 copper (G3)",
              "G4": "L5 copper (G4)", "GBL": "Bottom copper (GBL)", "GTS": "Top solder mask (GTS)",
              "GBS": "Bottom solder mask (GBS)", "GTO": "Top silkscreen (GTO)", "GBO": "Bottom silkscreen (GBO)",
              "GTP": "Top paste (GTP)", "GBP": "Bottom paste (GBP)", "GM": "board outline (GM)",
              "RoundHoles-Plated.TXT": "through drills (TXT)", "RoundHoles-NonPlated.TXT": "non-plated drills",
              "SlotHoles-Plated.TXT": "plated slots", "RoundHoles-Plated.TX3": "buried L3-L4 drills (TX3)",
              "RoundHoles-Plated.TX6": "Top-L2 lasers (TX6)", "RoundHoles-Plated.TX7": "L2-L3 lasers (TX7)",
              "RoundHoles-Plated.TX9": "L4-L5 lasers (TX9)", "RoundHoles-Plated.TX10": "L5-Bottom lasers (TX10)"}
# Rev 4: outline, mounting holes, X1's slots and the bottom silkscreen are Rev 3's; every other image must differ (the
# re-route touches all copper and every via drill file, the fiducials both masks, C38 both pastes, REV4 the top silk)
FILES_FIXED = {"GM", "RoundHoles-NonPlated.TXT", "SlotHoles-Plated.TXT", "GBO"}
FILES_MUST = set(FILE_WORDS) - FILES_FIXED


def changed_since_rev3(packaged):
    """(changed, same): the FILE_WORDS keys whose image differs from / equals Rev 3's released package. Gerbers compare as
    gerber_image(), drill files by tool sizes and hits; the LDP must be the same, the DRR changes with the counts."""
    if not os.path.isfile(REV3_ZIP) or sha256(REV3_ZIP) != REV3_ZIP_SHA256:
        raise ValueError("Rev_3/fabrication/%s is missing or not the released one: the notes' list of changed files comes "
                         "from it" % os.path.basename(REV3_ZIP))
    changed, same = [], []
    with zipfile.ZipFile(REV3_ZIP) as old:
        for key in FILE_WORDS:
            name = "%s.%s" % (BASE, key) if key in GERBER_EXTENSIONS else drill_name(key)
            a, b = old.read(name), packaged(out(name))
            if key in GERBER_EXTENSIONS:
                equal = a == b or gerber_image(a) == gerber_image(b)
            else:
                kind = FILE_TYPE.get(key, "PLATED")
                (ta, ha), (tb, hb) = excellon_bytes(a, kind), excellon_bytes(b, kind)
                by_size = [Counter((round(t[k], 3), hit) for k in h for hit in h[k]) for t, h in ((ta, ha), (tb, hb))]
                equal = by_size[0] == by_size[1]
            (same if equal else changed).append(key)
        if old.read(BASE + ".LDP") != packaged(out(BASE + ".LDP")):
            raise ValueError("the drill-pair layer map (LDP) changed since Rev 3")
    return changed, same


def check_changed(changed):
    """The images that cannot and that must differ from Rev 3's (stale or wrong CAM files stop here)."""
    if FILES_FIXED & set(changed) or not FILES_MUST <= set(changed):
        raise ValueError("CAM files against Rev 3's package: changed %s; %s must not change, %s must" % (
            changed, sorted(FILES_FIXED), sorted(FILES_MUST)))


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


def build_notes(F, drc, sha, pcb_md5, csv_name, mating, mount_holes, changed, same):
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
    # Rev 4: what is new is measured against Rev 3's released board (REV3_PCB), not typed
    B2, F2 = rev3_figures()
    offs2 = offset_drill_pairs(B2)
    was_keys = {frozenset((x, y) for x, y, _ in key) for key in site_key(offs2)}
    now_keys = {frozenset((x, y) for x, y, _ in key) for key in site_key(offs)}
    new_offs = []
    for key in sorted(now_keys - was_keys, key=sorted):
        (ax, ay), (bx, by) = sorted(key)
        gap = min(g for g, a, b in offs if {(round(a["x"], 3), round(a["y"], 3)), (round(b["x"], 3), round(b["y"], 3))}
                  == set(key))
        new_offs.append("%s beside %s, %.3f mm" % (site_text(B, ax, ay), site_text(B, bx, by), gap))
    gone_offs = len(was_keys - now_keys)
    msd = F["stacked"]["max_stack_depth_sites"]
    four_drill_sites = msd.get(4, msd.get("4"))   # int keys live, str keys in fab_facts.json
    if not four_drill_sites:
        raise ValueError("no four-drill stacked sites measured: %s" % msd)
    off_min = offs[0]
    if off_min[0] >= 0:
        raise ValueError("no offset drill pair overlaps in plan view any more: update Q3's wording")
    x3_vip = sorted({(e["pad"], e["side"], e["span"]) for e in F["via_in_pad"] if e["ref"] == "X3"},
                    key=lambda t: natural(t[0]))
    if any((s, span) != ("Bottom", "L5-Bot") for _, s, span in x3_vip):
        raise ValueError("X3's in-pad vias are not all L5-Bottom lasers on the Bottom: %s; rewrite VIA-IN-PAD" % x3_vip)
    # Rev 4: C38 is the only part that moved (finishing pass, beside Q1); the fiducials are free pads, new
    moved = moved_refs(B2, B)
    if moved != ["C38"]:
        raise ValueError("parts moved since Rev 3: %s; the notes say C38 only" % moved)
    c38 = sorted({p["layer"] for p in B["pads"] if p["ref"] == "C38"}), sorted({p["layer"] for p in B2["pads"]
                                                                                if p["ref"] == "C38"})
    if c38 != (["Top"], ["Bottom"]):
        raise ValueError("C38 is on %s (Rev 3: %s); change entry (3) says Bottom -> Top" % c38)
    fids, fids2 = free_pads(B), free_pads(B2)
    if fids2 or sorted(fids) != ["FD%d" % i for i in range(1, 7)] or \
            any(v[3:] != (1.0, 1.0, 0.0) for v in fids.values()) or \
            sorted(v[0] for v in fids.values()) != ["Bottom"] * 3 + ["Top"] * 3:
        raise ValueError("free pads: %s (Rev 3: %s); change entry (3) describes FD1-FD6, three 1.0 mm dots per side"
                         % (fids, fids2))
    fid_mask = check_mask_changes(B, B2, fids)
    # release review 2026-12-25 (DFM-1/DFM-5): no track wider than the rule within 0.05 mm of a covered pad's opening
    wide = neck_plan.remaining(B)
    if wide:
        raise ValueError("tracks still too wide at small pads (tools/route/neck/neck_plan.py): %s" % wide)
    # Rev 4: the outer GND fill against the edge, the tab windows and the non-plated holes, from GTL / GBL
    npth_xy = [(p["x"], p["y"]) for p in B["pads"] if p["hole"] > 2.0]
    npth_r = {p["hole"] / 2 for p in B["pads"] if p["hole"] > 2.0}
    if len(npth_xy) != 4 or len(npth_r) != 1:
        raise ValueError("expected four 2.50 mm non-plated holes, found %d (radii %s)" % (len(npth_xy), npth_r))
    npth_r = npth_r.pop()
    fill = {ext: outer_copper_edge(ext, npth_xy) for ext in ("GTL", "GBL")}
    fill_edge = min(fill[e]["fill"][0] for e in fill)
    fill_window = min(fill[e]["window"][0] for e in fill)
    fill_npth = min(fill[e]["npth"][0] for e in fill)
    if fill_edge < 0.39 or fill_window < 0.99 or fill_npth < 2.49:
        raise ValueError("outer GND fill: %.3f mm from the edge, %.3f mm in a tab window, %.3f mm from a non-plated "
                         "hole centre; the notes promise 0.40 / 1.00 / 2.50 (%s)" % (fill_edge, fill_window, fill_npth, fill))
    # Rev 4: the free silkscreen texts are Rev 3's except the revision mark, "A7" (moved east for FD1), the header
    # labels that lost their "D" (each re-centred on its pin: east, same row) and SCL (west, same row)
    t3, t4 = free_texts(REV3_PCB), free_texts(PCB)
    gone, new = sorted((t3 - t4).elements()), sorted((t4 - t3).elements())
    if sorted(g[1] for g in gone) != sorted([OLD_SILK_REVISION, "A7", "SCL"] + list(SILK_RELABEL)) or \
            sorted(n[1] for n in new) != sorted([SILK_REVISION, "A7", "SCL"] + list(SILK_RELABEL.values())):
        raise ValueError("free silk texts against Rev 3: gone %s, new %s; entry (5) says REV3 -> REV4, A7 and SCL moved "
                         "and %s renamed" % (gone, new, ", ".join("%s -> %s" % kv for kv in SILK_RELABEL.items())))
    moved = {}
    for old_txt, new_txt in [("A7", "A7"), ("SCL", "SCL")] + list(SILK_RELABEL.items()):
        was, now = [g for g in gone if g[1] == old_txt][0], [n for n in new if n[1] == new_txt][0]
        moved[old_txt] = now[2] - was[2]
        if now[0] != was[0] or abs(now[3] - was[3]) > 0.001:
            raise ValueError("%s -> %s left its layer or row (%s -> %s); entry (5) says same row" % (old_txt, new_txt, was, now))
    a7_shift, scl_shift = moved["A7"], -moved["SCL"]
    # the rest of entry (5): U1's designator hidden, X5's stub gone (the 0.15 mm dot line: legend_minimum())
    sys.path.insert(0, os.path.join(HERE, "route", "finish", "picture"))
    sys.path.insert(0, os.path.join(HERE, "route", "silk_fix"))
    import sk
    import plan_silk   # the stroke-font model that matched the released GTO ink to 0.0006 mm
    s_texts, s_lines = sk.overlay(PCB)
    for label, pin_x in SILK_PIN_X.items():
        t = [q for q in s_texts if q["text"] == label and q["ref"] is None and q["layer"] == "Top Overlay" and q["shown"]]
        if len(t) != 1 or t[0]["rot"] != 0 or t[0]["mirror"]:
            raise ValueError("expected one upright free Top Overlay text %r, found %d" % (label, len(t)))
        ink = plan_silk.box(plan_silk.strokes(label, t[0]["x"], t[0]["y"], t[0]["h"], t[0]["w"]))
        want = pin_x - (SCL_INK_WEST if label == "SCL" else 0.0)
        if abs((ink[0] + ink[2]) / 2 - want) > 0.01:
            raise ValueError("the ink of %r is centred at %.3f mm, entry (5) says %.3f (its pin%s)"
                             % (label, (ink[0] + ink[2]) / 2, want, " - 0.25" if label == "SCL" else ""))
    if [t for t in s_texts if t["ref"] == "U1" and t["shown"]] or \
            [q for q in s_lines if q["ref"] == "X5" and q["kind"] == "line" and abs(q["x1"] - 45.37) < 0.01
             and abs(q["x2"] - 45.37) < 0.01 and min(q["y1"], q["y2"]) > 7.0 and max(q["y1"], q["y2"]) < 7.6]:
        raise ValueError("U1's designator is printed or X5's outline stub at x 45.37 is back; entry (5) says both are gone")
    if not 0.1 < a7_shift < 2.0 or not 0.1 < scl_shift < 0.5 or not all(0.2 < moved[k] < 0.6 for k in SILK_RELABEL):
        raise ValueError("A7 / SCL / relabel shifts %s do not match entry (5): A7 east, SCL west, labels east "
                         "by half a D" % moved)
    # PANEL: the parts beside the left and right edges. 2026-12-06: the whole right short edge stays free of tabs
    # (owner decision 2026-12-04): X3's card opening and the side it faces come from the mating gate, the X3 contact
    # tails, X5 and C11 from their pads.
    import mating_gate
    try:
        x3_word, x3_gate = mating_gate.opening_edge(mating, "X3")
    except RuntimeError as exc:
        raise ValueError(str(exc)) from None
    if x3_gate["edge"] != "E" or x3_gate["edge_span"] != "short" or x3_gate["side"] != "Bottom":
        raise ValueError("X3 no longer opens toward the right short edge from the Bottom: rewrite the PANEL and X3 texts")
    if x3_gate["pattern"] != X3_PATTERN:
        raise ValueError("X3 is %s; the Rev 3 notes describe %s" % (x3_gate["pattern"], X3_PATTERN))
    # Rev 3: the housing front stands on or past the edge (positive = past it); the card end from mating.json card_out
    x3_front = max(x3_gate["face_out"])
    card_out = mating_gate.load_table()["footprints"][X3_PATTERN]["card_out"]
    if abs(x3_front + card_out["ejected"] - x3_gate["grip_out"]) > 0.002:
        raise ValueError("X3's card end: gate %s, mating.json %s past the front" % (x3_gate["grip_out"], card_out))
    x3_shell = edge_gap(B, "X3", "right", ("G1", "G2"))[0]
    x3_contacts, x3_y = edge_gap(B, "X3", "right", tuple("12345678"))
    x5, x5_y = edge_gap(B, "X5", "right")
    c11, c11_y = edge_gap(B, "C11", "right")
    c168, c168_y = edge_gap(B, "C168", "left")
    c161, c161_y = edge_gap(B, "C161", "left")
    if not (CORNER_R < min(c11_y + x3_y + x5_y) <= max(c11_y + x3_y + x5_y) < OUTLINE[3] - CORNER_R
            and 7.3 < min(c168_y + c161_y) <= max(c168_y + c161_y) < 20.3) \
            or not 0 <= x3_front <= 0.30 or not 0 < x3_shell < x3_contacts:
        raise ValueError("C11 / X3 / X5 / C168 / C161 left the PANEL note's edge stretches")
    for ys in (c11_y, c168_y, c161_y):
        if max(ys) - min(ys) > 0.001:
            raise ValueError("C11 / C168 / C161 no longer perpendicular to the edge")
    # 2026-12-11 tape-out fixes: U2's exposed pad and its nine lasers must still be as released on Rev 2 and Rev 3
    ep = [e for e in F["via_in_pad"] if (e["ref"], e["pad"]) == ("U2", "EP")]
    if (len(ep) != 9 or {(e["side"], e["span"], e["hole"], e["land"], e["pad_net"], e["via_net"], e["position"])
                         for e in ep} != {("Top", "Top-L2", 0.15, 0.3, "GND", "GND", "hole in pad")}):
        raise ValueError("U2-EP no longer carries nine 0.15/0.30 Top-L2 GND lasers: update the U2 check")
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
    if sorted((e["via_x"], e["via_y"]) for e in F2["via_in_pad"] if (e["ref"], e["pad"]) == ("U2", "EP")) != \
            sorted((e["via_x"], e["via_y"]) for e in ep):
        raise ValueError("U2-EP's lasers moved since Rev 3: the U2 check and Q3 / Q5 describe them as released")
    import olefile
    with olefile.OleFileIO(PCB) as ole:
        texts = ole.openstream("Texts6/Data").read()
    if texts.count(SILK_REVISION.encode()) != 1 or OLD_SILK_REVISION.encode() in texts:
        raise ValueError("the silkscreen revision mark is not %s once (%d found, %s %d times): change it on the board"
                         % (SILK_REVISION, texts.count(SILK_REVISION.encode()), OLD_SILK_REVISION,
                            texts.count(OLD_SILK_REVISION.encode())))
    q6_strips(F)
    tight = tight_mask_openings(B)
    l5_pour = l5_pour_gap(B) if l5_tracks else None
    # Rev 4: GTS changed, but check_mask_changes() proved that only the fiducial and C38 openings differ, so the webs
    # beside R130 / R133 quoted in SOLDER MASK are Rev 3's (R130-R133 did not move: moved_refs)
    # PANEL (2026-12-11): the top-edge stretch kept free of tabs, measured, and the corner tab windows kept clear
    top_parts = {}
    for ref in ("C80", "X4", "L1", "R115"):
        g, xs = edge_gap(B, ref, "top")
        if not 5.2 < min(xs) <= max(xs) < 15.7 or g > 1.0:
            raise ValueError("%s left the PANEL note's top-edge stretch x 5.2-15.7 mm" % ref)
        top_parts[ref] = g
    c80_y = [p["y"] for p in B["pads"] if p["ref"] == "C80"]
    if len(c80_y) != 2 or abs(c80_y[0] - c80_y[1]) < 0.5:
        raise ValueError("C80 is no longer perpendicular to the top edge")
    for edge, spans_ in TAB_WINDOWS.items():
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

    P("ASAR A7 FEATHER REV 4 - PCBWAY FABRICATION NOTES - *** PROVISIONAL ***")
    P("Revision: %s  (silkscreen \"ASAR A7\" and \"%s\")" % (REVISION, SILK_REVISION))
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
    import release_body_gate
    para("This data set is Rev 4 of the board, issued on %s. It replaces every Rev 1, "
         "Rev 2 and Rev 3 package (the last one is the Rev 3 package of %s); do not mix files "
         "of different packages. The names of the zip, these notes and the via-in-pad table "
         "start with %s_. Outline, stack (1080 outer prepregs, Q2), via classes, minimum "
         "track and gap, the hole-clearance rules (plus the new rule for the GND fill, change "
         "2) and the microSD socket X3 are Rev 3's. "
         "Changes from the Rev 3 package of %s:"
         % (RELEASE_DATE, REV3_RELEASE_DATE, RELEASE_PREFIX, REV3_RELEASE_DATE))
    arrow = lambda a, b: "%d, unchanged" % a if a == b else "%d -> %d" % (a, b)  # noqa: E731
    four2 = stack_sites(F2["stacked"]["max_stack_depth_sites"]).get("4", 0)
    para("(1) The routing is redrawn: every track on Top, L3, L4 and Bottom now runs at 0, "
         "45 or 90 degrees, with fewer layer changes. L2 and L5 stay solid GND and VCC3V3 "
         "pours; only their clearance holes follow the vias. Laser microvias %s (0.15 mm: "
         "%s), through vias %s, buried L3-L4 vias %s; sites with four stacked drills %s "
         "(Q3); via-in-pad contacts %s (VIA-IN-PAD). Offset drill site pairs in different "
         "laminations: %d new, %d gone (Q3). Across the solder-mask opening of each pad, the "
         "tracks into the bottom-side 0201 parts %s are at most %.2f mm wide, and a track "
         "wider than the mask opening of a fine-pitch pin of %s is narrowed to the pin "
         "width; the wider copper starts outside the opening."
         % (arrow(F2["laser_total"], F["laser_total"]), arrow(F2["lasers_015"], F["lasers_015"]),
            arrow(F2["through_total"], F["through_total"]), arrow(F2["buried_total"], F["buried_total"]),
            arrow(four2, four_drill_sites), arrow(F2["via_in_pad_summary"]["entries"], vs["entries"]),
            len(new_offs), gone_offs, ", ".join(sorted(neck_plan.PARTS_0201, key=natural)), neck_plan.NECK_0201,
            ", ".join(neck_plan.FINE_PITCH)), "  ")
    para("(2) Top and Bottom now carry a GND copper fill, every piece tied to L2 (by its own "
         "vias, except one 5.4 mm2 Bottom piece beside X3 that joins pad X3-B, which has its own "
         "via column), and Bottom a VCC1V0 copper area between the core regulator and the FPGA. "
         "The fill stops %.2f mm from the board edge and %.2f mm from the centres of the "
         "non-plated holes; along each panel tab window (PANEL) it is pulled back to %.2f mm "
         "from the edge, and past the window ends it returns to %.2f mm. It joins GND pads "
         "through thermal-relief spokes, except %s, which connect directly. Teardrops are "
         "added where tracks meet vias and drilled pads, on all layers."
         % (fill_edge, fill_npth, fill_window, fill_edge, solid_gnd_text()), "  ")
    para("(3) The 0201 capacitor C38 moved from the Bottom to the Top, beside the oscillator "
         "Q1 (assembly CPL); every other part is where Rev 3 had it. Six fiducials are new: "
         "%s on Top and %s on Bottom, each a round %.2f mm bare copper dot with no hole, no "
         "net and no paste, in a round mask opening of %s mm. They are not parts, so they are "
         "in neither the CPL nor the BOM; the assembly notes list their positions."
         % ("/".join(k for k in sorted(fids) if fids[k][0] == "Top"),
            "/".join(k for k in sorted(fids) if fids[k][0] == "Bottom"), fids["FD1"][3],
            " or ".join("%.1f" % d for d in sorted(set(fid_mask.values()), reverse=True))), "  ")
    # Rev 3: the fastener keepout (Level 1, docs/mounting_holes.md) and X3's dated exception, from release_body_gate
    para("(4) As in Rev 3, the 2.5 mm radius around the four mounting-hole centres stays "
         "free of outer copper and parts, except at two holes on the bottom side, where X3's "
         "pads and housing reach into it; every track, via and pad is at least %.3f mm from a "
         "non-plated hole wall (Q5). %s This applies to your support pins and fixtures too."
         % (np_min, release_body_gate.hardware_text(mount_holes)), "  ")
    words = lambda keys: ", ".join(FILE_WORDS[k] for k in keys)  # noqa: E731
    para("(5) The top silkscreen revision mark is now \"%s\", and the free top text "
         "\"A7\" moved %.2f mm east to make room for FD1. The header pin labels lost "
         "their \"D\" (%s on the 12-pin row, %s on the 16-pin row), each centred on its pin, and "
         "\"SCL\" moved %.2f mm west to open the gap to \"SDA\". U1's designator is no "
         "longer printed, the LD1 and LD2 polarity dots are redrawn with a 0.15 mm line (same "
         "0.25 mm outside diameter), and a 0.4 mm stub of X5's outline is gone. The bottom "
         "silkscreen is unchanged."
         % (SILK_REVISION, a7_shift, ", ".join(v for k, v in SILK_RELABEL.items() if k != "D4"),
            SILK_RELABEL["D4"], scl_shift), "  ")
    para("Files whose image differs from the Rev 3 package: %s, and the drill report (DRR). "
         "Same image: %s; the layer map (LDP) is identical."
         % (words(changed), words(same)))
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
         "L5-L6): all %d 0.10 mm lasers cross one of them, and at 0.080 mm a 0.10 mm "
         "laser is exactly at the 0.8:1 limit, so a resin-rich 1080 that presses "
         "thicker breaks it. Please state the pressed thickness of each prepreg in the "
         "stack-up file."
         % (l10["total"], vg.get(("Top-L2", 0.1, 0.25), 0), vg.get(("L2-L3", 0.1, 0.25), 0),
            vg.get(("L4-L5", 0.1, 0.25), 0), vg.get(("L5-Bot", 0.1, 0.25), 0), l10["total"]), "    ")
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
         "of Q5 and never meet in the board. In plan view %d such drill pairs, at %d site "
         "pairs (Rev 3: %d drill pairs at %d site pairs), come closer than 0.24 mm edge to "
         "edge, %d of the drill pairs overlapping (by up to %.3f mm: %s over %s). Site pairs "
         "new in Rev 4: %s; %d of Rev 3's site pairs %s gone. "
         "Please confirm that your CAM accepts these as "
         "drawn, as for the stacks above, or say what plan-view spacing you need."
         % (len(offs), len(now_keys), len(offs2), len(was_keys), sum(1 for g, _, _ in offs if g < 0), -off_min[0],
            site_text(B, off_min[1]["x"], off_min[1]["y"]), site_text(B, off_min[2]["x"], off_min[2]["y"]),
            "; ".join(new_offs) or "none", gone_offs, "is" if gone_offs == 1 else "are"), "    ")
    P("")
    P("Q4  Mechanical vias built as drawn, lands not enlarged.")
    para("Buried L3-L4: 0.15 mm drill in a 0.27 mm land, %d vias, plus %d in a 0.30 mm "
         "land (%s) = %d [enquiry: 230]. Through: 0.20 mm drill in a 0.35 mm land, %d "
         "vias [enquiry: 169]. %d buried vias sit under U1 balls. The clearance rule to "
         "these lands is 0.0762 mm and tracks run close to it, so the lands cannot be "
         "enlarged. PCBWay accepted the buried 0.15 / 0.27 mm as drawn on 2026-11-30: "
         "keep the 0.27 mm land. The buried vias are resin-filled, so their finished diameter "
         "is not critical: please use your smallest bit, 0.15 mm if you can (a 0.20 mm bit "
         "would leave only a 0.035 mm ring), and tell us the bit for the 0.15/0.27 buried "
         "and for the 0.20/0.35 through vias. Please confirm both via types on this data."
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
         "0.25 mm, tracks, vias and pads), 0.40 mm to the L2/L5 plane pours (rule "
         "Clearance_Plane_NPTH) and %.2f mm to the Top/Bottom GND fill (its rule: "
         "0.40 mm, TRACK AND SPACE); all pass DRC [enquiry: 0.086 / 0.25]."
         % (hw["laser"]["gap"], hw["buried"]["gap"], hw["through_via"]["gap"], F["npth_to_track"]["gap"],
            F["npth_to_via_land"], np_pad, fill_npth - npth_r), "    ")
    P("")
    P("Q6  Plane copper between clearance holes.")
    para("Between adjacent via-in-pad balls of U1 the L2 GND plane keeps strips of "
         "about 0.09 mm, the narrowest %.4f mm on this data's G1. The L5 VCC3V3 plane "
         "keeps a few such strips too, the narrowest %.4f mm on G4, and both planes have "
         "strips of about 0.086 mm between the X2 pins and the board edge. None on either plane is under 0.0762 mm. No connection depends on "
         "any of these strips: PCBWay may clear any strip on L2 or L5 below its minimum."
         % Q6_STRIPS, "    ")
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
         "%.4f mm, L4 %.4f mm. (c) Over most of the board the L2 and L5 pours run at 0.0762 "
         "mm from the lands of other nets%s. Please state the finished copper thickness "
         "of L2 to L5 after the fill plating, and say if any layer needs thinner copper for "
         "3/3 mil. Same-net gaps under 0.0762 mm, if your CAM finds any, may be filled or "
         "left as drawn."
         % (", ".join("%s %.4f mm%s" % (k, v, " (to lands and tracks)" if k == "L5-VCC3V3" else "")
                      for k, v in sp["by_layer"].items() if v < 9),
            F["track_to_u1_land_min"], sum(tent["Top"]["u1_openings"].values()),
            F["track_to_laser_land_min"]["L3-SIG"], F["track_to_laser_land_min"]["L4-SIG"],
            "; the L5 pour is %.4f mm from the L5 tracks" % l5_pour if l5_tracks else ""), "    ")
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
             "releases before 2026-11-23: 102; Rev 3: 0]: every one was moved out of its pad or replaced by "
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
         "parts, including the series resistors R122-R126 beside U3): an open or "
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
    P("Q11 Bow and twist: 0.5 % maximum (since Rev 3).")
    para("The housing of the microSD socket X3 is 13 mm long and needs a flat seat on the "
         "bottom side. Please confirm 0.5 % maximum, measured on the finished board, or state "
         "your limit.", "    ")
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
    P("Bow and twist: 0.5 % maximum (Q11)")
    P("Outline tolerance: +/-0.10 mm (routed), or state your limit")
    P("Acceptance: IPC-6012 Class 2; 100 % electrical test against the net list extracted")
    P("  from these Gerber and drill files")
    P("Finished hole sizes: 1.00 mm round, 0.50 x 1.20 mm slots, 2.50 mm non-plated; please")
    P("  state your tolerance for each")
    P("Markings: no order number, date code or logo on the board; on the panel rails only")
    P("Material: Shengyi S1000-2M, Tg 180")
    P("Surface finish: ENIG")
    P("Solder mask: green;  Silkscreen: white")
    lg = legend_minimum(PCB)
    P("Legend: smallest text %.2f mm high with a %.2f mm stroke, smallest line %.2f mm; please"
      % lg)
    P("  print it as drawn (no rescaling) and clip it only where it would land on exposed copper")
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
         "accepted as drawn on 2026-11-30: do not enlarge the lands, and tell us the bit "
         "you use (Q4). Fill and planarize every receiving microvia "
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
    para("The L2/L5 plane pours are pulled back 0.40 mm, the Top/Bottom GND fill %.2f mm, "
         "and tracks, vias and pads at least 0.25 mm, from all %d non-plated holes (Q5). In "
         "the Gerbers each non-plated hole is also a copper flash of exactly the hole "
         "size on all six copper layers (no annular ring); drilling the hole non-plated "
         "removes it." % (fill_npth - npth_r, len(F["npth"])), "    ")
    P("")
    P("TRACK AND SPACE")
    P("  Minimum designed track: %.4f mm (3 mil), used on Top, L3, L4 and Bottom." % F["track_min_width_routed"])
    P("  Clearance rules (all pass DRC):")
    gaps = {"Clearance": "0.0762 mm  all copper, all layers (global)",
            "Clearance_SDRAM_INNER": "0.10 mm    SDRAM data/address/control nets on L3/L4",
            "Clearance_SDRAM_CLK": "0.20 mm    SDRAM-CLK on L3/L4",
            "Clearance_Plane_ThruVia": "0.175 mm   L2/L5 plane pours to through vias",
            "Clearance_Plane_NPTH": "0.40 mm    L2/L5 plane pours to the non-plated holes",
            "Clearance_NPTH_Track": "0.25 mm    tracks, vias and pads to the non-plated holes",
            # Rev 4 finishing pass (docs/finishing_pass.md)
            "Clearance_GND_FILL": "0.20 mm    Top/Bottom GND fill to all other copper",
            "Clearance_GND_FILL_TH": "0.25 mm    Top/Bottom GND fill to through-hole pins",
            "Clearance_GND_FILL_SENS": "0.30 mm    Top/Bottom GND fill to the USB pair, XADC/reference nets, switch nodes",
            "Clearance_GND_FILL_X2": "0.30 mm    Top/Bottom GND fill to the X2 header pins",
            "Clearance_GND_FILL_NPTH": "0.40 mm    Top/Bottom GND fill to the non-plated holes (%.2f mm as drawn)"
                                       % (fill_npth - npth_r),
            "Clearance_VCC1V0_AREA": "0.20 mm    Bottom VCC1V0 area to all other copper",
            "Clearance_VCC1V0_AREA_SENS": "0.30 mm    Bottom VCC1V0 area to the USB pair, XADC/reference nets, switch nodes",
            "Clearance_FIDUCIAL_COPPER_1": "0.55 mm    all copper to the fiducial dot FD1",
            "Clearance_FIDUCIAL_COPPER_2": "0.35 mm    all copper to the fiducial dots FD2 and FD3",
            "Clearance_FIDUCIAL_COPPER_3": "0.55 mm    all copper to the fiducial dots FD4, FD5 and FD6",
            "Clearance_FIDUCIAL_FILL_TOP": "0.55 mm    Top GND fill to FD1-FD3",
            "Clearance_FIDUCIAL_FILL_BOTTOM": "0.75 mm    Bottom GND fill to FD4-FD6"}
    for r in F["clearance_rules"]:
        text = gaps.get(r["name"])
        if text is None:
            raise ValueError("clearance rule %s (%s) has no notes text: add it to gaps" % (r["name"], r["gap"]))
        if text is not None:
            # the text must state the rule's own value (Rules6 stores mm or mil)
            g = r["gap"]
            g_mm = float(g[:-2]) if g.endswith("mm") else float(g[:-3] if g.endswith("mil") else g) * 0.0254
            if abs(g_mm - float(text.split()[0])) > 0.0006:
                raise ValueError("rule %s is %s, the notes say %s" % (r["name"], g, text))
        P("    " + text)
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
    x3_mask = exp_mm.pop(("X3",), None)     # Rev 2's rule for the Hirose pads; it may stay or go on Rev 3
    if exp_mm != {("R130", "R133"): 0.035, ("C3",): 0.02, ("U2",): 0.035, ("U1",): 0.0, "All": 0.05} \
            or abs(sliver - 0.1) > 0.0006 or x3_mask not in (None, 0.04):
        raise ValueError("solder-mask rules changed, update the notes: %s, sliver %.4f" % (exp_mm, sliver))
    para("Mask openings are the pad plus 0.05 mm per side, except U1 1:1 (BGA U1), "
         "C3 0.02 mm, U2 0.035 mm, " + ("X3 0.04 mm, " if x3_mask else "") + "R130 and R133 0.035 mm, and the "
         "fiducials FD1-FD6 (round openings around 1.00 mm dots, see below); minimum "
         "mask web 0.10 mm (DRC rule, passes). R130 and R133 are 0201 series "
         "resistors beside U3 whose openings are reduced so that the webs R130-2 / "
         "R133-1 (0.105 mm) and R132-2 / R133-1 (0.108 mm) stay: keep these webs, do not "
         "gang or remove them. With your +/-0.035 mm mask registration the mask may "
         "cover up to 0.035 mm of a land edge on one side where the opening is 1:1 or "
         "reduced (U1, C3, U2, " + ("X3, " if x3_mask else "") + "R130, R133); that is acceptable. Do not enlarge the "
         "U1 openings. %d openings (%d Top, %d Bottom: %s) come closer than 0.035 mm to a track or "
         "via land of another net, %.3f mm at the least. Wherever your registration could bare "
         "that copper, reduce the opening, to not less than 0.02 mm per side, or round its "
         "corners. Do not bare copper of another net beside a pad. The fiducials have round "
         "openings of %s around their 1.00 mm copper dots: keep them as drawn."
         % (len(tight["Top"]) + len(tight["Bottom"]), len(tight["Top"]), len(tight["Bottom"]), tight_words(tight),
            min(tight["Top"][0][0], tight["Bottom"][0][0]),
            "; ".join("%.1f mm (%s)" % (d, ", ".join(k for k in sorted(fid_mask) if fid_mask[k] == d))
                      for d in sorted(set(fid_mask.values()), reverse=True))))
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
         "still inside USB's 90 ohm +/- 15 %%. The Top GND fill keeps 0.30 mm from the pair "
         "(the 0.30 mm fill rule in TRACK AND SPACE), more than 3.7 times the dielectric "
         "height even at its 0.080 mm maximum, so the pair stays a microstrip. It is electrically "
         "short; do not adjust it."
         % ("/".join("%.2f" % w for w in usb["usb_widths"].get("Top", [])), len(usb["usb_vias"]),
            usb["usb_track_length"]["USB_D_P"], usb["usb_track_length"]["USB_D_N"],
            usb["usb_coupled_length_by_gap"].get("Top 0.2000", 0.0)))
    P("")
    P("PANEL")
    # 2026-12-11 tape-out fixes: routed outline only, corner tab windows, the top-edge stretch (C80, X4, L1, R115
    # measured above), perforations outside the outline, supported depanel. 2026-12-06 text: "Please propose a panel
    # for approval. The outline has %.2f mm corner radii, so the boards must be routed out (tabs/mouse bites), not V-cut
    # through the corners. The micro-USB ..."
    para("Please propose a panel for approval, with global fiducials on the rails, top and "
         "bottom (each board also carries three fiducials per side, listed in the assembly notes): routed outline only, no V-cut on any "
         "edge (the outline has %.2f mm corner radii, and copper and parts sit close "
         "to every edge). Tabs (mouse bites) only in the corner windows: bottom edge "
         "(y = 0) x 2.6-5.2 and 45.6-48.2 mm; top edge (y = %.2f) x 2.6-5.2 and "
         "45.6-48.2 mm; if more support is needed, the left edge (x = 0) y 2.6-5.2 mm. "
         "Put the perforations entirely outside the outline, so that no bite or "
         "break-off nub reaches into the board: the L2 GND and L5 VCC3V3 planes run to "
         "0.25 mm of the edge (0.24 mm on the corner radii), and the Top and Bottom GND fill to %.2f mm "
         "(%.2f mm along the tab windows above, %.2f mm again past their ends). No tab, rail or "
         "break-off residue on the top edge from "
         "x 5.2 to 15.7 mm: the 0805 22 uF ceramic capacitor C80 sits %.2f mm inside it "
         "with its long axis perpendicular to the edge, the fixing tabs of the "
         "side-entry battery connector X4 %.2f mm, the power inductor L1 %.2f mm and "
         "the resistor R115 %.2f mm. Depanel with a supported router or punch, not by "
         "hand-snapping: bending the board cracks ceramic capacitors near the break "
         "line. "
         "The micro-USB receptacle X1 overhangs the left (x = 0) edge by "
         "0.70 mm (body) and 1.30 mm (flange) between y 7.3 and 15.6 mm: keep that "
         "stretch of edge free of tabs and rails (routed gap, at least 2 mm). "
         # 2026-12-06: the whole right short edge. Rev 3: X3's housing stands past it
         "No tab, rail, mouse bite or V-cut anywhere on the %s short edge (x = %.2f, "
         "y %.2f to %.2f mm, between the corner radii) either: the housing of the "
         "bottom-side microSD socket X3 overhangs it by %.2f mm (up to %.2f mm with the "
         "housing's tolerance) over 13.1 mm of its length. Route that edge smooth and "
         "free BEFORE assembly and keep the rail or the next board at least 2 mm away "
         "from it, or the socket cannot sit on its pads. X3's front shell pads are %.2f "
         "mm and its contact pads %.2f mm inside the edge; the pads of the STEMMA QT "
         "connector X5 are %.2f mm and the 0402 ceramic capacitor C11 %.2f mm inside it, "
         "C11 perpendicular to the edge. "
         # 2026-12-02: tools/route/mount_fix/holeB/fab_notes_panel_rev2.diff, with the distances measured
         "Keep the rest of the left edge free too: no tab or rail on the left edge "
         "from y 7.3 mm to the corner at y 20.3 mm. The 0603 ceramic capacitor C168 "
         "sits %.2f mm and the 0402 ceramic capacitor C161 %.2f mm inside it, both "
         "perpendicular to the edge (moved there out of the top-left mounting-hole "
         "washer area)." % (CORNER_R, OUTLINE[3], fill_edge, fill_window, fill_edge, top_parts["C80"], top_parts["X4"], top_parts["L1"],
                            top_parts["R115"], x3_word, OUTLINE[2], CORNER_R, OUTLINE[3] - CORNER_R, x3_front,
                            x3_front + 0.30, x3_shell, x3_contacts, x5, c11, c168, c161))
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
    P("Component Clearance was checked against 3D bodies on every part, and the component-body")
    P("gate passed (no body over another body, or over another part's pad at nominal size).")
    P("Gerbers: metric RS-274X, 0.0001 mm coordinate resolution")
    P("NC drill: metric Excellon 4:4, separate plated / non-plated / slot files")
    per_file = ", ".join("%s %s" % (s.split(".")[-1] if s.startswith("RoundHoles-Plated") else s.split("-")[0] + ("-NP" if "Non" in s else ""),
                                    "/".join(str(v["file"]) for v in dv[s].values())) for s in DRILL_ORDER)
    para("Every drill hit was matched one-to-one against the PcbDoc via and pad "
         "positions by tool size (0 missing, 0 extra in every file): " + per_file + ".")
    P("")
    para("Please send with the boards the electrical-test report and microsection photos "
         "(test coupon or spare board) of a U1 land with the Top-L2 / L2-L3 / L3-L4 / L4-L5 "
         "column and of a five-drill column (Q3), showing the pressed dielectrics, the copper of "
         "L1 to L6, the fill dimple and the rings. If that costs extra, quote it separately.")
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
    # name only, as the DRR already does. Every other member is packaged byte for byte. (Module level, so that
    # changed_since_rev3() compares what is packaged.)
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

    sha = check_pins()   # Rev 3: stops while a pin is PENDING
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
    # release gate (2026-12-16, ported from Zulu_A7_Fab_B): the board must carry the schematic's component parameters
    import param_sync_gate
    stale = param_sync_gate.refusal(os.path.dirname(PCB), PCB)
    if stale:
        raise ValueError(stale)
    holes = release_body_gate.mounting_holes()   # Rev 3: the fastener diameters of change entry (4)
    filenames = (["%s.%s" % (BASE, e) for e in GERBER_EXTENSIONS] + [drill_name(s) for s in DRILL_ORDER]
                 + [BASE + ".LDP", BASE + ".DRR"])
    sources = [out(f) for f in filenames]
    missing = [p for p in sources + [DRC] if not os.path.isfile(p)]
    if missing:
        raise FileNotFoundError("missing: " + ", ".join(missing))
    if any(os.path.getsize(p) == 0 for p in sources):
        raise ValueError("empty CAM file")
    pcb_mtime = os.path.getmtime(PCB)
    if RELEASE_DATE < datetime.datetime.fromtimestamp(pcb_mtime).strftime("%Y-%m-%d"):
        raise ValueError("RELEASE_DATE %s is before the PcbDoc's save: set it here and in generate_pcbway_assembly.py"
                         % RELEASE_DATE)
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
    changed, same = changed_since_rev3(packaged_bytes)
    check_changed(changed)
    print("image changed since Rev 3's package: %s; same: %s" % (", ".join(changed), ", ".join(same)))

    os.makedirs(FABRICATION, exist_ok=True)
    n_csv = write_csv(F, csv_path)
    if n_csv != len(F["via_in_pad"]):
        raise ValueError("CSV rows %d != %d" % (n_csv, len(F["via_in_pad"])))
    lines = build_notes(F, drc, sha, md5(PCB), os.path.basename(csv_path), mating, holes, changed, same)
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
