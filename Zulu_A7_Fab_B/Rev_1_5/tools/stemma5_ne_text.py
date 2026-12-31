"""Fab B Rev 5 (2026-12-16): X5 now sits in the north-east corner. Two texts on sheet zulu_a7_2 and X5's NOTE in the PcbDoc said "south-east".

    python -B tools/stemma5_ne_text.py sch|pcb [--dry-run]

"south-east" and "north-east" have the same length, so the stream is overwritten in place and nothing else moves.  Altium must not hold
the project.  Each place is named exactly and must be found the stated number of times, else nothing is written.
"""
import os
import sys

import olefile

sys.dont_write_bytecode = True
DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'Imported zulu_a7.PrjPcb')
NOTE = b'STEMMA QT / Qwiic I2C port, Top side, %s-east corner, plug from the east. SDA (pin 3)'
JOBS = {'sch': ('zulu_a7_2.SchDoc', 'FileHeader', [(NOTE, 1), (b'2026-12-15 (Rev 5): STEMMA QT / Qwiic I2C port X5, %s-east corner,', 1)]),
        'pcb': ('zulu_a7_fab_b.PcbDoc', 'PrimitiveParameters/Data', [(NOTE, 1)])}


def main():
    name, stream, texts = JOBS[sys.argv[1]]
    path = os.path.join(DIR, name)
    with olefile.OleFileIO(path) as f:
        old = new = f.openstream(stream).read()
    for t, n in texts:
        a, b = t % b'south', t % b'north'
        assert old.count(a) == n and old.count(b) == 0, (name, a, old.count(a), old.count(b))
        new = new.replace(a, b)
    assert len(new) == len(old) and sum(x != y for x, y in zip(old, new)) == 2 * len(texts)      # 's','u' of south -> 'n','r'
    if '--dry-run' not in sys.argv:
        with olefile.OleFileIO(path, write_mode=True) as f:
            f.write_stream(stream, new)
        with olefile.OleFileIO(path) as f:
            assert f.openstream(stream).read() == new
    print('%s: %d text(s) south-east -> north-east%s' % (name, len(texts), ' (dry run)' if '--dry-run' in sys.argv else ', written and read back'))


if __name__ == '__main__':
    main()
