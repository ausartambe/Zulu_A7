"""manual_x3.py: hand-placed X3 copper -> manual_x3.json + xrip_x3.json (extra rip = dead partial-route copper that is in the way)
VU: island2<->1 Top (2 vias each side), island1<->3 Top, C148-2 (VIN3 bypass under slot 2) <-> U8-11 on L3 at 1.10 mm
GND: G1..G4 two Top-L2 lasers each, X3-6 one; C149/C161/C168/C78 through vias + 0.30 Bottom tracks
VCC3V3: X3-4 and BTN-2 stack_tie in pad"""
import json, sys
import xgeo as X
T, V = X.T, X.vias_of
TOP, BOT, L3, L4 = 'Top Layer', 'Bottom Layer', 'L3-SIG', 'L4-SIG'
PREP = X.PREP
dead = json.load(open(PREP + '/conflicts.json'))['dead_after_rip']
M0 = X.load_model()
tracks, vias = [], []
# ---- VU
V2 = (5.85, 8.85)
vias += V('through', 'VU', *V2)
tracks += [T('VU', TOP, 0.4, 5.325, 9.425, 6.55, 9.75), T('VU', TOP, 0.4, V2[0], V2[1], 6.55, 9.75),
           T('VU', TOP, 0.4, 6.55, 9.75, 7.025, 11.175)]
tracks += [T('VU', TOP, 0.4, 8.475, 11.675, 9.4, 7.45)]
for p in ((11.65, 11.85), (12.15, 11.85)):     # a 3rd stack in U8-11 (11.45,9.35) only touched the L3 track's side: dropped (dead branch)
    vias += V('stack_bot', 'VU', *p) + V('buried', 'VU', *p)
tracks += [T('VU', L3, 1.1, 11.65, 11.85, 12.0, 10.9), T('VU', L3, 1.1, 12.0, 10.9, 12.0, 9.35)]
# ---- GND pad ties (Top-L2 lasers in pad)
for p in ((1.0, 6.1), (1.9, 6.1), (2.0, 19.25), (2.9, 19.25), (15.6, 11.5), (15.6, 12.4), (15.6, 17.2), (15.6, 18.1),
          (5.1, 16.26)):
    vias += V('uvia_top', 'GND', *p)
# ---- GND bottom caps: through vias next to the pads, 0.30 Bottom tracks
CAPV = {'C149': (5.1, 20.3), 'C161': (4.275, 16.85), 'C168': (6.275, 16.775), 'C78': (2.2, 7.65)}
CAPT = {'C149': (5.1, 19.6), 'C161': (4.9, 16.95), 'C168': (6.45, 17.3), 'C78': (1.55, 7.45)}
for k in sys.argv[1:]:
    ref, x, y = k.split(':')
    CAPV[ref] = (float(x), float(y))
for ref, p in CAPV.items():
    vias += V('through', 'GND', *p)
    tracks.append(T('GND', BOT, 0.3, p[0], p[1], *CAPT[ref]))
# ---- VCC3V3 pad ties
for p in ((5.1, 14.06), (17.25, 14.75)):
    vias += V('stack_tie', 'VCC3V3', *p)
# ---- extra rip: dead partial routes in the way of the hand copper
dk_t = {X.tk(t) for t in dead['tracks']}
dk_v = {X.vk(dict(v, span=list(v['span']))) for v in dead['vias']}
xrip = {'remove': [], 'remove_vias': []}
for it in range(5):
    M = X.load_model(remove=xrip)
    pr = X.check(M, tracks, vias)
    hit = 0
    import geo
    idx = geo.Index()
    for t in M['tracks']:
        idx.add('t', t)
    for v in M['vias']:
        idx.add('v', v)
    for o in tracks:
        for k2, q, _ in idx.near('t', o, o['layer']):
            if q['net'] != o['net'] and X.J.gap('t', o, k2, q) < X.R.clearance(o['net'], o['layer']) + 0.05:
                if k2 == 't' and X.tk(q) in dk_t and q not in xrip['remove']:
                    xrip['remove'].append(q); hit += 1
                if k2 == 'v' and X.vk(q) in dk_v and q not in xrip['remove_vias']:
                    xrip['remove_vias'].append(q); hit += 1
    for o in vias:
        for l in o['span']:
            for k2, q, _ in idx.near('v', o, l):
                if q['net'] != o['net'] and X.J.gap('v', o, k2, q) < X.R.clearance(o['net'], l) + 0.05:
                    if k2 == 't' and X.tk(q) in dk_t and q not in xrip['remove']:
                        xrip['remove'].append(q); hit += 1
                    if k2 == 'v' and X.vk(q) in dk_v and q not in xrip['remove_vias']:
                        xrip['remove_vias'].append(q); hit += 1
    if not hit:
        break
# the USB5V0 north stub (dead) blocks the VU Top link: in the dead set, ripped explicitly
for t in M0['tracks']:
    if t['net'] == 'USB5V0' and t['layer'] == TOP and t['w'] == 0.2 and min(t['y1'], t['y2']) >= 8.79 and \
            max(t['y1'], t['y2']) <= 10.43 and 6.49 <= min(t['x1'], t['x2']) <= 6.96 and t not in xrip['remove']:
        assert X.tk(t) in dk_t, t
        xrip['remove'].append(t)
M = X.load_model(remove=xrip)
pr = X.check(M, tracks, vias)
json.dump({'tracks': tracks, 'vias': vias}, open('manual_x3.json', 'w'), indent=1)
json.dump(xrip, open('xrip_x3.json', 'w'), indent=1)
print('extra rip (dead only): %d tracks %d vias' % (len(xrip['remove']), len(xrip['remove_vias'])))
for t in xrip['remove']:
    print('   rip T', X.J.desc('t', t))
for v in xrip['remove_vias']:
    print('   rip V', X.J.desc('v', v))
for p in pr:
    print(p)
print('problems', len(pr))
