import sys, json
from collections import defaultdict
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[3])
import fab_facts as ff  # tools/fab_facts.py; the tools dir is argv[3]
B = ff.read_board(sys.argv[1]); F = json.load(open(sys.argv[2], encoding="utf-8"))
key = lambda x, y: (round(x, 3), round(y, 3))
sites = defaultdict(set)
for v in B["vias"]:
    if v["span"] != ff.THRU: sites[key(v["x"], v["y"])].add(ff.SPAN_SHORT[v["span"]])
vip = {key(e["via_x"], e["via_y"]) for e in F["via_in_pad"] if e["span"] != "Top-Bot"}
smd = [p for p in B["pads"] if p["layer"] in ("Top", "Bottom") and p["hole"] == 0]
clear = lambda k: all(ff.pad_point_dist(p, *k) >= 0.2512 for p in smd)
inU1 = lambda k: 19.65 <= k[0] <= 29.15 and 6.68 <= k[1] <= 16.18
u1all = [k for k in sites if inU1(k) and k not in vip and clear(k)]
u1lob = [k for k in u1all if "L3-L4" in sites[k] and ({"L2-L3", "L4-L5"} & sites[k])]
print(json.dumps(dict(u1_box_sites=sum(1 for k in sites if inU1(k)), u1_box_pad_clear_no_vip=len(u1all), of_which_laser_on_buried=len(u1lob))))
