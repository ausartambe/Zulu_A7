"""Rev 1 release check (2026-12-06, X3 turn): offset drills in different laminations, saved board vs the board before
the X3 turn. Adapted from tools/route/mount_fix/release_check/offset_sites.py (2026-12-02).

Run from Rev_1:  python -B tools/route/x3_rot/release_check/offset_sites.py
Uses the packager's own offset_drill_pairs / site_text / npth_pad_gap / edge_gap on both PcbDocs (read only) and
prints the census, the pairs that are new on the saved board, the NPTH pad gap, the PANEL edge distances and the
via counts the FAB NOTES' change entry quotes.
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
    "saved": (os.path.join(REV1, "Asar_feather.PrjPcb", "asar_feather.PcbDoc"), "296763a971ef03fac0e2caeac021bec1"),
    "pre": (os.path.join(REV1, "backups", "asar_feather.PcbDoc.pre-x3-rot"), "8a6e68443195326cb2e2740386b22199"),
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
    F = fab_facts.measure(path)
    res[name] = (B, offs, F)
    msd = F["stacked"]["max_stack_depth_sites"]
    print("== %s (md5 %s)" % (name, got[:8]))
    print("vias %d: laser %d, through %d, buried %d; via-in-pad contacts %d; four-drill sites %s; blind/buried XY "
          "sites %d" % (F["via_total"], F["laser_total"], F["through_total"], F["buried_total"],
                        F["via_in_pad_summary"]["entries"], msd.get(4, msd.get("4")), F["stacked"]["hdi_sites"]))
    print("offset pairs < 0.24 edge-edge: %d, overlapping (<0): %d" % (len(offs), sum(1 for g, _, _ in offs if g < 0)))
    g, a, b = offs[0]
    print("worst %.4f %s | %s" % (g, pkg.site_text(B, a["x"], a["y"]), pkg.site_text(B, b["x"], b["y"])))
    np_pad = pkg.npth_pad_gap(B, F)
    print("NPTH: track %.4f, via land %.4f, pad %.4f (%s)" % (F["npth_to_track"]["gap"], F["npth_to_via_land"],
                                                            np_pad[0], np_pad[1]))

Bs, offs_s, Fs = res["saved"]
Bp, offs_p, Fp = res["pre"]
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
print("== gone from the pre-x3-rot board: %d pairs" % len(gone))
for g, a, b in gone:
    print("  %.4f  %s %s (%.3f, %.3f) | %s %s (%.3f, %.3f)" % (g, a["net"], fab_facts.SPAN_SHORT[a["span"]], a["x"], a["y"],
                                                              b["net"], fab_facts.SPAN_SHORT[b["span"]], b["x"], b["y"]))
print("== packager census OFFSET_PAIRS_2026_12_06 %s, saved board (%d, %d)"
      % (pkg.OFFSET_PAIRS_2026_12_06, len(offs_s), sum(1 for g, _, _ in offs_s if g < 0)))
print("== NEW_OFFSET_SITES: %d pinned" % len(pkg.NEW_OFFSET_SITES))
# the packager's pinned sites (new in this issue, and the two of the 2026-12-02 issue) must be among the board's pairs
for label, pinned in (("NEW_OFFSET_SITES", pkg.NEW_OFFSET_SITES), ("OFFSET_SITES_2026_12_02", pkg.OFFSET_SITES_2026_12_02)):
    for (ax, ay), (bx, by) in pinned:
        hit = [g for g, a, b in offs_s if {(round(a["x"], 3), round(a["y"], 3)), (round(b["x"], 3), round(b["y"], 3))}
               == {(ax, ay), (bx, by)}]
        print("== %s (%.3f, %.3f) / (%.3f, %.3f): %s" % (label, ax, ay, bx, by,
                                                       "%.4f" % min(hit) if hit else "NOT FOUND"))
for ref, edge in (("X3", "right"), ("X5", "right"), ("C11", "right"), ("C168", "left"), ("C161", "left")):
    d, along = pkg.edge_gap(Bs, ref, edge)
    print("== edge %s %s: %.4f mm, pads along %.3f..%.3f" % (ref, edge, d, min(along), max(along)))
r80 = sorted((p["pad"], round(p["x"], 4), round(p["y"], 4), p["layer"]) for p in Bs["pads"] if p["ref"] == "R80")
print("== R80 pads:", r80)
