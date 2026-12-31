# Plan C: X3 to Molex 503398-1892, least change, lowest VU resistance

XF 0.80, YC 12.90, no part moved.  `python -B harness.py C` exits 0.  Figures are in gates.txt of the same run.

## Why this position
`sweep.py` ran conflicts.py over XF 0.50-0.80 and YC 11.1-12.93.  YC 12.90 to 12.93 disturbs the least live VU and SD copper: both
through vias beside U8-24 and U8-18's stack stay.  Below YC 12.0 about 14 mm of USB5V0 is saved, but 4 to 6 VU via sites are lost.

## Power
- VU: one Top band replaces the thin Top and L3 pieces: 0.55 past U8-25, 0.80 between the no-copper areas, 1.30 under the socket.
  It feeds U8-18 / C160 (0.90 wide), U8-11 / C148 (two stacks into the old L3 piece) and the Bottom run to L1 and X2-22.
  Two more stacks feed a 1.10 to 1.50 L3 band to U8-5 / C167, U7 and U8-1 / U8-28.
- USB5V0: 0.40 on Top east and south of X3, without the old via at (16.375, 7.275).  The wide loop south of X3 is gone.
- Ground ties that the socket displaced are stacks in the pads (R114, C168, U7) or a through via (R103).

## Signals
L3 over L2 from a stack in each contact pad.  SD-CLK has one short Top piece and no hop.  SD-CMD goes under SD-DAT0 on L4 (0.78 mm).
SD-DAT2 goes over SD-CLK on Top (0.6 mm) in the free window of the socket.  PWR_CHRG runs on L4 without a new via.
LD4_A and TCK go under USB5V0 on L4.

## The three WARN
- dead: four SD-DAT0 objects near (24, 17.5) were already dangling on the base; they are outside this job.
- margins: SD-DAT3 to CHAN22 on L4 0.0917 at (16.95, 17.05).  The old SD-DAT3 track had the same gap; both ends are old copper.
- sd_lengths: the branch to pull-up R34-3 is 4.6 mm, base 2.9 mm.  It only carries a pull-up.

## Files
power.py and signals.py hold the geometry, make_plan.py builds design.json and plan.json.
sweep.py, q.py, router_c.py, route.py, configs.py, clean.py, trial_signals.py, go.sh, show.sh are the tools that found the topology
(go.sh and show.sh need C_SCRATCH set).  signals.py takes its DROP list from configs.py.
