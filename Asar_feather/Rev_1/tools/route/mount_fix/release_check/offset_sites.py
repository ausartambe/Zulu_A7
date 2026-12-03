"""Rev 1 release check (2026-12-02): offset drills in different laminations, saved board vs the pre-fix board.

Run from Rev_1:  python tools/route/mount_fix/release_check/offset_sites.py
Uses the packager's own offset_drill_pairs / site_text / npth_pad_gap / edge_gap on both PcbDocs (read only) and
prints the census, the pairs that are new on the saved board, the NPTH pad gap and the PANEL edge distances.
"""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REV1 = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(REV1, "tools"))
import fab_facts  # noqa: E402
import package_fabrication_release as pkg  # noqa: E402

BOARDS = {
    "saved": (os.path.join(REV1, "Asar_feather.PrjPcb", "asar_feather.PcbDoc"), "8a6e68443195326cb2e2740386b22199"),
    "pre": (os.path.join(REV1, "backups", "asar_feather.PcbDoc.pre-mount-fix"), "f1c7daee6882f0a92b1ccd700c1a60a3"),
}


def key(v):
    return (round(v["x"], 3), round(v["y"], 3), v["span"])


res = {}
for name, (path, want) in BOARDS.items():
    got = hashlib.md5(open(path, "rb").read()).hexdigest()
    if got != want:
        raise SystemExit("%s md5 %s != %s" % (name, got, want))
    B = fab_facts.read_board(path)
    offs = pkg.offset_drill_pairs(B)
    res[name] = (B, offs)
    print("== %s (md5 %s)" % (name, got[:8]))
    print("offset pairs < 0.24 edge-edge: %d, overlapping (<0): %d" % (len(offs), sum(1 for g, _, _ in offs if g < 0)))
    g, a, b = offs[0]
    print("worst %.4f %s | %s" % (g, pkg.site_text(B, a["x"], a["y"]), pkg.site_text(B, b["x"], b["y"])))

Bs, offs_s = res["saved"]
Bp, offs_p = res["pre"]
pre_keys = {frozenset((key(a), key(b))) for g, a, b in offs_p}
new = [(g, a, b) for g, a, b in offs_s if frozenset((key(a), key(b))) not in pre_keys]
sites = {}
for g, a, b in new:
    s = tuple(sorted(((round(a["x"], 3), round(a["y"], 3)), (round(b["x"], 3), round(b["y"], 3)))))
    sites[s] = min(g, sites.get(s, 9.0))
print("== new on the saved board: %d pairs at %d XY site pairs" % (len(new), len(sites)))
for (p, q), g in sorted(sites.items()):
    print("  %.4f  %s  beside  %s" % (g, pkg.site_text(Bs, *p), pkg.site_text(Bs, *q)))
saved_keys = {frozenset((key(a), key(b))) for g, a, b in offs_s}
gone = [(g, a, b) for g, a, b in offs_p if frozenset((key(a), key(b))) not in saved_keys]
print("== gone from the pre-fix board: %d pairs" % len(gone))
for g, a, b in gone:
    print("  %.4f  %s %s (%.3f, %.3f) | %s %s (%.3f, %.3f)" % (g, a["net"], fab_facts.SPAN_SHORT[a["span"]], a["x"], a["y"],
                                                              b["net"], fab_facts.SPAN_SHORT[b["span"]], b["x"], b["y"]))

F = fab_facts.measure(BOARDS["saved"][0])
print("== NPTH: track %s, via land %.4f, pad %s" % (F["npth_to_track"], F["npth_to_via_land"], pkg.npth_pad_gap(Bs, F)))
for ref, edge in (("C11", "right"), ("C168", "left"), ("C161", "left")):
    d, along = pkg.edge_gap(Bs, ref, edge)
    print("== edge %s %s: %.4f mm, pads along %s" % (ref, edge, d, along))
msd = F["stacked"]["max_stack_depth_sites"]
print("== four-drill sites:", msd.get(4, msd.get("4")))
