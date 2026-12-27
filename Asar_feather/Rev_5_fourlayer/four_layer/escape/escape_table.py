"""Escape study, step 6: per-ball escape table for U1 on A4, C4 and non-HDI 4L (3 mil), with Rev 4 as reference.

    python -B escape_table.py        -> escape_table.csv (one row per U1 signal / routed-supply ball) + a summary

A4  = 3 mil, north edge limited to 10 channel tracks (band.py), cap-blocked balls get Top channels first, the rest
      full-stack in pad to Bottom (escape_plan.bottom_escape, caps as placed).
C4  = ring 1 Top, ring 2 laser+buried in pad -> L3, ring 3 full stack -> Bottom; a ring-3 ball blocked by a cap
      takes a Top channel (3 mil).
NH  = non-HDI: ring 1 Top, ring 2 Top channel (3 mil), ring 3 dog-bone to a ring-4 moat site, 0.20/0.35 through
      via, out on Bottom in the site column (or 'blocked' by a cap)."""
import importlib.util, os, io, contextlib, csv, collections
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('ep', os.path.join(HERE, 'escape_plan.py'))
ep = importlib.util.module_from_spec(spec)
with contextlib.redirect_stdout(io.StringIO()):
    spec.loader.exec_module(ep)
G, B, sig, loc, match = ep.G, ep.B, ep.sig, ep.loc, ep.match
ch = lambda a: [c for c in (a - 1, a) if 0 <= c <= 17]
balls = [b for b in B if b['ring'] <= 3 and sig(b)]

# ---- A4
ep.out.clear()
allB = {(b['i'], b['j']) for b in balls if b['ring'] in (2, 3)}
r0, _ = ep.bottom_escape(allB, 'probe', quiet=True)
blk = {ij for ij, v in r0.items() if not v[0].startswith('ok')}
budget = {'N': 22 - len(ep.side_balls('N', 0, sig)), 'S': 18, 'W': 18, 'E': 18}
a4top = {}
for s in 'NSWE':
    cl = [(('r2', a), ch(a)) for a, b in ep.top[s]['r2']] + [(('r3', a), ch(a)) for a, b in ep.top[s]['r3']]
    cl.sort(key=lambda kc: (loc(s, kc[0][1], 1 if kc[0][0] == 'r2' else 2) not in blk, kc[0][0]))
    m = match(cl)
    ks = sorted(m, key=lambda k: (loc(s, k[1], 1 if k[0] == 'r2' else 2) not in blk, k[0]))[:budget[s]]
    for k in ks: a4top[loc(s, k[1], 1 if k[0] == 'r2' else 2)] = 'Top channel %s%.1f' % (s, m[k] + 0.5)
a4bot, _ = ep.bottom_escape(allB - set(a4top), 'A4', quiet=True)

# ---- C4
r3 = {(b['i'], b['j']) for b in balls if b['ring'] == 3}
c4bot, _ = ep.bottom_escape(r3, 'C4', quiet=True)
c4top = {}
for s in 'NSWE':
    need = [(a, ch(a)) for a, b in ep.top[s]['r3'] if not c4bot[(b['i'], b['j'])][0].startswith('ok')]
    for a, c in match(need).items(): c4top[loc(s, a, 2)] = 'Top channel %s%.1f' % (s, c + 0.5)

# ---- non-HDI
nh2 = {}
for s in 'NSWE':
    r2 = ep.side_balls(s, 1, sig)
    for a, c in match([(a, ch(a)) for a, b in r2]).items(): nh2[loc(s, a, 1)] = 'Top channel %s%.1f' % (s, c + 0.5)
need = [(b['i'], b['j']) for b in B if b['ring'] == 3 and (sig(b) or b['cls'] == 'P')]
sites4 = [(i, j) for i in range(3, 16) for j in range(3, 16) if ep.ring(i, j) == 4]
m3 = match([(ij, [s for s in sites4 if abs(s[0] - ij[0]) <= 1 and abs(s[1] - ij[1]) <= 1]) for ij in need])

rows = []; cnt = collections.Counter()
for b in sorted(balls, key=lambda b: (b['ring'], b['side'], b['along'])):
    ij = (b['i'], b['j'])
    if b['ring'] == 1: a4 = c4 = nh = 'Top own column'
    else:
        a4 = a4top.get(ij) or ('Bottom full stack, ' + a4bot[ij][0] + (' ' + ','.join(a4bot[ij][1]) if a4bot[ij][1] else ''))
        if b['ring'] == 2:
            c4 = 'L3 laser+buried, own column'
            nh = nh2.get(ij, 'NO CHANNEL')
        else:
            c4 = c4top.get(ij) or ('Bottom full stack, ' + c4bot[ij][0] + (' ' + ','.join(c4bot[ij][1]) if c4bot[ij][1] else ''))
            if ij in m3:
                s4 = m3[ij]; s = b['side']; dx, dy = ep.out_dir(s); x, y = ep.xy(*s4)
                h = ep.land_free(x, y, 0.35, b['net']) + ep.lane_free(x, y, x + dx * 2.5, y + dy * 2.5, b['net'])
                nh = 'moat via (%d,%d) -> Bottom %s' % (s4[0], s4[1], ('BLOCKED ' + ','.join(sorted(set(h)))) if h else 'ok')
            else: nh = 'NO MOAT SITE'
    for k, v in (('A4', a4), ('C4', c4), ('NH', nh)):
        cnt[(k, 'fail' if ('blocked' in v.lower() or 'collides' in v or 'NO ' in v) else v.split(',')[0].split(' (')[0].replace('Top channel', 'Top channel').split(' N')[0].split(' S')[0].split(' W')[0].split(' E')[0])] += 1
    rows.append(dict(net=b['net'], ring=b['ring'], side=b['side'], i=b['i'], j=b['j'], x=round(b['x'], 3), y=round(b['y'], 3),
                     rev4_vip=b.get('vip') or '', rev4_exit='+'.join(b.get('exit') or []), A4=a4, C4=c4, nonHDI=nh))
with open(os.path.join(HERE, 'escape_table.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print('%d U1 balls (103 signals + VCCADC + VCC1V8 ring-3 supply) -> escape_table.csv' % len(rows))
for k in ('A4', 'C4', 'NH'):
    print('  %s: %s' % (k, {kk[1]: v for kk, v in sorted(cnt.items()) if kk[0] == k}))
