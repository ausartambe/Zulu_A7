"""Rev 1 release check (2026-12-02): every CAM file of the 2026-11-28 fabrication zip against Altium's 2026-12-02
outputs. Reports byte-identical, identical apart from Altium's per-export TF.SameCoordinates GUID (and aperture
numbering), or changed.

Run from Rev_1:  python tools/route/mount_fix/release_check/gerber_vs_1128.py <superseded 11-28 fab zip>
"""
import os
import re
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
REV1 = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
OUT = os.path.join(REV1, "Asar_feather.PrjPcb", "Project Outputs for asar_feather")


def norm(data):
    text = data.decode("ascii")
    text = re.sub(r"G04 #@! TF\.SameCoordinates,[^*]*\*", "G04 #@! TF.SameCoordinates*", text)
    # renumber apertures in order of definition, so a shifted aperture table compares by shape
    ids = {}
    for m in re.finditer(r"%ADD(\d+)", text):
        ids.setdefault(m.group(1), str(10 + len(ids)))
    text = re.sub(r"%ADD(\d+)", lambda m: "%ADD" + ids[m.group(1)], text)
    text = re.sub(r"(?<![0-9XYIJ])D(\d{2,})\*", lambda m: "D" + ids.get(m.group(1), m.group(1)) + "*", text)
    text = re.sub(r"G04[^*]*(Date|Time|Generated)[^*]*\*", "G04 stamp*", text)
    return text


z = zipfile.ZipFile(sys.argv[1])
for name in z.namelist():
    if name.endswith((".txt", ".csv")) or name.startswith("Asar_Feather"):
        continue
    old = z.read(name)
    new = open(os.path.join(OUT, name), "rb").read()
    if old == new:
        verdict = "byte-identical"
    elif name.endswith((".LDP", ".DRR")) or "Holes" in name:
        verdict = "changed"
    else:
        verdict = "same image (only TF.SameCoordinates GUID / aperture numbers differ)" if norm(old) == norm(new) else "changed"
    extra = ""
    if verdict.startswith("same image"):
        a, b = old.decode().splitlines(), new.decode().splitlines()
        diff = [(x, y) for x, y in zip(a, b) if x != y]
        extra = "  (%d differing lines of %d)" % (len(diff), len(b))
    print("%-40s %s%s" % (name, verdict, extra))
