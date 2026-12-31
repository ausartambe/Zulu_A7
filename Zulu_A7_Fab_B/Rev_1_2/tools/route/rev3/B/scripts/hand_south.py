# hand_south.py: exec'd by hand.py (same namespace: add, via, drop, LAS_*, BUR, TOP..BOT)
# ---------------------------------------------------------------- X4 / DQ / GND ties
# D3: the ripped through via (33.975, 8.925) lands in the new X4-2 pad -> a buried L3-L4 + L4-L5 + L5-Bot stack at the
# SAME point (no Top land, X4-2 is Top-only); the D3 Bottom and L3 tracks stay as they are -> DQ length delta 0
via([BUR, LAS_45, LAS_B], 'D3', 33.975, 8.925, 'd3')
# U3-6 GND: the ripped GND through via (34.475, 9.0) also lands in X4-2 -> L2..Bottom stack at the same point (the plane
# on L2 is the tie); the Bottom GND track (34.75, 6.17)-(34.75, 8.6)-(34.475, 9.0) stays
via([LAS_23, BUR, LAS_45, LAS_B], 'GND', 34.475, 9.0, 'u3gnd')
# X4-2 GND pad: two Top-L2 lasers in the pad
via([LAS_T], 'GND', 34.39, 6.55, 'x4gnd')
via([LAS_T], 'GND', 34.39, 7.40, 'x4gnd')
# C8-1 GND: the ripped through via (37.15, 4.00) is under the new VU neck -> L2..Bottom stack at the same point
# (no Top land); the 0.5 Bottom track (37.15, 3.05)-(37.15, 4.00) from C8-1 stays
via([LAS_23, BUR, LAS_45, LAS_B], 'GND', 37.15, 4.00, 'c8gnd')

# ---------------------------------------------------------------- VU (Top) over X4: east under X4-2 (0.20, 0.10 to the
# pad), north round the TDI laser (35.60, 5.50), down x 36.10 (0.40 where it fits), the neck between X4-MP2 (top 3.70)
# and the SD-CMD laser (37.20, 4.50) at 0.20 (shared with CHAN23; 0.20 is today's width), then the kept east run
drop('VU', TOP, 34.65, 5.8, 36.525, 3.925)
drop('VU', TOP, 37.69, 3.3432, 42.825, 2.95)
add('VU', TOP, 0.2, [(34.05, 5.8), (35.0, 5.8), (35.2, 5.95), (35.3, 5.95)], 'vu')
add('VU', TOP, 0.4, [(35.3, 5.95), (35.95, 5.95), (36.1, 5.8), (36.1, 4.3)], 'vu')
add('VU', TOP, 0.2, [(36.1, 4.3), (36.1, 3.90), (37.62, 3.90), (38.2, 3.3041), (42.825, 2.95)], 'vu')

# ---------------------------------------------------------------- TDI / CHAN19 / CHAN25 under and around X4-MP2
# TDI: its L3 diagonal under MP2 (34.35,4.0)..(38.3,0.9) is replaced: L3 to a laser stack (35.60, 5.50) north of WE#,
# a straight Top run down x 35.60 (west of MP2, under VU's loop), a stack (35.65, 0.75), L3 along the south lane to the
# kept L3-L4 via (38.30, 0.90)
for a_, b_ in (((34.35, 4.0), (35.1, 4.0)), ((35.1, 4.0), (36.9362, 2.1638)), ((36.9362, 2.1638), (37.276, 2.1088)),
               ((37.276, 2.1088), (37.5986, 1.8284)), ((37.5986, 1.8284), (37.7592, 1.4675)),
               ((37.7592, 1.4675), (38.3, 0.9))):
    drop('TDI', L3, a_[0], a_[1], b_[0], b_[1])
