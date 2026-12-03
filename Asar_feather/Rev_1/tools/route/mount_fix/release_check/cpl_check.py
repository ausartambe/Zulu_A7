"""Rev 1 release check (2026-12-02): the assembly CPL and BOM against the saved board model and the 2026-11-28 release.

1. Every CPL row sits at the pad-extent centre of its part's pads in model_saved_8a6e6844.json (within 0.002 mm), and
   its side and rotation equal comps_saved_8a6e6844.json.
2. Against the 2026-11-28 CPL (inside the superseded assembly zip), the changed rows are exactly the 11 moved parts,
   and every pad of each moved part is at its plan TO position in parts.json, with the plan side and rotation.
3. The loose CPL / BOM equal the zip members.
4. BOM against 2026-11-28: the lines that differ, and in which columns.

Run from Rev_1:  python tools/route/mount_fix/release_check/cpl_check.py
"""
import csv
import io
import json
import math
import os
import sys
import zipfile
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
MF = os.path.dirname(HERE)
REV1 = os.path.abspath(os.path.join(MF, "..", "..", ".."))
ASM = os.path.join(REV1, "assembly")
OLD_ZIP = os.path.join(REV1, "backups", "Asar_Feather_PCBWay_Assembly_2026-11-28_PROVISIONAL_mount-fix_superseded.zip")
NEW_ZIP = os.path.join(ASM, "Asar_Feather_PCBWay_Assembly_2026-12-02_PROVISIONAL.zip")
CPL, BOM = "Asar_Feather_PCBWay_CPL.csv", "Asar_Feather_PCBWay_BOM.csv"
MOVED = ["LD3", "LD4", "LD5", "R136", "U10", "U4", "C11", "C168", "C161", "R80", "R82"]
fail = []


def rows(data):
    return list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"))))


def cpl(data):
    return {r["Designator"]: (float(r["Mid X"][:-2]), float(r["Mid Y"][:-2]), r["Layer"], int(r["Rotation"]))
            for r in rows(data)}


new_raw = open(os.path.join(ASM, CPL), "rb").read()
with zipfile.ZipFile(NEW_ZIP) as z:
    if z.read(CPL) != new_raw or z.read(BOM) != open(os.path.join(ASM, BOM), "rb").read():
        fail.append("zip CPL/BOM differ from the loose files")
with zipfile.ZipFile(OLD_ZIP) as z:
    old = cpl(z.read(CPL))
    old_bom = rows(z.read(BOM))
new = cpl(new_raw)
new_bom = rows(open(os.path.join(ASM, BOM), "rb").read())

model = json.load(open(os.path.join(MF, "model_saved_8a6e6844.json")))
comps = {c["ref"]: c for c in json.load(open(os.path.join(MF, "comps_saved_8a6e6844.json")))["comps"]}
pads = defaultdict(list)
for p in model["pads"]:
    pads[p["ref"]].append(p)

# 1. CPL vs the saved board model
worst = (0.0, None)
for ref, (x, y, side, rot) in sorted(new.items()):
    pp = pads[ref]
    x0 = min(p["x"] - p["w"] / 2 for p in pp)
    x1 = max(p["x"] + p["w"] / 2 for p in pp)
    y0 = min(p["y"] - p["h"] / 2 for p in pp)
    y1 = max(p["y"] + p["h"] / 2 for p in pp)
    d = math.hypot((x0 + x1) / 2 - x, (y0 + y1) / 2 - y)
    if d > worst[0]:
        worst = (d, ref)
    c = comps[ref]
    cside = "Top" if c["layer"] == "TOP" else "Bottom"
    if d > 0.002 or cside != side or int(round(c["rot"])) % 360 != rot:
        fail.append("CPL %s %s vs model centre (%.4f, %.4f) %s %s" % (ref, new[ref], (x0 + x1) / 2, (y0 + y1) / 2,
                                                                   cside, c["rot"]))
print("CPL rows: %d (top %d, bottom %d); 2026-11-28: %d" % (len(new), sum(v[2] == "Top" for v in new.values()),
                                                           sum(v[2] == "Bottom" for v in new.values()), len(old)))
print("1. CPL vs model_saved_8a6e6844 pad-extent centres: max deviation %.5f mm (%s); side/rotation vs "
      "comps_saved_8a6e6844: %s" % (worst[0], worst[1], "all agree" if not fail else "%d failures" % len(fail)))

# 2. changes vs 2026-11-28
if set(new) != set(old):
    fail.append("designator set changed: +%s -%s" % (sorted(set(new) - set(old)), sorted(set(old) - set(new))))
changed = [r for r in sorted(new) if new[r] != old.get(r)]
print("2. rows changed against 2026-11-28: %d" % len(changed))
for r in changed:
    print("   %-5s %-36s -> %s" % (r, old.get(r), new[r]))
if sorted(changed) != sorted(MOVED):
    fail.append("changed rows %s != the 11 moved parts" % changed)
plan = {p["ref"]: p for p in json.load(open(os.path.join(MF, "parts.json")))}
worst_plan = 0.0
for ref in MOVED:
    to = plan[ref]["to"]
    c = comps[ref]
    if ("Top" if c["layer"] == "TOP" else "Bottom") != to["layer"] or abs(c["rot"] - to["rot"]) > 1e-6:
        fail.append("%s side/rotation %s %s != plan %s %s" % (ref, c["layer"], c["rot"], to["layer"], to["rot"]))
    for name, (px, py) in to["pads"].items():
        mp = [p for p in pads[ref] if p["pad"] == name]
        if len(mp) != 1:
            fail.append("%s-%s: %d model pads" % (ref, name, len(mp)))
            continue
        d = math.hypot(mp[0]["x"] - px, mp[0]["y"] - py)
        worst_plan = max(worst_plan, d)
        if d > 1e-4:
            fail.append("%s-%s off plan by %.4f" % (ref, name, d))
print("   every pad of the 11 moved parts vs its plan TO position (parts.json): max %.4f mm; side and rotation as "
      "planned" % worst_plan)

# 4. BOM vs 2026-11-28
print("4. BOM: %d lines, 2026-11-28: %d" % (len(new_bom), len(old_bom)))
if len(new_bom) != len(old_bom):
    fail.append("BOM line count changed")
for a, b in zip(old_bom, new_bom):
    cols = [k for k in b if a.get(k) != b[k]]
    if cols:
        print("   item %s (%s): %s" % (b["Item #"], b["Designator"][:40], ", ".join(cols)))
        for k in cols:
            print("      was: %s" % a[k])
            print("      now: %s" % b[k])
        if cols != ["Your Instructions / Notes"]:
            fail.append("BOM item %s changed outside the notes column: %s" % (b["Item #"], cols))

print("CPL_CHECK %s" % ("PASS" if not fail else "FAIL"))
for f in fail:
    print("  FAIL", f)
sys.exit(1 if fail else 0)
