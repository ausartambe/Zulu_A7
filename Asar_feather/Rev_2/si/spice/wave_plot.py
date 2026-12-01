"""Read waveforms at U1 (ball and die), max corner, nominal FBGA package, worst nets + a passing one. -> ../results/read_waves.png"""
import os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
SI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fig, axs = plt.subplots(2, 2, figsize=(14, 8), sharey=True)
for ax, net in zip(axs.ravel(), ['D6', 'D4', 'D15', 'D13']):
    z = np.load(os.path.join(SI, 'wave', '%s_read_max_bga_L1.5.npz' % net))
    t = z['t'] * 1e9
    s = (t > 7.5) & (t < 13)
    ax.plot(t[s], z['rx_pin'][s], label='U1 ball')
    ax.plot(t[s], z['rx_die'][s], label='U1 die')
    for y, c in ((-0.2, 'grey'), (-0.55, 'orange'), (-0.95, 'red')):
        ax.axhline(y, color=c, lw=0.8, ls='--')
    ax.set_title('%s read, max corner, FBGA 1.5 nH (falling edge)' % net)
    ax.set_xlabel('ns'); ax.grid(alpha=0.3); ax.legend()
axs[0][0].set_ylabel('V'); axs[1][0].set_ylabel('V')
fig.suptitle('Asar Rev_1 SDRAM reads, R = 0. Dashed: -0.20 V (Table 4 timing band), -0.55 V, -0.95 V (last Table 4 row)')
fig.tight_layout(); fig.savefig(os.path.join(SI, 'results', 'read_waves.png'), dpi=100); print('ok')
