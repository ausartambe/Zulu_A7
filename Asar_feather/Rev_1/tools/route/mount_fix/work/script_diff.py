"""Rev 1 scripts vs the merged Rev 2 scripts, read-only: every line that differs must be a board-guard / focus message
(Rev_2 -> Rev_1) or a header comment line (guard note, AsarSeriesRConn -> AsarRebuildConn); everything else -- every
FROM/TO pad, every removal guard, every via and track, every silk check -- must be byte-identical.
    python -B work/script_diff.py"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
T1 = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
T2 = os.path.normpath(os.path.join(T1, '..', '..', 'Rev_2', 'tools'))
bad = 0
for f in ('AsarMountPlace.pas', 'FeatherCopper_MountFix.pas', 'AsarMountSilk.pas', 'AsarMountPlace.PrjScr',
          'FeatherCopper_MountFix.PrjScr', 'AsarMountSilk.PrjScr'):
    a = open(os.path.join(T2, f), 'rb').read().decode('latin1').split('\n')
    b = open(os.path.join(T1, f), 'rb').read().decode('latin1').split('\n')
    changed = [(x, y) for x, y in zip(a, b) if x != y]
    ok = len(a) == len(b)
    for x, y in changed:
        allowed = (x.replace('Rev_2', 'Rev_1') == y or
                   x.replace('AsarSeriesRConn', 'AsarRebuildConn') == y or
                   x.replace('board guard changed Rev_1 -> Rev_2.', 'board guard Rev_1 as emitted.') == y)
        guard = 'Pos(' in y or 'ShowMessage(' in y
        if not allowed or (guard and 'Rev_1' not in y):
            ok = False
            print('  %s: unexpected difference\n    Rev 2: %s\n    Rev 1: %s' % (f, x, y))
    ng = sum(1 for x, y in changed if 'Pos(' in y)
    print('%-30s lines %d / %d, differing %d (guards %d, messages/comments %d): %s' % (
        f, len(a), len(b), len(changed), ng, len(changed) - ng, 'only guards/comments' if ok else 'FAIL'))
    bad += not ok
    if b and any('Rev_2' in y for y in b):
        print('  %s still mentions Rev_2' % f)
        bad += 1
print('SCRIPT DIFF: %s' % ('PASS' if not bad else 'FAIL'))
sys.exit(1 if bad else 0)
