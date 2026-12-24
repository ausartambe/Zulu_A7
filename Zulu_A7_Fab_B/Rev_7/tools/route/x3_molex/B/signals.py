"""Final signals of plan B, finished by hand from the proposals of route.py + clean.py, written as centre lines.
python -B signals.py  -> signals.json (read by build.py)"""
import json
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
MX = os.path.dirname(HERE)
for p in (HERE, MX, MX + '/lib'):
    sys.path.insert(0, p)
import build as BLD  # noqa: E402
import geo as G  # noqa: E402
import nets as NT  # noqa: E402
import power as W  # noqa: E402

T, L3, L4, B, WT = W.T, W.L3, W.L4, W.B, 0.0762

# net -> (runs: layer and centre line, stacks: x, y, first layer, last layer)
SIG = {
    # under the card: contact laser pair, L3 east, one short dive below DAT2 / DAT3
    'SD-CLK': ([(L3, (2.60, 13.45), (3.20, 12.85), (5.55, 12.85)),
                (L4, (5.55, 12.85), (7.90, 12.85)),
                (L3, (7.90, 12.85), (13.29, 12.85), (15.80, 10.34)),
                (L4, (15.80, 10.34), (16.515, 10.34), (16.625, 10.45))],
               [(2.60, 13.45, T, L3), (5.55, 12.85, L3, L4), (7.90, 12.85, L3, L4), (15.80, 10.34, L3, L4)]),
    # all on L3; the branch to R35 leaves at (10.30, 17.05)
    'SD-CMD': ([(L3, (2.60, 11.60), (4.85, 11.60), (10.30, 17.05), (10.85, 17.05), (11.475, 16.425), (11.475, 16.025), (17.50, 10.00)),
                (L3, (10.30, 17.05), (10.10, 17.25), (10.10, 20.55))],
               [(2.60, 11.60, T, L3)]),
    # passes through the old stack at (11.05, 16.00), which carries the branch to R34-1
    'SD-DAT0': ([(L3, (2.60, 16.00), (8.45, 16.00), (8.90, 16.45)),
                 (L4, (8.90, 16.45), (10.525, 16.45), (10.975, 16.00), (11.05, 16.00)),
                 (L3, (11.05, 16.00), (11.05, 15.60), (15.60, 11.05)),
                 (L4, (15.60, 11.05), (16.125, 10.525))],
                [(2.60, 16.00, T, L3), (8.90, 16.45, L3, L4), (11.05, 16.00, L3, L4), (15.60, 11.05, L3, L4)]),
    'SD-DAT1': ([(L3, (2.60, 17.10), (4.60, 19.10), (9.75, 19.10)),
                 (L4, (9.75, 19.10), (11.45, 19.10))],
                [(2.60, 17.10, T, L3), (9.75, 19.10, L3, L4)]),
    # L4 past R34 (laser pair into R34-3), then under FPGA-TCK on L3 for the last millimetre
    'SD-DAT2': ([(L3, (2.60, 9.40), (4.00, 9.40), (11.00, 16.40)),
                 (L4, (11.00, 16.40), (13.225, 18.625), (13.825, 18.625), (15.90, 16.55), (15.90, 16.15), (16.55, 15.50), (16.60, 15.50)),
                 (L3, (16.60, 15.50), (16.60, 16.25), (16.70, 16.35)),
                 (L4, (16.70, 16.35), (17.05, 16.70))],
                [(2.60, 9.40, T, L3), (11.00, 16.40, L3, L4), (13.50, 18.625, L4, B), (16.60, 15.50, L3, L4), (16.70, 16.35, L3, L4)]),
    'SD-DAT3': ([(L3, (2.60, 10.50), (4.50, 10.50), (10.75, 16.75)),
                 (L4, (10.75, 16.75), (12.80, 18.80), (12.92, 18.92), (13.78, 18.92), (16.20, 16.50),
                  (16.425, 16.50), (16.975, 17.05), (17.15, 17.05)),
                 (B, (12.80, 18.80), (12.80, 19.00), (13.20, 19.40))],
                [(2.60, 10.50, T, L3), (10.75, 16.75, L3, L4), (12.80, 18.80, L4, B)]),
    # east of the VBATT strap, then one hop on Bottom below DAT2 and DAT3
    'PWR_CHRG': ([(L4, (7.925, 7.475), (9.45, 9.00), (12.50, 9.00), (14.575, 11.075), (14.575, 15.375), (15.60, 16.40)),
                  (B, (15.60, 16.40), (15.95, 16.75), (15.95, 17.70), (16.05, 17.80)),
                  (L4, (16.05, 17.80), (16.05, 17.25), (16.20, 17.10))],
                 [(15.60, 16.40, L4, B), (16.05, 17.80, L4, B)]),
    'LD4_A': ([(L3, (3.70, 13.825), (6.675, 13.825), (9.60, 16.75)),
               (L4, (9.60, 16.75), (10.35, 16.75), (10.95, 17.35)),
               (L3, (10.95, 17.35), (14.60, 17.35), (14.70, 17.25)),
               (T, (14.70, 17.25), (17.875, 17.25))],
              [(9.60, 16.75, L3, L4), (10.95, 17.35, L3, L4), (14.70, 17.25, T, L3)]),
}


def main():
    rt, rv = NT.rip(BLD.base())
    dump = lambda s: sorted([list(q) for q in s], key=str)
    out = {'rip_t': dump({G.tk(t) for t in rt}), 'rip_v': dump({G.vk(v) for v in rv}),
           'tracks': [t for n, (runs, _) in SIG.items() for r in runs for t in W.line(n, r[0], WT, *r[1:])],
           'vias': [v for n, (_, st) in SIG.items() for x, y, a, b in st for v in W.stack(n, x, y, a, b)]}
    with open(HERE + '/signals.json', 'w', newline='\n') as f:
        json.dump(out, f, indent=0)


if __name__ == '__main__':
    main()
