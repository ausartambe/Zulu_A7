"""Revision 3.0 -> 2.0 in the title blocks of the seven sheets and in the schematic PDF of Fab B Rev 7 (2026-12-30).

Sheets: only the text under REVISION in the title block, one digit in FileHeader, so every record keeps its length. The CC BY-SA 3.0
notice (sheet 3) and the "3.0 to 4.2 V" (sheet 2) are other texts and stay. PDF: the same text on each page and the document title;
Arial Bold digits have one width, so the page looks as Altium would print it. An unmodified sheet that is open in Altium loads itself again.

From Rev_7, after rev_label.py --apply, which makes the backup folder:
    python -B tools/route/rev_label/title_blocks.py            (dry run: a trial PDF in the backup folder, removed again)
    python -B tools/route/rev_label/title_blocks.py --apply    (backups/pre-rev20_2026-12-30/)
"""
import os
import re
import shutil
import sys

import pymupdf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rev_label import BACKUP, PCB, md5, streams, write_streams  # noqa: E402

PROJECT = os.path.dirname(PCB)
SHEETS = {'zulu_a7_0': '66927dd9', 'zulu_a7_1': 'e1715ccd', 'zulu_a7_2': '150e0fd0', 'zulu_a7_3': '6f811684', 'zulu_a7_4': '3d58fcfb',
          'zulu_a7_5': '4ad8f607', 'zulu_a7_6': '1bcbfcb3'}   # md5 before
PDF, PDF_BEFORE = os.path.join(PROJECT, 'zulu_a7_fab_b_schematic.pdf'), '59f90144'
# the REVISION caption, then the next record: the text under it, at its fixed place in the title block
TEXT = re.compile(rb'(\|Text=REVISION\|UniqueID=[A-Z]{8}\|Justification=6\x00.{4}\|RECORD=4\|IndexInSheet=\d+\|OwnerPartId=-1'
                  rb'\|Location\.X=1394\|Location\.Y=46\|Color=0\|FontID=\d+\|Text=)3\.0(\|UniqueID=[A-Z]{8}\x00)', re.S)
SHOW = re.compile(rb'\(((?:[^()\\]|\\.)*)\) ?Tj', re.S)   # Altium prints a word in kerned pieces, each its own command
TITLE = 'ZULU A7 schematic, revision %s'


def places(page, word):
    """Origins of the texts of a page that are exactly `word`."""
    return [tuple(round(v, 1) for v in s['origin']) for b in page.get_text('dict')['blocks'] for ln in b.get('lines', []) for s in ln['spans']
            if s['text'] == word]


def revision_digit(data):
    """Offsets of the digit that directly follows the caption REVISION, over all the pieces of text of a stream."""
    at = [i for m in SHOW.finditer(data) for i in range(m.start(1), m.end(1))]
    return [at[m.start(1)] for m in re.finditer(rb'REVISION(3)\.0', bytes(data[i] for i in at))]


def pdf(out):
    """Write the changed PDF to `out`."""
    doc = pymupdf.open(PDF)
    if len(doc) != 7 or doc.metadata['title'] != TITLE % '3.0':
        raise SystemExit('refusing: not the seven-page schematic of revision 3.0')
    for page in doc:
        found = [(x, d, i) for x in [*page.get_contents(), *(o[0] for o in page.get_xobjects())]
                 for d in [doc.xref_stream(x)] for i in revision_digit(d)]
        if len(places(page, '3.0')) != 1 or len(found) != 1:
            raise SystemExit('refusing: PDF page %d does not hold the revision once' % (page.number + 1))
        x, d, i = found[0]
        doc.update_stream(x, d[:i] + b'2' + d[i + 1:])
    m = dict(doc.metadata, title=TITLE % '2.0')
    doc.set_metadata({k: m[k] for k in ('title', 'author', 'subject', 'keywords', 'creator', 'producer', 'creationDate', 'modDate')})
    doc.save(out, garbage=0, deflate=False)
    doc.close()
    a, b = pymupdf.open(PDF), pymupdf.open(out)
    for p, q in zip(a, b, strict=True):
        if places(p, '3.0') != places(q, '2.0') or places(q, '3.0') or p.get_text().replace('\n3.0\n', '\n2.0\n') != q.get_text():
            raise SystemExit('refusing: PDF page %d differs in more than the revision' % (p.number + 1))
    if a.get_toc() != b.get_toc():
        raise SystemExit('refusing: the bookmarks of the PDF changed')
    a.close()
    b.close()


def main():
    plan = {}
    for name, before in SHEETS.items():
        path = os.path.join(PROJECT, name + '.SchDoc')
        if not md5(path).startswith(before):
            raise SystemExit('refusing: %s is not the sheet of 2026-12-27 (md5 %s)' % (name, md5(path)))
        S = streams(path)
        new, n = TEXT.subn(rb'\g<1>2.0\2', S['FileHeader'])
        at = [i for i in range(0, len(new), 65536) if new[i:i + 65536] != S['FileHeader'][i:i + 65536]]
        if n != 1 or len(new) != len(S['FileHeader']) or len(at) != 1:
            raise SystemExit('refusing: %s holds the revision %d times' % (name, n))
        k = [i for i in range(at[0], min(at[0] + 65536, len(new))) if new[i] != S['FileHeader'][i]]
        print('%s: byte %s, %r -> %r' % (name, k, chr(S['FileHeader'][k[0]]), chr(new[k[0]])))
        plan[path] = (S, new)
    if not md5(PDF).startswith(PDF_BEFORE):
        raise SystemExit('refusing: the schematic PDF is not that of 2026-12-27 (md5 %s)' % md5(PDF))
    made = os.path.join(BACKUP, 'new.pdf')
    pdf(made)
    print('PDF: the revision on 7 pages and the title')
    if '--apply' not in sys.argv:
        os.remove(made)
        print('dry run: nothing written (use --apply)')
        return
    for path in [*plan, PDF]:
        shutil.copy2(path, BACKUP)
    for path, (S, new) in plan.items():
        write_streams(path, {'FileHeader': new})
        if streams(path) != dict(S, FileHeader=new):
            for p in plan:
                shutil.copy2(os.path.join(BACKUP, os.path.basename(p)), p)
            raise SystemExit('restored the backups: the read-back of %s differs from the plan' % os.path.basename(path))
    os.replace(made, PDF)
    for path in [*plan, PDF]:
        print(md5(path)[:8], os.path.basename(path))


if __name__ == '__main__':
    main()
