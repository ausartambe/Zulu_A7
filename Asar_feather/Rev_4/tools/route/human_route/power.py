"""power.py RESULT [RESULT ...] [--limit 10] [--json out] [-j 4]  -- field-solved DC resistance of every supply net of the Asar Feather
from its source pad to every other pad, base against results; and for GND / VCC3V3 pads the resistance of the outer / inner copper to
the nearest plane vias (all plane vias of that copper island tied together).  Lists what got worse by more than --limit percent
(and 0.3 mOhm).  Port of Fab B Rev 7 human_route/power.py; the sources are Asar's (model_base.json pads, docs/ltc3556.md):

  VU        U8-24  LTC3556 VOUT (PowerPath output; on Asar U8-28 is EN, not VU as on Fab B)
  USB5V0    X1-1   micro-B VBUS                         VBATT   X4-1   battery connector
  VCC1V0    L3-2   U7 buck (SC189A) inductor output     NetL3_1 U7-5   U7 switch node
  VCC1V8    L2-2   LTC3556 Buck2 inductor output        PWR_SW2 U8-19  Buck2 switch node
  VCC3V3    plane L5 (buck-boost VOUT3 U8-12 feeds it)  PWR_SWAB3 U8-9, PWR_SWCD3 U8-14  buck-boost switch nodes
  PWR_SW    U8-26  PowerPath switch node (L8)           PWR_SW1 U8-4   Buck1 switch node (L9)
  PWR_FB1   L9-2   Buck1 output, unloaded sequencing slot (L9 -> C168, FB1 U8-6)
  VCCADC    L7-2   bead from VCC1V8                     GNDADC  L6-2   bead from GND
  FT-VCORE  U2-49  FT2232H VREGOUT                      FT-VPHY L4-1, FT-VPLL L5-1  beads from VCC3V3
  GND       plane L2
The first run on the base writes power_base.json next to this file (delete it by hand when the base changes).
"""
import json
import os
import sys

for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
    os.environ[_v] = '1'                                   # shared computer: one thread per worker
from multiprocessing import Pool  # noqa: E402

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
sys.path.insert(0, HERE)
import judge as J  # noqa: E402
import copper as K  # noqa: E402
import numpy as np  # noqa: E402
from scipy import sparse  # noqa: E402
from scipy.sparse.linalg import splu  # noqa: E402

SRC = {'VU': ('U8', '24'), 'USB5V0': ('X1', '1'), 'VBATT': ('X4', '1'), 'VCC1V0': ('L3', '2'), 'VCC1V8': ('L2', '2'), 'VCCADC': ('L7', '2'),
       'FT-VCORE': ('U2', '49'), 'FT-VPHY': ('L4', '1'), 'FT-VPLL': ('L5', '1'), 'PWR_SW': ('U8', '26'), 'PWR_SW1': ('U8', '4'),
       'PWR_SW2': ('U8', '19'), 'PWR_SWAB3': ('U8', '9'), 'PWR_SWCD3': ('U8', '14'), 'NetL3_1': ('U7', '5'), 'GNDADC': ('L6', '2'),
       'PWR_FB1': ('L9', '2')}
PLANE = {'GND': 'L2-GND', 'VCC3V3': 'L5-VCC3V3'}


def check(M):
    """every source pad exists and carries its net; the planes are the board's pours"""
    pads = {(p['ref'], p['pad']): p['net'] for p in M['pads']}
    for n, k in SRC.items():
        assert pads.get(k) == n, 'source %s-%s is %r, not %s' % (k[0], k[1], pads.get(k), n)
    for n, L in PLANE.items():
        assert M['planes'].get(L) == n, (L, M['planes'].get(L))
    pw = set(J.POWER) | {'GND', 'GNDADC'}
    missing = pw - set(SRC) - set(PLANE)
    assert not missing, 'power nets without a source: %s' % sorted(missing)


def full(path):
    M = J.load(HERE + '/model_base.json')
    if path != 'base':
        r = json.load(open(path))
        M['tracks'] = r['tracks']
        M['vias'] = r['vias']
        for v in M['vias']:
            v['span'] = J.G.span(v)
    return M


def peak_mb():
    try:
        import ctypes
        from ctypes import wintypes

        class PMC(ctypes.Structure):
            _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD), ('PeakWorkingSetSize', ctypes.c_size_t),
                        ('WorkingSetSize', ctypes.c_size_t), ('QuotaPeakPagedPoolUsage', ctypes.c_size_t), ('QuotaPagedPoolUsage', ctypes.c_size_t),
                        ('QuotaPeakNonPagedPoolUsage', ctypes.c_size_t), ('QuotaNonPagedPoolUsage', ctypes.c_size_t),
                        ('PagefileUsage', ctypes.c_size_t), ('PeakPagefileUsage', ctypes.c_size_t)]
        c = PMC()
        c.cb = ctypes.sizeof(PMC)
        k32 = ctypes.WinDLL('kernel32', use_last_error=True)
        k32.GetCurrentProcess.restype = wintypes.HANDLE
        k32.K32GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]
        if not k32.K32GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(c), c.cb):
            return float('nan')
        return c.PeakWorkingSetSize / 2 ** 20
    except Exception:
        return float('nan')


