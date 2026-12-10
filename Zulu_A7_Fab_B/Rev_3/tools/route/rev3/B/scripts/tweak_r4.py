"""tweak_r4.py: work/r4.json (router leftovers) -> work/r4b.json with two hand DFA fixes:
 LED2: the router's L3-Bot stack (33.225, 20.625) put its land 0.07 mm over the R84-1 pad corner (partial via-in-pad);
       moved to (33.35, 20.75), land clear of the pad, Bottom entry track ends inside the pad;
 GND (R86-1): the router's through via (31.075, 23.325) sat 0.02 mm from X1-MP2 (Top); moved to (31.00, 23.325),
       centred between MP1 and MP2 (about 0.1 mm to each)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bgeo as G
p = json.load(open(os.path.join(G.WORK, 'r4.json')))


def mv(x, y, nx, ny, net):
    n = 0
    for v in p['vias']:
        if v['net'] == net and abs(v['x'] - x) < 1e-6 and abs(v['y'] - y) < 1e-6:
            v['x'], v['y'] = nx, ny
            n += 1
    for t in p['tracks']:
        if t['net'] != net:
            continue
        for a, b in (('x1', 'y1'), ('x2', 'y2')):
            if abs(t[a] - x) < 1e-6 and abs(t[b] - y) < 1e-6:
                t[a], t[b] = nx, ny
                n += 1
    return n


print('LED2', mv(33.225, 20.625, 33.35, 20.75, 'LED2'))
for t in p['tracks']:
    if t['net'] == 'LED2' and t['layer'] == 'Bottom Layer':
        t.update(x1=33.35, y1=20.75, x2=33.0, y2=20.45)
print('GND', mv(31.075, 23.325, 31.0, 23.325, 'GND'))
json.dump(p, open(os.path.join(G.WORK, 'r4b.json'), 'w', newline='\n'), indent=1)
