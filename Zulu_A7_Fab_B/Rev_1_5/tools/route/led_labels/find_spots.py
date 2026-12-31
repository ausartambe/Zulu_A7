"""Fab B Rev 2 LED silkscreen labels: where can they go? (2026-11-28, owner: "is there room to add LED silkscreens on
Fab b?"). READ-ONLY. Port of Asar_feather/Rev_1/tools/route/led_labels/find_spots.py (itself from no-PMOD Rev 4).

    python tools/route/led_labels/find_spots.py <model.json>      (model from tools/route_model.py, current board)

Two label sets are searched for every LED (all seven are on Top (LD0-LD5 in the column between BTN and U2, LD6 by X1)):
  designators  LD0 LD1 LD2 LD3 LD4 LD5 LD6
  functions    LD0 LD1 LD2 PWR CHRG DONE RXTX   (the no-PMOD Rev 4 set)
Text style: stroke font, height 0.8 mm, stroke 0.15 mm (the no-PMOD label size PCBWay accepted). Also tried at
0.6 mm / 0.12 mm to show what a smaller label would buy.

Each candidate keeps MARGIN (0.26 mm; board rules Silk To Solder Mask 0.254 mm on pads, Silk To Silk 0.254 mm) from
every Top / through pad and every printing Top Overlay text, track, arc and fill; stays 0.3 mm inside the board edge
and off every Top part body (silk under a body is hidden); and sits nearer its own LED than any other LED by 0.3 mm.
Silk may cross vias: every via on this board is tented or plugged. Within each set the labels keep MARGIN from each
other (joint search, minimal total distance). Writes spots.json beside this file.
"""
import json
import math
import os
import struct
import sys

import olefile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(os.path.dirname(HERE))
ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
import body_check  # noqa: E402

U = 2.54e-6
MARGIN = 0.26
SETS = {
    'designators': {r: r for r in ('LD0', 'LD1', 'LD2', 'LD3', 'LD4', 'LD5', 'LD6')},
    'functions': {'LD0': 'LD0', 'LD1': 'LD1', 'LD2': 'LD2', 'LD3': 'PWR', 'LD4': 'CHRG', 'LD5': 'DONE', 'LD6': 'RXTX'},
}
SIZES = [(0.8, 0.15), (0.6, 0.12)]
PCB = os.path.join(ROOT, 'Imported zulu_a7.PrjPcb', 'zulu_a7_fab_b.PcbDoc')


def ink(text, x, y, rot, h, stroke):
    """Altium stroke-font ink box (same model as the no-PMOD label and U2-label searches)."""
    e = stroke / 2
    w = sum((5 / 6 if c in '1I' else 1) for c in text[:-1]) * h + (1 / 3 if text[-1] in '1I' else 2 / 3) * h
    return {0: (x - e, y - e, x + w + e, y + h + e), 90: (x - h - e, y - e, x + e, y + w + e)}[rot]


def gap(a, b):
    dx = max(a[0] - b[2], b[0] - a[2])
    dy = max(a[1] - b[3], b[1] - a[3])
    if dx < 0 and dy < 0:
        return max(dx, dy)
    return math.hypot(max(dx, 0), max(dy, 0))