def job(a):
    path, net = a
    M = full(path)
    out = {}
    if net in SRC:
        F = K.Field(M, net, 0.025)
        for p in M['pads']:
            if p['net'] == net and (p['ref'], p['pad']) != SRC[net]:
                out['%s-%s' % (p['ref'], p['pad'])] = F.resistance(SRC[net], (p['ref'], p['pad']))
        return path, net, out, peak_mb()
    pl = PLANE[net]                       # tie the plane: every via of the net that reaches it is grounded with its barrel resistance
    M = dict(M, pads=[p for p in M['pads'] if p['net'] == net], vias=[v for v in M['vias'] if v['net'] == net], tracks=[t for t in M['tracks'] if t['net'] == net])
    F = K.Field(M, net, 0.04)
    gnd = np.zeros(F.n)
    x0, y0, idx, cov = F.lay[pl]
    for q in idx[idx >= 0]:
        gnd[q] = 1e6
    W = F.W
    L = (sparse.diags(np.asarray(W.sum(axis=1)).ravel() + gnd + 1e-12) - W).tocsc()
    lu = splu(L, permc_spec='MMD_AT_PLUS_A', options={'SymmetricMode': True}, diag_pivot_thresh=0.0)
    for p in M['pads']:
        w = F.weights(p['ref'], p['pad'])
        if w is None or not len(w[0]):
            continue
        rhs = np.zeros(F.n)
        np.add.at(rhs, w[0], w[1])
        x = lu.solve(rhs)
        out['%s-%s' % (p['ref'], p['pad'])] = float(rhs @ x) * 1000
    return path, net, out, peak_mb()


if __name__ == '__main__':
    a = sys.argv[1:]
    lim, js, nj = 10.0, None, 4
    if '--limit' in a:
        i = a.index('--limit')
        lim = float(a[i + 1])
        del a[i:i + 2]
    if '--json' in a:
        i = a.index('--json')
        js = a[i + 1]
        del a[i:i + 2]
    if '-j' in a:
        i = a.index('-j')
        nj = min(5, int(a[i + 1]))                         # at most 6 python processes of one agent: parent + 5
        del a[i:i + 2]
    check(full('base'))
    cache = HERE + '/power_base.json'
    base = json.load(open(cache)) if os.path.exists(cache) else None
    nets = list(SRC) + list(PLANE)
    jobs = [(p, n) for p in ([] if base else ['base']) + a for n in nets]
    R, peak = {}, 0.0
    with Pool(nj) as P:
        for p, n, o, mb in P.imap_unordered(job, jobs, 1):
            R.setdefault(p, {})[n] = o
            peak = max(peak, mb)
    if base is None:
        base = R['base']
        json.dump(base, open(cache, 'w'), indent=0)
        print('base: %d supply nets, %d paths (peak worker memory %.0f MB)' % (len(base), sum(len(v) for v in base.values()), peak))
        for n in nets:
            v = base[n]
            fin = [r for r in v.values() if r == r and r != float('inf')]
            print('   %-10s %-10s %3d pads   worst %7.2f mOhm   %s' % (n, '%s-%s' % SRC[n] if n in SRC else PLANE[n], len(v), max(fin) if fin else float('nan'),
                                                                     'OPEN: ' + ', '.join(k for k, r in v.items() if r == float('inf')) if any(r == float('inf') for r in v.values()) else ''))
    if js:
        json.dump(R, open(js, 'w'), indent=0)
    for p in a:
        worse = []
        tot = 0
        better = 0
        for n in nets:
            for k, r0 in base[n].items():
                r1 = R[p][n].get(k, float('inf'))
                tot += 1
                if r1 > r0 * (1 + lim / 100) and r1 - r0 > 0.3:
                    worse.append(((r1 / r0 - 1) * 100, n, k, r0, r1))
                if r1 < r0 * 0.9:
                    better += 1
        print('%s: %d paths, %d better by >10 %%, %d worse by >%g %%' % (p, tot, better, len(worse), lim))
        for w in sorted(worse, reverse=True)[:40]:
            print('   %+6.1f %%  %-9s %-8s %7.2f -> %7.2f mOhm' % w)
