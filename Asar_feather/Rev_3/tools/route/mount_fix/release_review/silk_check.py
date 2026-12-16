"""Independent review: Top silkscreen (GTO) objects near the moved parts, new vs 2026-12-01 Gerber.
Reports draw/flash end points inside a few boxes (board coordinates: the Gerber origin is checked against the GM)."""
import re, sys
def parse(path):
    t = open(path, encoding='latin-1').read()
    m = re.search(r'%FSLAX(\d)(\d)Y(\d)(\d)\*%', t)
    dec = int(m.group(2))
    x = y = 0; out = []
    for cmd in re.findall(r'(X-?\d+)?(Y-?\d+)?(?:I-?\d+)?(?:J-?\d+)?D0?([123])\*', t):
        if cmd[0]: x = int(cmd[0][1:]) / 10 ** dec
        if cmd[1]: y = int(cmd[1][1:]) / 10 ** dec
        out.append((round(x, 4), round(y, 4), cmd[2]))
    return out
def bbox(path):
    pts = parse(path)
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)
def main():
  S = sys.argv[1]
  for tag in ('old_fab', 'new_fab'):
      gm = bbox(S + '/' + tag + '/asar_feather.GM')
      ox, oy = gm[0], gm[1]
      pts = [(round(x - ox, 3), round(y - oy, 3), d) for x, y, d in parse(S + '/' + tag + '/asar_feather.GTO')]
      print(tag, 'GM bbox', gm, 'GTO points', len(pts))
      boxes = {'U10 new': (1.5, 15.3, 6.0, 18.2), 'U10 old': (4.0, 17.5, 7.0, 20.6), 'LD dots new x~8.165': (7.9, 2.5, 8.5, 7.2),
               'LD dots old x~7.305': (7.1, 2.5, 7.5, 7.2), 'X1 text old': (1.8, 16.8, 2.8, 17.9), 'X1 text new': (4.5, 13.6, 5.5, 14.4),
               'hole A r2.5': (0.04, 0.04, 5.04, 5.04), 'hole B r2.5': (0.04, 17.82, 5.04, 22.82), 'hole C r2.5': (45.76, 0.04, 50.76, 5.04), 'hole D r2.5': (45.76, 17.82, 50.76, 22.82)}
      for name, (x0, y0, x1, y1) in boxes.items():
          sel = [p for p in pts if x0 <= p[0] <= x1 and y0 <= p[1] <= y1]
          if name.startswith('hole'):
              hx, hy = (x0 + x1) / 2, (y0 + y1) / 2
              sel = [p for p in sel if ((p[0] - hx) ** 2 + (p[1] - hy) ** 2) ** 0.5 < 2.5]
          print('   %-20s %3d points %s' % (name, len(sel), sel[:6]))

if __name__ == '__main__':
    main()
