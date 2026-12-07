"""print the raw X3 / R80 records of the Rev 1 PcbDoc (read-only)"""
import os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rawlib as RL
B = RL.load()
for c in B['comps']:
    if c.get('SOURCEDESIGNATOR') in ('X3', 'R80'):
        print({k: c.get(k) for k in ('SOURCEDESIGNATOR', 'PATTERN', 'LAYER', 'X', 'Y', 'ROTATION', 'NAMEON', 'COMMENTON')})
        print('  origin mm', RL.mil(c['X']), RL.mil(c['Y']))
for p in B['pads']:
    if p['ref'] in ('X3', 'R80'):
        print('%s-%s layer %d net %s  (%.6f, %.6f)' % (p['ref'], p['name'], p['layer'], p['net'], p['x'], p['y']))
for v in B['vias']:
    if 40.5 < v['x'] < 41.2 and 2.8 < v['y'] < 5.0:
        print('via', v)
for t in B['tracks']:
    if t['net'] == 'N$LD0B':
        print('trk', t)
print('tracks %d vias %d pads %d' % (len(B['tracks']), len(B['vias']), len(B['pads'])))
