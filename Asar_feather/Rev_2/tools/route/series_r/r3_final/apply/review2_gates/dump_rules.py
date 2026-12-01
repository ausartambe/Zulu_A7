"""Dump selected rule kinds from the PcbDoc Rules6 stream (read only)."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import rules_impact as RI
PCB = sys.argv[1]
kinds = sys.argv[2].split(',')
for kv in RI.rules(PCB):
    if kv.get('RULEKIND') in kinds:
        keep = {k: v for k, v in kv.items() if k in ('NAME', 'RULEKIND', 'PRIORITY', 'ENABLED', 'SCOPE1EXPRESSION', 'SCOPE2EXPRESSION',
                'EXPANSION', 'MINSOLDERMASKWIDTH', 'GAP', 'CLEARANCE', 'GENERICCLEARANCE', 'ISTENTINGTOP', 'ISTENTINGBOTTOM',
                'MINSILKSCREENTOSOLDERMASKWIDTH','MINSILKSCREENTOSILKSCREENWIDTH', 'CHECKMASKOPENINGS','CLEARANCETOEXPOSEDCOPPER') or 'MASK' in k or 'COPPER' in k}
        print(keep)
