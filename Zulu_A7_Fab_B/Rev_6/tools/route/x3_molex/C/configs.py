"""What route.py may lay anew.  drop = base copper taken away first (net, layer, box); groups = cells to join (layer index, x, y)."""
import power as PW
TOP, L3, L4, BOT = PW.TOP, PW.L3, PW.L4, PW.BOT
CT = {n: (0, 2.2, round(PW.YC + dy, 3)) for n, dy in (('SD-DAT2', -2.38), ('SD-DAT3', -1.28), ('SD-CMD', -0.18), ('SD-CLK', 2.02),
                                                      ('SD-DAT0', 4.22), ('SD-DAT1', 5.32))}
WEST = 0.4
CONFIGS = {}


def sd(net, *tails, **kw):
    return dict({'groups': [[CT[net]]] + [list(t) for t in tails], 'inpad': [CT[net]], 'layers': (0, 1, 2)}, **kw)


CONFIGS['Q1'] = {
    'tracks': PW.T('TCK', TOP, 0.0762, (17.9, 18.725), (23.925, 18.725)),
    'win': (0.4, 7.0, 18.2, 21.0), 'keep': [('LD4_A', 3.7, 13.825)],
    'drop': [('SD-DAT2', None, 8.5, 11.5, 14.1, 17.0), ('SD-DAT2', None, 14.9, 15.5, 15.4, 15.9), ('SD-DAT2', L3, 14.9, 15.4, 16.1, 15.9),
             ('SD-DAT3', None, 13.0, 14.2, 14.4, 15.4), ('SD-DAT3', L4, 14.0, 14.3, 17.0, 17.1), ('SD-DAT3', None, 13.05, 15.9, 13.45, 16.5),
             ('LD4_A', L3, 3.5, 13.6, 9.4, 14.6), ('LD4_A', TOP, 14.4, 14.5, 17.0, 17.1),
             ('PWR_CHRG', L4, 13.6, 14.5, 16.2, 17.2), ('PWR_CHRG', L3, 13.0, 13.0, 14.0, 14.9), ('PWR_CHRG', None, 13.6, 14.5, 13.95, 14.9),
             ('SD-CLK', L3, 6.5, 11.4, 9.4, 14.2), ('TCK', None, 14.0, 18.5, 24.0, 19.0)],
    'nets': {
        'SD-DAT1': sd('SD-DAT1', [(2, 7.25, 18.15)]),
        'SD-DAT0': sd('SD-DAT0', [(1, 7.925, 16.125), (1, 11.05, 16.0)]),
        'SD-CMD': sd('SD-CMD', [(1, 9.15, 16.4), (1, 10.9, 18.15), (1, 13.0, 16.05), (1, 13.0, 13.6)]),
        'SD-CLK': sd('SD-CLK', [(1, 16.275, 10.775)]),
        'SD-DAT2': sd('SD-DAT2', [(0, 15.975, 15.65), (1, 15.975, 15.65)], [(3, 13.85, 16.3), (3, 14.125, 16.575)], layers=(0, 1, 2, 3)),
        'SD-DAT3': sd('SD-DAT3', [(2, 16.95, 17.05), (2, 17.15, 17.05)], [(1, 13.25, 16.3), (1, 13.25, 19.45), (2, 13.25, 19.45)], layers=(0, 1, 2)),
        'LD4_A': {'groups': [[(k, 3.7, 13.825) for k in range(4)], [(0, 16.9, 17.025), (0, 17.875, 17.25)]], 'layers': (0, 1, 2, 3), 'through': True},
        'PWR_CHRG': {'groups': [[(2, 7.925, 7.475), (1, 7.925, 7.475)], [(2, 16.15, 17.075), (2, 16.175, 17.075), (2, 16.375, 17.1)]], 'layers': (0, 1, 2, 3), 'through': True},
        'TCK': {'groups': [[(1, 13.05, 20.075), (1, 11.025, 20.075)], [(0, 17.9, 18.725)]],
                'layers': (0, 1, 2), 'through': True},
    },
}

Q = dict(CONFIGS['Q1'])                                                   # SD-CLK ends in the buried via of its old tail, the Top stack goes
Q['drop'] = Q['drop'] + [('SD-CLK', None, 16.1, 10.6, 16.45, 10.95), ('SD-CLK', L3, 16.2, 10.4, 16.7, 10.85)]
Q['nets'] = dict(Q['nets'])
Q['nets']['SD-CLK'] = sd('SD-CLK', [(2, 16.625, 10.45), (1, 16.625, 10.45)])
CONFIGS['Q2'] = Q
CONFIGS['Q3'] = dict(Q, vcost={'top': 1.5, 'bur': 1.5, 'bot': 1.0, 'thr': 2.5})
CONFIGS['Q4'] = dict(Q, vcost={'top': 2.5, 'bur': 2.5, 'bot': 1.5, 'thr': 4.0}, hist=0.2)


def weigh(base, vc, **nets):
    """copy of a config with per-net prices: (price of a mm, price of a via step)"""
    c = dict(base, vcost={'top': vc, 'bur': vc, 'bot': vc * 0.7, 'thr': vc * 1.6}, nets=dict(base['nets']))
    for n, (mm, v) in nets.items():
        n = {'CLK': 'SD-CLK', 'CMD': 'SD-CMD', 'DAT0': 'SD-DAT0', 'DAT2': 'SD-DAT2', 'DAT3': 'SD-DAT3', 'CHRG': 'PWR_CHRG', 'LD4': 'LD4_A'}[n]
        c['nets'][n] = dict(c['nets'][n], cost=(1.1 * mm, mm, mm, 1.3 * mm), vcost={'top': v, 'bur': v, 'bot': v * 0.7, 'thr': v * 1.6})
    return c


CONFIGS['Q5'] = weigh(Q, 2.0, CLK=(1.2, 5.0), CMD=(2.0, 1.5), CHRG=(0.7, 2.5), LD4=(0.7, 2.5), DAT3=(1.0, 3.0))
CONFIGS['Q6'] = weigh(Q, 1.5, CLK=(1.2, 3.0), CMD=(1.6, 1.5), CHRG=(0.8, 1.8), LD4=(0.8, 1.8), DAT3=(1.0, 2.0))
CHOSEN = 'Q2'
