"""Fab B Rev 6 (2026-12-16): X3 becomes the Molex 503398-1892 push-push microSD socket in the schematic.

    python -B tools/x3_molex_sch.py --dir <folder with zulu_a7_0..6.SchDoc> [--dry-run]

--dir has no default on purpose. Altium must not hold the project while this runs (an open sheet saved later writes the old
X3 back). Port of Asar_feather/Rev_3/tools/route/x3_molex/sch/x3_sch_molex.py; the symbol work is the reverse of
tools/x3_3m_sheet3.py. Two sheets change, every object is found by content, and the rest of the project is only read.

zulu_a7_3 (Flash / SDRAM / microSD): X3, 3M 2908-05WB-MG -> Molex 503398-1892.
  * ComponentDescription, AllPinCount 12 -> 14, parameters DeviceName / MANF / MANF# / MOUSER# / Comment / SPEC, footprint
    model 3M-2908-05WB-MG -> MOLEX-503398-1892 (this sheet's model records carry no ModelDatafileEntity0, so only
    ModelName).  LibReference / DesignItemId keep the symbol's library name MICROSD_CONDM3D-SF, as on the Asar.
  * Pins A (detect switch) and B (detect lever) come back to the places they had until 2026-12-03, as copies of this
    sheet's own pin G4 with the old UniqueIDs, named DET_SW / DET_LEVER as on the Asar. The No-ERC cross of A comes back,
    A has no net. B gets a 10-unit wire down to a GND port at (355,777): copies of the shell ground's wire and port.
  * SPEC: tools/generate_jlcpcb_assembly.py cuts everything after ' -- ' (buyer_spec), so the place on this board, the
    second source and the drawing number stay in the schematic and no buyer reads them as an offer or an instruction.
  * The 4-line note at (70,590..560).
zulu_a7_4 (FT2232HQ): ComponentDescription and NOTE of JP3 and JP4 said that a pin strip "would sit on X3's shell". That
    was the 3M. The new text holds for every X3 position of the job (YC 11.0..13.2) and names none.

No text of the two sheets gives a coordinate of X3, so nothing here waits for the final XF / YC.

Everything is checked before anything is written; a second run is refused. When the folder is the live project folder,
each changed sheet is first copied to backups/<sheet>.pre-x3-molex (an existing backup stops the run).
Proof: tools/x3_molex_sch_proof.py.
"""
import argparse
import hashlib
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
from sync_sch_common import (NEW_HDR, check_sheet, component, designators, duplicate_uids, field, insert, join,  # noqa: E402
                             load, num, owner, read_stream, set_field, write_stream)

REV = os.path.dirname(HERE)
LIVE = os.path.join(REV, 'Imported zulu_a7.PrjPcb')
BACKUP_EXT = '.pre-x3-molex'
MD5S = {3: '44d052fc533c8619b9d5587873931b2c', 4: '29eca67508ce79328d40d74ff14d34d3'}      # the Rev 5 sheets
LIBREF = 'MICROSD_CONDM3D-SF'
MPN_OLD, MPN = '2908-05WB-MG', '503398-1892'
FP_OLD, FP = '3M-2908-05WB-MG', 'MOLEX-503398-1892'
DESCRIPTION = ('microSD socket, push-push, 3M 2908-05WB-MG', 'microSD socket, push-push, Molex 503398-1892')
PARAMS = {
    'DeviceName': (MPN_OLD, MPN),
    'MANF': ('3M', 'Molex'),
    'MANF#': (MPN_OLD, MPN),
    'MOUSER#': ('517-2908-05WB-MG', '538-503398-1892'),
    'Comment': (MPN_OLD, MPN),
    'SPEC': ('microSD push-push (spring eject), top mount, 1.85 mm high, 0.5 A; 8 contacts + G1/G2 lock pins and G3/G4 '
             'shell tabs (GND); no card-detect switch (DAT3 is pulled up by R34, so detect in firmware); 3M TS-2197-02',
             'microSD push-push, 1.28 mm high, 0.5 A, 10,000 cycles; shell G1-G4 + detect lever B on GND; detect switch '
             'A open (not used) -- on this board Top side, card mouth west; a card is detected in firmware (R34 pulls DAT3 '
             'up); GCT MEM2080-00-128-00-A fits the same pads (5,000 cycles; not approved yet); drawing SD-503398-003'),
}
OLD_PINS = ['1', '2', '3', '4', '5', '6', '7', '8', 'G1', 'G2', 'G3', 'G4']
NEW_PINS = [('A', 'DET_SW', 345, 'HWZFKGJD'), ('B', 'DET_LEVER', 355, 'WDZWWBGR')]      # x at y 807, pointing down, hot at 787
NOERC = (b'|RECORD=22|OwnerPartId=-1|Location.X=345|Location.Y=787|Color=255|Symbol=Thin Cross|IsActive=T|SuppressAll=T'
         b'|UniqueID=JTARIGZM\x00')                                                     # the record of 2026-12-03 again
