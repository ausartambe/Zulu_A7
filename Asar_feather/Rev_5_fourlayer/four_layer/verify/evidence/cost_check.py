"""Re-derive the evidence report's 4-board cost figures (claim 5) from its own stated method."""
A = 675.0          # Rev 4 cart price, 4 boards (PCBWay online = 1+N+1 price only, per hdi_fab_facts.md line 55)
Z = 680.76         # Zulu HDI + VIP anchor, 5 boards
print("15-20 %% of 675: %.0f-%.0f USD" % (0.15*A, 0.20*A))
print("report range 85-205 USD as %% of 675: %.1f-%.1f %%" % (85/A*100, 205/A*100))
for base in (A, Z):
    hi = base*0.85 - 25; lo = base*0.80 - 100
    print("base %.2f: less 15-20 %% then 25-100 USD -> %.0f-%.0f USD (saving %.0f-%.0f vs 675)" % (base, lo, hi, A-hi, A-lo))
    print("base %.2f: less 15-20 %% only (no lamination credit) -> %.0f-%.0f USD (saving %.0f-%.0f)" % (base, base*0.80, base*0.85, A-base*0.85, A-base*0.80))
# Xilinx model applies the +20 % per two layers to the base board, not to the via-technology adders.
# UG1099 adders: blind +20-40, buried +25-60, microvia +30, via-in-pad +30, two layers +20 (additive reading).
for adders in (0.20+0.25+0.30+0.30, 0.40+0.60+0.30+0.30):
    base6 = A/(1+adders)            # 6L base board inside the 675
    base4 = base6/1.20              # same board with two fewer layers
    print("UG1099 additive reading, adders %.0f %%: 6L base %.0f, saving %.0f USD (%.1f %% of 675)" % (adders*100, base6, base6-base4, (base6-base4)/A*100))
print("plain 4L (c): 490.76 x 0.80-0.85 = %.0f-%.0f (report 400-430)" % (490.76*0.80, 490.76*0.85))
