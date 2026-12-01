import re, glob, os, sys
base = 'C:/Users/tambe/Documents/Electronics/Zulu_A7'
proven = [p for p in glob.glob(base+'/Asar_feather/Rev_2/tools/*.pas') if 'AsarSeriesR' not in os.path.basename(p)]
proven += glob.glob(base+'/Zulu_A7_Fab_B/Rev_2/tools/*.pas') + glob.glob(base+'/Zulu_A7_no_pmod/Rev_4/tools/*.pas')
def strip(t):
    t = re.sub(r'\{[^}]*\}', ' ', t, flags=re.S)
    t = re.sub(r"'[^']*'", "''", t)
    t = re.sub(r'//[^\n]*', ' ', t)
    return t
words = {}; members = {}
for p in proven:
    t = strip(open(p, encoding='latin-1').read())
    for w in re.findall(r'[A-Za-z_][A-Za-z0-9_]*', t):
        words.setdefault(w.lower(), set()).add(os.path.basename(p))
    for w in re.findall(r'\.\s*([A-Za-z_][A-Za-z0-9_]*)', t):
        members.setdefault(w.lower(), set()).add(os.path.basename(p))
for f in sorted(glob.glob(base+'/Asar_feather/Rev_2/tools/AsarSeriesR*.pas')):
    t = strip(open(f, encoding='latin-1').read())
    ids = sorted(set(re.findall(r'[A-Za-z_][A-Za-z0-9_]*', t)), key=str.lower)
    mem = sorted(set(re.findall(r'\.\s*([A-Za-z_][A-Za-z0-9_]*)', t)), key=str.lower)
    print('==', os.path.basename(f))
    for w in ids:
        s = words.get(w.lower())
        if not s: print('  UNPROVEN ident:', w)
    for w in mem:
        s = members.get(w.lower())
        if not s: print('  UNPROVEN member:', w)
        else: print('  member %-28s %d files e.g. %s' % (w, len(s), sorted(s)[:3]))
