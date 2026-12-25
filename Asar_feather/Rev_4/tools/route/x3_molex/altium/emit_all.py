"""Emit all six scripts of one plan, in their run order.

    python -B emit_all.py PLANDIR OUTDIR           then: python -B pas_check_mx.py PLANDIR OUTDIR

PLANDIR needs design.json, plan.json and the models harness.py writes (model_parts.json, model_placed.json). They must
belong to the current plan: check_models rebuilds the copper from model_base.json + plan.json and stops when it differs.
"""
import os
import sys

import common_mx as C
import emit_body
import emit_conn
import emit_copper
import emit_keepout
import emit_lib
import emit_place


def check_models(pl):
    M = C.load(pl.dir, 'model_placed.json')

    def kt(t):
        return (t['net'], t['layer']) + tuple(round(t[a], 4) for a in ('w', 'x1', 'y1', 'x2', 'y2'))

    def kv(v):
        return (v['net'],) + tuple(round(v[a], 4) for a in ('x', 'y', 'size', 'hole')) + C.Plan.ends(v)
    rt, rv = {kt(t) for t in pl.plan['remove']}, {kv(v) for v in pl.plan['remove_vias']}
    want_t = sorted([kt(t) for t in pl.base['tracks'] if kt(t) not in rt] + [kt(t) for t in pl.plan['tracks']])
    want_v = sorted([kv(v) for v in pl.base['vias'] if kv(v) not in rv] + [kv(v) for v in pl.plan['vias']])
    if sorted(map(kt, M['tracks'])) != want_t or sorted(map(kv, M['vias'])) != want_v:
        raise SystemExit('model_placed.json is not this plan.json: run harness.py on %s again' % pl.name)
    at = {(p['ref'], p['pad']): (p['x'], p['y'], p['net']) for p in M['pads'] if p['ref'] != 'X2'}

    def same(ref, n, c, net):
        g = at[(ref, n)]
        if max(abs(g[0] - c[0]), abs(g[1] - c[1])) > 2e-4 or g[2] != net:
            raise SystemExit('model_placed.json has %s-%s at %s, design.json says %s %s' % (ref, n, g, c, net))
    for n, c in pl.x3_to.items():
        same('X3', n, c, C.P.NETS[n])
    for m in pl.moves:
        for n, c in m['to'].items():
            same(m['ref'], n, c, m['nets'][n])


def main():
    pl, out = C.Plan(sys.argv[1]), os.path.abspath(sys.argv[2])
    check_models(pl)
    print('plan %s (%s): X3 origin %s; moved %s' % (pl.name, C.stamp(pl), C.txy(pl.org), ' '.join(m['ref'] for m in pl.moves) or 'none'))
    emit_lib.emit(pl, out)
    emit_place.emit(pl, out)
    emit_body.emit(pl, out)
    emit_copper.emit(pl, out)
    emit_keepout.emit(pl, out)
    emit_conn.emit(pl, out)


if __name__ == '__main__':
    main()
