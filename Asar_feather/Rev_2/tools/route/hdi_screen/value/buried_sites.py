# Read-only: classify Asar Rev 2 HDI sites that stack a laser on the buried L3-L4 via.
import sys, json, os
from collections import Counter, defaultdict
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[3])
import fab_facts as ff  # tools/fab_facts.py; the tools dir is argv[3]
pcb, facts = sys.argv[1], sys.argv[2]
B = ff.read_board(pcb)
F = json.load(open(facts, encoding="utf-8"))
SS = ff.SPAN_SHORT
key = lambda x, y: (round(x, 3), round(y, 3))
sites = defaultdict(set); nets = {}
for v in B["vias"]:
    if v["span"] == ff.THRU: continue
    k = key(v["x"], v["y"]); sites[k].add(SS[v["span"]]); nets[k] = v["net"]
vip_xy = set()
for e in F["via_in_pad"]:
    if e["span"] != "Top-Bot":
        vip_xy.add(key(e["via_x"], e["via_y"]))
U1 = (19.65, 6.68, 29.15, 16.18)
inU1 = lambda k: U1[0] <= k[0] <= U1[2] and U1[1] <= k[1] <= U1[3]
# SMD pads on outer layers (for a pad-proximity check: through land r .175 + 0.0762 => centre >= 0.2512 from pad copper)
smd = [p for p in B["pads"] if p["layer"] in ("Top", "Bottom") and p["hole"] == 0]
def near_pad(k, lim=0.2512):
    return any(ff.pad_point_dist(p, k[0], k[1]) < lim for p in smd)
res = {}
lob = {k: s for k, s in sites.items() if "L3-L4" in s and ({"L2-L3", "L4-L5"} & s)}
res["laser_on_buried_sites"] = len(lob)
res["both_faces"] = sum(1 for s in lob.values() if {"L2-L3", "L4-L5"} <= s)
res["lob_in_U1_box"] = sum(1 for k in lob if inU1(k))
res["lob_with_vip_laser"] = sum(1 for k in lob if k in vip_xy)
free = [k for k in lob if not inU1(k) and k not in vip_xy]
res["lob_outside_U1_no_vip"] = len(free)
res["lob_outside_U1_no_vip_and_0.2512_from_smd"] = sum(1 for k in free if not near_pad(k))
res["lob_free_nets"] = dict(Counter(nets[k] for k in free if not near_pad(k)).most_common(12))
# any site (all 895): candidates by same coarse screen
allfree = [k for k in sites if not inU1(k) and k not in vip_xy and not near_pad(k)]
res["all_sites_outside_U1_no_vip_clear_of_smd"] = len(allfree)
res["all_sites_total"] = len(sites)
# stacked laser-on-laser interfaces at sites that also are via-in-pad
lol = {k: s for k, s in sites.items() if ({"Top-L2", "L2-L3"} <= s) or ({"L4-L5", "L5-Bot"} <= s)}
res["laser_on_laser_sites"] = len(lol)
res["lol_with_vip"] = sum(1 for k in lol if k in vip_xy)
res["lol_in_U1_box"] = sum(1 for k in lol if inU1(k))
# depth-3+ sites under U1
res["depth_ge3_in_U1"] = sum(1 for k, s in sites.items() if len(s) >= 3 and inU1(k))
res["depth_ge3_total"] = sum(1 for s in sites.values() if len(s) >= 3)
res["buried_total_sites"] = sum(1 for s in sites.values() if "L3-L4" in s)
res["buried_alone"] = sum(1 for s in sites.values() if s == {"L3-L4"})
print(json.dumps(res, indent=1))
