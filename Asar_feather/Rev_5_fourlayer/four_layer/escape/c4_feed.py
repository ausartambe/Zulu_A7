"""Escape study, step 7: C4 supply feeds into the core on L3. A column a of a side is open on L3 through the ring band
when neither its ring-2 ball (L3 land if signal/VCC3V3 escaping on L3) nor its ring-3 ball (buried land of a full stack
if signal) has an L3 land. Prints runs of open columns per side (a run of n columns gives (n+1)*0.5 - 0.27 - 2*0.0762 mm of copper between the neighbouring 0.27 lands).
    python -B c4_feed.py"""
import importlib.util, os, io, contextlib
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('ep', os.path.join(HERE, 'escape_plan.py'))
ep = importlib.util.module_from_spec(spec)
with contextlib.redirect_stdout(io.StringIO()):
    spec.loader.exec_module(ep)
for s in 'NSWE':
    open_cols = []
    for a in range(2, 17):
        b2 = ep.G.get(ep.loc(s, a, 1)); b3 = ep.G.get(ep.loc(s, a, 2))
        l2 = b2 is not None and (ep.sig(b2) or b2['net'] == 'VCC3V3')
        l3 = b3 is not None and ep.sig(b3)
        if not l2 and not l3: open_cols.append(a)
    runs = []; cur = []
    for a in open_cols:
        if cur and a == cur[-1] + 1: cur.append(a)
        else:
            if cur: runs.append(cur)
            cur = [a]
    if cur: runs.append(cur)
    print('%s: open columns %s; runs %s; widest feed %.2f mm' % (s, open_cols, [len(r) for r in runs],
          max([(len(r) + 1) * 0.5 - 0.27 - 2 * 0.0762 for r in runs] or [0])))