SHELL_WIRE, SHELL_PORT = (375, 927, 375, 937), (375, 937)
WIRE, PORT = (355, 777, 355, 787), (355, 777)
WIRE_UID, PORT_UID = 'KXMOLEXW', 'KXMOLEXP'
NOTE = [   # x, y, old, new
    (70, 590, '2026-12-03: X3 is now the 3M 2908-05WB-MG push-push socket (was Hirose DM3D-SF)',
     '2026-12-16: X3 is now the Molex 503398-1892 push-push socket (was 3M 2908-05WB-MG).'),
    (70, 580, '(3M TS-2197-02). Same 8-contact pinout; G1/G2 lock pins and',
     'Drawing SD-503398-003. GCT MEM2080-00-128-00-A fits the same pads (not approved yet).'),
    (70, 570, 'G3/G4 shell tabs to GND. No card-detect switch: DAT3 has a 4.7k',
     'Same 8-contact pinout. Shell G1-G4 and detect lever B to GND (Molex note 7); detect'),
    (70, 560, 'pull-up (R34), so firmware detects a card by its CMD8/ACMD41 reply.',
     'switch A open, not used: firmware detects a card by its CMD8/ACMD41 reply.'),
]
JP_DESC = (", but nothing is populated and a strip does not fit: JP4 (west) and JP3 form one row above the microSD socket X3, "
           "and a 1x3 body would sit on X3's shell.",
           ", but nothing is populated and no strip is meant to go in: JP4 (west) and JP3 form one row above the microSD "
           "socket X3, whose housing and shell pads begin just south of the row, and over JP4 a strip's body would reach the "
           "west board edge.")
JP_NOTE = ("Flying leads or a pogo jig only: a 2.54 mm strip does not fit, its body would sit on X3's shell.",
           "Flying leads or a pogo jig only, no 2.54 mm strip: over JP4 its body would reach the V-scored west board edge, and "
           "X3's housing and shell pads begin just south of the row.")


def stop(msg):
    sys.exit('REFUSED, nothing written: ' + msg)


def need(ok, msg):
    if not ok:
        stop(msg)


def one(hits, what):
    need(len(hits) == 1, '%s found %d times, expected once' % (what, len(hits)))
    return hits[0]


def at(b):
    return num(b, 'Location.X'), num(b, 'Location.Y')


def put(R, i, key, old, new):
    """Replace one text value; the old one must be exactly the expected one and have no %UTF8% twin."""
    b = R[i][1]
    need(('%UTF8%' + key + '=').encode() not in b, 'record %d has a UTF8 %s' % (i, key))
    need(field(b, key) == old, 'record %d %s is %r' % (i, key, field(b, key)))
    R[i] = [R[i][0], set_field(b, key, new)]


def child(R, root, name):
    return one([i for i, (h, b) in enumerate(R) if field(b, 'RECORD') == '41' and owner(b) == root and
                field(b, 'Name') == name], 'parameter ' + name)


def sheet3(R):
    c = component(R, 'X3')
    need(field(R[c][1], 'LibReference') == LIBREF, 'X3 is drawn with %s' % field(R[c][1], 'LibReference'))
    put(R, c, 'ComponentDescription', *DESCRIPTION)
    put(R, c, 'AllPinCount', '12', '14')
    pins = {field(b, 'Designator'): i for i, (h, b) in enumerate(R) if field(b, 'RECORD') == '2' and owner(b) == c}
    need(sorted(pins) == OLD_PINS, 'X3 pins are %s' % sorted(pins))
    for name, (old, new) in PARAMS.items():
        put(R, child(R, c, name), 'Text', old, new)
    m = one([i for i, (h, b) in enumerate(R) if field(b, 'RECORD') == '45' and field(b, 'ModelName') == FP_OLD], 'model ' + FP_OLD)
    need(owner(R[owner(R[m][1])][1]) == c and field(R[m][1], 'ModelDatafileEntity0') is None,
         'the %s model is not X3\'s, or carries a data file entry' % FP_OLD)
    put(R, m, 'ModelName', FP_OLD, FP)
    for x, y, old, new in NOTE:
        put(R, one([i for i, (h, b) in enumerate(R) if field(b, 'RECORD') == '4' and at(b) == (x, y)], 'note (%d,%d)' % (x, y)),
            'Text', old, new)

    sheet = [i for i, (h, b) in enumerate(R) if owner(b) in (None, 0)]
    for i in sheet:                                  # the place must be empty
        b = R[i][1]
        for x, y in (at(b), (num(b, 'X1'), num(b, 'Y1')), (num(b, 'X2'), num(b, 'Y2'))):
            need(x is None or y is None or not (320 <= x <= 400 and 760 <= y <= 800),
                 'record %d is already at (%s,%s)' % (i, x, y))
    g4 = R[pins['G4']][1]
    need((at(g4), field(g4, 'Name'), num(g4, 'PinLength'), field(g4, 'PinConglomerate'), field(g4, 'Electrical')) ==
         ((365, 897), 'GND', 20, '57', '4'), 'pin G4 is not the template expected')
    spec = child(R, c, 'SPEC')
    need(spec == pins['G4'] + 1, 'SPEC no longer follows pin G4')                  # where A and B sat until 2026-12-03
    ins = []
    for des, name, x, uid in NEW_PINS:
        b = g4
        for k, v in (('PinConglomerate', '59'), ('Location.X', str(x)), ('Location.Y', '807'), ('Name', name),
                     ('Designator', des), ('UniqueID', uid)):
            b = set_field(b, k, v)
        ins.append((spec, R[pins['G4']][0], b, ('old', c)))
    w = one([i for i in sheet if field(R[i][1], 'RECORD') == '27' and field(R[i][1], 'LocationCount') == '2' and
             tuple(num(R[i][1], k) for k in ('X1', 'Y1', 'X2', 'Y2')) == SHELL_WIRE], 'shell GND wire')
    p = one([i for i in sheet if field(R[i][1], 'RECORD') == '17' and field(R[i][1], 'Text') == 'GND' and
             at(R[i][1]) == SHELL_PORT], 'shell GND port')
    z = max(num(R[i][1], 'IndexInSheet') or 0 for i in sheet)
    wire, port = R[w][1], R[p][1]
    for k, v in list(zip(('X1', 'Y1', 'X2', 'Y2'), WIRE)) + [('IndexInSheet', z + 1), ('UniqueID', WIRE_UID)]:
        wire = set_field(wire, k, str(v))
    for k, v in list(zip(('Location.X', 'Location.Y'), PORT)) + [('IndexInSheet', z + 2), ('UniqueID', PORT_UID)]:
        port = set_field(port, k, str(v))
    n = len(R)
    ins += [(n, NEW_HDR, NOERC, None), (n, NEW_HDR, wire, None), (n, NEW_HDR, port, None)]
    return insert(R, ins)[0]


