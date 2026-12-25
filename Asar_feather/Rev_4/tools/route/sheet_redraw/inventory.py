"""Inventory of the original sheets, one Markdown file per sheet, for whoever redraws them.

    python -B inventory.py <folder with the seven original SchDocs> <out folder> [--fabb <folder with Fab B Rev 7 final SchDocs>]

Per sheet: page and fonts, title block (FRAME part and sheet parameters), every note and free text verbatim, every part with
library ref, value, footprint and each pin (number, name, net, electrical type), the multi-gate parts and how their gates are
stored, the nets that leave the sheet, No-ERC marks, open pins and what the rule check would say about the pin types.
With --fabb, the pin types of the same part in Fab B Rev 7 (redrawn and type-corrected on 2026-12-24) are shown beside them.
Only reads; writes sheetN.md files.
"""
import collections
import glob
import hashlib
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402
from check import footprint, netlist  # noqa: E402
from kit import connect, load  # noqa: E402

TYPE = {'0': 'input', '1': 'io', '2': 'output', '3': 'open collector', '4': 'passive', '5': 'hiz', '6': 'open emitter', '7': 'power'}
DRIVE = {'1', '2', '3', '6', '7'}                          # Altium counts these as a driving source
NOT_LIKE_FABB = {'X2'}                                    # same library as Fab B's X2, other pin map (Feather): no type hints


def natural(t):
    return re.sub(r'\d+', lambda m: m[0].zfill(6), str(t))


def etype(pin):
    return TYPE.get(pin.rec.get('Electrical') or '0', '?')


def md5(path):
    with open(path, 'rb') as fh:
        return hashlib.md5(fh.read()).hexdigest()


def note_text(t):
    return (t or '').replace('~~', '\x01').replace('~1', '\n').replace('\x01', '~')


def cell(t):
    return str(t).replace('|', '/').replace('\n', ' / ')


