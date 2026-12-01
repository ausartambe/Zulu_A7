"""Parse r3_final/FeatherCopper_SeriesR3.pas and compare every add / remove line with plan.json (4-decimal emit form);
regenerate with an unchanged tools/emit_copper.py into a temp dir and diff (only the guard should differ)."""
import json, os, re, subprocess, sys, tempfile, shutil
from collections import Counter
H = os.path.dirname(os.path.abspath(__file__)); F = os.path.join(H, '..', 'r3_final')
TOOLS = os.path.normpath(os.path.join(H, '..', '..', '..'))
P = json.load(open(os.path.join(F, 'plan.json')))
s = open(os.path.join(F, 'FeatherCopper_SeriesR3.pas')).read()
LAY = {'eTopLayer': 'Top Layer', 'eMidLayer3': 'L2-GND', 'eMidLayer1': 'L3-SIG', 'eMidLayer2': 'L4-SIG', 'eMidLayer4': 'L5-VCC3V3', 'eBottomLayer': 'Bottom Layer'}
# adds, grouped under N := NetByName('x')
net = None; V = []; T = []
for line in s.splitlines():
    m = re.match(r"\s*N := NetByName\('(.*)'\);", line)
    if m: net = m.group(1).replace("''", "'")
    m = re.match(r"\s*V\(N, ([-\d.]+), ([-\d.]+), ([-\d.]+), ([-\d.]+), (\w+), (\w+)\);", line)
    if m: V.append((net, float(m.group(1)), float(m.group(2)), float(m.group(3)), float(m.group(4)), LAY[m.group(5)], LAY[m.group(6)]))
    m = re.match(r"\s*T\(N, (\w+), ([-\d.]+), ([-\d.]+), ([-\d.]+), ([-\d.]+), ([-\d.]+)\);", line)
    if m: T.append((net, LAY[m.group(1)], float(m.group(2)), float(m.group(3)), float(m.group(4)), float(m.group(5)), float(m.group(6))))
pv = Counter((v['net'], round(v['x'], 4), round(v['y'], 4), v['size'], v['hole'], v['from'], v['to']) for v in P['vias'])
pt = Counter((t['net'], t['layer'], round(t['w'], 4), round(t['x1'], 4), round(t['y1'], 4), round(t['x2'], 4), round(t['y2'], 4)) for t in P['tracks'])
print('pas adds: vias %d tracks %d; == plan (4 dp): vias %s tracks %s' % (len(V), len(T), Counter(V) == pv, Counter(T) == pt))
rt = re.findall(r"If \(nm = '([^']*)'\) And \(K.Layer = (\w+)\) And \(Abs\(tw - ([\d.]+)\)", s)
rv = re.findall(r"If \(nm = '([^']*)'\) And \(Abs\(tw - ([\d.]+)\) < 0.002\) And \(Abs\(x - ([\d.]+)\) < 0.002\) And \(Abs\(y - ([\d.]+)\) < 0.002\) And \(KV.LowLayer = (\w+)\) And \(KV.HighLayer = (\w+)\)", s)
print('pas remove lines: tracks %d (plan %d), vias %d (plan %d)' % (len(rt), len(P['remove']), len(rv), len(P['remove_vias'])))
print('nets with adds in pas:', len({x[0] for x in V} | {x[0] for x in T}))
# regenerate with the UNCHANGED tools/emit_copper.py in a temp copy and diff
tmp = tempfile.mkdtemp()
shutil.copy(os.path.join(TOOLS, 'emit_copper.py'), tmp)
r = subprocess.run([sys.executable, os.path.join(tmp, 'emit_copper.py'), os.path.join(F, 'plan_emit.json'), 'SeriesR3'], capture_output=True, text=True, cwd=tmp)
print(r.stdout.strip(), r.stderr.strip()[:300])
g = open(os.path.join(tmp, 'FeatherCopper_SeriesR3.pas')).read().splitlines()
h = s.splitlines()
import difflib
d = [l for l in difflib.unified_diff(g, h, lineterm='', n=0) if l.startswith(('+', '-')) and not l.startswith(('+++', '---'))]
print('diff regenerated(stock) vs r3_final .pas: %d changed lines' % len(d))
for l in d: print('   ', l[:200])
shutil.rmtree(tmp)
