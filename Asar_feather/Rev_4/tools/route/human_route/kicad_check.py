"""kicad_check.py WORKDIR [--target] NAME=RESULT.json [NAME=RESULT.json ...]   (run with KiCad's python: "C:/Program Files/KiCad/10.0/bin/python.exe")

Second opinion on a re-route with KiCad's own engine, no code shared with judge.py: the Asar Rev 4 PcbDoc is loaded (read only), its
tracks and vias are replaced by those of RESULT.json, the planes are poured again, and kicad-cli runs the DRC and the connection check
with the board rules.  Two references are always checked too: "base" (the PcbDoc as it is) and "model" (model_base.json put through the same
rebuild as a result).  Compare a result with "model": KiCad's Altium import gives the PcbDoc's stacked lasers another via type than
the rebuild does, so "base" reports some 90 more holes_co_located than any rebuilt board.  Only what a result has beyond "model" counts.

Asar Feather port (2026-12-23) of Fab B Rev 7 kicad_check.py.  Rules written to the .kicad_dru are the PcbDoc's own (rules.txt), not
the 0.09 design target of judge.py, so the base is clean in KiCad as it is in Altium and every new violation is a real one:
  clearance 3 mil = 0.0762 (Clearance), SDRAM nets on L3 / L4 0.10 (3.937 mil), SDRAM-CLK there 0.20 (7.874 mil), copper to the X2
  NPTH holes 0.25 (Clearance_NPTH_Track), hole to hole 0.24 (9.4488 mil), edge 0.30 (router.EDGE; the PcbDoc has no edge rule),
  via land >= 0.25 and drill >= 0.10 (the 0.25 / 0.10 lasers of RoutingVias), ring >= 0.06 (buried 0.27 / 0.15), track >= 0.0762.
  SDRAM nets come from the PcbDoc classes (lib/asar_facts.json).  The board size comes from model_base.json.
--target  uses judge.py's design target 0.09 (router.CLEAR) as the board clearance instead of the 3 mil rule; the base itself then has
          some 920 gaps under it, so read the clearance count of a result against "model" (counts per type, not positions).
WORKDIR must be a folder of your own (scratch); nothing is written next to the PcbDoc.
"""
import collections
import json
import os
import re
import subprocess
import sys

import pcbnew
import wx

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(os.path.dirname(HERE))
BOARD = os.path.join(os.path.dirname(TOOLS), 'Asar_feather.PrjPcb', 'asar_feather.PcbDoc')
CLI = 'C:/Program Files/KiCad/10.0/bin/kicad-cli.exe'
_B = json.load(open(os.path.join(HERE, 'model_base.json')))['board']
W, H = _B['w'], _B['h']                                                 # 50.80 x 22.86
FX = json.load(open(os.path.join(HERE, 'lib', 'asar_facts.json')))
CL = FX['clearance']
SDRAM = sorted(CL['sdram_nets'])
CLK = 'SDRAM-CLK'
NPTH_MIN = CL['npth']                                                   # 0.25


def build(name, model, out, inner, clr):
    b = pcbnew.PCB_IO_MGR.FindPlugin(pcbnew.PCB_IO_MGR.ALTIUM_DESIGNER).LoadBoard(BOARD, None)
    c = b.GetBoardEdgesBoundingBox().GetCenter()
    F = pcbnew.FromMM
    P = lambda x, y: pcbnew.VECTOR2I(c.x + F(x - W / 2), c.y - F(y - H / 2))
    lid = {b.GetLayerName(l): l for l in b.GetEnabledLayers().CuStack()}
    canon = {b.GetLayerName(l): pcbnew.LayerName(l) if hasattr(pcbnew, 'LayerName') else b.GetStandardLayerName(l) for l in b.GetEnabledLayers().CuStack()}
    if model:
        M = json.load(open(model))
        for t in list(b.GetTracks()):
            b.Remove(t)
        for t in M['tracks']:
            o = pcbnew.PCB_TRACK(b)
            o.SetStart(P(t['x1'], t['y1']))
            o.SetEnd(P(t['x2'], t['y2']))
            o.SetWidth(F(t['w']))
            o.SetLayer(lid[t['layer']])
            o.SetNet(b.FindNet(t['net']))
            b.Add(o)
        for v in M['vias']:
            o = pcbnew.PCB_VIA(b)
            o.SetPosition(P(v['x'], v['y']))
            s = v['span']
            o.SetViaType(pcbnew.VIATYPE_THROUGH if len(s) == 6 else pcbnew.VIATYPE_BURIED if s[0] == 'L3-SIG' else pcbnew.VIATYPE_MICROVIA)
            o.SetLayerPair(lid[s[0]], lid[s[-1]])
            o.SetWidth(F(v['size']))
            o.SetDrill(F(v['hole']))
            o.SetNet(b.FindNet(v['net']))
            b.Add(o)
    p = os.path.join(out, name + '.kicad_pcb')
    r = ['(version 1)', '(rule board (constraint clearance (min %.4fmm)))' % clr,
         '(rule holes (constraint hole_to_hole (min %.4fmm)))' % CL['hole_hole'],
         '(rule edge (constraint edge_clearance (min %.2fmm)))' % CL['edge_router'],
         '(rule holeclr (constraint hole_clearance (min %.4fmm)))' % clr,
         '(rule npth (constraint hole_clearance (min %.3fmm)) (condition "B.Pad_Type == \'NPTH, mechanical\'"))' % NPTH_MIN,
         '(rule via (constraint via_diameter (min 0.25mm)))', '(rule drill (constraint hole_size (min 0.10mm)))',
         '(rule ring (constraint annular_width (min 0.06mm)))', '(rule width (constraint track_width (min 0.0762mm)))']
    for L in inner:
        L = canon.get(L, L)
        r += ['(rule sd_%s_%d (layer "%s") (constraint clearance (min %.4fmm)) (condition "A.NetName == \'%s\'"))' % (
            L.replace('.', ''), i, L, CL['sdram_inner'], q) for i, q in enumerate(SDRAM) if q != CLK]
        r.append('(rule clk_%s (layer "%s") (constraint clearance (min %.4fmm)) (condition "A.NetName == \'%s\'"))' % (L.replace('.', ''), L, CL['sdram_clk_inner'], CLK))
    open(os.path.join(out, name + '.kicad_dru'), 'w').write('\n'.join(r) + '\n')
    pcbnew.SaveBoard(p, b, True)
    print('layers', json.dumps(canon))
    return p