def fabb_types(folder):
    """{(ref, pin): (lib, pin name, type)} and {(lib, pin): type} of Fab B Rev 7's final sheets."""
    by_ref, by_lib = {}, {}
    for path in sorted(glob.glob(os.path.join(folder, '*.SchDoc'))):
        s = load(path)
        for p in s.list:
            for n, q in p.pins.items():
                by_ref[p.ref, n] = (p.lib, q.name, etype(q))
                by_lib[p.lib, n, q.name] = etype(q)
    return by_ref, by_lib


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    fb = sys.argv[sys.argv.index('--fabb') + 1] if '--fabb' in sys.argv else None
    if fb:
        args.remove(fb)
    if len(args) != 2:
        sys.exit(__doc__)
    src, out = args
    os.makedirs(out, exist_ok=True)
    paths = {os.path.basename(p): p for p in sorted(glob.glob(os.path.join(src, '*.SchDoc')))}
    sheets = {n: load(p) for n, p in paths.items()}
    named, unnamed = netlist(sheets)
    net_of, members = {}, {}
    for k, m in named.items():
        members[k] = m
        for q in m:
            net_of[q] = k
    for i, m in enumerate(sorted(unnamed, key=lambda m: sorted(m)), 1):
        k = '(unnamed %s)' % '+'.join('%s.%s' % q for q in sorted(m)[:2]) if len(m) > 1 else '(open)'
        for q in m:
            net_of[q] = k
        if len(m) > 1:
            members[k] = m
    where = collections.defaultdict(set)                  # (ref, pin) -> sheets
    labels = collections.defaultdict(set)                 # net name -> sheets with a label or port of that name
    for n, s in sheets.items():
        for p in s.list:
            for k in p.pins:
                where[p.ref, k].add(n)
        for r in s.top(25, 17):
            labels[r.get('Text')].add(n)
    fbr, fbl = fabb_types(fb) if fb else ({}, {})
    types = {}                                            # (ref, pin) -> pin record, project wide
    for s in sheets.values():
        for p in s.list:
            for k, q in p.pins.items():
                types[p.ref, k] = q

    for n, s in sheets.items():
        num = int(re.search(r'(\d+)\.SchDoc$', n, re.I)[1])
        L = []
        say = L.append
        sh = s.sheet
        frame = [p for p in s.list if p.lib == 'DOCFIELD' and not p.pins]
        title = next((p for p in frame), None)
        say('# Sheet %d of 7: %s (automatic part)' % (num + 1, n))
        say('')
        say('md5 %s, %d records, %d part records, %d designators.' % (md5(paths[n]), len(s.recs), len(s.list), len({p.ref for p in s.list})))
        say('Page: %g x %g units (%s, custom %s, WorkspaceOrientation %s), BorderOn %s, TitleBlockOn %s.' % (
            s.w, s.h, 'portrait' if s.h > s.w else 'landscape', sh.get('UseCustomSheet'), sh.get('WorkspaceOrientation'), sh.get('BorderOn'), sh.get('TitleBlockOn')))
        fonts = ['%d: %s %d%s%s' % (i, f.name, f.size, ' ' + f.style if f.style else '', ' rot %s' % sh.get('Rotation%d' % i) if sh.get('Rotation%d' % i) else '')
                 for i in range(1, int(sh.get('FontIdCount')) + 1) for f in [s.font_of(i)]]
        say('Font table: ' + '; '.join(fonts) + '.')
        top = collections.Counter(kit.NAMES.get(r.kind, 'record %d' % r.kind) for r in s.recs[2:] if r.parent is None)
        say('Sheet-level objects: ' + ', '.join('%s %d' % kv for kv in sorted(top.items())) + '.')
        say('')

        # ---- title block
        say('## Title block')
        say('')
        if title is not None:
            say('Frame part %s (library ref DOCFIELD, no pins, on neither the board nor the BOM; remove it as allowed). Its parameters:' % title.name)
            seen = set()
            for r in title.rec.kids:
                if r.kind in (34, 41) and (r.get('Name'), r.get('Text')) not in seen:
                    seen.add((r.get('Name'), r.get('Text')))
                    say('- %s = %r%s' % (r.get('Name') or 'Designator', r.get('Text'), '' if r.flag('IsHidden') else ' (printed)'))
            vis = [t for t in title.texts]
            say('Printed by the frame: ' + '; '.join('%s %r' % (t.name or 'Designator', t.printed) for t in vis))
        else:
            say('No frame part.')
        pars = [(r.get('Name'), r.get('Text')) for r in s.top(41)]
        full = [(a, b) for a, b in pars if b not in (None, '', '*')]
        say('')
        say('Sheet parameters (record 41 at sheet level, %d; kept by the redraw, wipe() does not touch them). With a value: %s.' % (
            len(pars), ', '.join('%s=%r' % kv for kv in full) or 'none'))
        say('')

        # ---- texts
        say('## Notes and free texts (verbatim)')
        say('')
        for r in s.top(28):
            say('- note frame (%g, %g)-(%g, %g):' % (r.num('Location.X'), r.num('Location.Y'), r.num('Corner.X'), r.num('Corner.Y')))
            say('')
            say('  > ' + note_text(r.get('Text')).replace('\n', '\n  > '))
            say('')
        for r in sorted(s.top(4), key=lambda r: (-r.num('Location.Y'), r.num('Location.X'))):
            say('- text at (%g, %g): %r' % (r.num('Location.X'), r.num('Location.Y'), r.get('Text')))
        say('')
        long = collections.defaultdict(set)
        for p in s.list:
            for r in p.rec.kids:
                t = r.get('Text') or ''
                if r.kind == 41 and len(t) > 30 and not re.match(r'(GateName|SymbolName)_', r.get('Name') or ''):
                    long[r.get('Name'), t, r.flag('IsHidden')].add(p.ref)
        if long:
            say('Long parameter texts stored in parts (hidden ones are not printed but stay in the file; do not edit them; '
                'they are background for the notes, and may be out of date - the netlist wins):')
            for (name, t, hidden), refs in sorted(long.items(), key=lambda v: (natural(min(v[1], key=natural)), v[0][0])):
                say('- %s .%s%s: %r' % (', '.join(sorted(refs, key=natural)), name, ' (hidden)' if hidden else ' (PRINTED)', t))
            say('')

        # ---- parts
        say('## Parts')
        say('')
        say('Pin rows: number | pin name | net (project net; (open) = connected to nothing) | electrical type now%s.' % (
            ' | type in Fab B Rev 7 final, when different (same designator and pin name, or same library, pin and name)' if fb else ''))
        say('')
        refs = collections.OrderedDict()
        for p in sorted(s.list, key=lambda p: (natural(p.ref), p.gate)):
            refs.setdefault(p.ref, []).append(p)
        for ref, gates in refs.items():
            p0 = gates[0]
            com = next((r.get('Text') for r in p0.rec.kids if r.kind == 41 and r.get('Name') == 'Comment'), '')
            vis = ['%s=%r' % (t.name or 'Designator', t.printed) for p in gates for t in p.texts if t.rec.kind != 34]
            multi = p0.gates > 1
            say('### %s  (%s, value %r, footprint %s%s)' % (ref, p0.lib, com, footprint(p0) or '-', ', %d of %d gates on this sheet' % (len(gates), p0.gates) if multi else ''))
            if vis:
                say('Printed texts: ' + '; '.join(sorted(set(vis))))
            rows = []
            for p in gates:
                for k, q in sorted(p.pins.items(), key=lambda v: natural(v[0])):
                    t = etype(q)
                    f = ''
                    if fb and ref not in NOT_LIKE_FABB:
                        a = fbr.get((ref, k))
                        ft = a[2] if a and a[1] == q.name else fbl.get((p.lib, k, q.name))
                        f = ft if ft and ft != t else ''
                        if f and a and a[1] == q.name and a[0] != p.lib:
                            f += ' (Fab B part %s)' % a[0]
                    v = p.value.printed if multi and p.value is not None else ''
                    rows.append((p.name if multi else '', k, q.name if not v else '%s (gate text %s)' % (q.name, v), net_of.get((ref, k), '?'), t, f))
            if ref in NOT_LIKE_FABB and fb:
                say('(No Fab B column: same library as Fab B\'s part, but another pin map.)')
            if rows:
                say('')
                say('| gate | pin | name | net | type | Fab B |' if multi else '| pin | name | net | type | Fab B |')
                say('|---|---|---|---|---|---|' if multi else '|---|---|---|---|---|')
                for r in rows:
                    say('| ' + ' | '.join(cell(v) for v in (r if multi else r[1:])) + ' |')
            else:
                say('No pins (graphics or text only).')
            say('')

        # ---- gates
        multis = [(ref, g) for ref, g in refs.items() if g[0].gates > 1]
        if multis:
            say('## Multi-gate parts')
            say('')
            say('Each gate is its own part record (RECORD=1) with CurrentPartId = gate number; every record carries the pins and graphics of '
                'all gates (OwnerPartId) and shows only its own. symbols.py addresses a gate by its printed name (ref + letters: U3A, U3AB). '
                'A gate with no pin carries only texts (for example the type of the part).')
            say('')
            for ref, g in multis:
                allg = [p for s2 in sheets.values() for p in s2.list if p.ref == ref]
                placed = sorted({p.gate for p in allg})
                missing = sorted(set(range(1, g[0].gates + 1)) - set(placed))
                pinless = [p.name for p in g if not p.pins]
                say('- %s: PartCount %d gates; %d on this sheet, %d in the project%s; pinless gates here: %s; gates not placed anywhere: %s' % (
                    ref, g[0].gates, len(g), len(allg), ' (also on %s)' % ', '.join(sorted({o for o in sheets if o != n and any(p.ref == ref for p in sheets[o].list)}))
                    if len(allg) > len(g) else '', ' '.join(pinless) or 'none', missing or 'none'))
            say('')

        # ---- nets
        say('## Nets that leave the sheet')
        say('')
        say('Net labels and power ports on this sheet, and the other sheets where the same net has pins or labels. Names are global '
            '(HierarchyMode=0, flat): the same name on two sheets is one net.')
        say('')
        here = collections.Counter((r.get('Text'), 'power port' if r.kind == 17 else 'label', r.get('Style')) for r in s.top(25, 17))
        say('| net | object | count | style | pins here | other sheets (pins) | other sheets (labels) |')
        say('|---|---|---|---|---|---|---|')
        for (text, kind, style), c in sorted(here.items(), key=lambda v: natural(v[0][0])):
            m = members.get(text, frozenset())
            mine = sum(1 for q in m if n in where[q])
            other = sorted({o for q in m for o in where[q]} - {n})
            st = {'2': 'bar', '4': 'ground', '0': 'circle', '1': 'arrow', '3': 'wave', '5': 'signal ground', '6': 'earth'}.get(style or '', style or '') if kind == 'power port' else ''
            say('| %s | %s | %d | %s | %d | %s | %s |' % (cell(text), kind, c, st, mine, ', '.join(o.replace('.SchDoc', '') for o in other) or '-',
                                                     ', '.join(o.replace('.SchDoc', '') for o in sorted(labels[text] - {n})) or '-'))
        say('')

        # ---- No-ERC
        c = connect(s)
        say('## No-ERC marks')
        say('')
        marks = s.top(22)
        if not marks:
            say('None.')
        for r in marks:
            p = (r.tick('Location.X'), r.tick('Location.Y'))
            on = [q for q in c.pins if q.hot == p or c.on(p) & c.on(q.hot)]
            say('- at (%g, %g): %s' % (p[0] / kit.F, p[1] / kit.F, ', '.join('%s.%s %s' % (q.part.name, q.number, q.name) for q in on) or 'on nothing'))
        say('')

        # ---- ERC view
        say('## Open pins and pin types (what Altium\'s rule check would see)')
        say('')
        quiet = {(q.part.ref, q.number) for r in marks for p in [(r.tick('Location.X'), r.tick('Location.Y'))] for q in c.pins if q.hot == p or c.on(p) & c.on(q.hot)}
        opn = [(p, k, q) for p in s.list for k, q in p.pins.items() if net_of.get((p.ref, k)) == '(open)']
        if opn:
            say('Open pins (single-pin nets): ' + ', '.join('%s.%s %s (%s%s)' % (p.name, k, q.name, etype(q), ', No-ERC' if (p.ref, k) in quiet else ', NO No-ERC')
                                                            for p, k, q in sorted(opn, key=lambda v: (natural(v[0].name), natural(v[1])))))
        else:
            say('Open pins: none.')
        one = sorted(k for k, m in named.items() if len(m) == 1 and any(n in where[q] for q in m))
        if one:
            say('')
            say('Named nets with a single pin in the whole project: ' + ', '.join('%s (%s)' % (k, ' '.join('%s.%s' % q for q in named[k])) for k in one))
        say('')
        nets_here = sorted({net_of[p.ref, k] for p in s.list for k in p.pins if net_of.get((p.ref, k), '(open)') != '(open)'}, key=natural)
        flags = []
        for k in nets_here:
            m = members.get(k, frozenset())
            ts = collections.Counter((types[q].rec.get('Electrical') or '0') for q in m if q in types)
            ins = [q for q in m if (types[q].rec.get('Electrical') or '0') == '0']
            outs = [q for q in m if (types[q].rec.get('Electrical') or '0') == '2']
            if ins and not (set(ts) & DRIVE):
                flags.append('%s: %d input pin(s) and no driving pin (%s)%s' % (k, len(ins), ' '.join(sorted('%s.%s' % q for q in m)),
                                                                                  ' - the net has a power port' if k in labels and any(r.get('Text') == k for s2 in sheets.values() for r in s2.top(17)) else ''))
            if len(outs) > 1:
                flags.append('%s: %d output pins on one net (%s)' % (k, len(outs), ' '.join(sorted('%s.%s' % q for q in outs))))
            pw = [q for q in m if (types[q].rec.get('Electrical') or '0') == '7']
            if pw and not re.match(r'(VCC|GND|VU|VBATT|USB5V0|FT-V|PWR_)', k):
                flags.append('%s: power pin(s) on a net that is not a supply: %s' % (k, ' '.join(sorted('%s.%s' % q for q in pw))))
            if outs and re.match(r'(VCC|GND)', k):
                flags.append('%s: output pin(s) on a supply: %s' % (k, ' '.join(sorted('%s.%s' % q for q in outs))))
        say('Project nets with pins on this sheet, as the rule check would judge their types (passive pins do not drive):')
        say('')
        for f in flags or ['nothing to note']:
            say('- ' + f)
        say('')
        with open(os.path.join(out, 'sheet%d.auto.md' % num), 'w', encoding='ascii', errors='backslashreplace', newline='\n') as fh:
            fh.write('\n'.join(L) + '\n')
        print('sheet %d: %d lines' % (num, len(L)))


if __name__ == '__main__':
    main()
