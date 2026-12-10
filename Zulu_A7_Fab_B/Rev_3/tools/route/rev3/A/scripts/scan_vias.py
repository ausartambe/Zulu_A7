"""scan_vias.py: slack of candidate hand vias (stack / uvia) inside given pads on prep/after_rip.json (KO pads included)."""
import sys
import ageo as X
M = X.load(X.PREP + '/after_rip.json')
idx = X.index(M)
P = {(p['ref'], p['pad']): p for p in M['pads']}


def scan(ref, pad, kind, net, step=0.025, top=8, inset=0.0):
    p = P[(ref, pad)]
    res = []
    nx = int((p['w'] - 2 * inset) / step) + 1
    ny = int((p['h'] - 2 * inset) / step) + 1
    for i in range(nx):
        for j in range(ny):
            x = round(p['x'] - p['w'] / 2 + inset + i * step, 4)
            y = round(p['y'] - p['h'] / 2 + inset + j * step, 4)
            vs = X.vias_of(kind, net, x, y)
            s, h = X.slack(M, [('v', v) for v in vs], idx)
            if s >= 0 and h >= 0:
                res.append((round(min(s, h), 4), round(s, 4), round(h, 4), x, y))
    res.sort(reverse=True)
    print(ref, pad, kind, 'legal', len(res), 'of', nx * ny)
    for r in res[:top]:
        print('   ', r)
    return res


if __name__ == '__main__':
    scan('U2', '54', 'stack_top', 'FT-RXTX-LED', inset=-0.1)
    scan('U2', '55', 'stack_top', 'FT-RXTX-LED', inset=-0.1)
    scan('LD6', 'K', 'stack_top', 'FT-RXTX-LED')
    scan('X1', '5', 'uvia_top', 'GND')
    for mp in ('MP1', 'MP2', 'MP3', 'MP4'):
        scan('X1', mp, 'uvia_top', 'GND', step=0.05, top=4)
    scan('X4', '2', 'uvia_top', 'GND', step=0.05, top=10)
