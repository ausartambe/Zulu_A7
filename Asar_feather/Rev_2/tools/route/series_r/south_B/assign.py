"""south_B joint site choice: one site per bit (D8..D15) from sites.json, mutually legal (bodies >= 0.26, pads
>= 0.20 apart), minimising sum(len) + 2 * sum(max(0, len - 2)); branch and bound. Planarity is NOT modelled (the
router decides).    python assign.py [--max 3.4] [--per 120] [--fix D15=x,y,o ...] [--top 5]
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def gap(a, b):
    dx = max(a[0] - b[2], b[0] - a[2])
    dy = max(a[1] - b[3], b[1] - a[3])
    if dx < 0 and dy < 0:
        return max(dx, dy)
    return math.hypot(max(dx, 0), max(dy, 0))


def pads(c):
    return [(x - 0.15, y - 0.15, x + 0.15, y + 0.15) for x, y in c['ends']]


def compatible(a, b):
    if gap(a['body'], b['body']) < 0.26:
        return False
    return all(gap(p, q) >= 0.20 for p in pads(a) for q in pads(b))


def cost(l):
    return l + 2 * max(0.0, l - 2.0)


def main():
    a = sys.argv[1:]
    mx = float(a[a.index('--max') + 1]) if '--max' in a else 3.4
    per = int(a[a.index('--per') + 1]) if '--per' in a else 120
    topn = int(a[a.index('--top') + 1]) if '--top' in a else 5
    excl = set(a[a.index('--bits') + 1].split(',')) if '--bits' in a else None
    S = json.load(open(os.path.join(HERE, 'sites.json')))['cands']
    bits = ['D%d' % i for i in range(8, 16)] if excl is None else sorted(excl, key=lambda b: int(b[1:]))
    opts = {}
    for b in bits:
        cs = [c for c in S if c['len'][b][0] <= mx and round(c['cx'] / 0.05) == c['cx'] / 0.05 and
              abs(round(c['cy'] / 0.05) - c['cy'] / 0.05) < 1e-6]
        cs = [c for c in S if c['len'][b][0] <= mx and abs(c['cx'] * 20 - round(c['cx'] * 20)) < 1e-6 and
              abs(c['cy'] * 20 - round(c['cy'] * 20)) < 1e-6]
        cs.sort(key=lambda c: c['len'][b][0])
        opts[b] = cs[:per]
        print(b, len(cs), 'options; best %.2f' % (cs[0]['len'][b][0] if cs else -1))
    order = sorted(bits, key=lambda b: len(opts[b]))
    best = []

    def lb(i):
        return sum(cost(opts[b][0]['len'][b][0]) for b in order[i:] if opts[b])

    def rec(i, chosen, tot):
        if len(best) >= topn and tot + lb(i) >= best[-1][0]:
            return
        if i == len(order):
            best.append((tot, dict(chosen)))
            best.sort(key=lambda x: x[0])
            del best[topn:]
            return
        b = order[i]
        for c in opts[b]:
            if all(compatible(c, o) for o in chosen.values()):
                chosen[b] = c
                rec(i + 1, chosen, tot + cost(c['len'][b][0]))
                del chosen[b]
    rec(0, {}, 0.0)
    for tot, ch in best:
        print('cost %.2f' % tot)
        for b in bits:
            c = ch[b]
            print('   %-4s %s (%.3f, %.3f) len %.2f pad1 end %d rips %s' % (b, c['o'], c['cx'], c['cy'], c['len'][b][0],
                                                                      c['len'][b][1], c['rips']))
    json.dump([{b: {k: v for k, v in c.items()} for b, c in ch.items()} for _, ch in best],
              open(os.path.join(HERE, 'assign.json'), 'w'), indent=0)


if __name__ == '__main__':
    main()
