"""prep_offline.py -- same-length edits of closed files (Altium must not have them open):
  PcbDoc  C0603 lands 1.10 x 1.00 -> 1.10 x 0.85 mm (19 parts, 38 pads: the bank had 0.10 mm of copper gap and no mask web)
  PcbLib  C0603 the same land
python -B prep_offline.py FILE.PcbDoc|FILE.PcbLib [--apply]      without --apply only says what it would change
The layer stack is NOT edited here: Board6 also holds a packed copy (V9_STACKCUSTOMDATA), so it goes through the Layer Stack Manager."""
import struct, sys
import olefile
sys.dont_write_bytecode = True
OLD, NEW = 393701, 334646                 # 1.00 and 0.85 mm in 1/10000 mil


def prims(d, i=0):
    """(type, [(offset, length) of each sub-record])"""
    n = {1: 1, 2: 6, 3: 1, 4: 1, 5: 2, 6: 1, 11: 1, 12: 1}
    while i < len(d):
        t = d[i]; i += 1; s = []
        for _ in range(n[t]):
            k = struct.unpack_from('<I', d, i)[0]; s.append((i + 4, k)); i += 4 + k
        yield t, s


def lands(d, start, sel):
    d = bytearray(d); c = 0
    for t, s in prims(d, start):
        if t != 2: continue
        o, n = s[4]
        if not sel(struct.unpack_from('<H', d, o + 7)[0]): continue
        v = struct.unpack_from('<6i', d, o + 21); assert all(abs(x - 433071) < 60 for x in v[::2]) and all(abs(y - OLD) < 60 for y in v[1::2]), v
        assert s[5][1] == 0 or not any(d[s[5][0]:s[5][0] + 232]), 'land with per-layer sizes'
        for j in (25, 33, 41): struct.pack_into('<i', d, o + j, NEW)
        c += 1
    return bytes(d), c


def main():
    f, go = sys.argv[1], '--apply' in sys.argv; o = olefile.OleFileIO(f, write_mode=go); new = {}
    if f.lower().endswith('.pcblib'):
        d = o.openstream('C0603/Data').read(); i = 4 + struct.unpack_from('<I', d, 0)[0]
        q, c = lands(d, i, lambda z: True); assert c == 2, c; new['C0603/Data'] = q; print('PcbLib C0603: %d lands' % c)
    else:
        i, ref = 0, {}
        d = o.openstream('Components6/Data').read(); k = 0
        while i < len(d):
            n = struct.unpack_from('<I', d, i)[0]
            if b'|PATTERN=C0603|' in d[i + 4:i + 4 + n]: ref[k] = 1
            i += 4 + n; k += 1
        assert len(ref) == 19, len(ref)
        q, c = lands(o.openstream('Pads6/Data').read(), 0, lambda z: z in ref); assert c == 38, c; new['Pads6/Data'] = q; print('PcbDoc C0603: %d parts, %d lands' % (len(ref), c))
    for s, q in new.items():
        old = o.openstream(s).read(); assert len(old) == len(q); print(s, 'bytes changed:', sum(a != b for a, b in zip(old, q)))
        if go: o.write_stream(s, q)
    o.close(); print('written' if go else 'dry run, nothing written')


if __name__ == '__main__': main()
