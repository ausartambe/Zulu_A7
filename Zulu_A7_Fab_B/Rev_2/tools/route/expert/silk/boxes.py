"""boxes.py -- printed names after parts/silk.json -> silk/boxes.json (side, text, box), for fill.py.  Needs the board from before silk.json was applied."""
from sk import *
T, L = overlay(); a, new, err = apply(T, L, json.load(open(R + '/tools/route/expert/parts/silk.json'))); assert not err, err
B = [dict(side=q['layer'].split()[0], text=q['text'], box=[round(float(v), 4) for v in box(q)]) for q in a if q['kind'] == 'text']
json.dump(B, open(S + '/boxes.json', 'w', newline=chr(10)), indent=0); print(len(B), 'printed names')