def main():
    out = os.path.abspath(sys.argv[1])
    os.makedirs(out, exist_ok=True)
    global APP
    APP = wx.App(False)
    wx.Log.SetActiveTarget(wx.LogStderr())
    target = '--target' in sys.argv
    if target:
        sys.argv.remove('--target')
    clr = CL['design'] if target else CL['rule_generic']
    if sys.argv[2:3] == ['--build']:                                   # one board per process: KiCad's module is not happy with several
        build(sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None, out, CL['inner_layers'], clr)
        sys.stdout.flush()
        os._exit(0)
    jobs = [('base', None), ('model', os.path.join(HERE, 'model_base.json'))] + [a.split('=', 1) for a in sys.argv[2:]]
    print('board clearance %.4f mm (%s)' % (clr, 'design target' if target else 'PcbDoc rule'))
    for k in range(0, len(jobs), 4):                                    # at most 4 KiCad builds at a time (shared computer)
        bs = [subprocess.Popen([sys.executable, '-B', os.path.abspath(__file__), out] + (['--target'] if target else []) + ['--build', n] +
                               ([os.path.abspath(m)] if m else []), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True) for n, m in jobs[k:k + 4]]
        for q in bs:
            o = q.communicate()[0]
            if 'layers' in o and k == 0 and q is bs[0]:
                print(o.strip().splitlines()[-1])
    for n, _ in jobs:
        t = open(os.path.join(out, n + '.kicad_pcb')).read()
        print('%-6s %d tracks, %d vias' % (n, len(re.findall(r'^\s*\(segment\b', t, re.M)), len(re.findall(r'^\s*\(via\b', t, re.M))))
    ps = [(n, os.path.join(out, n + '.kicad_pcb')) for n, _ in jobs]
    res = {}
    for k in range(0, len(ps), 4):
        run = [(n, p, subprocess.Popen([CLI, 'pcb', 'drc', '--format', 'json', '--severity-all', '--refill-zones', '-o', p[:-10] + '.json', p],
                                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)) for n, p in ps[k:k + 4]]
        for n, p, q in run:
            q.communicate()
            d = json.load(open(p[:-10] + '.json'))
            c = collections.Counter(v['type'] for v in d['violations'])
            c['UNCONNECTED'] = len(d['unconnected_items'])
            res[n] = (c, d)
    keys = sorted(set().union(*[c for c, _ in res.values()]))
    print('%-32s' % 'type' + ''.join('%10s' % n for n in res))
    for k in keys:
        print('%-32s' % k + ''.join('%10d' % c[k] for c, _ in res.values()))
    # counts can hide a swap (one gap gone, another one made): list what each result has that the rebuilt base ("model") has not,
    # by violation type and item positions; holes_co_located (stacked lasers, count varies run to run) and footprint-library notes skip
    skip = {'holes_co_located', 'lib_footprint_issues'}
    key = lambda v: (v['type'], tuple(sorted((round(i['pos']['x'], 3), round(i['pos']['y'], 3), i.get('description', '')[:60]) for i in v.get('items', []))))
    ref = {key(v) for v in res['model'][1]['violations']} | {('UNCONNECTED', key(v)[1]) for v in res['model'][1]['unconnected_items']}
    for n, (c, d) in res.items():
        if n in ('base', 'model'):
            continue
        mine = [v for v in d['violations'] if v['type'] not in skip] + [dict(v, type='UNCONNECTED') for v in d['unconnected_items']]
        newv = [v for v in mine if (v['type'], key(v)[1]) not in ref]
        print('%s: %d new against model %s' % (n, len(newv), dict(collections.Counter(v['type'] for v in newv))))
        for v in newv[:4]:
            print('    %s: %s' % (v['type'], ' | '.join(i.get('description', '')[:90] for i in v.get('items', []))))


if __name__ == '__main__':
    main()
