"""probe.py -- planner B scratch: one JTAG net alone on a model, several via costs / windows -> probe/<net>_<vc>_<mg>.json"""
import json, math, os, sys, time
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import blib  # noqa
import router as R
import fastroute as FR
import route_conn as C
HDR = {'TCK': ('JP3', '1'), 'TMS': ('JP3', '2'), 'TDI': ('JP4', '1'), 'TDO': ('JP4', '2')}
model, net = sys.argv[1], sys.argv[2]
vcs = [float(v) for v in sys.argv[3].split(',')]
mgs = [float(v) for v in sys.argv[4].split(',')]
tag = sys.argv[5] if len(sys.argv) > 5 else 'p'
R.CLEAR = float(os.environ.get('CLR', '0.10'))
R.EDGE = 0.40
XL = float(os.environ.get('XLIM', '34'))
M = json.load(open(model))
isl = C.islands(M)
ref, pad = HDR[net]
pi = [i for i, p in enumerate(M['pads']) if p['ref'] == ref and p['pad'] == pad][0]
hdr = [g for g in isl[net] if pi in g['pads']][0]
main_g = max([g for g in isl[net] if pi not in g['pads']], key=lambda g: len(g['tracks']) + len(g['pads']))
sub = {'pads': [i for i in main_g['pads'] if M['pads'][i]['x'] <= XL],
       'tracks': [i for i in main_g['tracks'] if max(M['tracks'][i]['x1'], M['tracks'][i]['x2']) <= XL],
       'vias': [i for i in main_g['vias'] if M['vias'][i]['x'] <= XL]}
B = R.Board(M)
for vc in vcs:
    for mg in mgs:
        TF = float(os.environ.get('TF', '1.5')); SF = float(os.environ.get('SF', '1.0'))
        R.VIA_COST.update({'stack_top': vc * SF, 'stack_bot': vc * SF, 'buried': vc, 'through': vc * TF})
        Rt = FR.FastRouter(B, 4000000)
        t1 = time.time()
        win = R.window(B, [R.bbox(M, hdr), R.bbox(M, sub)], mg)
        r = Rt.route(net, R.island_mask(B, M, hdr, win), R.island_mask(B, M, sub, win), win)
        if not r:
            print('%s vc %.1f mg %.1f: FAIL %s %.0fs' % (net, vc, mg, Rt.why, time.time() - t1), flush=True)
            continue
        Rt.commit(net, *r)
        L = sum(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) for t in Rt.out_t)
        th = sum(1 for v in Rt.out_v if v['from'] == 'Top Layer' and v['to'] == 'Bottom Layer')
        print('%s vc %.1f mg %.1f: %.2f mm, %d via objs (%d through), %d tracks, %.0fs  %s' % (
            net, vc, mg, L, len(Rt.out_v), th, len(Rt.out_t), time.time() - t1,
            ' '.join('%s-%s@%.2f,%.2f' % (v['from'][:2], v['to'][:2], v['x'], v['y']) for v in Rt.out_v)), flush=True)
        json.dump({'tracks': Rt.out_t, 'vias': Rt.out_v}, open(os.path.join(HERE, 'probe', '%s_%s_%g_%g.json' % (tag, net, vc, mg)), 'w'))
        B = R.Board(M)   # fresh raster for the next probe
