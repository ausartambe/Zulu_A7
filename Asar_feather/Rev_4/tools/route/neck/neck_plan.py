"""Release review 2026-12-25, findings DFM-1 and DFM-5: neck the tracks that enter small pads wider than the pad.

The Rev 4 re-route ran 0.25-0.60 mm tracks straight into one pad of twelve bottom-side 0201 parts, and tracks wider than
the mask opening into ten fine-pitch pads of U8, U2 and X1 (DFM-5 named U8-25 and X1-1). The copper fills that end's mask opening, so the two ends of a 0201 wet unequally (tombstoning), and
on fine pitch the wettable USB5V0 copper creeps toward the neighbour pad. This plan narrows, on each such track, the part
whose copper comes within MARGIN of the pad's mask opening (pad + 0.05 mm per side) to the neck width (NECK_0201, or
the pin width on FINE_PITCH); the rest of the track keeps its width. Tracks are changed in place (pad end moved to the
split point) and a neck track is added, so a teardrop at the far end (a via) stays attached.

main() writes neck_plan.json only, and only from board 3e44a511 (the plan was applied 2026-12-25: board 97dc5fc4);
neck_emit.py turns the plan into ../../AsarR4X_Neck3.pas (Run NeckDown with the Rev 4 PcbDoc focused). remaining() is
the release gate of package_fabrication_release.py. Board read with tools/fab_facts.read_board(); coordinates in mm
from the board origin, as the PcbDoc scripts use.

Known limits (2026-12-25 neck check): the split point is the first of 4000 samples along the track (at most 0.6 um
apart here) inside the band, rounded to 1 um, so a remnant's copper may end up to 0.4 um inside MARGIN (remaining()
allows 5 um); the band uses MASK = 0.05 for every pad, conservative for U2 (openings pad + 0.035 mm), while the
fine-pitch trigger uses each part's real expansion (MASK_EXP, fix check N-2); the rule acts on tracks wider than a fine-pitch pin's opening, so 0.30 mm tracks
into 0.25 / 0.28 mm pins (U8-18, -19, -24, -26, U2-12, -49) stay as drawn; remaining() checks free tracks only (the
board has no arcs on Top / Bottom, and no region copper in a covered opening is wider than the pin).
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
import fab_facts as ff                      # noqa: E402
# package_fabrication_release imports this module for its release gate (remaining()), so it is imported in main() only

MASK = 0.05            # mask opening = pad + 0.05 mm per side (rule "All"; the packager pins every mask rule)
MASK_EXP = {"U2": 0.035}   # rule SolderMaskExpansion_U2, pinned by package_fabrication_release (SOLDER MASK section)
MARGIN = 0.05          # the wide copper stays this far outside the opening (covers PCBWay's +/-0.035 mm registration)
# the 0201 parts whose end-to-end wetting differed by 0.22 pad areas or more on board 3e44a511 (release review DFM-1);
# C152 (0.28) is left out on purpose: its imbalance comes from the via lands on pad 2, and necking makes it worse
PARTS_0201 = ("R19", "R113", "C89", "C155", "C41", "C156", "C159", "C123", "C117", "C158", "C91")
NECK_0201 = 0.20
FINE_PITCH = ("U8", "U2", "X1")   # 0.5 / 0.5 / 0.65 mm pitch: a track wider than the pin's mask opening is necked to the pin width
FINE_PITCH_PADS = {"U8": 29, "U2": 65, "X1": 9}   # SMD pads per part (neck check PKG-8: a renamed part must not empty the gate)
WHOLE = {"R113-1"}                # feedback sense stub: the whole track goes to 0.20 mm (it carries microamps)
REMNANT = 0.20                    # a wide remnant shorter than this goes too (the whole track is necked)
LC = {"Top": "T", "Bottom": "B"}
EXPECTED_MD5 = "3e44a511b830fb805cf25fb32088440f"


def box_of(p):
    sx, sy = (p["sx"], p["sy"]) if round(p["rot"]) % 180 == 0 else (p["sy"], p["sx"])
    return (p["x"] - sx / 2 - MASK, p["y"] - sy / 2 - MASK, p["x"] + sx / 2 + MASK, p["y"] + sy / 2 + MASK)


def dist_box(x, y, b):
    dx = max(b[0] - x, 0.0, x - b[2])
    dy = max(b[1] - y, 0.0, y - b[3])
    return math.hypot(dx, dy)


def key(t, w=None, a=None, b=None):
    a = a or (t["x1"], t["y1"])
    b = b or (t["x2"], t["y2"])
    pa, pb = (round(a[0] * 1000), round(a[1] * 1000)), (round(b[0] * 1000), round(b[1] * 1000))
    if pb < pa:
        pa, pb = pb, pa
    return "%s|%s|%d|%d|%d|%d|%d" % (t["net"], LC[t["layer"]], round((w or t["width"]) * 1000), pa[0], pa[1], pb[0], pb[1])


def targets_of(B):
    """(pad, neck width, trigger width) for every pad the rule covers."""
    out = []
    for ref in PARTS_0201:
        pads = [p for p in B["pads"] if p["ref"] == ref]
        if len(pads) != 2:
            raise ValueError("%s: %d pads" % (ref, len(pads)))
        out += [(p, NECK_0201, NECK_0201) for p in pads]
    for ref in FINE_PITCH:
        pads = [p for p in B["pads"] if p["ref"] == ref and p["layer"] in LC and p["hole"] == 0]
        if len(pads) != FINE_PITCH_PADS[ref]:
            raise ValueError("%s: %d SMD pads, expected %d" % (ref, len(pads), FINE_PITCH_PADS[ref]))
        for p in pads:
            w = round(min(p["sx"], p["sy"]), 3)
            out.append((p, w, w + 2 * MASK_EXP.get(ref, MASK)))
    return out


def remaining(B, tol=0.005):
    """Release gate: tracks still wider than the rule allows within MARGIN of a covered pad's mask opening (tol absorbs
    the micrometre rounding of the split points). Empty on a necked board."""
    bad = []
    for p, neck, trigger in targets_of(B):
        b = box_of(p)
        for t in B["tracks"]:
            if t["layer"] != p["layer"] or t["net"] != p["net"] or t["width"] <= trigger + 1e-4 or t["poly"] != -1:
                continue
            r = t["width"] / 2 + MARGIN - tol
            n = 400
            if any(dist_box(t["x1"] + (t["x2"] - t["x1"]) * i / n, t["y1"] + (t["y2"] - t["y1"]) * i / n, b) < r for i in range(n + 1)):
                bad.append("%s-%s %s %.2f mm" % (p["ref"], p["pad"], t["net"], t["width"]))
    return bad


def main():
    import package_fabrication_release as R
    if R.md5(R.PCB).lower() != EXPECTED_MD5:
        raise SystemExit("PcbDoc is not 3e44a511 (the board the plan was made for); remaining(): %s" % (remaining(ff.read_board(R.PCB)) or "none"))
    B = ff.read_board(R.PCB)
    plan, seen, added = [], set(), set()
    for p, neck, trigger in targets_of(B):
            b = box_of(p)
            for t in B["tracks"]:
                if t["layer"] != p["layer"] or t["net"] != p["net"] or t["width"] <= trigger + 1e-4 or t["poly"] != -1:
                    continue
                r = t["width"] / 2 + MARGIN
                n = 4000
                pts = [(t["x1"] + (t["x2"] - t["x1"]) * i / n, t["y1"] + (t["y2"] - t["y1"]) * i / n) for i in range(n + 1)]
                inside = [i for i, (x, y) in enumerate(pts) if dist_box(x, y, b) < r]
                if not inside:
                    continue
                i0, i1 = inside[0], inside[-1]
                if i1 - i0 + 1 != len(inside):
                    raise SystemExit("not one interval")
                k = key(t)
                if k in seen:
                    raise SystemExit("track %s near two target pads: plan it by hand" % k)
                seen.add(k)
                L = math.hypot(t["x2"] - t["x1"], t["y2"] - t["y1"])
                P0, P1 = pts[i0], pts[i1]
                ends = (i0 == 0, i1 == n)
                whole = "%s-%s" % (p["ref"], p["pad"]) in WHOLE
                if L * (i0 / n) < REMNANT or (whole and ends[1]):
                    ends, P0 = (True, ends[1]), pts[0]
                if L * (1 - i1 / n) < REMNANT or (whole and ends[0]):
                    ends, P1 = (ends[0], True), pts[n]
                a, z = (t["x1"], t["y1"]), (t["x2"], t["y2"])
                dx, dy = z[0] - a[0], z[1] - a[1]
                # split points measured from the end that keeps its width, rounded to whole micrometres on each axis:
                # an axis-parallel or 45-degree track keeps its exact angle on both sides of the split
                if not ends[0]:
                    P0 = (a[0] + round(dx * i0 / n, 3), a[1] + round(dy * i0 / n, 3))
                if not ends[1]:
                    P1 = (z[0] - round(dx * (n - i1) / n, 3), z[1] - round(dy * (n - i1) / n, 3))
                step = {"pad": "%s-%s" % (p["ref"], p["pad"]), "net": t["net"], "layer": t["layer"], "old_key": k,
                        "old_width": round(t["width"], 4), "neck": neck, "length": round(L, 4)}
                if ends == (True, True):
                    step.update(kind="width", new_keys=[key(t, neck)])
                elif ends[1]:          # pad at (x2, y2): the wide part keeps x1..P0
                    step.update(kind="end2", move_from=[round(z[0], 7), round(z[1], 7)], move_to=[round(P0[0], 7), round(P0[1], 7)],
                                add=[[round(P0[0], 7), round(P0[1], 7), round(z[0], 7), round(z[1], 7)]],
                                new_keys=[key(t, None, a, P0), key(t, neck, P0, z)])
                elif ends[0]:          # pad at (x1, y1)
                    step.update(kind="end1", move_from=[round(a[0], 7), round(a[1], 7)], move_to=[round(P1[0], 7), round(P1[1], 7)],
                                add=[[round(a[0], 7), round(a[1], 7), round(P1[0], 7), round(P1[1], 7)]],
                                new_keys=[key(t, None, P1, z), key(t, neck, a, P1)])
                else:
                    raise SystemExit("%s: neck in the middle of %s, plan it by hand" % (step["pad"], k))
                step["neck_length"] = round(math.hypot(P1[0] - P0[0], P1[1] - P0[1]), 4)
                nk = step["new_keys"][-1]
                if nk in added:
                    raise SystemExit("%s: neck %s would duplicate another" % (step["pad"], nk))
                added.add(nk)
                plan.append(step)
    json.dump(plan, open(os.path.join(HERE, "neck_plan.json"), "w"), indent=1)
    for s in plan:
        print("%-8s %-8s %-7s %.2f -> %.2f  %-5s neck %.3f of %.3f mm  %s" % (s["pad"], s["net"], s["layer"], s["old_width"], s["neck"],
                                                                        s["kind"], s["neck_length"], s["length"], s["old_key"]))
    done = {s["pad"].split("-")[0] for s in plan}
    print("0201 parts with no track to neck:", [r for r in PARTS_0201 if r not in done])
    print(len(plan), "tracks")


if __name__ == "__main__":
    main()
