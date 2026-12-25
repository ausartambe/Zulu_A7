"""Predicted wettable copper per pad (pad + same-net tracks and via lands inside its mask opening, Altium objects only;
the fill's relief spokes are the same before and after) of the parts in neck_plan.py, before and after the plan.
Reads the pre-neck board (backups/pre-neck_2026-12-25/, the same file as the PcbDoc blob of commit ff4e479) and applies
the plan to it; the live PcbDoc is already necked (neck check N8)."""
import json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import neck_plan as NP                       # noqa: E402
ff = NP.ff
import package_fabrication_release as R  # noqa: E402
PRE = os.path.join(os.path.dirname(os.path.dirname(R.PCB)), "backups", "pre-neck_2026-12-25", "asar_feather.PcbDoc")
if not os.path.exists(PRE):
    sys.exit("pre-neck board missing: %s (restore it with git show ff4e479:<PcbDoc path>)" % PRE)
if R.md5(PRE) != NP.EXPECTED_MD5:
    sys.exit("%s is not board %s" % (PRE, NP.EXPECTED_MD5))
B = ff.read_board(PRE)
plan = json.load(open(os.path.join(HERE, "neck_plan.json")))
PX = 0.0025


def tracks_after():
    out = []
    by_key = {s["old_key"]: s for s in plan}
    for t in B["tracks"]:
        s = by_key.get(NP.key(t)) if t["layer"] in NP.LC else None
        if s is None:
            out.append(t); continue
        if s["kind"] == "width":
            out.append(dict(t, width=s["neck"])); continue
        a, z = (t["x1"], t["y1"]), (t["x2"], t["y2"])
        P = tuple(s["move_to"])
        if s["kind"] == "end2":
            out += [dict(t, x2=P[0], y2=P[1]), dict(t, x1=P[0], y1=P[1], width=s["neck"])]
        else:
            out += [dict(t, x1=P[0], y1=P[1]), dict(t, x2=P[0], y2=P[1], width=s["neck"])]
    return out


def wet(p, tracks):
    b = NP.box_of(p)
    xs = np.arange(b[0] + PX / 2, b[2], PX); ys = np.arange(b[1] + PX / 2, b[3], PX)
    X, Y = np.meshgrid(xs, ys)
    b0 = NP.box_of(p); m = NP.MASK
    img = (X >= b0[0] + m) & (X <= b0[2] - m) & (Y >= b0[1] + m) & (Y <= b0[3] - m)
    for t in tracks:
        if t["layer"] != p["layer"] or t["net"] != p["net"]:
            continue
        ax, ay, bx, by = t["x1"], t["y1"], t["x2"], t["y2"]
        if NP.dist_box(ax, ay, b) > 2 and NP.dist_box(bx, by, b) > 2:
            continue
        dx, dy = bx - ax, by - ay; L2 = dx * dx + dy * dy or 1e-12
        u = np.clip(((X - ax) * dx + (Y - ay) * dy) / L2, 0, 1)
        img |= np.hypot(X - ax - u * dx, Y - ay - u * dy) <= t["width"] / 2
    for v in B["vias"]:
        if v["net"] == p["net"] and p["layer"] in v["span"]:
            img |= np.hypot(X - v["x"], Y - v["y"]) <= v["size"] / 2
    sx, sy = p["sx"], p["sy"]
    return img.sum() * PX * PX / (sx * sy)


after = tracks_after()
rows = []
TARGETS = [(r, None) for r in NP.PARTS_0201 + ("C152",)] + sorted({tuple(s["pad"].split("-")) for s in plan if s["pad"].split("-")[0] in NP.FINE_PITCH})
for (ref, pad) in TARGETS:
    pads = sorted((p for p in B["pads"] if p["ref"] == ref), key=lambda p: p["pad"])
    if pad is not None:
        pads = [p for p in pads if p["pad"] == pad]
    w0 = [round(wet(p, B["tracks"]), 2) for p in pads]
    w1 = [round(wet(p, after), 2) for p in pads]
    rows.append((ref, [p["pad"] for p in pads], w0, w1))
    print("%-5s pads %-8s before %-14s after %-14s imbalance %.2f -> %.2f" % (ref, ",".join(p["pad"] for p in pads), w0, w1,
          abs(w0[0] - w0[-1]), abs(w1[0] - w1[-1])))
