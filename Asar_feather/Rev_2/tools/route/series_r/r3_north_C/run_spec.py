"""The negotiated jobs (one per connection to make) and the routing window."""
import os
import place
G = float(os.environ.get('NEG_G', 0.025))
_b = [float(v) for v in os.environ.get('NEG_BOX', '24.5,39.6,12.0,18.6').split(',')]
WIN = (int(_b[2] / G), int(_b[3] / G), int(_b[0] / G), int(_b[1] / G))
U1 = {0: (28.3999, 15.4301), 1: (28.9, 14.93), 2: (27.3999, 14.93), 3: (28.3999, 15.93), 4: (26.9, 14.93), 5: (27.9, 15.93),
      6: (27.9, 15.4301), 7: (25.9, 14.93)}


LMULT = os.environ.get('NEG_LMULT', '')
# SD-CMD topology: 'r35' = U1 -> R35-1 -> X3 (as before); 'x3' = U1 -> X3 direct under U3 and R35-1 (the pull-up) -> X3
SDA_DST = (38.45, 12.405) if os.environ.get('NEG_SDCMD', 'r35') == 'x3' else (32.53, 17.23)


def spec():
    P = place.parts()
    p2 = {P[r][0]: place.pad_xy(P, r, 2) for r in P}
    s = [dict(name='D%d' % b, net='D%d' % b, src=U1[b], dst=p2[b]) for b in range(8)]
    s += [dict(name='A2', net='A2', src=(28.3999, 14.93), dst=(38.2, 13.83)),
          dict(name='A3', net='A3', src=(28.9, 14.4301), dst=(38.2, 13.03)),
          dict(name='A0', net='A0', src=(28.3999, 14.4301), dst=(37.4, 13.03)),
          dict(name='A1', net='A1', src=(27.9, 14.4301), dst=(37.4, 13.83)),
          dict(name='BS1', net='BS1', src=(25.3999, 15.4301), dst=(36.6, 13.83)),
          dict(name='LDQM', net='LDQM', src=(25.3999, 14.93), dst=(35.0, 13.83)),
          dict(name='RAS#', net='RAS#', src=(27.3999, 15.4301), dst=(35.8, 13.83)),
          dict(name='WE#', net='WE#', src=(26.9, 15.4301), dst=(35.8, 14.63)),
          dict(name='SD-CMDa', net='SD-CMD', src=(21.3999, 15.4301), dst=SDA_DST),
          dict(name='SD-CMDb', net='SD-CMD', src=(32.53, 17.23), dst=(38.45, 12.405)),
          dict(name='CHAN20', net='CHAN20', src=(22.9, 15.4301), dst=(39.37, 21.59), layers=['L3-SIG'], novia=True),
          dict(name='FLASH-D01', net='FLASH-D01', src=(19.9, 8.4301), dst=(41.45, 16.235)),
          dict(name='GNDtie', net='GND', plane=True, cbox=(31.85, 33.35, 14.95, 16.70), ideal=(32.10, 15.80))]
    for j in s:      # BS1 comes from the north: keep it out of the U1-U3 gap corner (it crosses north of the strip)
        if j['name'] == 'BS1' and os.environ.get('NEG_BS1_BLOCK'):
            j['block'] = [tuple(float(v) for v in os.environ['NEG_BS1_BLOCK'].split(','))]
    if LMULT:      # layer preference: Dn (north-bound) on L3, command/address (south-bound) on L4
        f = float(LMULT)
        for j in s:
            if j['name'].startswith('D'):
                j['lmult'] = {'L4-SIG': f, 'Bottom Layer': 2.0}
            elif j['name'] in ('A0', 'A1', 'A2', 'A3', 'BS1', 'LDQM', 'RAS#', 'WE#'):
                j['lmult'] = {'L3-SIG': f, 'Bottom Layer': 2.0}
            elif not j.get('plane'):
                j['lmult'] = {'Bottom Layer': 2.0}
    return s


def keepout():
    """Top keep-out bar across the middle of the gap between the two pads of every new 0201 (0.40 across, 0.02 thick):
    no track can cross under a resistor body between its pads; via-in-pad stays possible"""
    P = place.parts()
    out = []
    for ref, (bit, rot, cx, cy) in P.items():
        if rot in (90, 270):
            out.append(('Top Layer', cx - 0.20, cy - 0.01, cx + 0.20, cy + 0.01))
        else:
            out.append(('Top Layer', cx - 0.01, cy - 0.20, cx + 0.01, cy + 0.20))
    return out
