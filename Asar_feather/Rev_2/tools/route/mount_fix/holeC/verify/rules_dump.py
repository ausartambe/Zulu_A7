# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
_MOUNT_CHECKER = _os.environ.get('MOUNT_CHECKER', '')   # the mount checker's folder (geom.py ...): session scratch, not in git
if not _MOUNT_CHECKER:
    raise SystemExit('set MOUNT_CHECKER to the folder of the mount checker (geom.py); it is not in the repository')
import sys
sys.path.insert(0, _MOUNT_CHECKER)
from rules import *
P=sys.argv[1] if len(sys.argv)>1 else _ASAR + 'Rev_2/Asar_feather.PrjPcb/asar_feather.PcbDoc'
d=load(P)
for pre,r in split_rules(d['Rules6/Data']):
    k=kv(r)
    if k.get('ENABLED')=='FALSE': continue
    keep={kk:v for kk,v in k.items() if kk in ('NAME','RULEKIND','SCOPE1EXPRESSION','SCOPE2EXPRESSION','GAP','GENERICCLEARANCE','EXPANSION','MINIMUM','MINLIMIT','MAXLIMIT','PREFEREDWIDTH','PRIORITY','LAYERKIND','NETSCOPE','OBJECTKIND','MINSOLDERMASKWIDTH','MINLIMIT','HOLETOHOLECLEARANCE','VIASTYLE','ALLOWEDHOLESIZE','CONNECTSTYLE','POLYGONCONNECTSTYLE','RELIEFCONDUCTORWIDTH','AIRGAPWIDTH','CLEARANCE','MINIMUMDISTANCE','DISTANCE','PLANECONNECTSTYLE','ISSOLDERMASKEXPANSIONFROMHOLEEDGE','USESEPARATECOMPONENTCLEARANCE','VERTICALCLEARANCE','PROXIMITY','MINWIDTH','MAXWIDTH','MINHOLEWIDTH','MAXHOLEWIDTH','MINOUTERDIAMETER','VIATYPE','MAXHEIGHT','MINHEIGHT','NETANTENNAETOLERANCE','EXPANSIONTOP','EXPANSIONBOTTOM','TENTINGTOP','TENTINGBOTTOM','STUBLENGTH','ALLOWEDRANGE','MINRING','ABSOLUTEMINWIDTH')}
    extra={kk:v for kk,v in k.items() if kk.startswith('CLEARANCE') or 'GAP' in kk or 'WIDTH' in kk or 'EXPANSION' in kk or 'DISTANCE' in kk}
    keep.update({kk:v for kk,v in extra.items() if len(keep)<40})
    print(keep)
