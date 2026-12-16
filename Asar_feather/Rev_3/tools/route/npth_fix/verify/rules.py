from common import *
def split_rules(s):
    i=0; out=[]
    while i<len(s):
        pre=struct.unpack_from('<H',s,i)[0]; i+=2
        n=struct.unpack_from('<I',s,i)[0]; i+=4
        out.append((pre,s[i:i+n])); i+=n
    assert i==len(s); return out
