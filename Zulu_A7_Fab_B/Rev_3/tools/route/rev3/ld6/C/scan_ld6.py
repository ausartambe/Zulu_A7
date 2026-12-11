"""scan_ld6.py -- planner C: grid scan of LD6 alone west of X1 (R136 parked at its current place), riding dot."""
import json, sys, time
sys.dont_write_bytecode = True
import cand as K
K.FULL = False
rows = []
t0 = time.time()
for rot in (0, 180):
    for i in range(0, 37):
        x = round(26.6 + 0.05 * i, 3)
        for j in range(0, 17):
            y = round(20.40 + 0.05 * j, 3)
            r = K.evaluate({'x': x, 'y': y, 'rot': rot}, {'x': 35.6, 'y': 19.1, 'rot': 0}, verbose=False)
            m = r['mins']
            cu = min(c[1][0][0] for c in r['copper'] if c[0].startswith('LD6'))
            web = min(c[1][0][0] for c in r['mask'] if c[0].startswith('LD6'))
            cc = r['bodies']['LD6']['cc_slack'][0][0]
            bp = r['bodies']['LD6']['bodypad_slack'][0][0]
            s = r['silk']
            dot_ok = s['dot_k'] and s['dot_lead'] >= 0.05 and s['dot_worst'][0] >= 0 and not s['dot_body']
            rows.append((rot, x, y, cu, web, cc, bp, dot_ok, s['dot_lead'], s['dot_worst'][0], s['dot_near'][0][1] if not s['dot_k'] else 'K',
                         r['copper'][0][1][0][1] if r['copper'][0][1] else '', [c for c in r['copper'] if c[0].startswith('LD6')]))
print('scanned %d in %.0f s' % (len(rows), time.time() - t0))
json.dump(rows, open('work/scan_ld6.json', 'w'), default=str)
ok = [r for r in rows if r[3] >= 0.10 and r[4] >= 0.10 and r[5] >= 0 and r[6] >= 0]
print('placements with copper >= 0.10, web >= 0.10, CC ok, body-pad ok: %d (rot0 %d, rot180 %d)' % (
    len(ok), sum(1 for r in ok if r[0] == 0), sum(1 for r in ok if r[0] == 180)))
okd = [r for r in ok if r[7]]
print('... and riding dot ok: %d (rot0 %d, rot180 %d)' % (len(okd), sum(1 for r in okd if r[0] == 0), sum(1 for r in okd if r[0] == 180)))
for rot in (0, 180):
    print('rot', rot)
    for r in sorted([r for r in ok if r[0] == rot], key=lambda r: (r[2], r[1])):
        print('   x %.2f y %.2f cu %.4f web %.4f cc+%.3f bp+%.3f dot %s lead %.3f dslack %.3f %s' % (r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8], r[9], r[10]))
