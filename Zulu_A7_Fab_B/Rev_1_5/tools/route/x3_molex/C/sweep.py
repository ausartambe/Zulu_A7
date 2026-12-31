"""Sweep of conflicts.find over the placement window: how much live copper each (XF, YC) disturbs.  python -B C/sweep.py"""
import json, os, sys
sys.dont_write_bytecode = True
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace(chr(92), '/')
sys.path[:0] = [H, H + '/lib']
import conflicts as Q, geo as G, gates_mx as GM  # noqa: E402
M = json.load(open(H + '/model_base.json'))
idle = {id(t) for n in GM.SUPPLY for t in Q.idle_supply(M, n)}
rows = []
for xf in (0.5, 0.6, 0.7, 0.8):
    for yc in (11.1, 11.4, 11.7, 12.0, 12.2, 12.4, 12.6, 12.7, 12.8, 12.85, 12.9, 12.93):
        r, B = Q.find(M, xf, yc)
        rem = Q.removal(M, r)
        mm = {}
        for t in rem['remove']:
            if id(t) not in idle:
                k = 'SD' if t['net'].startswith('SD-') else t['net']
                mm[k] = mm.get(k, 0) + G.tlen(t)
        sites = {}
        for v in rem['remove_vias']:
            k = 'SD' if v['net'].startswith('SD-') else v['net']
            sites.setdefault(k, set()).add((round(v['x'], 3), round(v['y'], 3)))
        vu = sorted(sites.get('VU', []))
        rows.append((mm.get('VU', 0), xf, yc))
        print('XF %.2f YC %5.2f  VU %5.2f mm %d sites | USB5V0 %5.2f mm %d | SD %5.2f mm %d | GND %d 3V3 %d sites | LD4_A %.1f TDI %.1f TCK %.1f | all %5.1f mm  %s' % (
            xf, yc, mm.get('VU', 0), len(vu), mm.get('USB5V0', 0), len(sites.get('USB5V0', [])), mm.get('SD', 0), len(sites.get('SD', [])),
            len(sites.get('GND', [])), len(sites.get('VCC3V3', [])), mm.get('LD4_A', 0), mm.get('TDI', 0), mm.get('TCK', 0), sum(mm.values()),
            sorted(set(mm) - {'VU', 'USB5V0', 'SD', 'LD4_A', 'TDI', 'TCK'})), vu)
