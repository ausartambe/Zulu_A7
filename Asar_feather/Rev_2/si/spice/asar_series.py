"""Series-resistor study for the Asar DQ reads: asar_sim.run_case with a resistor R between U3's ball and the board
(bus_sim's ZULU_RSER hook: an ideal R at the U3 end, which is where a source-series R belongs for reads), nominal FBGA
package and the low-L corner of the sweep. Writes ../results/results_series.json, pkg field 'rser<R>_<pkg>'.

    python asar_series.py [--r 15,22,33] [--pkgs bga_L1.5,bga_L1.0] [--ends u3,u1] [--nets D0,...] [--workers 10] [--tag series]
'u1' puts the R at U1's ball instead (position check: the nets are electrically short).
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import asar_sim as A


def run(task):
    net, corner, r, pkg, end = task
    A.np.savez_compressed = lambda *a, **k: None      # keep the R = 0 waveforms in ../wave untouched (worker only)
    if end == 'u3':
        os.environ['ZULU_RSER'] = str(r)
    else:                                              # R between U1's ball and the board (the receiving end)
        os.environ['ZULU_RSER'] = '0'
        import bus_sim as B
        orig = B.net_elements

        def patched(M, n, _o=orig, _r=r):
            el, n1, n3, rep = _o(M, n)
            return el + ['Rs1 u1pin %s %g' % (n1, _r)], 'u1pin', n3, rep
        B.net_elements = patched
    out = A.run_case((net, 'read', corner, 'fab', pkg))
    out['pkg'] = 'rser%g%s_%s' % (r, '' if end == 'u3' else 'atU1', pkg)
    out['rser'], out['r_end'] = r, end
    return out


def main():
    import multiprocessing as mp
    a = sys.argv[1:]
    rs = [float(x) for x in (a[a.index('--r') + 1].split(',') if '--r' in a else ['15', '22', '33'])]
    pkgs = a[a.index('--pkgs') + 1].split(',') if '--pkgs' in a else ['bga_L1.5', 'bga_L1.0']
    nets = a[a.index('--nets') + 1].split(',') if '--nets' in a else A.NETS
    workers = int(a[a.index('--workers') + 1]) if '--workers' in a else 10
    ends = a[a.index('--ends') + 1].split(',') if '--ends' in a else ['u3']
    tag = a[a.index('--tag') + 1] if '--tag' in a else 'series'
    T = [(n, c, r, p, e) for e in ends for p in pkgs for r in rs for c in ('typ', 'max') for n in nets]
    out = []
    with mp.Pool(workers, maxtasksperchild=1) as pool:
        for r in pool.imap_unordered(run, T):
            out.append(r)
            print(json.dumps(r), flush=True)
    json.dump(out, open(os.path.join(os.path.dirname(HERE), 'results', 'results_%s.json' % tag), 'w'), indent=1)
    print('done %d, errors %d' % (len(out), sum('error' in r for r in out)))


if __name__ == '__main__':
    main()
