"""rule_order.py -- closed board file: puts one clearance rule first in the priority list, the rules above it move down by one.
python -B rule_order.py FILE.PcbDoc [--first Clearance_SDRAM_CLK] [--apply]      without --apply only says what it would change
Rules6: 2 bytes, 4-byte length, text record.  The new area rules of the finishing pass went in above the 0.20 mm rule of the SDRAM clock."""
import argparse, re, struct, sys
import olefile
a = argparse.ArgumentParser(); a.add_argument('file'); a.add_argument('--first', default='Clearance_SDRAM_CLK'); a.add_argument('--apply', action='store_true'); a = a.parse_args()
o = olefile.OleFileIO(a.file, write_mode=a.apply); d = o.openstream('Rules6/Data').read(); R, i = [], 0
while i < len(d):
    n = struct.unpack_from('<I', d, i + 2)[0]; R.append([d[i:i + 2], d[i + 6:i + 6 + n]]); i += 6 + n
get = lambda r, k: (re.search(rb'\|%s=([^|\0]*)' % k, r[1]) or [b'', b''])[1].decode('latin-1')
C = [r for r in R if get(r, b'RULEKIND') == 'Clearance']; P = {get(r, b'NAME'): int(get(r, b'PRIORITY')) for r in C}
assert sorted(P.values()) == list(range(1, len(P) + 1)) and a.first in P, P
new = {n: 1 if n == a.first else p + (p < P[a.first]) for n, p in P.items()}
for r in C:
    r[1], c = re.subn(rb'\|PRIORITY=\d+', b'|PRIORITY=%d' % new[get(r, b'NAME')], r[1]); assert c == 1
q = b''.join(h + struct.pack('<I', len(t)) + t for h, t in R); assert len(q) == len(d), 'stream length changes: %d -> %d' % (len(d), len(q))
for n in sorted(new, key=new.get): print(new[n], n, '' if new[n] == P[n] else '(was %d)' % P[n])
if a.apply: o.write_stream('Rules6/Data', q)
o.close(); print('written' if a.apply else 'dry run, nothing written')
