"""Rev 1 release check (2026-12-02): the fabrication zip against Altium's outputs and the drill table.

Members: 13 Gerbers, 8 drill files, LDP, DRR, notes, CSV and nothing else. Gerbers, drill files and DRR are
byte-identical to Altium's outputs; the LDP differs only in its first line, where the local path is replaced by the
file name. Notes and CSV equal the loose copies in fabrication/. Excellon hits per tool equal the table of
docs/release_2026-12-02.md; all metric; slots G85; through + buried + laser = the saved board model's via count.

Run from Rev_1:  python tools/route/mount_fix/release_check/zip_check.py
"""
import json
import os
import re
import sys
import zipfile
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
MF = os.path.dirname(HERE)
REV1 = os.path.abspath(os.path.join(MF, "..", "..", ".."))
OUT = os.path.join(REV1, "Asar_feather.PrjPcb", "Project Outputs for asar_feather")
FAB = os.path.join(REV1, "fabrication")
ZIP = os.path.join(FAB, "Asar_Feather_PCBWay_Fabrication_2026-12-02_PROVISIONAL.zip")
B = "asar_feather"
GERBERS = ["GTL", "G1", "G2", "G3", "G4", "GBL", "GTS", "GBS", "GTO", "GBO", "GTP", "GBP", "GM"]
DRILLS = ["RoundHoles-Plated.TXT", "RoundHoles-NonPlated.TXT", "SlotHoles-Plated.TXT", "RoundHoles-Plated.TX3",
          "RoundHoles-Plated.TX6", "RoundHoles-Plated.TX7", "RoundHoles-Plated.TX9", "RoundHoles-Plated.TX10"]
TABLE = {  # tool mm: hits, 2026-12-02 (the record's drill table)
    "RoundHoles-Plated.TXT": {0.20: 110, 1.00: 28}, "RoundHoles-NonPlated.TXT": {2.50: 4},
    "SlotHoles-Plated.TXT": {0.50: 2}, "RoundHoles-Plated.TX3": {0.15: 313},
    "RoundHoles-Plated.TX6": {0.10: 180, 0.15: 219}, "RoundHoles-Plated.TX7": {0.10: 128, 0.15: 200},
    "RoundHoles-Plated.TX9": {0.10: 64, 0.15: 241}, "RoundHoles-Plated.TX10": {0.10: 45, 0.15: 289},
}
fail = []
z = zipfile.ZipFile(ZIP)
names = z.namelist()
want = (["%s.%s" % (B, e) for e in GERBERS] + ["%s-%s" % (B, d) for d in DRILLS] + [B + ".LDP", B + ".DRR",
        "Asar_Feather_PCBWay_FAB_NOTES.txt", "Asar_Feather_VIA_IN_PAD.csv"])
if names != want:
    fail.append("members %s" % names)
print("members: %d (%d Gerbers, %d drill files, LDP, DRR, notes, CSV)" % (len(names), len(GERBERS), len(DRILLS)))
if z.testzip() is not None or z.comment:
    fail.append("zip test / comment")
ident = 0
for n in names:
    data = z.read(n)
    if n.startswith("Asar_Feather"):
        if data != open(os.path.join(FAB, n), "rb").read():
            fail.append("%s differs from the loose copy" % n)
        continue
    alt = open(os.path.join(OUT, n), "rb").read()
    if n.endswith(".LDP"):
        a, b = alt.split(b"\r\n", 1), data.split(b"\r\n", 1)
        first_ok = re.fullmatch(rb"Layer Pairs Export File for PCB: asar_feather\.PcbDoc", b[0]) is not None
        if a[1] != b[1] or not first_ok or not a[0].endswith(b"asar_feather.PcbDoc"):
            fail.append("LDP differs beyond its first line")
        print("LDP: first line in the zip %r; the rest byte-identical to Altium's: %s" % (b[0].decode(), a[1] == b[1]))
        continue
    if data != alt:
        fail.append("%s is not byte-identical to Altium's output" % n)
    else:
        ident += 1
print("byte-identical to Altium's outputs: %d of %d Gerber/drill/DRR members" % (ident, len(GERBERS) + len(DRILLS) + 1))
for n in names:
    if n.split(".")[-1] in GERBERS:
        t = z.read(n).decode("ascii")
        if "%MOMM*%" not in t:
            fail.append("%s not metric" % n)

totals = Counter()
for d in DRILLS:
    text = z.read("%s-%s" % (B, d)).decode("ascii")
    if "METRIC,LZ" not in text or ";FILE_FORMAT=4:4" not in text:
        fail.append("%s not metric 4:4 LZ" % d)
    tools = {m.group(1): round(float(m.group(2)), 2)
             for m in (re.fullmatch(r"T(\d{2})F\d+S\d+C(\d+\.\d+)", s.strip()) for s in text.split("%", 1)[0].splitlines())
             if m}
    body = text.split("%", 1)[1]
    cur, hits = None, Counter()
    for line in body.splitlines():
        m = re.fullmatch(r"T(\d{2})", line.strip())
        if m:
            cur = tools[m.group(1)]
            continue
        if re.match(r"[XY]", line.strip()):
            hits[cur] += 1
            if d.startswith("Slot") and "G85" not in line:
                fail.append("slot hit without G85: %s" % line)
    if dict(hits) != TABLE[d]:
        fail.append("%s hits %s != %s" % (d, dict(hits), TABLE[d]))
    print("  %-26s %s" % (d, ", ".join("%.2f: %d" % kv for kv in sorted(hits.items()))))
    kind = "laser" if d[-3:] in ("TX6", "TX7", "TX9", "X10") else ("buried" if d.endswith("TX3") else "through")
    if d == "RoundHoles-Plated.TXT":
        totals["through"] += hits[0.20]
    elif kind != "through":
        totals[kind] += sum(hits.values())
model = json.load(open(os.path.join(MF, "model_saved_8a6e6844.json")))
nvia = len(model["vias"])
print("through %d + buried %d + laser %d = %d; saved board model vias %d" % (totals["through"], totals["buried"],
      totals["laser"], sum(totals.values()), nvia))
if sum(totals.values()) != nvia or (totals["through"], totals["buried"], totals["laser"]) != (110, 313, 1366):
    fail.append("via totals")
drr = z.read(B + ".DRR").decode("ascii")
m = re.search(r"MicroVia Totals\s+(\d+)", drr)
print("DRR MicroVia Totals: %s" % (m.group(1) if m else None))
if not m or int(m.group(1)) != 1366:
    fail.append("DRR microvia total")
print("ZIP_CHECK %s" % ("PASS" if not fail else "FAIL"))
for f in fail:
    print("  FAIL", f)
sys.exit(1 if fail else 0)
