from alib import *
from pmod import pmod, R26
import json
def stage1(pm=None, scl='N19'):
    D = Design({'j1_d': 2.54, 'x5': 'SE_E_0.40', 'parts': {'R26': R26}, 'drop_nets': ['FT-PWREN#', 'UART_FT_DTR#'], 'pin_map': pm or {'P19': 'I2C-SDA', 'N19': 'I2C-SCL', 'M18': 'BTN'}})
    pmod(D)
    for n in ('FT-PWREN#', 'UART_FT_DTR#', 'BTN'): D.drop(n)
    return D
if __name__ == '__main__':
    D = stage1()
    json.dump(D.model(), open(L.SCRATCH.replace('/harness', '/A') + '/st1.json', 'w'))
