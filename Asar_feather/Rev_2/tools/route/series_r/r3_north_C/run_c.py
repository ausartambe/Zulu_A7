"""Run the negotiated route of every ripped north-corridor connection.
    python run_c.py <model_route.json> <outdir> [--iters N] [--pops P] [--only A,B]"""
import argparse, json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import negotiate_c as N
from common import load
import place

ap = argparse.ArgumentParser()
ap.add_argument('model')
ap.add_argument('outdir')
ap.add_argument('--iters', type=int, default=60)
ap.add_argument('--pops', type=int, default=600000)
ap.add_argument('--only', default='')
ap.add_argument('--vcost', type=float, default=1.0)
ap.add_argument('--hist', type=float, default=0.4)
ap.add_argument('--seed', type=int, default=0)
ap.add_argument('--init', default='', help='comma-separated checkpoints to warm-start from (later wins)')
ap.add_argument('--win', default='24.5,39.6,12.0,18.6')
a = ap.parse_args()
os.makedirs(a.outdir, exist_ok=True)
logf = open(os.path.join(a.outdir, 'log.txt'), 'a')


def log(m):
    print(m, flush=True)
    logf.write(m + '\n'); logf.flush()


import run_spec
spec = run_spec.spec()
if a.only:
    keep = set(a.only.split(','))
    spec = [s for s in spec if s['name'] in keep]
for s in spec:
    s['vcost'] = a.vcost
M = load(a.model)
win = run_spec.WIN
t0 = time.time()
jobs = N.make_jobs(M, spec)
neg = N.Neg(M, jobs, win, log=log, pops=a.pops, keepout=run_spec.keepout(), hist_step=a.hist, seed=a.seed)
log('prep %.0fs, window %s' % (time.time() - t0, win))
if a.init:
    neg.warm([json.load(open(f)) for f in a.init.split(',')])
ok = neg.run(a.iters, ckpt=os.path.join(a.outdir, 'ckpt.json'))
log('converged %s total %.0fs' % (ok, time.time() - t0))
