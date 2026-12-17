"""Signal part of plan C: the topology route.py found with config Q5, drawn clean by hand (45 degrees, no jogs, gaps of 0.10 and more).

Order of the L3 fan-out from the contacts, south to north: DAT2, DAT3, CLK, LD4_A, CMD, DAT0, DAT1.  What is kept of the old routes
starts at: DAT1 L4 (7.25, 18.15), DAT0 L3 (7.925, 16.125), CMD L3 (9.15, 16.4), CLK buried via (16.625, 10.45), DAT2 stack to the Top
(15.975, 15.65), DAT3 L4 (16.95, 17.05), PWR_CHRG L4 (16.15, 17.075), TCK L3 (13.05, 20.075) and Top y = 18.725, LD4_A Top y = 17.25."""
import configs
from power import BOT, L3, L4, TOP, T, XF, YC, stack, through

W = 0.0762
tracks, vias = [], []


def sig(net, layer, *pts):
    global tracks
    tracks += T(net, layer, W, *pts)


# ---------------------------------------------------------------- SD-CLK: one stack, then L3 over L2 all the way to its old buried via
sig('SD-CLK', TOP, (2.20, 14.92), (2.90, 14.22), (2.90, 14.175), (3.675, 13.40))
vias += stack('SD-CLK', 3.675, 13.40, TOP, L3)
sig('SD-CLK', L3, (3.675, 13.40), (11.925, 13.40), (12.625, 12.70), (13.05, 12.70), (15.70, 10.05), (16.35, 10.05), (16.625, 10.325), (16.625, 10.45))
# ---------------------------------------------------------------- SD-CMD: L3, a 0.78 mm hop on L4 under SD-DAT0
vias += stack('SD-CMD', 2.20, 12.77, TOP, L3)
sig('SD-CMD', L3, (2.20, 12.77), (5.355, 15.925), (7.175, 15.925))
vias += stack('SD-CMD', 7.175, 15.925, L3, L4) + stack('SD-CMD', 7.725, 16.475, L3, L4)
sig('SD-CMD', L4, (7.175, 15.925), (7.725, 16.475))
sig('SD-CMD', L3, (7.725, 16.475), (9.075, 16.475), (9.15, 16.40))
# ---------------------------------------------------------------- SD-DAT0, SD-DAT1: straight L3 into what was there
vias += stack('SD-DAT0', 2.20, 17.12, TOP, L3) + stack('SD-DAT1', 2.20, 18.15, TOP, L3) + stack('SD-DAT1', 7.25, 18.15, L3, L4)
sig('SD-DAT0', L3, (2.20, 17.12), (6.38, 17.12), (7.375, 16.125), (7.925, 16.125))
sig('SD-DAT1', L3, (2.20, 18.15), (7.25, 18.15))
# ---------------------------------------------------------------- SD-DAT2: L3, a 0.6 mm hop on the Top over SD-CLK in the free window; branch to R34-3 from an in-line buried via
vias += stack('SD-DAT2', 2.20, 10.52, TOP, L3) + stack('SD-DAT2', 12.265, 12.64, TOP, L3) + stack('SD-DAT2', 12.69, 13.065, TOP, L3)
sig('SD-DAT2', L3, (2.20, 10.52), (2.57, 10.52), (4.69, 12.64), (12.265, 12.64))
sig('SD-DAT2', TOP, (12.265, 12.64), (12.69, 13.065))
sig('SD-DAT2', L3, (12.69, 13.065), (12.915, 13.065), (14.975, 15.125), (15.50, 15.65), (15.975, 15.65))
vias += stack('SD-DAT2', 14.975, 15.125, L3, L4) + stack('SD-DAT2', 13.825, 16.275, L4, BOT)
sig('SD-DAT2', L4, (14.975, 15.125), (13.825, 16.275))
sig('SD-DAT2', BOT, (13.825, 16.275), (13.85, 16.30))
# ---------------------------------------------------------------- SD-DAT3: L3, down once to L4 and into its old L4 run; branch to R34-4 from an in-line buried via
vias += stack('SD-DAT3', 2.20, 11.62, TOP, L3) + stack('SD-DAT3', 11.725, 13.025, L3, L4) + stack('SD-DAT3', 13.275, 15.925, L3, L4)
sig('SD-DAT3', L3, (2.20, 11.62), (3.605, 13.025), (11.725, 13.025))
sig('SD-DAT3', L4, (11.725, 13.025), (11.725, 14.375), (13.275, 15.925), (13.525, 16.175), (13.525, 16.3875), (13.7125, 16.575), (15.95, 16.575), (16.00, 16.525), (16.425, 16.525), (16.95, 17.05))
sig('SD-DAT3', L3, (13.275, 15.925), (13.25, 15.95), (13.25, 16.30))
# ---------------------------------------------------------------- LD4_A: L3, L4 under the socket's east side and USB5V0, up beside the LED row
sig('LD4_A', L3, (3.70, 13.825), (4.95, 15.075), (11.55, 15.075))
vias += stack('LD4_A', 11.55, 15.075, L3, L4) + through('LD4_A', 16.05, 18.175)
sig('LD4_A', L4, (11.55, 15.075), (14.65, 18.175), (16.05, 18.175))
sig('LD4_A', TOP, (16.05, 18.175), (16.975, 17.25), (17.875, 17.25))
# ---------------------------------------------------------------- PWR_CHRG: L4 without any new via, under the VU band and round R116
sig('PWR_CHRG', L4, (7.925, 7.475), (9.025, 8.575), (12.85, 8.575), (13.20, 8.925), (13.20, 9.425), (11.35, 11.275), (11.35, 13.175),
    (11.525, 13.35), (11.525, 14.65), (13.95, 17.075), (16.15, 17.075))
# ---------------------------------------------------------------- TCK: under USB5V0 on L4
sig('TCK', L3, (13.05, 20.075), (14.90, 20.075))
vias += stack('TCK', 14.90, 20.075, L3, L4) + through('TCK', 16.35, 18.625)
sig('TCK', L4, (14.90, 20.075), (16.35, 18.625))
sig('TCK', TOP, (16.35, 18.625), (16.45, 18.725), (23.925, 18.725))

DROP = configs.CONFIGS['Q2']['drop'] + [('LD4_A', TOP, 16.8, 16.9, 17.95, 17.35)]
KEEP = [('LD4_A', 3.7, 13.825)]