def sheet4(R):
    for ref in ('JP3', 'JP4'):
        c = component(R, ref)
        for i, key, (old, new) in ((c, 'ComponentDescription', JP_DESC), (child(R, c, 'NOTE'), 'Text', JP_NOTE)):
            t = field(R[i][1], key)
            need(t.count(old) == 1, '%s %s is not the Rev 5 text' % (ref, key))
            put(R, i, key, t, t.replace(old, new))
    return R


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--dir', help='project folder holding the SchDocs (required)')
    ap.add_argument('--dry-run', action='store_true', help='run every check, write nothing')
    a = ap.parse_args()
    if not a.dir:
        stop('give the project folder with --dir')
    path = {n: os.path.join(a.dir, 'zulu_a7_%d.SchDoc' % n) for n in range(7)}
    for p in path.values():
        need(os.path.isfile(p), '%s not found' % p)
    for n, want in MD5S.items():
        with open(path[n], 'rb') as f:
            got = hashlib.md5(f.read()).hexdigest()
        need(got == want, '%s is %s, not the Rev 5 sheet %s (already applied?)' % (os.path.basename(path[n]), got[:8], want[:8]))
    S = {n: load(p) for n, p in path.items()}
    taken = {field(b, 'UniqueID') for R in S.values() for h, b in R}
    fresh = [p[3] for p in NEW_PINS] + [field(NOERC, 'UniqueID'), WIRE_UID, PORT_UID]
    need(not taken & set(fresh) and len(set(fresh)) == len(fresh), 'a UniqueID of the new records is in use: %s'
         % sorted(taken & set(fresh)))
    for n in MD5S:
        need(join(S[n]) == read_stream(path[n]), 'sheet %d does not re-join' % n)
        need(num(S[n][0][1], 'Weight') == len(S[n]) - 1, 'sheet %d header Weight is already wrong' % n)
    need('X3' in designators(S[3]).values(), 'X3 is not on sheet 3')
    dup = {n: duplicate_uids(S[n]) for n in MD5S}
    before = {n: len(S[n]) - 1 for n in MD5S}
    out = {3: sheet3(S[3]), 4: sheet4(S[4])}
    for n, R in out.items():
        check_sheet(R, dup[n])                        # Weight, NUL, owners first, no new duplicate UniqueID
    blobs = {n: join(R) for n, R in out.items()}
    if a.dry_run:
        print('dry run OK: every check passed, nothing written')
        return
    if os.path.samefile(a.dir, LIVE):
        bak = os.path.join(REV, 'backups')
        os.makedirs(bak, exist_ok=True)
        dst = {n: os.path.join(bak, os.path.basename(path[n]) + BACKUP_EXT) for n in blobs}
        need(not any(os.path.exists(p) for p in dst.values()), 'a *%s backup already exists in %s' % (BACKUP_EXT, bak))
        for n, p in dst.items():
            shutil.copy2(path[n], p)
    for n, blob in blobs.items():
        write_stream(path[n], blob)
        if read_stream(path[n]) != blob:
            sys.exit('FAILED: read-back of %s differs, restore the backup' % path[n])
        with open(path[n], 'rb') as f:
            print('%s: %d -> %d records, md5 %s' % (os.path.basename(path[n]), before[n], len(out[n]) - 1,
                                                  hashlib.md5(f.read()).hexdigest()))


if __name__ == '__main__':
    main()
