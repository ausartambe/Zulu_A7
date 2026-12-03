import struct, pcb
from g import REV
d = pcb.load(REV[2]['pcb']); C = pcb.comps(d); N = pcb.nets(d)
s = d['ShapeBasedComponentBodies6/Data']
recs = pcb.split_bin(s, 1)
print(len(recs))
r = recs[0][1][0]
print(r[:40].hex())
i = 18
n = struct.unpack_from('<I', r, i)[0]
print(n, r[22:22 + min(n, 600)].decode('latin1'))
