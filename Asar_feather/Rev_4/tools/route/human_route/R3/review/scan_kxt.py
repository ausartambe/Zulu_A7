"""scan_kxt.py [RESULT] -- coupling-weighted same-layer exposure of victim nets, base -> result.
K = sum over victim track samples of k(D) * dl for the nearest copper of each aggressor net within 1.0 mm edge gap, where
k(D) = 1 / (1 + (D / h)^2) is the classic edge-coupled crosstalk fall-off over a reference plane at height h (D = centre-to-centre
distance, h = dielectric to the reference plane: Top / Bottom 0.071 mm prepreg, L3 0.0714 to L2, L4 0.0711 to L5).  Aggressors: tracks
and vias of every net sensitive.py does not call quiet (signals, clocks, switch nodes).  K is in mm of 'fully coupled' length.
Sensitive.py's near counts only gaps < 0.20 mm (k at that gap ~0.06), so copper parked at 0.20-0.30 mm (k ~0.04-0.06) is invisible to it.
Writes scan_kxt.txt here."""
import collections
import sys

from rlib import G, C, J, R, ROUTE, SHORT, load_pair, Grid, layer_objs, gap_pt
import sensitive as SN

HT = {'Top Layer': 0.071 + 0.0175, 'L3-SIG': 0.0714 + 0.0075, 'L4-SIG': 0.0711 + 0.0075, 'Bottom Layer': 0.071 + 0.0175}   # to mid-copper


def kexp(M, net):
    out = collections.Counter()
    band = collections.Counter()
    mine = [t for t in M['tracks'] if t['net'] == net]
    grids = {}
    for L in {t['layer'] for t in mine}:
        ob = [(k, o) for k, o in layer_objs(M, L) if k in ('t', 'v') and o['net'] and o['net'] != net and o['net'] not in SN.QUIET and
              o['net'] != SN.PARTNER.get(net)]
        grids[L] = Grid(ob)
    for t in mine:
        Lt = G.tlen(t)
        if Lt < 1e-6:
            continue
        h = HT[t['layer']]
        n = max(1, round(Lt / 0.05))
        for i in range(n):
            f = (i + .5) / n
            x, y = t['x1'] + (t['x2'] - t['x1']) * f, t['y1'] + (t['y2'] - t['y1']) * f
            best = {}
            for k, o in grids[t['layer']].near(x - 1.1, y - 1.1, x + 1.1, y + 1.1):
                g = gap_pt(k, o, x, y) - t['w'] / 2
                if g < 1.0:
                    wa = o['w'] if k == 't' else o['size']
                    D = g + (t['w'] + wa) / 2
                    if D < best.get(o['net'], (9, 9))[0]:
                        best[o['net']] = (D, g)
            for a, (D, g) in best.items():
                out[(a, t['layer'])] += Lt / n / (1 + (D / h) ** 2)
                band[0 if g < 0.2 else 1 if g < 0.3 else 2] += Lt / n / (1 + (D / h) ** 2)
    return out, band


def main():
    res = sys.argv[1] if len(sys.argv) > 1 else J.HERE + '/R3/candidate.json'
    B, N = load_pair(res)
    rows, det = [], []
    for net in tuple(SN.AN) + tuple(SN.FB) + tuple(SN.CK):
        (kb, bb), (kn, bn) = kexp(B, net), kexp(N, net)
        tb, tn = sum(kb.values()), sum(kn.values())
        rows.append('%-15s K %6.3f -> %6.3f mm (%+6.1f %%)   from gaps <0.20: %5.3f -> %5.3f   0.20-0.30: %5.3f -> %5.3f   0.30-1.0: %5.3f -> %5.3f' % (
            net, tb, tn, 100 * (tn - tb) / tb if tb else 0, bb[0], bn[0], bb[1], bn[1], bb[2], bn[2]))
        for a, L in sorted(set(kb) | set(kn), key=lambda q: -(kn.get(q, 0) - kb.get(q, 0))):
            d = kn.get((a, L), 0) - kb.get((a, L), 0)
            if d > 0.05:
                det.append('   %-15s %-4s %-16s K %5.3f -> %5.3f' % (net, SHORT[L], a, kb.get((a, L), 0), kn.get((a, L), 0)))
    txt = '\n'.join(rows) + '\n\nlargest rises per aggressor (> 0.05 mm of K):\n' + '\n'.join(det) + '\n'
    open(J.HERE + '/R3/review/scan_kxt.txt', 'w').write(txt)
    print(txt)


if __name__ == '__main__':
    main()
