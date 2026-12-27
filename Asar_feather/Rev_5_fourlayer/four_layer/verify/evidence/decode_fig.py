import sys
lines = open('ug1099.txt', encoding='utf-8').read().split('\n')
def dec(s):
    return ''.join(chr(ord(c) + 29) if ord(c) < 0x60 else c for c in s)
start = [i for i, l in enumerate(lines) if 'Figure 5-2:' in l][0]
for l in lines[start:start + 25]:
    print(repr(l), '->', dec(l))
start = [i for i, l in enumerate(lines) if 'Figure 5-4:' in l][0]
for l in lines[start:start + 18]:
    print(repr(l), '->', dec(l))
