"""Escape study, step 5: A4 at 3 mil when the north edge may send only 22 Top tracks through the part row
(band.py), i.e. 10 channel tracks after the 12 ring-1 signals; the rest of the north ring-2/3 signals go to Bottom.
Run with and without the six 0201 caps that sit in the ring band (C107 C108 C109 C110 C112 C113).
    python -B a4_band.py"""
import importlib.util, os, sys, io, contextlib
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('ep', os.path.join(HERE, 'escape_plan.py'))
ep = importlib.util.module_from_spec(spec)
with contextlib.redirect_stdout(io.StringIO()):
    spec.loader.exec_module(ep)
budget = {'N': 22 - len(ep.side_balls('N', 0, ep.sig)), 'S': 18, 'W': 18, 'E': 18}
allB = {(b['i'], b['j']) for b in ep.B if b['ring'] in (2, 3) and ep.sig(b)}
band = {'C107', 'C108', 'C109', 'C110', 'C112', 'C113'}
for label, drop in (('caps as placed', set()), ('six band caps moved off the ring band', band)):
    ep.botpads[:] = [p for ps in ep.caps.values() for p in ps if p['ref'] not in drop]
    ep.out.clear()
    r0, _ = ep.bottom_escape(allB, 'probe', quiet=True)
    blk = {ij for ij, v in r0.items() if not v[0].startswith('ok')}
    onTop = set()
    for s in 'NSWE':
        ch = lambda a: [c for c in (a - 1, a) if 0 <= c <= 17]
        cl = [(('r2', a), ch(a)) for a, b in ep.top[s]['r2']] + [(('r3', a), ch(a)) for a, b in ep.top[s]['r3']]
        cl.sort(key=lambda kc: (ep.loc(s, kc[0][1], 1 if kc[0][0] == 'r2' else 2) not in blk, kc[0][0]))
        m = ep.match(cl)
        ks = sorted(m, key=lambda k: (ep.loc(s, k[1], 1 if k[0] == 'r2' else 2) not in blk, k[0]))[:budget[s]]
        onTop |= {ep.loc(s, k[1], 1 if k[0] == 'r2' else 2) for k in ks}
    rest = allB - onTop
    res, bad = ep.bottom_escape(rest, 'A4 3 mil, north Top budget %d channel tracks, %s: %d on Top, %d to Bottom' % (budget['N'], label, len(onTop), len(rest)))
    print('\n'.join(ep.out))