add('TDI', L3, 0.0762, [(34.35, 5.575), (35.6, 5.5)], 'tdi')
via([LAS_T, LAS_23], 'TDI', 35.6, 5.5, 'tdi')
add('TDI', TOP, 0.0762, [(35.6, 5.5), (35.6, 0.85), (35.65, 0.75)], 'tdi')
via([LAS_T, LAS_23], 'TDI', 35.65, 0.75, 'tdi')
add('TDI', L3, 0.0762, [(35.65, 0.75), (36.0, 0.75), (38.3, 0.9)], 'tdi')
# CHAN19: its Top run now ends at a stack (35.30, 3.95) (west of the TDI run), L3 south-east under MP2 through the gap
# between CHAN20's two pocket vias (the old TDI diagonal's place) into the X2-29 land (38.80, 1.475)
drop('CHAN19', TOP, 34.2, 3.9, 35.65, 3.9)
drop('CHAN19', TOP, 35.65, 3.9, 35.8578, 3.74)
drop('CHAN19', TOP, 37.6281, 2.3772, 38.8, 1.475)
add('CHAN19', TOP, 0.0762, [(34.2, 3.9), (35.3, 3.9), (35.3, 3.95)], 'chan19')
via([LAS_T, LAS_23], 'CHAN19', 35.3, 3.95, 'chan19')
add('CHAN19', L3, 0.0762, [(35.3, 3.95), (36.25, 2.85), (36.6, 2.5), (36.9, 2.2), (37.075, 2.125), (38.35, 1.825),
                           (38.8, 1.475)], 'chan19')
# CHAN25: L3 run end moved back to (32.525, 3.00), buried hop to L4 under CHAN27/TCK (router trial path), buried back
# to L3 (33.875, 4.00), L3 north of the CHAN19 stack, south-east under MP2 to a stack (37.775, 2.80), Top lane y 2.6
# between PROG# and VU to the U1-W13 side through via (47.90, 2.00) (the old edge-band run y 0.36 is left to prune)
drop('CHAN25', L3, 24.1, 3.0, 33.8, 3.0)
add('CHAN25', L3, 0.0762, [(24.1, 3.0), (32.525, 3.0), (32.525, 2.9)], 'chan25')
via([BUR], 'CHAN25', 32.525, 2.9, 'chan25')
add('CHAN25', L4, 0.0762, [(32.525, 2.9), (32.775, 2.925), (33.875, 4.0)], 'chan25')
via([BUR], 'CHAN25', 33.875, 4.0, 'chan25')
add('CHAN25', L3, 0.0762, [(33.875, 4.0), (34.3, 4.25), (35.6, 4.25), (36.35, 3.5), (36.75, 3.0), (37.775, 2.8)],
    'chan25')
via([LAS_T, LAS_23], 'CHAN25', 37.775, 2.8, 'chan25')
add('CHAN25', TOP, 0.0762, [(37.775, 2.8), (37.975, 2.6), (46.325, 2.575), (46.7, 2.575), (46.85, 2.5), (47.575, 2.5),
                            (47.9, 2.175), (47.9, 2.0)], 'chan25')

# CHAN23 (Top): X2-33 side stack (37.00, 6.65) -> down the old line -> under the SD-CMD laser in the neck (y 4.17)
# -> the U1-V14 side end (38.20, 4.50)
add('CHAN23', TOP, 0.0762, [(37.0, 6.65), (36.83, 4.40), (37.06, 4.17), (37.95, 4.17), (38.2, 4.5)], 'chan23')

# VBATT (Top 0.30): kept run end (29.30, 6.025) -> into the new X4-1
add('VBATT', TOP, 0.3, [(29.3, 6.025), (32.2, 6.5)], 'vbatt')

# ---------------------------------------------------------------- CHAN20 (L3): new X2-30 (26.67, 1.27) -> y 0.65 under
# the VCC3V3 vias -> up beside the SD-CMD diagonal -> y 1.55 -> between the ANALOG-IO0 and FT-VPLL buried vias -> the
# pocket via (36.275, 2.40) -> L4 stub -> (37.00, 2.475) -> the U1-V15 side (L3). CHAN25's dead L3 tail is removed
# (CHAN25 is re-routed by the router from its run end (33.80, 3.00)).
drop('CHAN25', L3, 33.8, 3.0, 34.6, 2.2)
drop('CHAN25', L3, 34.6, 2.2, 34.8, 1.5)
drop('CHAN25', L3, 34.8, 1.5, 35.3, 1.0)
drop('CHAN25', L3, 35.3, 1.0, 35.8, 1.0)
add('CHAN20', L3, 0.0762, [(26.67, 1.27), (27.3, 0.65), (33.0, 0.65), (33.05, 1.55), (34.70, 1.55), (35.035, 1.259),
                           (35.5, 1.02), (36.275, 2.4)], 'chan20')
