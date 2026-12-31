# -*- coding: utf-8 -*-
"""Snapshot of the Fab B Rev 2 2026-12-07 release board for the Rev 4 FAB NOTES (2026-12-11). Read only.

    python -B tools/route/rev4/release/snapshot_rev2.py

Reads backups/zulu_a7_fab_b.PcbDoc.pre-jtag (the Rev 2 release board, md5 e7c1957d, refused otherwise) with
tools/sync_altium_read.py and writes tools/route/rev4/release/release_rev2_2026-12-07_components.json: every part
[pattern, side, rotation, x mm, y mm], every pad 'REF-PAD' [x mm, y mm, net], every free silkscreen text
[layer, text, x mm, y mm, mirrored], and the designators / comments the board prints (component name_on /
comment_on). tools/fab_notes.py measures the Rev 4 changes against it. Its 'parts' and the
first four fields of its 'free_texts' equal Rev_3/tools/route/rev3/release_rev2_2026-12-07_components.json (read from
the same board on 2026-12-10); Rev 4 adds all 902 pads (Rev 3 kept X1/X2 only), the mirror flag and the shown designators / comments.
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
import sync_altium_read as R  # noqa: E402

SRC = os.path.join(ROOT, 'backups', 'zulu_a7_fab_b.PcbDoc.pre-jtag')
OUT = os.path.join(HERE, 'release_rev2_2026-12-07_components.json')
REV2_MD5 = 'e7c1957dae58028baa9ffde699cb468b'


def main():
    md5 = hashlib.md5(open(SRC, 'rb').read()).hexdigest()
    if md5 != REV2_MD5:
        raise SystemExit('%s is md5 %s, not the Rev 2 2026-12-07 release board %s' % (SRC, md5, REV2_MD5))
    B = R.read(SRC)
    pads = {}
    for p in B['pads']:
        key = '%s-%s' % (p['ref'], p['pad'])
        if key in pads:
            raise SystemExit('pad %s twice' % key)
        pads[key] = [p['x'], p['y'], p['net']]
    out = {
        '_note': 'Every part, pad and free silkscreen text of the Fab B Rev 2 2026-12-07 release board '
                 'zulu_a7_fab_b.PcbDoc (md5 %s; Rev_4/backups/zulu_a7_fab_b.PcbDoc.pre-jtag), read with '
                 'tools/sync_altium_read.py by tools/route/rev4/release/snapshot_rev2.py on 2026-12-11: parts '
                 '[pattern, side, rotation, x mm, y mm], pads [x mm, y mm, net], free texts [layer, text, x mm, y mm, '
                 'mirrored], designators_shown / comments_shown [refs]. tools/fab_notes.py measures the Rev 4 '
                 'changes against it.' % REV2_MD5,
        'md5': md5,
        'parts': {c['ref']: [c['pattern'], c['side'], round(c['rot'], 6), c['x'], c['y']] for c in B['comps']},
        'pads': pads,
        'free_texts': [[t['layer'], t['text'], t['x'], t['y'], t['mirror']] for t in B['texts'] if t['comp'] is None],
        'designators_shown': sorted(c['ref'] for c in B['comps'] if c['name_on']),
        'comments_shown': sorted(c['ref'] for c in B['comps'] if c['comment_on']),
    }
    with open(OUT, 'w', encoding='ascii', newline='\n') as f:
        json.dump(out, f, indent=1, sort_keys=True)
        f.write('\n')
    print('wrote %s: %d parts, %d pads, %d free texts' % (OUT, len(out['parts']), len(pads), len(out['free_texts'])))


if __name__ == '__main__':
    main()
