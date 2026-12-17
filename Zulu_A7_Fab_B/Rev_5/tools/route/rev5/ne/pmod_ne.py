"""pmod_ne.py -- shared, gate-proven moves for j1_d = -2.54 (J1 one pin pitch SOUTH).  Copy / import; do not edit.
  pmod(D)        the 8 Pmod signals re-drawn by hand, R26 at (63.86, 19.27) rot 270, JA1 / PMOD-1 shortened: no via added
  cts(D)         R93 to U2's side, the 12 mm CTS# branch into the NE corner removed
  rxd(D)         R94 onto RXD's own Bottom track beside G19, the RXD branch to the old R94 removed
PARTS = the spec entries that go with them."""
from alib import B, L3, L4, T


PARTS = {'R26': {'x': 63.86, 'y': 19.27, 'rot': 270}, 'R93': {'x': 40.45, 'y': 14.85, 'rot': 90}, 'R94': {'x': 52.55, 'y': 14.9, 'rot': 270}}


def pmod(D, r26=True):
    """r26=False leaves R26 / JA1 where they are and only stretches PMOD-1 to the moved pin (study case a)"""
    D.cut('PMOD-2', T, (62.475, 10.875), (62.475, 15.125)); D.cut('PMOD-2', T, (62.475, 15.125), (63.86, 16.51))
    D.line('PMOD-2', T, (62.475, 10.875), (62.475, 12.585), (63.86, 13.97))
    D.cut('PMOD-3', L4, (62.1, 8.725), (62.1, 12.21)); D.cut('PMOD-3', L4, (62.1, 12.21), (63.86, 13.97))
    D.line('PMOD-3', L4, (62.1, 8.725), (62.1, 10.02), (62.44, 10.36), (62.79, 10.36), (63.86, 11.43))
    D.cut('PMOD-4', B, (60.8, 10.36), (62.79, 10.36)); D.cut('PMOD-4', B, (62.79, 10.36), (63.86, 11.43))
    D.line('PMOD-4', B, (60.8, 10.36), (62.39, 10.36), (63.86, 8.89))
    for n, l, y, y0 in (('PMOD-8', B, 15.24, 16.51), ('PMOD-9', B, 12.70, 13.97), ('PMOD-10', T, 10.16, 11.43)):
        D.cut(n, l, (65.13, y), (66.4, y0))
        if n != 'PMOD-8':
            D.line(n, l, (65.13, y), (66.4, y0 - 2.54))
    for a in (((62.56, 15.24), (65.13, 15.24)), ((62.13, 14.81), (62.56, 15.24))):
        D.cut('PMOD-8', B, *a)
    D.line('PMOD-8', B, (62.13, 14.81), (62.46, 15.14), (65.23, 15.14), (66.4, 13.97))
    for a in (((65.13, 17.78), (66.4, 19.05)), ((62.78, 17.78), (65.13, 17.78)), ((62.6, 17.6), (62.78, 17.78)), ((62.6, 16.1), (62.6, 17.6)),
              ((61.9, 15.4), (62.6, 16.1)), ((61.9, 14.1), (61.9, 15.4))):
        D.cut('PMOD-7', B, *a)
    D.line('PMOD-7', B, (61.9, 14.1), (61.9, 15.04), (62.2, 15.34), (65.23, 15.34), (66.4, 16.51))
    if not r26:
        D.line('PMOD-1', B, (63.86, 19.05), (63.86, 16.51))
        return
    D.drop('PMOD-1')
    D.line('PMOD-1', B, (63.86, 16.51), (63.86, 18.97))
    D.cut('JA1', L4, (62.4, 22.14), (62.85, 22.59)); D.cut('JA1', L4, (62.4, 16.75), (62.4, 22.14)); D.cutvia('JA1', 62.85, 22.59)
    ja1(D)


def ja1(D):
    D.line('JA1', L4, (62.4, 16.75), (62.4, 18.6), (62.6, 18.8)); D.via('JA1', 'sbot', 62.6, 18.8); D.line('JA1', B, (62.6, 18.8), (63.37, 19.57), (63.86, 19.57))


def cts(D):
    D.cut('UART_FT_CTS#', T, (49.15, 16.15), (49.4, 15.9)); D.drop('UART_FT_CTS#', (48.45, 16.1, 62.3, 22.7))
    D.line('UART_FT_CTS#', T, (39.4, 15.3), (40.05, 15.3), (40.325, 15.025), (40.325, 14.95), (40.8, 14.475)); D.via('UART_FT_CTS#', 'thru', 40.8, 14.475)
    D.line('UART_FT_CTS#', B, (40.8, 14.475), (40.725, 14.55), (40.45, 14.55)); D.line('VCC3V3', B, (40.45, 15.15), (40.85, 15.15), w=.2); D.cutvia('VCC3V3', 60.8, 22.59)


def rxd(D):
    n = 'UART_FT_RXD'
    D.drop(n, (52.14, 14.1, 52.76, 15.06)); D.cut(n, L3, (51.4, 13.45), (52.15, 14.2)); D.drop(n, (53.1, 15.4, 58.8, 19.9))
    D.cut(n, B, (52.75, 15.05), (53.15, 15.45)); D.cut(n, L3, (51.35, 13.45), (51.4, 13.45)); D.cutvia(n, 51.35, 13.45)
    D.cut(n, T, (50.95, 13.45), (51.35, 13.45)); D.cut(n, T, (50.9, 13.4), (50.95, 13.45))
    D.line(n, B, (52.3, 15.75), (52.4, 15.75), (52.55, 15.6), (52.55, 15.2)); D.line('VCC3V3', B, (52.55, 14.6), (52.55, 14.2), w=.2); D.via('VCC3V3', 'bot', 52.55, 14.2); D.cut('VCC3V3', B, (59.35, 19.85), (59.42, 20.34))