def main():
    M = json.load(open(sys.argv[1]))
    W, H = M['board']['w'], M['board']['h']
    f = olefile.OleFileIO(PCB)
    comps = [dict(x.split('=', 1) for x in r.strip('|').split('|') if '=' in x)
             for r in f.openstream('Components6/Data').read().decode('latin-1', 'replace').split(chr(0))
             if 'PATTERN=' in r]

    def records(stream, nsub):
        d, i, out = f.openstream(stream).read(), 0, []
        while i + 5 <= len(d):
            i += 1
            subs = []
            for _ in range(nsub):
                n = struct.unpack('<I', d[i:i + 4])[0]
                subs.append(d[i + 4:i + 4 + n])
                i += 4 + n
            out.append(subs)
        return out

    silk = []
    for b, s in records('Texts6/Data', 2):
        if b[0] != 33:
            continue
        comp = struct.unpack('<H', b[7:9])[0]
        # free texts print; component-owned texts print only when they are a shown designator
        if comp != 0xFFFF and not (b[41] == 1 and comp < len(comps) and comps[comp].get('NAMEON') == 'TRUE'):
            continue
        txt = s[1:1 + s[0]].decode('latin-1') if s else ''
        if not txt.strip():
            continue
        x, y, h = [struct.unpack('<i', b[13 + 4 * k:17 + 4 * k])[0] * U for k in range(3)]
        rot = round(struct.unpack('<d', b[27:35])[0]) % 360
        st = struct.unpack('<i', b[36:40])[0] * U
        if rot in (0, 90):
            silk.append(ink(txt, x, y, rot, h, st))
        else:
            bx = ink(txt, x, y, (rot - 180) % 360, h, st)
            silk.append((2 * x - bx[2], 2 * y - bx[3], 2 * x - bx[0], 2 * y - bx[1]))
    for (b,) in records('Tracks6/Data', 1):
        if b[0] == 33:
            x1, y1, x2, y2, w = [struct.unpack('<i', b[13 + 4 * k:17 + 4 * k])[0] * U for k in range(5)]
            silk.append((min(x1, x2) - w / 2, min(y1, y2) - w / 2, max(x1, x2) + w / 2, max(y1, y2) + w / 2))
    for (b,) in records('Arcs6/Data', 1):
        if b[0] == 33:
            x, y, r = [struct.unpack('<i', b[13 + 4 * k:17 + 4 * k])[0] * U for k in range(3)]
            w = struct.unpack('<i', b[41:45])[0] * U
            silk.append((x - r - w / 2, y - r - w / 2, x + r + w / 2, y + r + w / 2))
    for (b,) in records('Fills6/Data', 1):
        if b[0] == 33:
            x1, y1, x2, y2 = [struct.unpack('<i', b[13 + 4 * k:17 + 4 * k])[0] * U for k in range(4)]
            silk.append((min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)))
    pads = [(p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2) for p in M['pads']
            if p['drill'] or 'Top Layer' in p['layers']]
    top = body_check.load(sys.argv[1])['Top']
    bodies = [b for v in top.values() for b in v['body']]
    own = {}
    for ref in SETS['designators']:
        pp = [p for p in M['pads'] if p['ref'] == ref]
        box = (min(p['x'] - p['w'] / 2 for p in pp), min(p['y'] - p['h'] / 2 for p in pp),
               max(p['x'] + p['w'] / 2 for p in pp), max(p['y'] + p['h'] / 2 for p in pp))
        for bb in top.get(ref, {}).get('body', []):
            box = (min(box[0], bb[0]), min(box[1], bb[1]), max(box[2], bb[2]), max(box[3], bb[3]))
        own[ref] = box

    def near(lst, c, r=7.0):
        return [o for o in lst if gap(o, (c[0] - r, c[1] - r, c[2] + r, c[3] + r)) <= 0]

    result = {}
    for th, ts in SIZES:
        for sname, labels in SETS.items():
            key = '%s %.1f' % (sname, th)
            cands = {}
            for ref, text in labels.items():
                c0 = own[ref]
                cx, cy = (c0[0] + c0[2]) / 2, (c0[1] + c0[3]) / 2
                obs, bods = near(silk + pads, c0), near(bodies, c0)
                out = []
                for rot in (0, 90):
                    # anchor grid widened to +-4.3 mm (the Asar review: a +-3 mm grid on the text's ANCHOR, its lower
                    # left corner, under-samples boxes west / south of the LED); d <= 3.0 below still bounds the box
                    for ix in range(-172, 173):
                        for iy in range(-172, 173):
                            x, y = round(cx + ix * 0.025, 3), round(cy + iy * 0.025, 3)
                            box = ink(text, x, y, rot, th, ts)
                            d = gap(box, c0)
                            if d > 3.0 or d < MARGIN:
                                continue
                            if box[0] < 0.3 or box[1] < 0.3 or box[2] > W - 0.3 or box[3] > H - 0.3:
                                continue
                            if any(gap(box, v) < d + 0.3 for r, v in own.items() if r != ref):
                                continue
                            g = min(gap(box, o) for o in obs) if obs else 9
                            if g < MARGIN or any(gap(box, b) < 0.05 for b in bods):
                                continue
                            score = d + (0.4 if rot else 0) + 0.2 * abs((box[1] + box[3]) / 2 - cy)
                            out.append((round(score, 3), rot, x, y, round(g, 3), tuple(round(v, 3) for v in box)))
                out.sort()
                cands[ref] = out
            # joint choice among the labels that have candidates
            pool = {r: v[:400:7][:60] for r, v in cands.items() if v}
            refs = sorted(pool, key=lambda r: len(pool[r]))
            best = [None, None]

            def search(i, chosen, total):
                if best[0] is not None and total >= best[0]:
                    return
                if i == len(refs):
                    best[0], best[1] = total, dict(chosen)
                    return
                for c in pool[refs[i]]:
                    if all(gap(c[5], o[5]) >= MARGIN for o in chosen.values()):
                        chosen[refs[i]] = c
                        search(i + 1, chosen, total + c[0])
                        del chosen[refs[i]]
            search(0, {}, 0.0)
            if best[1] is None and refs:   # no joint set with all of them: drop the most crowded until one exists
                for drop in refs:
                    sub = [r for r in refs if r != drop]
                    refs_backup = refs[:]
                    refs[:] = sub
                    search(0, {}, 0.0)
                    refs[:] = refs_backup
                    if best[1]:
                        break
            chosen = best[1] or {}
            print('== %s (h %.1f / stroke %.2f)' % (key, th, ts))
            for ref, text in labels.items():
                n = len(cands[ref])
                c = chosen.get(ref)
                if c:
                    print('  %s %-4s %5d candidates; chosen rot %d at (%.3f, %.3f) ink %s gap-to-LED score %.2f clearance %.3f'
                          % (ref, text, n, c[1], c[2], c[3], c[5], c[0], c[4]))
                else:
                    print('  %s %-4s %5d candidates; %s' % (ref, text, n, 'NO LEGAL SPOT' if not n else 'not in joint set'))
            result[key] = {r: dict(text=labels[r], candidates=len(cands[r]),
                                   chosen=(dict(rot=chosen[r][1], x=chosen[r][2], y=chosen[r][3], ink=chosen[r][5],
                                                clearance=chosen[r][4]) if r in chosen else None))
                           for r in labels}
    json.dump(result, open(os.path.join(HERE, 'spots.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
