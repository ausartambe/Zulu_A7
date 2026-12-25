"""Before/after picture of every pad in neck_plan.json: pads (grey), same-layer tracks (copper), mask openings (dashed)."""
import json, math, os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle, Circle
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import neck_plan as NP          # noqa: E402
import neck_predict as PR       # noqa: E402  (builds the after-track list)
B = PR.B
plan = PR.plan
after = PR.tracks_after()
changed = {NP.key(t) for t in after if t["layer"] in NP.LC} - {NP.key(t) for t in B["tracks"] if t["layer"] in NP.LC}


def capsule(t, n=10):
    ax, ay, bx, by, r = t["x1"], t["y1"], t["x2"], t["y2"], t["width"] / 2
    a = math.atan2(by - ay, bx - ax)
    pts = [(bx + r * math.cos(a - math.pi / 2 + math.pi * i / n), by + r * math.sin(a - math.pi / 2 + math.pi * i / n)) for i in range(n + 1)]
    pts += [(ax + r * math.cos(a + math.pi / 2 + math.pi * i / n), ay + r * math.sin(a + math.pi / 2 + math.pi * i / n)) for i in range(n + 1)]
    return pts


pads = []
for s in plan:
    if s["pad"] not in pads:
        pads.append(s["pad"])
groups = []
for name in pads:
    ref, pd = name.split("-")
    p = [q for q in B["pads"] if q["ref"] == ref and q["pad"] == pd][0]
    if not any(abs(p["x"] - g[0]) < 0.6 and abs(p["y"] - g[1]) < 0.6 and p["layer"] == g[2] for g in groups):
        groups.append((p["x"], p["y"], p["layer"], name))
cols = 4
rows = math.ceil(len(groups) / cols)
fig, axs = plt.subplots(rows, cols * 2, figsize=(cols * 2 * 2.6, rows * 2.6))
for gi, (cx, cy, layer, name) in enumerate(groups):
    for k, (tracks, title) in enumerate(((B["tracks"], "before"), (after, "after"))):
        ax = axs[gi // cols][2 * (gi % cols) + k]
        H = 0.9
        ax.set_xlim(cx - H, cx + H); ax.set_ylim(cy - H, cy + H); ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
        ax.set_facecolor("#203020")
        for q in B["pads"]:
            if q["layer"] != layer or abs(q["x"] - cx) > 1.5 or abs(q["y"] - cy) > 1.5:
                continue
            sx, sy = (q["sx"], q["sy"]) if round(q["rot"]) % 180 == 0 else (q["sy"], q["sx"])
            ax.add_patch(Rectangle((q["x"] - sx / 2, q["y"] - sy / 2), sx, sy, color="#c0c0c0", zorder=3))
            ax.add_patch(Rectangle((q["x"] - sx / 2 - NP.MASK, q["y"] - sy / 2 - NP.MASK), sx + 2 * NP.MASK, sy + 2 * NP.MASK, fill=False,
                                   ls="--", lw=0.6, ec="white", zorder=5))
            ax.text(q["x"], q["y"], q["pad"], fontsize=5, ha="center", va="center", zorder=6)
        for t in tracks:
            if t["layer"] != layer or max(abs(t["x1"] - cx), abs(t["x2"] - cx)) > 2.5 or max(abs(t["y1"] - cy), abs(t["y2"] - cy)) > 2.5:
                continue
            new = title == "after" and t["layer"] in NP.LC and NP.key(t) in changed
            ax.add_patch(Polygon(capsule(t), closed=True, color="#ff9020" if new else "#c87533", alpha=0.9, zorder=4))
        for v in B["vias"]:
            if layer in v["span"] and abs(v["x"] - cx) < 1.5 and abs(v["y"] - cy) < 1.5:
                ax.add_patch(Circle((v["x"], v["y"]), v["size"] / 2, color="#d0b040", zorder=4))
                ax.add_patch(Circle((v["x"], v["y"]), v["hole"] / 2, color="black", zorder=4))
        ax.set_title("%s %s (%s)" % (name, title, layer[0]), fontsize=7)
for j in range(len(groups), rows * cols):
    axs[j // cols][2 * (j % cols)].axis("off"); axs[j // cols][2 * (j % cols) + 1].axis("off")
plt.tight_layout()
out = os.path.join(HERE, "neck_before_after.png")
plt.savefig(out, dpi=110)
print(out, len(groups), "areas")
