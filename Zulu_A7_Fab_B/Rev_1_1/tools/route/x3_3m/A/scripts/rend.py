"""rend.py <model.json> <out.png> <layer> [x0 x1 y0 y1] [--hl NET,NET] [--plan plan.json]"""
import json, sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
args = sys.argv[1:]
hl = set()
plan = None
if '--hl' in args:
    k = args.index('--hl'); hl = set(args[k+1].split(',')); del args[k:k+2]
if '--plan' in args:
    k = args.index('--plan'); plan = json.load(open(args[k+1])); del args[k:k+2]
M = json.load(open(args[0])); out = args[1]; layer = args[2]
x0, x1, y0, y1 = [float(a) for a in args[3:7]] if len(args) >= 7 else (0, 25, 0, 25.4)
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
def span(v):
    return v['span'] if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to'])+1]
fig, ax = plt.subplots(figsize=(16, 16 * (y1 - y0) / (x1 - x0)), dpi=110)
ax.set_aspect('equal'); ax.set_xlim(x0, x1); ax.set_ylim(y0, y1)
ax.add_patch(Rectangle((0, 0), 69.85, 25.4, fc='#f4f4ee', ec='k'))
ax.add_patch(Rectangle((0.4, 0.4), 69.05, 24.6, fc='none', ec='gray', ls=':'))
def col(net, base):
    return 'magenta' if net in hl else base
for p in M['pads']:
    ls = p['layers'] or (STACK if p['drill'] else [])
    if layer not in ls and not (p['ref'] == 'KO'):
        continue
    if p['ref'] == 'KO':
        if layer not in p['layers']:
            continue
        ax.add_patch(Rectangle((p['x']-p['w']/2, p['y']-p['h']/2), p['w'], p['h'], fc='none', ec='red', hatch='///', lw=0.8))
        continue
    c = col(p['net'], '#e8a090' if layer == 'Top Layer' else '#90b0e8')
    if p['shape'] == 'circle':
        ax.add_patch(Circle((p['x'], p['y']), min(p['w'], p['h'])/2, fc=c, ec='k', lw=0.3, alpha=0.8))
    else:
        ax.add_patch(Rectangle((p['x']-p['w']/2, p['y']-p['h']/2), p['w'], p['h'], fc=c, ec='k', lw=0.3, alpha=0.8))
    if x0 <= p['x'] <= x1 and y0 <= p['y'] <= y1 and (p['w'] > 0.3 or p['net'] in hl):
        ax.text(p['x'], p['y'], '%s-%s\n%s' % (p['ref'], p['pad'], p['net'][:10]), fontsize=4.5, ha='center', va='center')
def drawt(t, c, alpha=0.8, z=2):
    ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color=c, lw=max(0.5, t['w']*110*16/(x1-x0)/1.4*0.72), alpha=alpha, solid_capstyle='round', zorder=z)
for t in M['tracks']:
    if t['layer'] == layer:
        drawt(t, col(t['net'], '#b03020' if layer == 'Top Layer' else '#2060b0'), 0.55)
for v in M['vias']:
    s = span(v)
    if layer in s:
        thr = s[0] == 'Top Layer' and s[-1] == 'Bottom Layer'
        ax.add_patch(Circle((v['x'], v['y']), v['size']/2, fc=col(v['net'], 'black' if thr else 'gray'), ec='none', alpha=0.8, zorder=3))
if plan:
    for t in plan.get('remove', []):
        if t['layer'] == layer:
            drawt(t, 'orange', 0.6, 4)
    for t in plan.get('tracks', []):
        if t['layer'] == layer:
            drawt(t, 'lime', 0.9, 5)
    for v in plan.get('vias', []):
        if layer in span(v):
            ax.add_patch(Circle((v['x'], v['y']), v['size']/2, fc='green', ec='k', lw=0.3, zorder=6))
    for v in plan.get('remove_vias', []):
        if layer in span(v):
            ax.add_patch(Circle((v['x'], v['y']), v['size']/2, fc='none', ec='orange', lw=1, zorder=6))
# net labels for tracks of hl nets
ax.set_title('%s %s' % (args[0].split('/')[-1], layer))
ax.grid(True, lw=0.2)
ax.set_xticks([x for x in range(int(x0), int(x1)+1)])
ax.set_yticks([y for y in range(int(y0), int(y1)+1)])
plt.savefig(out, bbox_inches='tight')
