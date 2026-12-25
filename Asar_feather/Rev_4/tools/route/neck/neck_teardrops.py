"""Teardrop regions (ShapeBasedRegions6, free, kind 0) that touch a track of neck_plan.json, and the via or pad they sit on."""
import json, os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "finish", "check"))
import olefile
import stream_diff as sd
plan = json.load(open(os.path.join(HERE, "neck_plan.json")))
S = sd.streams(olefile.OleFileIO(sd.SAVED))
R = [r for r in sd.regs(S) if r['stream'] == 'ShapeBasedRegions6' and not r['poly'] and not r['ref'] and r['kind'] == '0' and r['net']]
V = sd.vias(S)
L = {"Top": "Top Layer", "Bottom": "Bottom Layer"}
print(len(R), "free kind-0 regions;", len(V), "vias")
hits = {}
for s in plan:
    k = s["old_key"].split("|"); w = int(k[2]) / 1000
    a = (int(k[3]) / 1000, int(k[4]) / 1000); b = (int(k[5]) / 1000, int(k[6]) / 1000)
    for i, r in enumerate(R):
        if r['net'] != s['net'] or r['layer'] != L[s['layer']]:
            continue
        if any(sd.seg(p, a, b) <= w / 2 + 0.01 for p in r['pts']):
            xs = [x for x, y in r['pts']]; ys = [y for x, y in r['pts']]
            near = [v for v in V if v['net'] == r['net'] and min(xs) - 0.2 < v['x'] < max(xs) + 0.2 and min(ys) - 0.2 < v['y'] < max(ys) + 0.2]
            hits.setdefault(i, []).append((s['pad'], s['kind'], s['old_key']))
            print("%-7s %-5s %-38s teardrop %d bbox (%.3f..%.3f, %.3f..%.3f) vias %s" % (s['pad'], s['kind'], s['old_key'], i, min(xs), max(xs), min(ys), max(ys),
                  [(round(v['x'], 3), round(v['y'], 3)) for v in near]))
print(len(hits), "teardrops touch planned tracks")
