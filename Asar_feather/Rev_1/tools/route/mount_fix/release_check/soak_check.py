"""Rev 1 release check (2026-12-02): the pad-to-plane connection of each pad of the moved bottom passives (C161,
C168, R80, R82), for the assembly notes' bottom-side soak / tombstoning bullet (Rev 2 review fix 7).

For every pad: the vias inside the pad, and every track that touches the pad with its width, followed along the
same net/layer to the vias it reaches (a dog-bone). Read only, from model_saved_8a6e6844.json.
Run from Rev_1:  python tools/route/mount_fix/release_check/soak_check.py
"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
M = json.load(open(os.path.join(HERE, "..", "model_saved_8a6e6844.json")))
PLANES = {v: k for k, v in M["planes"].items()}   # net -> plane layer


def in_pad(p, x, y):
    return abs(x - p["x"]) <= p["w"] / 2 + 1e-6 and abs(y - p["y"]) <= p["h"] / 2 + 1e-6


def touches(p, t):
    for x, y in ((t["x1"], t["y1"]), (t["x2"], t["y2"])):
        if in_pad(p, x, y):
            return (x, y)
    return None


def walk(net, layer, start, seen, depth=0):
    """Tracks of `net` on `layer` from `start`; returns [(total length, end via)]."""
    out = []
    for t in M["tracks"]:
        if t["net"] != net or t["layer"] != layer or id(t) in seen:
            continue
        for a, b in (((t["x1"], t["y1"]), (t["x2"], t["y2"])), ((t["x2"], t["y2"]), (t["x1"], t["y1"]))):
            if math.hypot(a[0] - start[0], a[1] - start[1]) < 1e-3:
                seen.add(id(t))
                L = math.hypot(b[0] - a[0], b[1] - a[1])
                vias = [v for v in M["vias"] if v["net"] == net and math.hypot(v["x"] - b[0], v["y"] - b[1]) < 1e-3]
                for v in vias:
                    out.append((L, t["w"], v))
                if depth < 20:
                    out += [(L + l2, min(t["w"], w2), v2) for l2, w2, v2 in walk(net, layer, b, seen, depth + 1)]
    return out


for ref in ("C161", "C168", "R80", "R82"):
    for p in sorted((p for p in M["pads"] if p["ref"] == ref), key=lambda p: p["pad"]):
        layer = p["layers"][0]
        inside = [v for v in M["vias"] if v["net"] == p["net"] and in_pad(p, v["x"], v["y"]) and layer in v["span"]]
        print("%s-%s %s net %s on %s, pad %.2f x %.2f" % (ref, p["pad"], p["net"], p["net"], layer, p["w"], p["h"]))
        for v in inside:
            print("   in-pad via %s-%s %.2f/%.2f at (%.3f, %.3f)%s" % (v["span"][0], v["span"][-1], v["size"], v["hole"],
                  v["x"], v["y"], "  -> plane %s" % PLANES[p["net"]] if PLANES.get(p["net"]) in v["span"] else ""))
        for t in M["tracks"]:
            if t["net"] == p["net"] and t["layer"] == layer:
                end = touches(p, t)
                if end:
                    print("   track w %.4f from (%.3f, %.3f) to (%.3f, %.3f)" % (t["w"], t["x1"], t["y1"], t["x2"], t["y2"]))
                    other = (t["x2"], t["y2"]) if end == (t["x1"], t["y1"]) else (t["x1"], t["y1"])
                    if in_pad(p, *other):
                        continue
                    for L, w, v in walk(p["net"], layer, end, set()):
                        print("      reaches via %s-%s %.2f/%.2f at (%.3f, %.3f) after %.2f mm (min width %.4f)%s"
                              % (v["span"][0], v["span"][-1], v["size"], v["hole"], v["x"], v["y"], L, w,
                                 "  -> plane %s" % PLANES[p["net"]] if PLANES.get(p["net"]) in v["span"] else ""))
