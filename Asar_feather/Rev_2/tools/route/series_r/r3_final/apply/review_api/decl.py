import re, glob, os
base = 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Asar_feather/Rev_2/tools/'
def strip(t):
    t = re.sub(r'\{[^}]*\}', ' ', t, flags=re.S)
    t = re.sub(r"'[^']*'", "''", t)
    return t
KW = set('''begin end var function procedure if then else while do for to downto and or not nil result exit true false
array of string integer double boolean try except finally repeat until div mod const'''.split())
for f in sorted(glob.glob(base+'AsarSeriesR*.pas')):
    t = strip(open(f, encoding='latin-1').read())
    decl = set()
    # var blocks and params: name lists before ':'
    for m in re.finditer(r'([A-Za-z_][A-Za-z0-9_]*(?:\s*,\s*[A-Za-z_][A-Za-z0-9_]*)*)\s*:\s*[A-Za-z]', t):
        for n in re.split(r'\s*,\s*', m.group(1)): decl.add(n.lower())
    for m in re.finditer(r'(?:Function|Procedure)\s+([A-Za-z_]\w*)', t, re.I): decl.add(m.group(1).lower())
    used = set()
    for m in re.finditer(r'(?<![.\w#$])([A-Za-z_]\w*)', t):
        w = m.group(1)
        if w.lower() in KW or w.lower() in decl: continue
        used.add(w)
    print(os.path.basename(f), sorted(used, key=str.lower))
