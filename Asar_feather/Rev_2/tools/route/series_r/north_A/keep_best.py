"""Watch a router checkpoint and keep the state with the fewest open connections:
    python keep_best.py <variant dir> <checkpoint name> [seconds]
writes <dir>/best_<checkpoint>.json (plan copy) and prints each improvement."""
import json
import os
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', '..', '..')))
import merge  # noqa: E402
import route_conn as C  # noqa: E402

D, ck = sys.argv[1], sys.argv[2]
end = time.time() + float(sys.argv[3] if len(sys.argv) > 3 else 3600)
base = json.load(open(os.path.join(D, 'm5p.json')))
best, last = 99, 0
while time.time() < end:
    p = os.path.join(D, ck)
    try:
        m = os.path.getmtime(p)
        if m != last:
            last = m
            P = json.load(open(p))
            M = merge.apply(json.loads(json.dumps(base)), P)
            oc = C.open_count(C.islands(M))
            n = sum(oc.values())
            if n < best:
                best = n
                shutil.copy(p, os.path.join(D, 'best_' + ck))
                print('%s open %d %s' % (time.strftime('%H:%M:%S'), n, dict(oc)), flush=True)
                if n == 0:
                    break
    except Exception as e:  # noqa: BLE001  (checkpoint being written)
        pass
    time.sleep(10)
