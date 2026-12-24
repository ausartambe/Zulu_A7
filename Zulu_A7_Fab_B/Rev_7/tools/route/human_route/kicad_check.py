"""kicad_check.py WORKDIR NAME=RESULT.json [NAME=RESULT.json ...]     (run with KiCad's python)

Second opinion on a re-route with KiCad's own engine, no code shared with judge.py: the Rev_7 PcbDoc is loaded, its tracks and vias
are replaced by those of RESULT.json, the planes are poured again, and kicad-cli runs the DRC and the connection check with the
board rules.  "base" is always checked too (the board as it is); only what a result has beyond the base counts against it."""
import collections, json, os, re, subprocess, sys
import pcbnew, wx
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
BOARD = os.path.join(os.path.dirname(TOOLS), 'Imported zulu_a7.PrjPcb', 'zulu_a7_fab_b.PcbDoc')
CLI = 'C:/Program Files/KiCad/10.0/bin/kicad-cli.exe'
W, H = 68.58, 25.4
INNER = {'L3-SIG': 'In2.Cu', 'L4-SIG': 'In3.Cu'}
SDRAM = 'A0 A1 A10 A11 A12 A2 A3 A4 A5 A6 A7 A8 A9 BS0 BS1 CAS# CKE D0 D1 D10 D11 D12 D13 D14 D15 D2 D3 D4 D5 D6 D7 D8 D9 LDQM RAS# SDRAM-CLK SDRAM-CS# SDRAM-D0 SDRAM-D1 SDRAM-D10 SDRAM-D11 SDRAM-D12 SDRAM-D13 SDRAM-D14 SDRAM-D15 SDRAM-D2 SDRAM-D3 SDRAM-D4 SDRAM-D5 SDRAM-D6 SDRAM-D7 SDRAM-D8 SDRAM-D9 UDQM WE#'


def build(name, model, out, sd):
    b = pcbnew.PCB_IO_MGR.FindPlugin(pcbnew.PCB_IO_MGR.ALTIUM_DESIGNER).LoadBoard(BOARD, None)
    c = b.GetBoardEdgesBoundingBox().GetCenter(); F = pcbnew.FromMM
    P = lambda x, y: pcbnew.VECTOR2I(c.x + F(x - W / 2), c.y - F(y - H / 2))
    lid = {b.GetLayerName(l): l for l in b.GetEnabledLayers().CuStack()}
    if model:
        M = json.load(open(model))
        for t in list(b.GetTracks()): b.Remove(t)
        for t in M['tracks']:
            o = pcbnew.PCB_TRACK(b); o.SetStart(P(t['x1'], t['y1'])); o.SetEnd(P(t['x2'], t['y2'])); o.SetWidth(F(t['w']))
            o.SetLayer(lid[t['layer']]); o.SetNet(b.FindNet(t['net'])); b.Add(o)
        for v in M['vias']:
            o = pcbnew.PCB_VIA(b); o.SetPosition(P(v['x'], v['y'])); s = v['span']
            o.SetViaType(pcbnew.VIATYPE_THROUGH if len(s) == 6 else pcbnew.VIATYPE_BURIED if s[0] == 'L3-SIG' else pcbnew.VIATYPE_MICROVIA)
            o.SetLayerPair(lid[s[0]], lid[s[-1]]); o.SetWidth(F(v['size'])); o.SetDrill(F(v['hole'])); o.SetNet(b.FindNet(v['net'])); b.Add(o)
    p = os.path.join(out, name + '.kicad_pcb')
    names, inner = sd, INNER
    r = ['(version 1)', '(rule board (constraint clearance (min 0.09mm)))', '(rule holes (constraint hole_to_hole (min 0.24mm)))',
         '(rule edge (constraint edge_clearance (min 0.30mm)))', '(rule holeclr (constraint hole_clearance (min 0.09mm)))',
         '(rule via (constraint via_diameter (min 0.27mm)))', '(rule drill (constraint hole_size (min 0.15mm)))',
         '(rule ring (constraint annular_width (min 0.06mm)))', '(rule width (constraint track_width (min 0.08mm)))']
    for L in inner.values():
        r += ['(rule sd_%s_%d (layer "%s") (constraint clearance (min 0.10mm)) (condition "A.NetName == \'%s\'"))' % (L.replace('.', ''), i, L, q) for i, q in enumerate(names)]
        r.append('(rule clk_%s (layer "%s") (constraint clearance (min 0.20mm)) (condition "A.NetName == \'SDRAM-CLK\'"))' % (L.replace('.', ''), L))
    open(os.path.join(out, name + '.kicad_dru'), 'w').write('\n'.join(r) + '\n')
    pcbnew.SaveBoard(p, b, True); return p


def main():
    out = os.path.abspath(sys.argv[1]); os.makedirs(out, exist_ok=True)
    global APP; APP = wx.App(False); wx.Log.SetActiveTarget(wx.LogStderr())
    if sys.argv[2:3] == ['--build']:                                   # one board per process: KiCad's module is not happy with several
        build(sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None, out, SDRAM.split()); sys.stdout.flush(); os._exit(0)
    jobs = [('base', None)] + [a.split('=', 1) for a in sys.argv[2:]]
    bs = [subprocess.Popen([sys.executable, '-B', os.path.abspath(__file__), out, '--build', n] + ([os.path.abspath(m)] if m else []), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True) for n, m in jobs]
    for q in bs: q.communicate()
    for n, _ in jobs:
        t = open(os.path.join(out, n + '.kicad_pcb')).read(); print('%-6s %d tracks, %d vias' % (n, len(re.findall(r'^\s*\(segment\b', t, re.M)), len(re.findall(r'^\s*\(via\b', t, re.M))))
    ps = [(n, os.path.join(out, n + '.kicad_pcb')) for n, _ in jobs]
    run = [(n, p, subprocess.Popen([CLI, 'pcb', 'drc', '--format', 'json', '--severity-all', '--refill-zones', '-o', p[:-10] + '.json', p], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)) for n, p in ps]
    res = {}
    for n, p, q in run:
        o = q.communicate()[0].decode(errors='replace')
        d = json.load(open(p[:-10] + '.json')); c = collections.Counter(v['type'] for v in d['violations']); c['UNCONNECTED'] = len(d['unconnected_items']); res[n] = (c, d)
    keys = sorted(set().union(*[c for c, _ in res.values()])); print('%-32s' % 'type' + ''.join('%10s' % n for n in res))
    for k in keys: print('%-32s' % k + ''.join('%10d' % c[k] for c, _ in res.values()))


if __name__ == '__main__': main()
