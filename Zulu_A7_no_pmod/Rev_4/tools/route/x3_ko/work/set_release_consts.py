"""Set the 2026-12-03 X3 keep-out release constants. Each replacement must hit exactly once; the line ending of the
matched text (CRLF or LF; these files are mixed) is kept for the replacement. generate_jlcpcb_assembly.py was done by
the first run of this script (3 replacements), so it is not repeated here."""
import sys
T = 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_no_pmod/Rev_4/tools/'
CR, LF = chr(13), chr(10)


def sub(fn, pairs):
    b = open(T + fn, 'rb').read().decode('utf-8')
    for old, new in pairs:
        hits = [(eol, b.count(old.replace(LF, eol))) for eol in ((LF, CR + LF) if LF in old else (LF,))]
        ok = [eol for eol, c in hits if c == 1]
        if len(ok) != 1 or sum(c for _, c in hits) != 1:
            sys.exit('%s: %r hits %s' % (fn, old[:60], hits))
        eol = ok[0]
        b = b.replace(old.replace(LF, eol), new.replace(LF, eol))
    open(T + fn, 'wb').write(b.encode('utf-8'))
    print(fn, 'ok', len(pairs))


sub('package_fabrication_release.py', [
    ('RELEASE_DATE = "2026-11-27"', 'RELEASE_DATE = "2026-12-03"'),
    ("# no-PMOD Rev 4 Zulu_a7_no_pmod.PcbDoc with R4's SPEC/NOTE parameters corrected",
     "# no-PMOD Rev 4 X3 keep-out issue (2026-12-03, docs/x3_keepouts.md): 9 Top keep-outs over X3's spring slots and\n"
     "# flange strip, 8 nets re-routed (tools/route/x3_ko/final_plan.json), saved 22:03:35, microvias marked (1285),\n"
     "# DRC 0/0 22:05:37 with Component Clearance: SHA-256 55DAA08B..., MD5 fe2af4f7.\n"
     "# Before it: no-PMOD Rev 4 Zulu_a7_no_pmod.PcbDoc with R4's SPEC/NOTE parameters corrected"),
    ('    "716B51AD873B6020A0BEF4B38CA41B0316D905C6797BF975DF4936668633B384"\n)\nEXPECTED_PCB_MD5 = "f13a87691605f29b8f749591b8dc76ac"',
     '    "55DAA08B433EE50B8AE7BFCC9FFA11ACA3E5F57D8E546023E4AD70631960CC30"\n)\nEXPECTED_PCB_MD5 = "fe2af4f7d7e0307c632c470115b44772"'),
    ('# no-PMOD Rev 4 after the routing clean-up (2026-11-27 12:31:48 DRR)',
     '# no-PMOD Rev 4 X3 keep-out issue (2026-12-03 22:12:04 DRR, G85): TXT T02 308, TX3 383, TX6 347, TX7 307, TX9 305,\n'
     '# TX10 326 (= fab_facts.json drill_hits_per_tool, 0 missing / 0 extra).\n'
     '# no-PMOD Rev 4 after the routing clean-up (2026-11-27 12:31:48 DRR)'),
    ('    "TXT": {"02": 313, "04": 2, "05": 46},\n    "TX3": {"01": 383},\n    "TX6": {"01": 350},\n    "TX7": {"01": 313},\n    "TX9": {"01": 303},\n    "TX10": {"01": 324},',
     '    "TXT": {"02": 308, "04": 2, "05": 46},\n    "TX3": {"01": 383},\n    "TX6": {"01": 347},\n    "TX7": {"01": 307},\n    "TX9": {"01": 305},\n    "TX10": {"01": 326},'),
    ('# no-PMOD Rev 4 after the clean-up: 350 + 313 + 303 + 324 = 1290',
     '# no-PMOD Rev 4 X3 keep-out issue (2026-12-03): 347 + 307 + 305 + 326 = 1285 (mark_microvias --expect 1285).\n'
     '# no-PMOD Rev 4 after the clean-up: 350 + 313 + 303 + 324 = 1290'),
    ('EXPECTED_MICROVIA_TOTAL = 1290', 'EXPECTED_MICROVIA_TOTAL = 1285'),
])
sub('fab_notes.py', [
    ("RELEASE_DATE = '2026-11-27'", "RELEASE_DATE = '2026-12-03'"),
    ("SUPERSEDED_PACKAGE = None", "SUPERSEDED_PACKAGE = '2026-11-27'"),
    ("SUPERSEDED_FACTS = None", "SUPERSEDED_FACTS = os.path.join(HERE, 'fab_facts_2026-11-27_f13a8769.json')"),
])
