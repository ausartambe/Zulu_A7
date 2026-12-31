"""prj_clean.py FILE.PrjPcb [--apply]   -- takes the links to files that do not exist out of an Altium project (the project must be closed in Altium).
Documents and generated documents keep their order and are numbered again; every other section stays as it is, byte for byte."""
import os, re, sys
p = sys.argv[1]; b = open(p, 'rb').read(); s = b.decode('utf-8-sig' if b[:3] == b'\xef\xbb\xbf' else 'latin1'); d = os.path.dirname(os.path.abspath(p))
S = re.split(r'(?m)^(?=\[)', s); out = []; n = {'Document': 0, 'GeneratedDocument': 0}; gone = []
for x in S:
    m = re.match(r'\[(Document|GeneratedDocument)(\d+)\]', x)
    if m:
        f = re.search(r'(?m)^DocumentPath=([^\r\n]*)', x).group(1)
        if not os.path.exists(os.path.join(d, f.replace(chr(92), '/'))): gone.append(f); continue
        n[m.group(1)] += 1; x = '[%s%d]' % (m.group(1), n[m.group(1)]) + x[m.end():]
    elif x.startswith('[Generic_ScriptingSystem]'):
        f = re.search(r'StartProcName=([^>\r\n]*)>', x)
        if f and not os.path.exists(os.path.join(d, f.group(1).replace(chr(92), '/'))): gone.append('start script ' + f.group(1)); x = x.replace(f.group(0), 'StartProcName=')
    out.append(x)
t = ''.join(out)
print('dead links:', len(gone)); [print('  ', g) for g in gone]; print('left:', n)
if '--apply' in sys.argv:
    e = t.encode('latin1') if b[:3] != b'\xef\xbb\xbf' else b'\xef\xbb\xbf' + t.encode('utf-8')
    open(p + '.tmp', 'wb').write(e); os.replace(p + '.tmp', p); print('written', len(b), '->', len(e), 'bytes')
