"""Referee of the Asar Feather Rev 4 re-route on the 45-degree grid: hard electrical gates against the base board, and a style score
per layer.  Port (2026-12-23) of Zulu_A7_Fab_B/Rev_7/tools/route/human_route/judge.py; every board constant is Asar's and comes from
lib/asar_facts.json (python -B lib/facts.py: PcbDoc, rules.txt, model_base.json, x3_molex keep-outs).  See PORT.md.  Review fixes of
2026-12-24 (F01-F17, proof files in review/, checks in fix_check/) are marked with their finding number; the round 3 rule changes of
2026-12-24 (PORT.md "Round 3 rule changes", proofs in R3/rule/) are marked R3, the round 4 changes (PORT.md "Round 4 rule changes",
proofs in R4/rule/, the comparison guard R4/guard.py) R4.

    python -B judge.py RESULT.json [--base model_base.json] [--layers "Top Layer,L3-SIG"] [--json out.json] [--list N] [--no-dead]
                                   [--vias] [--no-style] [--no-power]

RESULT.json   {"tracks": [ALL tracks of the board], "vias": [ALL vias]}   same objects as model_base.json (a model file is fine).
              Pads never change.  --layers judges and scores only these layers (the other layers must equal the base).
Exit 0 = every gate PASS.  The score is only comparable between results that pass.

WHAT IS JUDGED (F01, F03, F12): the copper Altium will hold, not the floats of the file.  Every via span is rebuilt as the whole stack
between its end layers (Altium draws a via from its first to its last layer); the result is put through altium/diff_plan.py's own
keys (0.001 mm; vias keyed without their size) and emit_rev4.py's '%.4f', so an object diff_plan would leave as the base has it is
judged as the base object, and every re-drawn number is rounded to 4 decimals before any gate.  Where that copper is not what the
file says (a via span that leaves out layers, a move below 0.001 mm, a via size change diff_plan cannot see), objects fails.

GATES (all measured against the base; nothing the base already has is held against a result)
  objects    pads untouched; legal via types only (lasers 0.30/0.15 and 0.25/0.10, buried 0.27/0.15, through 0.35/0.20; the four
             buried 0.30/0.15 of the base only where they are); tracks on Top / L3 / L4 / Bottom, the five L5-VCC3V3 tracks of the
             base exactly as they are; finite numbers; no zero-length or duplicate track; contiguous via spans; emitted as drawn
  drc        exact clearance 0.09 (design target, router.CLEAR), SDRAM nets on L3/L4 0.10, SDRAM-CLK there 0.20, hole-hole 0.24,
             edge 0.30 measured to the round corners; zero tolerance (9.9e-5 more than geo asks, Altium forgives no shortfall);
             X2-1 is measured as the 1.70 square it is on every layer (PcbDoc and Rev 3 Gerbers); X1 MH1 / MH2 as the obround
             capsules they are (F11).  Base relief by GEOMETRY (F08): a violation is the base's own when every object in it is base
             copper (a pad, a base via, a base track, or a track lying wholly inside same-net base tracks at least as wide) and a
             clearance still meets the rule Altium itself checks (0.0762, SDRAM inner 0.10, SDRAM-CLK inner 0.20).
             R4 U1 ball-field relief: inside the U1 pad box grown by 0.30 mm (19.475..29.325 x 6.505..16.355) new copper may clear
             U1 ball pads, vias and tracks at U1_CLR 0.085 instead of 0.09 when the pair rule is the design 0.09 (so never SDRAM on
             L3/L4), the new object is not on a supply net (POWER, GND, GNDADC) and both objects are in the box (a pad or via wholly,
             a track by its stretch closer than 0.09 to the other object); other pads in the box (the Bottom decaps) keep 0.09.
             Geometry: 0.5 mm pitch, 0.25 balls, 0.0762 track -> 0.0869 each side on the channel centre line
  edge       new copper >= 0.40 mm from the outline (corner arcs included), or as far as the same net had on that layer
  keepout    no new Bottom copper in the nine X3 (Molex 503398) no-copper areas; new Bottom copper >= 0.09 from the 13 Altium
             keep-out fills (Altium's DRC applies the clearance rule to them); new tracks and vias >= Clearance_NPTH_Track exactly
             (9.8425 mil = 0.2499995 mm, + the 9.9e-5 zero-tolerance margin, F04) from the X2 NPTH holes, or as close as the base was
  conn       every net one island (route_conn on the real lands: X2-1 is the 1.70 square on every layer, PcbDoc mid-layer shape and
             Rev 3 Gerbers G2 / G3, and the base's own L4 RST# track ends in its corner 0.94 mm from the centre); a NEW track
             reaching X2-1 must reach its round land 0.924 x 1.70 = 1.571 mm (SPEC); and no new floating copper: a track or via
             that reaches neither a pad nor its net's pour (F05; route_conn drops such islands, Altium reports them)
  dead       no dangling track, no dead via (lib/prune_stubs.py, Fab B's 0.01 mm join rule; a via is live only when its net's copper
             meets it on two DISTINCT layers, F06, and its land, not its centre, may touch a pad, F02) beyond what the base has.
             Compared by GEOMETRY (F09): a dead track is the base's own if it lies inside base dead tracks, a dead via if a base dead
             via sat at the same place with the same end layers (prune calls 431 base tracks dead at 0.014 mm joints Altium joins).
             R3: once the C88 dead-branch buried via (see vias) is gone, the C88-1 stub the branch hung on, the VCC1V0 through via at
             (23.9375, 3.8) and copper inside the Bottom track (23.4301, 3.8)-(23.9375, 3.8), may be dead (idle in the base by
             lib/copper.idle; prune saw it live only through the branch's two overlapping L3 pieces).  R4: this relief holds only
             while BOTH stub objects are still there; with the branch gone the stub may be removed whole (see vias), and a stub
             half (the track without its via, or the via without its track) is dead or floating copper again
  width      track widths of a net and layer are widths the base used there (wider allowed up to the Altium Width rule; the USB
             pair keeps exactly its 0.10; SDRAM nets, whose Width_SDRAM carries the 50-ohm target, stay within 0.005 of their base
             width on the layer, F15), the widest-path width between any two terminals (pads / via stacks) of a net on a layer is
             not reduced and no terminal pair is lost (always run for supply nets and GNDADC, F02), and every track meets the per-
             layer min / max of its Width rule in Altium units (1e-4 mil, round(w / 2.54e-6) against the rule, F12):
             SDRAM 0.10 on L3/L4/Bottom, VCC3V3 1.05 on L3/L4 and 0.20 on Bottom, VU/USB5V0/VBATT 0.20, VCC1V0 0.15 (0.30 on
             L3/L4), PWR_SWITCH 0.20, PWR_RAILS 0.15, max 1.5 / 1.0 / 0.5 / SDRAM 0.15.  (A net whose vias changed skips the widest-
             path check; R3: removing the C88 dead-branch via alone does not, only terminal pairs through that via are skipped;
             R4: the same for the C88-1 stub via, and for the VBATT exit stack moved as below, whose pairs are matched to the stack's
             old place)
  length     per net total track length <= 1.10 x base + 0.5 mm
  pairs      USB_D_P/N (Altium pair USB): coupled share no lower (0.02), gap within 0.01, skew no worse (0.005);  AIN15, AIN16:
             leg length difference no more than the base skew + 0.50 mm (R3; was + 0.005).  Printed, not gated (line 'ain'): the AIN
             legs' coupled share (pair_stats), mean gap and share of the P leg with the N leg within 0.6 mm on its layer (ain_info)
  sensitive  (F16) the feedback, switch-node and analog nets of sensitive.py (FB, SW, AN): their mm near / over switching copper
             (sensitive.py's rules on a fixed 0.02 mm board lattice, exposure()) no higher than the base + 0.03 mm (one lattice
             sample; re-cutting the same copper moves it by <= 1e-4 mm), for all three groups.  Length: SW nets no longer than the
             base + 0.005 mm; FB and AN nets no longer than 1.05 x base + 0.30 mm (R3; was base + 0.005)
  power      (F02) every supply net whose copper changed (power.py's SRC and PLANE nets) is field-solved (lib/copper.supply, the
             same solve as power.py; base from power_base.json): no pad path worse than the base by more than 10 % and 0.3 mOhm
  planes     (F17) no new signal copper runs more than 1.0 mm over a void of its reference plane (L2-GND under Top / L3, L5-VCC3V3
             under L4 / Bottom; lib/planes.py's void test), measured along chains of joined pieces so a run cut into short pieces counts
             whole, unless the base's longest run on that net and layer was within 0.10 mm of it
  vias       (only with --vias) power, ground and USB nets keep their vias (the two idle GND lasers excepted, and, R3, the VCC1V0
             L3-L4 buried via of the dead branch at C88, (25.2, 3.8) within 0.002 mm, which may be removed when the power gate runs and
             passes; R3/rule/dead_branch_proof.txt proves the branch reaches no pad except through the through via at (23.9375, 3.8)
             and carries no current; nothing else of the net may change).  R4: with that branch gone (and the power gate passing),
             the C88-1 stub may go too: exactly the VCC1V0 through via (23.9375, 3.8) and the Bottom track (23.4301, 3.8)-(23.9375,
             3.8), both or neither, provided VCC1V0 is one island holding C88-1 (R4/rule/c88_proof.txt: C88-1 keeps its via-in-pad
             L5-Bot via at (22.7, 3.8)).  R4: the VBATT exit stack (13.05, 18.9) (matched by net and place within 0.002) may move by
             at most VMOVE_MAX 0.15 mm, whole (the same via elements, one new site), when power passes and VBATT is one island
             (R4/rule/vbatt_measure.txt: the GND through via beside it at (13.002, 18.44) cannot move: it fails the no-plug rule at
             every place within 0.15 and its L2 / L5 plane webs go negative).  AIN legs (F10): via
             sites per leg do not rise and the two legs of a pair change layer together (site counts within 1, or no further apart
             than the base); SDRAM and clock nets (F07: router.SDRAM + SDRAM-CLK, SD-CLK, CLK-12M-*, FPGA-CCLK, CHAN-CLK) get no
             extra via site and no deeper stack; a new 0.25/0.10 laser only where a 0.30/0.15 would not clear every rule (F14; R4:
             'clear' at the clearance new copper must keep, so the U1 relief applies; a signal stack moved whole is not a new laser);
             a new via keeps 0.40 from the edge, a new Bottom via land stays out of the X3 areas, no laser is newly stacked over an
             L3-L4 buried via, and no pour island is cut off the main L2 / L5 pour (lib/planes.py) by more than 0.02 mm2.
             R4 signal via moves: a via of a net that is not frozen, not an AIN leg and not a timing net, moved is a move, not a new
             site (the gate counts sites; there is no two-for-one rule in the judge): edge, X3, F14, drc, planes and through still
             apply to it.  A stack holding a buried via moved WHOLE (same element multiset at one new site, at most SMOVE_MAX 0.30
             mm, one-to-one with a base site of the net) is not 'newly stacked over a buried via' when the net's via-site count does
             not rise and its hops.py cost (stacks, short hops, spare vias) does not rise
  through    no new through via whose land comes within 0.10 mm of an SMD pad of any net (no-plug plan, no tolerance, F13); always on
STYLE (counted on copper that shows: a track end inside its own pad or via land is not judged)
  off45      segments not at a multiple of 45 degrees and longer than 0.03 mm            10 each + 2 per mm
  micro      segments shorter than max(own width, 0.10) that are not hidden at a pad / via 5
  acute      free bends sharper than 90 degrees                                          10
  square     free 90-degree corners (a person mitres them)                                2
  jog        S-shaped side steps of less than 0.25 mm                                     3
  tee        T joints whose branch leaves at less than 40 degrees or off the 45 grid       3
  overlap    track wholly inside a wider same-net track, collinear unmerged joints         2
  bends      every free bend                                                            0.3
  detour     free-run length over the octilinear distance of its ends, mm in excess        1 per mm
  tight      mm of track run closer than 0.12 to foreign copper (0.13 for SDRAM inner)      0.05 per mm
"""
import collections
import json
import math
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
LIB = HERE + '/lib'
for _p in (HERE + '/altium', HERE, LIB):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import geo as G  # noqa: E402
import prune_stubs as PS  # noqa: E402
import diff_plan as DP  # noqa: E402      the emitter's own object keys (altium/diff_plan.py)
import sensitive as SN  # noqa: E402      FB / SW / AN / CK net lists and the near / over measure

C, R = G.C, G.R
FX = G.FACTS
assert set(R.SDRAM) == set(FX['clearance']['sdram_nets'])           # router.SDRAM = classes SDRAM_DATA + SDRAM_ADDR + SDRAM_CTRL
ROUTE = G.ROUTE
_usb = next(d for d in FX['diff_pairs'] if d['name'] == 'USB')
PAIRS = {'USB': (_usb['p'], _usb['n']), 'AIN15': ('AIN15_P', 'AIN15_N'), 'AIN16': ('AIN16_P', 'AIN16_N')}
AIN = {k: v for k, v in PAIRS.items() if k != 'USB'}
FIXED_W = {_usb['p'], _usb['n']}                                       # 0.10 / 0.20 gap on the 0.071 mm prepreg: width is impedance
IMPEDANCE = set(R.SDRAM)                                               # F15: Width_SDRAM carries the 50-ohm target
W_TOL = 0.005                                                          # F15: an SDRAM track stays within 0.005 of its base width
KO_LAYER = FX['keepout_areas']['layer']                                # X3 sits on the Bottom side
KO = FX['keepout_areas']['areas']                                      # x3_molex/final/keepouts.json: no-copper areas
KOF = [k['box'] for k in FX['keepout_fills'] if k['layer'] == KO_LAYER]  # Altium keep-out fills: the clearance rule applies to them
NPTH = FX['clearance']['npth_pads']                                    # X2's four mounting holes (rule names X2- / X1-)
NPTH_RULE = FX['clearance']['npth']                                    # F04: 9.8425 mil = 0.2499995 mm exactly, not rounded
ALTIUM_CLR = FX['clearance']['rule_generic']                           # 0.0762: the generic rule Altium itself checks
DESIGN_CLR = R.CLEAR                                                   # 0.09
ZT = 9.9e-5                                                            # zero tolerance: geo forgives 1e-4, Altium nothing (1e-6 left)
UNIT = 2.54e-6                                                         # F12: Altium's internal unit, 1e-4 mil, in mm
EMIT = '%.4f'                                                          # F03: altium/emit_rev4.py writes every number like this
DEAD_VIAS = {(d['net'], d['x'], d['y'], d['from']) for d in FX['dead_vias']}   # carry nothing on the base (lib/facts.py proves it)
WMIN, WMAX = FX['wmin'], FX['wmax']                                    # per net, per layer, from the Width rules
POWER = {n for n, r in FX['width_rule_of'].items() if r not in ('Width', 'Width_SDRAM')}
FROZEN = POWER | {'GND', 'GNDADC'} | {n for p in PAIRS.values() for n in p}     # the special nets (hops.py, R1 tools and faults.py use
                                                                               # this name); the vias gate uses VFROZEN
VFROZEN = POWER | {'GND', 'GNDADC'} | FIXED_W                          # F10: nets whose vias may not change (AIN legs have own rule)
TIMING = set(R.SDRAM) | set(SN.CK)                                     # F07: no extra via site, no deeper stack
QUIET = tuple(SN.FB) + tuple(SN.SW) + tuple(SN.AN)                     # F16: no new exposure to switching copper; length below
VOID_RUN, VOID_TOL = 1.0, 0.10                                         # F17: mm over a plane void in one run; slack over the base run
QUIET_LEN, QUIET_NEAR = 0.005, 0.03                                    # mm; 0.03 = one 0.02 mm lattice sample on a 45-degree run
                                                                       # (identical copper re-cut moves exposure() by <= 1e-4 mm)
                                                                       # QUIET_LEN: switch-node (SW) nets only since round 3
QUIET_RATIO, QUIET_ADD = 1.05, 0.30                                    # R3: FB and AN nets, length <= 1.05 x base + 0.30 mm
AIN_SKEW = 0.50                                                        # R3: AIN leg length difference <= base skew + 0.50 mm
# R3: the VCC1V0 dead branch near C88 (R3/rule/prove_dead_branch.py: it reaches no pad except through the through via at
# (23.9375, 3.8) and carries no current).  Its L3-L4 buried via may be removed under --vias when the power gate runs and passes;
# matched by net, position within 0.002 mm and span L3-L4.  With it gone, the C88-1 stub the branch hung on (that through via and
# the Bottom track from C88-1 to it, idle in the base by lib/copper.idle) may be called dead by prune_stubs without failing the dead gate
BRANCH_VIA = ('VCC1V0', 25.2, 3.8, 'L3-SIG', 'L4-SIG')
BRANCH_STUB_VIA = ('VCC1V0', 23.9375, 3.8, 'Top Layer', 'Bottom Layer')
BRANCH_STUB_TRACK = dict(net='VCC1V0', layer='Bottom Layer', w=0.5, x1=23.4301, y1=3.8, x2=23.9375, y2=3.8)
BRANCH_TOL = 0.002
# R4 (PORT.md "Round 4 rule changes"): U1 ball-field relief.  In the box of U1's ball pads (measured from the base's pads), grown by
# U1_GROW, new copper of a non-supply net may clear U1 ball pads, vias and tracks at U1_CLR instead of the 0.09 design target, when
# both objects of the clearance lie in the box and the pair's rule is the design target (SDRAM inner 0.10 / 0.20 stay).  A straight
# 0.0762 escape between two 0.25 lands at 0.5 mm pitch has (0.5 - 0.25 - 0.0762) / 2 = 0.0869 mm each side, so 0.09 cannot be met
U1_REF, U1_GROW, U1_CLR = 'U1', 0.30, 0.085
SUPPLY = POWER | {'GND', 'GNDADC'}                                     # supply and ground nets (power.py's SRC + PLANE nets)
# R4: the C88-1 stub (BRANCH_STUB_VIA + BRANCH_STUB_TRACK) may go, both or neither, under --vias once the branch via is gone, when
# the power gate runs and passes and C88-1 stays on the net's one island (R4/rule/c88_proof.txt: C88-1 is fed by the via-in-pad
# stack at (22.7, 3.8))
# R4: the VBATT exit.  Of the VBATT stack at (13.05, 18.9) and the GND through via at (13.002, 18.44) only the VBATT stack may move
# (R4/rule/vbatt_measure.txt: the GND via is the U8-16 ground via of the LTC3556, already 0.077 / 0.093 from the U8-16 / L2-1 pads,
# so any move makes it a new through via inside the 0.10 no-plug distance, and its L5 antipad sits beside the PWR_SW2 inductor pad).
# All base vias of the net at the site move together to one new site at most VMOVE_MAX away, with the same spans, sizes and holes,
# when the power gate runs and passes and the net stays one island
VMOVE_SITE = ('VBATT', 13.05, 18.9)
VMOVE_MAX = 0.15
# R4: a signal stack (not frozen, not AIN, not timing) moved whole by at most SMOVE_MAX with the same spans, sizes and holes is a
# move, not a new stack over a buried via, when the net's via-site count and its hops cost do not rise
SMOVE_MAX = 0.30
WPATH = POWER | {'GNDADC'}                                             # F02: widest path checked on every touched layer
SQUARE_TH = {(p['ref'], p['pad']) for p in FX['square_th_pads']}       # X2-1
WEIGHT = {'off45': 10, 'off45_mm': 2, 'micro': 5, 'acute': 10, 'square': 2, 'jog': 3, 'tee': 3, 'overlap': 2, 'bends': 0.3,
          'detour_mm': 1, 'tight_mm': 0.05}


def inner_land(p):
    """a square plated through-hole pad -> the round land 0.924 x its side the SPEC asks new tracks to reach (Fab B's inner land)"""
    if (p['ref'], p['pad']) in SQUARE_TH and p['drill'] > 0 and p['plated'] and abs(p['w'] - p['h']) < 1e-3:
        return dict(p, shape='circle', w=p['w'] * 0.9238, h=p['h'] * 0.9238)
    return p


def drc(M, detail=False):
    """geo.drc forgives a shortfall of 0.0001 mm, Altium's DRC forgives none: ask for that much more (1e-6 mm is left for rounding)"""
    c, h = R.clearance, R.HOLE_HOLE
    R.clearance, R.HOLE_HOLE = lambda net, layer: c(net, layer) + ZT, h + ZT
    try:
        return G.drc(M, detail)
    finally:
        R.clearance, R.HOLE_HOLE = c, h


def altium_clr(net, layer):
    """the clearance Altium's own rules ask: router's 0.09 design target is the generic 3 mil rule there"""
    c = R.clearance(net, layer)
    return ALTIUM_CLR if abs(c - DESIGN_CLR) < 1e-9 else c


def wmax(net, layer):
    return WMAX[net][layer] if net in WMAX else 0.5


def units(mm):
    """F12: a length in Altium's internal units (emit_rev4.py's MMsToCoord rounds to them)"""
    return int(round(mm / UNIT))


def load(path):
    M = json.load(open(path))
    for v in M['vias']:
        v['span'] = G.span(v)
    return M


# ------------------------------------------------------------------------------------------------ what Altium will hold (F01, F03)
def _num(o, cols):
    return all(isinstance(o.get(c), (int, float)) and math.isfinite(o[c]) for c in cols)


def q4(x):
    return float(EMIT % x)


def emit_track(t):
    return dict(t, x1=q4(t['x1']), y1=q4(t['y1']), x2=q4(t['x2']), y2=q4(t['y2']), w=q4(t['w'])) if _num(t, ('x1', 'y1', 'x2', 'y2', 'w')) else t


def emit_via(v):
    return dict(v, x=q4(v['x']), y=q4(v['y']), size=q4(v['size']), hole=q4(v['hole'])) if _num(v, ('x', 'y', 'size', 'hole')) else v


def emitted(B, Rz):
    """the copper Altium holds after altium/diff_plan.py (keys at 0.001 mm, vias keyed without size) and emit_rev4.py ('%.4f'):
    a key whose count does not rise keeps the base objects (none re-drawn); a key that rises gets copies of its first result object;
    a key that drops loses all base objects and gets that many copies.  -> (tracks, vias, problems)"""
    prob, vias = [], []
    for v in Rz['vias']:
        w = dict(v)
        try:
            ok = G.span_ok(w)
            w['span'] = G.span(w)
        except (KeyError, ValueError, IndexError, TypeError):
            prob.append('bad via span %s' % v)
            continue
        if not ok:
            prob.append('via span %s is not contiguous: Altium draws %s to %s (every layer between): %s' % (
                v.get('span'), w['span'][0], w['span'][-1], G.desc('v', w)))
        w.pop('from', None)
        w.pop('to', None)
        vias.append(w)
    out = []
    for src, dst, dkey, jkey, rnd, d in ((B['tracks'], Rz['tracks'], DP.tkey, G.tk, emit_track, 't'),
                                         (B['vias'], vias, DP.vkey, G.vk, emit_via, 'v')):
        by0, by1 = collections.defaultdict(list), collections.defaultdict(list)
        for o in src:
            by0[dkey(o)].append(o)
        for o in dst:
            by1[dkey(o)].append(o)
        eff = []
        for k in list(by0) + [k for k in by1 if k not in by0]:
            keep = by0[k] if len(by1[k]) >= len(by0[k]) else []
            eff += keep + ([rnd(by1[k][0])] * (len(by1[k]) - len(keep)) if len(by1[k]) > len(keep) else [])
        drawn = [rnd(o) for o in dst]
        want, got = collections.Counter(map(jkey, drawn)), collections.Counter(map(jkey, eff))
        lost = want - got
        effk = collections.defaultdict(list)
        for e in eff:
            effk[dkey(e)].append(e)
        for o in drawn:
            if lost.get(jkey(o), 0) > 0:
                lost[jkey(o)] -= 1
                prob.append('not emitted as drawn (diff_plan keys at 0.001 mm%s): Altium keeps a base object here, not %s%s%s' % (
                    ', vias without their size' if d == 'v' else '', G.desc(d, o), ' (and no such via type)' if d == 'v' and not G.vtype(o) else '',
                    _shift(d, o, effk.get(dkey(o), ()))))
        out.append(eff)
    return out[0], out[1], prob


def _shift(d, o, es):
    """how far the copper Altium keeps is from the drawn object (so a 0.1 um re-key reads differently from a lost via size)"""
    if not es:
        return ''
    if d == 't':
        f = lambda e: max(e['w'] - o['w'], o['w'] - e['w'], min(
            max(abs(e['x1'] - o['x1']), abs(e['y1'] - o['y1']), abs(e['x2'] - o['x2']), abs(e['y2'] - o['y2'])),
            max(abs(e['x1'] - o['x2']), abs(e['y1'] - o['y2']), abs(e['x2'] - o['x1']), abs(e['y2'] - o['y1']))))
        e = min(es, key=f)
        return ' (kept copper %.4f mm from it)' % f(e)
    e = min(es, key=lambda e: max(abs(e['x'] - o['x']), abs(e['y'] - o['y'])))
    return ' (kept: %s)' % G.desc('v', e)


class Cover:
    """is a track's copper inside the union of given tracks of its net and layer, each at least as wide? (F08, F09)  Sampled every
    0.005 mm along the centre line: a point is inside when some track's capsule holds the whole width there (1e-4 tolerance)"""
    STEP = 0.005

    def __init__(self, tracks):
        self.by = collections.defaultdict(list)
        self.keys = set()
        for t in tracks:
            self.by[(t['net'], t['layer'])].append(t)
            self.keys.add(G.tk(t))

    def inside(self, t, tol=1e-4, keys=True):
        if keys and G.tk(t) in self.keys:
            return True
        x0, y0, x1, y1 = G.bbox('t', t)
        us = [u for u in self.by.get((t['net'], t['layer']), ()) if u['w'] >= t['w'] - 1e-6 and
              G.box_box(G.bbox('t', u), (x0, y0, x1, y1)) <= 1e-6]
        if not us:
            return False
        n = max(1, int(math.ceil(G.tlen(t) / self.STEP)))
        for i in range(n + 1):
            x, y = t['x1'] + (t['x2'] - t['x1']) * i / n, t['y1'] + (t['y2'] - t['y1']) * i / n
            if not any(C.seg_dist(*G.seg(u), x, y) <= (u['w'] - t['w']) / 2 + tol for u in us):
                return False
        return True


def relieved(k, objs, bvk, bcov):
    """F08: a violation the base already had, whatever the segmentation: every object is base copper and a clearance still meets the
    rule Altium itself checks"""
    for kk, o in objs:
        if kk == 'v' and G.vk(o) not in bvk or kk == 't' and not bcov.inside(o):
            return False
    if k[0] == 'clr':
        (ka, a), (kb, b) = objs
        rule = max(altium_clr(a.get('net') or '', k[1]), altium_clr(b.get('net') or '', k[1]))
        return G.gap(ka, a, kb, b) >= rule - 1e-6
    return True


def u1_box(M):
    """R4: the box of U1's ball pads, grown by U1_GROW (from the model's own pads: 19.775-29.025 x 6.805-16.055 on the base)"""
    ps = [p for p in M['pads'] if p['ref'] == U1_REF]
    return (min(p['x'] - p['w'] / 2 for p in ps) - U1_GROW, min(p['y'] - p['h'] / 2 for p in ps) - U1_GROW,
            max(p['x'] + p['w'] / 2 for p in ps) + U1_GROW, max(p['y'] + p['h'] / 2 for p in ps) + U1_GROW)


def in_box(x, y, b):
    return b[0] - 1e-9 <= x <= b[2] + 1e-9 and b[1] - 1e-9 <= y <= b[3] + 1e-9


def pt_gap(k, o, x, y):
    """edge distance from a point to the copper of a pad, track or via"""
    if k == 'p':
        return C.pad_point(o, x, y)
    if k == 't':
        return C.seg_dist(*G.seg(o), x, y) - o['w'] / 2
    return math.hypot(o['x'] - x, o['y'] - y) - o['size'] / 2


def near_span(t, k, o, lim):
    """R4: the stretch of track t whose copper comes closer than lim to object o -> (end point, end point) of that stretch of t's centre
    line, or None.  The edge distance from a point moving along a line to a convex land (round, rectangle, capsule) is convex, so the
    stretch is one interval: golden-section search for the closest point, bisection for the two ends"""
    L = G.tlen(t)
    P = lambda s: (t['x1'] + (t['x2'] - t['x1']) * s / L, t['y1'] + (t['y2'] - t['y1']) * s / L) if L > 0 else (t['x1'], t['y1'])
    f = lambda s: pt_gap(k, o, *P(s)) - t['w'] / 2
    a, b, r = 0.0, L, (math.sqrt(5) - 1) / 2
    for _ in range(80):
        c, d = b - r * (b - a), a + r * (b - a)
        if f(c) <= f(d):
            b = d
        else:
            a = c
    sm = (a + b) / 2
    if f(sm) >= lim:
        return None

    def cross(lo, hi, rising):
        for _ in range(60):
            m = (lo + hi) / 2
            if (f(m) < lim) == rising:
                hi = m
            else:
                lo = m
        return (lo + hi) / 2
    s0 = 0.0 if f(0.0) < lim else cross(0.0, sm, True)
    s1 = L if f(L) < lim else cross(sm, L, False)
    return P(s0), P(s1)


def field_need(L, ka, a, kb, b, new_a, new_b, box):
    """R4: the clearance new copper must keep between objects a and b on layer L: U1_CLR when the U1 ball-field relief applies (the
    pair's rule is the 0.09 design target; every new object of the pair is on a non-supply net; each object is a U1 ball pad, a via
    or a track; both lie in the U1 box: a pad or via whole, a track over the stretch where it comes closer than the design target to
    the other object), else the pair's rule"""
    rule = max(R.clearance(a.get('net') or '', L), R.clearance(b.get('net') or '', L))
    if box is None or abs(rule - DESIGN_CLR) > 1e-9 or not (new_a or new_b):
        return rule
    for k, o, nw, ko, oo in ((ka, a, new_a, kb, b), (kb, b, new_b, ka, a)):
        if nw and (o.get('net') or '') in SUPPLY:
            return rule
        if k == 'p':
            if o.get('ref') != U1_REF:
                return rule
            bb = G.pbox(o)
        elif k == 'v':
            bb = G.bbox('v', o)
        else:
            s = near_span(o, ko, oo, DESIGN_CLR + ZT)
            if s is None:
                continue
            bb = (min(s[0][0], s[1][0]), min(s[0][1], s[1][1]), max(s[0][0], s[1][0]), max(s[0][1], s[1][1]))
        if not (in_box(bb[0], bb[1], box) and in_box(bb[2], bb[3], box)):
            return rule
    return U1_CLR


def is_new(k, o, bvk, bcov):
    """not base copper: a via whose key is not a base via, a track not lying inside same-net base tracks at least as wide"""
    return k == 'v' and G.vk(o) not in bvk or k == 't' and not bcov.inside(o)


def field_relieved(k, objs, bvk, bcov, box):
    """R4: a clearance violation of new copper that meets U1_CLR where the U1 ball-field relief applies (field_need)"""
    if k[0] != 'clr':
        return False
    (ka, a), (kb, b) = objs
    need = field_need(k[1], ka, a, kb, b, is_new(ka, a, bvk, bcov), is_new(kb, b, bvk, bcov), box)
    return need < DESIGN_CLR and G.gap(ka, a, kb, b) >= need + ZT - 1e-4


def gkey(v):
    """a via by place and end layers (size left out: a resized dead via is still the same dead via)"""
    s = G.span(v)
    return (v['net'], round(v['x'], 3), round(v['y'], 3), s[0], s[-1])


def dead_copper(M):
    """prune_stubs' dead tracks and vias of a model, as objects of the model"""
    Mx = {'pads': M['pads'], 'tracks': [dict(t) for t in M['tracks']], 'vias': [dict(v) for v in M['vias']], 'planes': M['planes'],
          'board': M['board']}
    _, _, lt, lv = PS.analyse(Mx)
    out = []
    for objs, live, key in ((M['tracks'], lt, G.tk), (M['vias'], lv, G.vk)):
        n = collections.Counter(map(key, live))
        dd = []
        for o in objs:
            if n.get(key(o), 0) > 0:
                n[key(o)] -= 1
            else:
                dd.append(o)
        out.append(dd)
    return out


def floating(M, isl):
    """F05: tracks and vias in no island that reaches a pad or the net's pour (route_conn.islands leaves such islands out)"""
    ht, hv = set(), set()
    for gs in isl.values():
        for g in gs:
            ht.update(g['tracks'])
            hv.update(g['vias'])
    return [t for i, t in enumerate(M['tracks']) if i not in ht], [v for i, v in enumerate(M['vias']) if i not in hv]


def exposure(M, net, h=0.02):
    """F16: sensitive.measure's rules and aggressor set (near: foreign switching copper on the same layer closer than 0.20 edge to edge;
    over: such copper on the other inner layer, centre distance < 0.15, runs within 20 degrees), but sampled on a fixed board lattice:
    every h mm of x (of y for steep runs), half-open per track, so the same copper gives the same figure however it is cut into
    tracks (sensitive.measure samples each track at its own midpoints and moves by up to 0.12 mm when tracks are only re-cut,
    fix_check/make_split.py) -> (length, near, over, {aggressor net: mm})"""
    mine = [t for t in M['tracks'] if t['net'] == net]
    ag = collections.defaultdict(list)
    for q in M['tracks']:
        if q['net'] != net and q['net'] not in SN.QUIET and q['net'] != SN.PARTNER.get(net):
            ag[q['layer']].append(q)
    length = near = over = 0.0
    who = collections.Counter()
    for t in mine:
        dx, dy = t['x2'] - t['x1'], t['y2'] - t['y1']
        L = math.hypot(dx, dy)
        length += L
        if L < 1e-6:
            continue
        ux, uy = dx / L, dy / L
        box = (min(t['x1'], t['x2']) - 1.2, min(t['y1'], t['y2']) - 1.2, max(t['x1'], t['x2']) + 1.2, max(t['y1'], t['y2']) + 1.2)
        inbox = lambda q: min(q['x1'], q['x2']) < box[2] and max(q['x1'], q['x2']) > box[0] and min(q['y1'], q['y2']) < box[3] and \
            max(q['y1'], q['y2']) > box[1]
        same = [q for q in ag[t['layer']] if inbox(q)]
        other = []
        if t['layer'] in ('L3-SIG', 'L4-SIG'):
            for q in ag['L4-SIG' if t['layer'] == 'L3-SIG' else 'L3-SIG']:
                lq = math.hypot(q['x2'] - q['x1'], q['y2'] - q['y1'])
                if inbox(q) and lq > 0 and abs(((q['x2'] - q['x1']) * uy - (q['y2'] - q['y1']) * ux) / lq) < 0.342:
                    other.append(q)
        if not same and not other:
            continue
        ax = 0 if abs(dx) >= 0.98 * abs(dy) else 1             # 45-degree pieces always on the x lattice (4-decimal ends tilt them)
        c0, dc = (t['x1'], dx) if ax == 0 else (t['y1'], dy)
        lo, hi = sorted((c0, c0 + dc))
        step = h * L / abs(dc)
        for k in range(int(math.ceil(lo / h - 1e-9)), int(math.ceil(hi / h - 1e-9))):
            f = (k * h - c0) / dc
            x, y = t['x1'] + f * dx, t['y1'] + f * dy
            hit = [q['net'] for q in same if C.seg_dist(*G.seg(q), x, y) - q['w'] / 2 - t['w'] / 2 < 0.20]
            if hit:
                near += step
                who[hit[0]] += step
            hit = [q['net'] for q in other if C.seg_dist(*G.seg(q), x, y) < 0.15]
            if hit:
                over += step
                who[hit[0]] += step
    return length, near, over, who


def sites(M, net):
    return len({(round(v['x'], 3), round(v['y'], 3)) for v in M['vias'] if v['net'] == net})


def depth(M, net):
    """F07: dielectric crossings of the net's via sites (a stack Top -> L4 is 3), summed"""
    st = collections.defaultdict(set)
    for v in M['vias']:
        if v['net'] == net:
            st[(round(v['x'], 3), round(v['y'], 3))] |= {G.STACK.index(L) for L in v['span']}
    return sum(max(s) - min(s) for s in st.values())


def is_at(v, ref):
    """R3: is via v the via named by ref = (net, x, y, first layer, last layer)?  Position within BRANCH_TOL"""
    s = G.span(v)
    return v['net'] == ref[0] and abs(v['x'] - ref[1]) <= BRANCH_TOL and abs(v['y'] - ref[2]) <= BRANCH_TOL and (s[0], s[-1]) == ref[3:]


def branch_removed(B, N):
    """R3: the base has the C88 dead-branch buried via and the result has no via there any more"""
    return any(is_at(v, BRANCH_VIA) for v in B['vias']) and not any(is_at(v, BRANCH_VIA) for v in N['vias'])


def stub_present(M):
    """R4: (is the C88-1 stub via there, is a Bottom track of its net reaching that via's land there) in model M"""
    net, x, y = BRANCH_STUB_VIA[:3]
    sv = any(is_at(v, BRANCH_STUB_VIA) for v in M['vias'])
    st = any(t['net'] == net and t['layer'] == BRANCH_STUB_TRACK['layer'] and
             C.seg_dist(*G.seg(t), x, y) <= t['w'] / 2 + 0.35 / 2 + 1e-4 for t in M['tracks'])
    return sv, st


def site_move(B, N, site, rmax):
    """R4: every base via of net site[0] at (site[1], site[2]) (within BRANCH_TOL) is gone, and the same vias (spans, sizes, holes)
    are new at ONE other place of that net; no other via of the net changed -> {'gone', 'new' (via keys), 'from', 'to', 'd'} with
    'ok' = the move is at most rmax, or None when the net's via changes are not such a move"""
    net, x0, y0 = site
    bs = [v for v in B['vias'] if v['net'] == net and abs(v['x'] - x0) <= BRANCH_TOL and abs(v['y'] - y0) <= BRANCH_TOL]
    b, n = collections.Counter(map(G.vk, B['vias'])), collections.Counter(map(G.vk, N['vias']))
    gone = collections.Counter(k for k in (b - n).elements() if k[0] == net)
    new = collections.Counter(k for k in (n - b).elements() if k[0] == net)
    if not bs or gone != collections.Counter(map(G.vk, bs)) or not new:
        return None
    at = {(k[1], k[2]) for k in new}
    if len(at) != 1 or collections.Counter(k[3:] for k in new.elements()) != collections.Counter(k[3:] for k in gone.elements()):
        return None
    (x1, y1), = at
    d = math.hypot(x1 - bs[0]['x'], y1 - bs[0]['y'])
    return {'gone': set(gone), 'new': set(new), 'from': (bs[0]['x'], bs[0]['y']), 'to': (x1, y1), 'd': d, 'ok': d <= rmax + 1e-6}


def stack_moves(B, N, nets):
    """R4: signal stacks moved whole: a base site of a net in nets with no via of the net left there, and a site of the result with no
    base via of the net there, holding the same vias (spans, sizes, holes), at most SMOVE_MAX apart; paired one to one, nearest
    first -> {(net, x, y) of the new site: (net, x, y) of the base site}"""
    bs, ns = collections.defaultdict(list), collections.defaultdict(list)
    for M, s in ((B, bs), (N, ns)):
        for v in M['vias']:
            if v['net'] in nets:
                s[(v['net'], round(v['x'], 3), round(v['y'], 3))].append(G.vk(v)[3:])
    gone = [k for k in bs if k not in ns]
    cand = sorted((math.hypot(k1[1] - k0[1], k1[2] - k0[2]), k1, k0) for k1 in ns if k1 not in bs for k0 in gone
                  if k0[0] == k1[0] and collections.Counter(bs[k0]) == collections.Counter(ns[k1]) and
                  math.hypot(k1[1] - k0[1], k1[2] - k0[2]) <= SMOVE_MAX + 1e-6)
    out, used = {}, set()
    for d, k1, k0 in cand:
        if k1 not in out and k0 not in used:
            out[k1] = k0
            used.add(k0)
    return out


def hops_cost(M, net):
    """R4: hops.py's COST (4 x stacks + 3 x short runs + 4 x spare vias) of one net"""
    import hops as HP                                      # hops.py imports this module, so only here
    sub = {k: [o for o in M[k] if o['net'] == net] for k in ('pads', 'tracks', 'vias')}
    r = HP.measure(sub).get(net)
    return 0 if r is None else 4 * r['stacks'] + 3 * len(r['short']) + 4 * len(r['spare'])


def ain_info(M, a, b):
    """R3, printed and not gated: how far the two AIN legs run together.  Sampled like pair_stats (every 0.05 mm of leg a, edge-to-
    edge gap to leg b on the same layer).  coupled = pair_stats' share of leg a within 0.03 of the usual gap; gap_mean = length-
    weighted mean gap where leg b is within 0.6 mm; within_0.6 = share of leg a with leg b that close"""
    ta, tb = ([t for t in M['tracks'] if t['net'] == n] for n in (a, b))
    s = n = w = 0.0
    for t in ta:
        m = max(1, int(G.tlen(t) / 0.05))
        for i in range(m):
            f = (i + .5) / m
            x, y = t['x1'] + (t['x2'] - t['x1']) * f, t['y1'] + (t['y2'] - t['y1']) * f
            g = [C.seg_dist(*G.seg(u), x, y) - (u['w'] + t['w']) / 2 for u in tb if u['layer'] == t['layer']]
            d = G.tlen(t) / m
            n += d
            if g and min(g) < 0.6:
                s += min(g) * d
                w += d
    return {'coupled': pair_stats(M, a, b)['coupled'], 'gap_mean': round(s / w, 4) if w else None, 'within_0.6': round(w / max(n, 1e-9), 3)}


def small_laser(v):
    return v['size'] < 0.26 and len(v['span']) == 2 and v['span'] != ['L3-SIG', 'L4-SIG']


def fits_big(N, v, near, need=None):
    """F14: would a 0.30/0.15 laser at this place clear every rule (0.09 design clearance, SDRAM inner, hole-hole, edge 0.40, X3,
    keep-out fills, NPTH)?  R4: need(layer, kind, object, kind, object) gives the clearance new copper must keep (the U1 ball-field
    relief, field_need); without it the pair's rule"""
    w = dict(v, size=0.30, hole=0.15)
    for L in w['span']:
        for k, o in near(L, w['x'], w['y']):
            if k == 'v' and o is v:
                continue
            if (o.get('net') or '') != w['net'] or not o.get('net'):
                c = need(L, 'v', w, k, o) if need else max(R.clearance(w['net'], L), R.clearance(o.get('net') or '', L))
                if G.gap('v', w, k, o) < c + ZT - 1e-4:
                    return False
            if k == 'v' and not G.stack_step(w, o) and math.hypot(o['x'] - w['x'], o['y'] - w['y']) - (o['hole'] + w['hole']) / 2 < \
                    R.HOLE_HOLE + ZT - 1e-4:
                return False
            if k == 'p' and o['drill'] > 0 and G.hole_gap('v', w, 'p', o) < R.HOLE_HOLE + ZT - 1e-4:
                return False
    if G.edge_gap(N, 'v', w) < 0.40 - 1e-4:
        return False
    if KO_LAYER in w['span'] and (any(G.obj_box('v', w, a) <= 1e-6 for a in KO) or any(G.obj_box('v', w, a) < DESIGN_CLR - 1e-6 for a in KOF)):
        return False
    return not any(npth_gap('v', w, p) < NPTH_RULE + ZT - 1e-6 for p in NPTH)


def neighbourhood(M):
    """objects per layer in 1 mm cells -> near(layer, x, y) lists what lies within about 1 mm (drilled pads on every layer)"""
    grid = collections.defaultdict(list)
    for k, o in G.objs(M):
        ls = set(G.STACK) if k == 'p' and o['drill'] > 0 else G.layers_of(k, o)
        x0, y0, x1, y1 = G.bbox(k, o)
        for L in ls:
            for gx in range(int(math.floor(x0)) - 1, int(math.floor(x1)) + 2):
                for gy in range(int(math.floor(y0)) - 1, int(math.floor(y1)) + 2):
                    grid[(L, gx, gy)].append((k, o))
    return lambda L, x, y: grid.get((L, int(math.floor(x)), int(math.floor(y))), ())


def power_rows(B, N, nets, cache=None):
    """F02: field-solved supply resistance of the changed supply nets against the base (power.py's sources and criterion)"""
    import copper as K
    import power as PW                                     # SRC / PLANE; power.py imports this module, so only here
    out = []
    for net in sorted(nets & (set(PW.SRC) | set(PW.PLANE))):
        a = dict(src=PW.SRC.get(net), plane=PW.PLANE.get(net))
        r0 = cache[net] if cache and net in cache else K.supply(B, net, **a)
        r1 = K.supply(N, net, **a)
        for k in sorted(r0):
            b, n = r0[k], r1.get(k, float('inf'))
            if b != b or b == float('inf'):
                continue
            if n != n or n > b * 1.10 and n - b > 0.3:
                out.append('%s %s %.2f -> %.2f mOhm (%+.1f %%; supply paths: no worse than base by 10 %%)' % (net, k, b, n, (n / b - 1) * 100))
    return out


def terminals(M, net, layer):
    """pads and via stacks of a net on a layer: [(kind, object)]"""
    out = [('p', p) for p in M['pads'] if p['net'] == net and layer in G.pad_layers(p)]
    seen = set()
    for v in M['vias']:
        if v['net'] == net and layer in v['span'] and (round(v['x'], 3), round(v['y'], 3)) not in seen:
            seen.add((round(v['x'], 3), round(v['y'], 3)))
            out.append(('v', v))
    return out


def bottleneck(M, net, layer):
    """widest-path width between terminals: {(terminal i, terminal j): width}, by joining tracks from wide to narrow"""
    T = terminals(M, net, layer)
    tr = sorted([t for t in M['tracks'] if t['net'] == net and t['layer'] == layer], key=lambda t: -t['w'])
    par = list(range(len(T) + len(tr)))

    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    members = {i: {i} for i in range(len(T))}
    res = {}
    done = []

    def join(a, b, w):
        a, b = find(a), find(b)
        if a == b:
            return
        for i in members.get(a, ()):
            for j in members.get(b, ()):
                res[(min(i, j), max(i, j))] = w
        par[a] = b
        members[b] = members.get(b, set()) | members.pop(a, set())
    for i in range(len(T)):
        for j in range(i):
            if G.gap(*T[i], *T[j]) <= 1e-4:
                join(i, j, 9.0)
    for t in tr:
        me = len(T) + len(done)
        for i, (k, o) in enumerate(T):
            if G.gap(k, o, 't', t) <= 1e-4:
                join(me, i, t['w'])
        for d, u in enumerate(done):
            if G.gap('t', u, 't', t) <= 1e-4:
                join(me, len(T) + d, t['w'])
        done.append(t)
    name = [(k, round(o['x'], 3), round(o['y'], 3)) for k, o in T]
    return {(name[i], name[j]): w for (i, j), w in res.items()}


# ------------------------------------------------------------------------------------------------ style
def style(M, layer):
    tr = [t for t in M['tracks'] if t['layer'] == layer]
    own = collections.defaultdict(list)
    for k, o in [('p', p) for p in M['pads'] if layer in G.pad_layers(p) and p['net']] + \
            [('v', v) for v in M['vias'] if layer in v['span']]:
        own[o['net']].append((k, o))
    key = lambda x, y: (round(x, 3), round(y, 3))
    ends = collections.defaultdict(list)
    by = collections.defaultdict(list)
    for i, t in enumerate(tr):
        by[t['net']].append(i)
        ends[(t['net'], key(t['x1'], t['y1']))].append(i)
        ends[(t['net'], key(t['x2'], t['y2']))].append(i)

    def covered(net, x, y):
        for k, o in own[net]:
            if k == 'v':
                if math.hypot(o['x'] - x, o['y'] - y) <= o['size'] / 2 + 1e-4:
                    return True
            elif C.pad_point(o, x, y) <= 1e-4:
                return True
        return False
    cov = {}
    for (net, q) in ends:
        cov[(net, q)] = covered(net, *q)

    def dirn(t, q):
        a, b = (t['x1'], t['y1']), (t['x2'], t['y2'])
        if key(*a) != q:
            a, b = b, a
        return b[0] - a[0], b[1] - a[1]

    def hidden(t):
        """the whole segment lies inside one own land (rectangles and circles are convex)"""
        for k, o in own[t['net']]:
            if k == 'v':
                r = o['size'] / 2 - t['w'] / 2
                if math.hypot(o['x'] - t['x1'], o['y'] - t['y1']) <= r + 1e-4 and math.hypot(o['x'] - t['x2'], o['y'] - t['y2']) <= r + 1e-4:
                    return True
            elif not C.pad_round(o) and min(t['x1'], t['x2']) - t['w'] / 2 >= o['x'] - o['w'] / 2 - 1e-4 and \
                    max(t['x1'], t['x2']) + t['w'] / 2 <= o['x'] + o['w'] / 2 + 1e-4 and \
                    min(t['y1'], t['y2']) - t['w'] / 2 >= o['y'] - o['h'] / 2 - 1e-4 and max(t['y1'], t['y2']) + t['w'] / 2 <= o['y'] + o['h'] / 2 + 1e-4:
                return True
        return False
    out = collections.defaultdict(list)
    n = collections.Counter()
    for i, t in enumerate(tr):
        L = G.tlen(t)
        r = math.degrees(math.atan2(t['y2'] - t['y1'], t['x2'] - t['x1'])) % 45
        if L > 0.03 and min(r, 45 - r) > 0.3 and not hidden(t):
            out['off45'].append(t)
            n['off45_mm'] += L
        if L < max(t['w'], 0.10) - 1e-4 and not cov[(t['net'], key(t['x1'], t['y1']))] and not cov[(t['net'], key(t['x2'], t['y2']))]:
            out['micro'].append(t)
        for j in by[t['net']]:
            u = tr[j]
            if j != i and (u['w'], j) > (t['w'], i) and u['w'] >= t['w'] - 1e-9 and \
                    C.seg_dist(*G.seg(u), t['x1'], t['y1']) <= (u['w'] - t['w']) / 2 + 1e-4 and \
                    C.seg_dist(*G.seg(u), t['x2'], t['y2']) <= (u['w'] - t['w']) / 2 + 1e-4:
                out['overlap'].append(t)
                break
    for (net, q), ii in ends.items():
        if cov[(net, q)]:
            continue
        d = [dirn(tr[i], q) for i in ii]
        body = [j for j in by[net] if j not in ii and C.seg_dist(*G.seg(tr[j]), *q) <= 1e-3]
        if len(ii) == 2 and not body:
            (ax, ay), (bx, by_) = d
            la, lb = math.hypot(ax, ay), math.hypot(bx, by_)
            if la < 1e-9 or lb < 1e-9:
                continue
            ins = math.degrees(math.acos(max(-1, min(1, (ax * bx + ay * by_) / la / lb))))
            if ins > 179.7:
                if abs(tr[ii[0]]['w'] - tr[ii[1]]['w']) < 1e-6:
                    out['overlap'].append(tr[ii[0]])
                continue
            n['bends'] += 1
            if ins < 89.5:
                out['acute'].append(tr[ii[0]])
            elif ins < 90.5:
                out['square'].append(tr[ii[0]])
        elif body or len(ii) > 2:
            rays = list(d)
            for j in body:
                u = tr[j]
                rays += [(u['x1'] - q[0], u['y1'] - q[1]), (u['x2'] - q[0], u['y2'] - q[1])]
            an = sorted(math.degrees(math.atan2(b, a)) % 360 for a, b in rays if math.hypot(a, b) > 1e-6)
            if any(min((y - x) % 360, 360 - (y - x) % 360) < 40 for x, y in zip(an, an[1:] + an[:1]) if len(an) > 1):
                out['tee'].append(tr[ii[0]])
    # jogs and detours along free chains
    free = {k: ii for k, ii in ends.items() if len(ii) == 2 and not cov[k]}
    used = set()
    for i0 in range(len(tr)):
        if i0 in used:
            continue
        t = tr[i0]
        used.add(i0)
        pts = [key(t['x1'], t['y1']), key(t['x2'], t['y2'])]
        for side in (1, 0):
            cur = i0
            while True:
                q = pts[-1] if side else pts[0]
                ii = free.get((t['net'], q))
                if not ii:
                    break
                nx = ii[0] if ii[1] == cur else ii[1]
                if nx in used:
                    break
                used.add(nx)
                u = tr[nx]
                a, b = key(u['x1'], u['y1']), key(u['x2'], u['y2'])
                f = b if a == q else a
                pts = pts + [f] if side else [f] + pts
                cur = nx
        dx, dy = abs(pts[-1][0] - pts[0][0]), abs(pts[-1][1] - pts[0][1])
        octd = max(dx, dy) + (math.sqrt(2) - 1) * min(dx, dy)
        ln = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))
        n['detour_mm'] += max(0.0, ln - octd)
        for a, b, c, e in zip(pts, pts[1:], pts[2:], pts[3:]):
            v1, v2, v3 = (b[0] - a[0], b[1] - a[1]), (c[0] - b[0], c[1] - b[1]), (e[0] - c[0], e[1] - c[1])
            l1, l3 = math.hypot(*v1), math.hypot(*v3)
            if l1 < 1e-6 or l3 < 1e-6:
                continue
            if (v1[0] * v3[0] + v1[1] * v3[1]) / l1 / l3 > 0.9995 and abs(v1[0] * v2[1] - v1[1] * v2[0]) / l1 < 0.25:
                out['jog'].append({'net': t['net'], 'layer': layer, 'w': t['w'], 'x1': b[0], 'y1': b[1], 'x2': c[0], 'y2': c[1]})
    n['tight_mm'] = tight(M, layer, tr)
    for k in ('off45', 'micro', 'acute', 'square', 'jog', 'tee', 'overlap'):
        n[k] = len(out[k])
    n['tracks'] = len(tr)
    n['length_mm'] = sum(G.tlen(t) for t in tr)
    n['score'] = sum(WEIGHT[k] * n[k] for k in WEIGHT)
    return n, out


def tight(M, layer, tr):
    """mm of track run with a foreign object nearer than 0.12 (0.13 SDRAM inner), sampled every 0.1 mm"""
    ob = [('p', p) for p in M['pads'] if layer in G.pad_layers(p)] + [('t', t) for t in tr] + [('v', v) for v in M['vias'] if layer in v['span']]
    grid = collections.defaultdict(list)
    for k, o in ob:
        x0, y0, x1, y1 = G.bbox(k, o)
        for gx in range(int((x0 - .2) / .5), int((x1 + .2) / .5) + 1):
            for gy in range(int((y0 - .2) / .5), int((y1 + .2) / .5) + 1):
                grid[(gx, gy)].append((k, o))
    s = 0.0
    for t in tr:
        L = G.tlen(t)
        lim = max(0.12, R.clearance(t['net'], layer) + 0.03)
        m = max(1, int(L / 0.1))
        for i in range(m):
            f = (i + .5) / m
            x, y = t['x1'] + (t['x2'] - t['x1']) * f, t['y1'] + (t['y2'] - t['y1']) * f
            for k, o in grid.get((int(x / .5), int(y / .5)), ()):
                if o['net'] == t['net'] and o['net']:
                    continue
                g = C.pad_point(o, x, y) if k == 'p' else C.seg_dist(*G.seg(o), x, y) - o['w'] / 2 if k == 't' else math.hypot(o['x'] - x, o['y'] - y) - o['size'] / 2
                if g - t['w'] / 2 < lim - 1e-6:
                    s += L / m
                    break
    return s


def pair_stats(M, a, b):
    """leg lengths, share of leg a that runs parallel to leg b at its usual spacing, and that spacing"""
    ta, tb = ([t for t in M['tracks'] if t['net'] == n] for n in (a, b))
    la, lb = sum(map(G.tlen, ta)), sum(map(G.tlen, tb))
    d = []
    for t in ta:
        m = max(1, int(G.tlen(t) / 0.05))
        for i in range(m):
            f = (i + .5) / m
            x, y = t['x1'] + (t['x2'] - t['x1']) * f, t['y1'] + (t['y2'] - t['y1']) * f
            g = [C.seg_dist(*G.seg(u), x, y) - (u['w'] + t['w']) / 2 for u in tb if u['layer'] == t['layer']]
            d.append((min(g) if g else 9.0, G.tlen(t) / m))
    near = sorted(g for g, _ in d if g < 0.6)
    med = near[len(near) // 2] if near else 9.0
    return {'len': (round(la, 3), round(lb, 3)), 'skew': round(abs(la - lb), 3), 'gap': round(med, 4),
            'coupled': round(sum(w for g, w in d if abs(g - med) <= 0.03) / max(la, 1e-9), 3)}


def npth_gap(k, o, p):
    """copper of a track / via to the wall of a non-plated hole"""
    if k == 't':
        return C.seg_dist(*G.seg(o), p['x'], p['y']) - p['drill'] / 2 - o['w'] / 2
    return math.hypot(o['x'] - p['x'], o['y'] - p['y']) - p['drill'] / 2 - o['size'] / 2




# ------------------------------------------------------------------------------------------------ gates
def judge(B, N, layers=ROUTE, vias_ok=False, dead=True, problems=(), power=True, power_base=None):
    """N should be the copper Altium will hold (main() passes the result through emitted()); problems = emitted()'s list"""
    import planes as PL
    F = collections.OrderedDict()
    btk, bvk = collections.Counter(map(G.tk, B['tracks'])), collections.Counter(map(G.vk, B['vias']))
    ntk = collections.Counter(map(G.tk, N['tracks']))
    nvk = collections.Counter(map(G.vk, N['vias']))
    new = [t for t in N['tracks'] if G.tk(t) not in btk]
    newv = [v for v in N['vias'] if G.vk(v) not in bvk]
    bcov = Cover(B['tracks'])
    f = F['objects'] = list(problems)
    if collections.Counter(map(G.pk, N['pads'])) != collections.Counter(map(G.pk, B['pads'])):
        f.append('pads changed')
    for t in N['tracks']:
        if not _num(t, ('x1', 'y1', 'x2', 'y2', 'w')) or t['layer'] not in G.STACK or (t['layer'] not in ROUTE and G.tk(t) not in btk):
            f.append('bad track %s' % t)
        elif G.tlen(t) < 0.002:
            f.append('zero length %s' % G.desc('t', t))
    for L in set(G.STACK) - set(ROUTE):                     # the five L5-VCC3V3 tracks of the base stay exactly as they are
        if collections.Counter(k for k in ntk.elements() if k[1] == L) != collections.Counter(k for k in btk.elements() if k[1] == L):
            f.append('layer %s changed (its base tracks must stay as they are)' % L)
    f += ['duplicate %s' % (k,) for k, n in ntk.items() if n > max(1, btk.get(k, 0))]
    f += ['via type %s' % G.desc('v', v) for v in N['vias'] if not G.vtype(v)]
    f += ['bad via %s' % v for v in N['vias'] if not _num(v, ('x', 'y', 'size', 'hole'))]
    if set(layers) != set(ROUTE):
        for L in set(ROUTE) - set(layers):
            if collections.Counter(k for k in ntk.elements() if k[1] == L) != collections.Counter(k for k in btk.elements() if k[1] == L):
                f.append('layer %s changed' % L)
    if not vias_ok and nvk != bvk:
        f.append('vias changed: %d gone, %d new' % (sum((bvk - nvk).values()), sum((nvk - bvk).values())))
    b0 = drc(B)
    n0, who = drc(N, detail=True)
    box = u1_box(B)                  # R4: U1 ball-field relief (U1_CLR for new copper in the box, field_need)
    F['drc'] = [n0[k] for k in n0 if k not in b0 and not relieved(k, who[k], bvk, bcov) and not field_relieved(k, who[k], bvk, bcov, box)]
    f = F['edge'] = []
    bedge = collections.defaultdict(lambda: 9.0)
    for t in B['tracks']:
        bedge[(t['net'], t['layer'])] = min(bedge[(t['net'], t['layer'])], G.edge_gap(B, 't', t))
    for t in new:
        if G.edge_gap(N, 't', t) < min(0.40, bedge[(t['net'], t['layer'])]) - 1e-4:
            f.append('%.3f %s' % (G.edge_gap(N, 't', t), G.desc('t', t)))
    f = F['keepout'] = []
    bk = {(t['net'], i) for t in B['tracks'] if t['layer'] == KO_LAYER for i, a in enumerate(KO) if G.obj_box('t', t, a) <= 1e-6}
    for t in new:
        if t['layer'] == KO_LAYER:
            f += ['X3 area %d %s' % (i, G.desc('t', t)) for i, a in enumerate(KO) if G.obj_box('t', t, a) <= 1e-6 and (t['net'], i) not in bk]
    for o, k in [(t, 't') for t in new if t['layer'] == KO_LAYER] + [(v, 'v') for v in newv if KO_LAYER in v['span']]:
        f += ['%.4f to keep-out fill %d: %s' % (G.obj_box(k, o, a), i, G.desc(k, o)) for i, a in enumerate(KOF) if G.obj_box(k, o, a) < DESIGN_CLR - 1e-6]
    for p in NPTH:                   # F04: the exact rule (0.2499995) plus the zero-tolerance margin, every layer, no rounding
        old = min([npth_gap('t', t, p) for t in B['tracks']] + [npth_gap('v', v, p) for v in B['vias']] + [9.0])
        lim = min(NPTH_RULE + ZT - 1e-6, old - 1e-6)
        f += ['NPTH %s-%s %.6f < %.7f %s' % (p['ref'], p['pad'], npth_gap(k, o, p), NPTH_RULE, G.desc(k, o))
              for k, o in [('t', t) for t in new] + [('v', v) for v in newv] if npth_gap(k, o, p) < lim]
    isl, isl0 = C.islands(N), C.islands(B)
    F['conn'] = ['%s: %d islands' % (n, len(g)) for n, g in isl.items() if len([x for x in g if x['pads'] or x['plane']]) > 1]
    for p in N['pads']:              # SPEC: X2-1 counts as its round land; a new track that only reaches the square's corner is refused
        q = inner_land(p)
        if q is p:
            continue
        for t in new:                # (base copper only re-segmented is the base's own entry, F08)
            if t['net'] == p['net'] and t['layer'] in G.pad_layers(p) and C.pad_seg(p, G.seg(t)) <= t['w'] / 2 + 1e-4 and \
                    C.pad_seg(q, G.seg(t)) > t['w'] / 2 + 1e-4 and not bcov.inside(t):
                F['conn'].append('ends in a corner of %s-%s, outside its round land r %.3f (end it at the pad centre): %s' % (
                    p['ref'], p['pad'], q['w'] / 2, G.desc('t', t)))
    (bft, bfv), (nft, nfv) = floating(B, isl0), floating(N, isl)
    fcov, fvk = Cover(bft), {gkey(v) for v in bfv}
    F['conn'] += ['floating copper (reaches no pad and no pour of its net): %s' % G.desc('t', t) for t in nft if not fcov.inside(t)]
    F['conn'] += ['floating via (reaches no pad and no pour of its net): %s' % G.desc('v', v) for v in nfv if gkey(v) not in fvk]
    brem, (s_via, s_trk) = branch_removed(B, N), stub_present(N)       # R3 / R4: the C88 branch and the C88-1 stub
    vmove = site_move(B, N, VMOVE_SITE, VMOVE_MAX)                       # R4: the VBATT exit stack moved (geometry only)
    if dead:                         # F09: by geometry, not by object key
        (bt, bv), (nt, nv) = dead_copper(B), dead_copper(N)
        dcov, dvk = Cover(bt), {gkey(v) for v in bv}
        if brem and s_via and s_trk:  # R3: with the C88 dead branch gone, the C88-1 stub it hung on (idle in the base) may be dead;
            dcov = Cover(bt + [BRANCH_STUB_TRACK])       # R4: only while both stub objects are there (one without the other dangles)
            dvk = dvk | {gkey(v) for v in nv if is_at(v, BRANCH_STUB_VIA)}
        ids = {id(t) for t in nt}    # a dead strip lying wholly inside the result's live copper of its net adds no copper: no stub
        lcov = Cover([t for t in N['tracks'] if id(t) not in ids])
        F['dead'] = ['dead track %s' % G.desc('t', t) for t in nt if not dcov.inside(t) and not lcov.inside(t, keys=False)] + \
            ['dead via %s' % G.desc('v', v) for v in nv if gkey(v) not in dvk]
    f = F['width'] = []
    ws = collections.defaultdict(set)
    for t in B['tracks']:
        ws[(t['net'], t['layer'])].add(round(t['w'], 4))
    for t in new:
        s = ws[(t['net'], t['layer'])]
        if t['net'] in IMPEDANCE:    # F15: impedance class, width stays what the base drew on the layer (or the rule's own minimum)
            s = s or {round(WMIN[t['net']][t['layer']], 4)}
            lo, top = min(s), max(s) + W_TOL
        else:
            s = s or {0.0762}
            lo, top = min(s), max(s) if t['net'] in FIXED_W else max(max(s), wmax(t['net'], t['layer']))
        if t['w'] < lo - 1e-6 or t['w'] > top + 1e-6:
            f.append('width %s (base %s)' % (G.desc('t', t), sorted(s)))
    touched = {(t['net'], t['layer']) for t in new} | {(k[0], k[1]) for k in (btk - ntk)}
    bvia = {G.vk(v) for v in B['vias'] if is_at(v, BRANCH_VIA)} if brem else set()
    skipv = [BRANCH_VIA] if brem else []                 # terminals whose pairs are not compared (removed vias)
    if brem and not s_via and not s_trk:                 # R4: the C88-1 stub removed with the branch
        bvia |= {G.vk(v) for v in B['vias'] if is_at(v, BRANCH_STUB_VIA)}
        skipv.append(BRANCH_STUB_VIA)
    mvia = vmove['gone'] | vmove['new'] if vmove and vmove['ok'] else set()     # R4: the moved VBATT stack: same terminal, new place
    vmoved = {k[0] for k in (nvk - bvk) if k not in mvia} | {k[0] for k in (bvk - nvk) if k not in bvia | mvia}   # nets whose vias
    for net, L in sorted(touched):                                     # changed: other terminals, width kept by class only (R3: the dead-
        if net in vmoved or L not in ROUTE:                            # branch via's removal alone does not end the widest-path check of
            continue                                                   # VCC1V0; R4: nor the C88-1 stub's removal, nor the VBATT move)
        if net not in WPATH and max(ws[(net, L)] or {0}) <= min(ws[(net, L)] or {0}) + 1e-9 and \
                all(t['w'] >= min(ws[(net, L)] or {0}) - 1e-6 for t in new if (t['net'], t['layer']) == (net, L)):
            continue                 # one signal width on the layer and nothing narrower: nothing can narrow (F02: supplies always run)
        bb, nn = bottleneck(B, net, L), bottleneck(N, net, L)
        if mvia and net == VMOVE_SITE[0]:                # R4: the moved stack keeps the base terminal's name
            to, fr = ('v', round(vmove['to'][0], 3), round(vmove['to'][1], 3)), ('v', round(vmove['from'][0], 3), round(vmove['from'][1], 3))
            nn = {tuple(fr if x == to else x for x in k): w for k, w in nn.items()}
        for k, w in bb.items():
            if any(net == s[0] and any(x[0] == 'v' and abs(x[1] - s[1]) <= BRANCH_TOL and abs(x[2] - s[2]) <= BRANCH_TOL for x in k)
                   for s in skipv):
                continue             # R3: a terminal pair through the removed dead-branch via (R4: or the removed C88-1 stub via)
            w1 = nn.get(k, nn.get((k[1], k[0]), 0))
            if w1 < w - 1e-4:
                f.append('%s %s %s %s: %.3f -> %.3f' % ('lost' if w1 == 0 else 'narrower', net, L, k, w, w1))
    for t in N['tracks']:            # F12: the per-layer limits of the board's Width rules in Altium units (no shortfall forgiven)
        lo = WMIN[t['net']][t['layer']] if t['net'] in WMIN else 0.0762
        if units(t['w']) < units(lo):
            F['width'].append('under the %s rule minimum %.7f on its layer: %s' % (FX['width_rule_of'].get(t['net'], 'Width'), lo, G.desc('t', t)))
        elif units(t['w']) > units(wmax(t['net'], t['layer'])):
            F['width'].append('over the %s rule maximum %.4f: %s' % (FX['width_rule_of'].get(t['net'], 'Width'), wmax(t['net'], t['layer']), G.desc('t', t)))
    lb, ln = collections.Counter(), collections.Counter()
    for M, c in ((B, lb), (N, ln)):
        for t in M['tracks']:
            c[t['net']] += G.tlen(t)
    F['length'] = ['%s %.2f -> %.2f' % (n, lb[n], ln[n]) for n in ln if ln[n] > 1.10 * lb[n] + 0.5]
    f = F['pairs'] = []
    P = {}
    for nm, (a, b) in PAIRS.items():
        sb, sn = pair_stats(B, a, b), pair_stats(N, a, b)
        P[nm] = {'base': sb, 'new': sn}
        if nm == 'USB' and (sn['coupled'] < sb['coupled'] - 0.02 or sn['skew'] > sb['skew'] + 0.005 or abs(sn['gap'] - sb['gap']) > 0.01):
            f.append('USB %s -> %s' % (sb, sn))
        if nm != 'USB':              # R3: 0.50 mm of skew is about 3 ps; XADC inputs settle over microseconds
            if sn['skew'] > sb['skew'] + AIN_SKEW:
                f.append('%s skew above base + %.2f mm: %s -> %s' % (nm, AIN_SKEW, sb, sn))
            P[nm]['info'] = {'base': ain_info(B, a, b), 'new': ain_info(N, a, b)}       # not gated
    f = F['sensitive'] = []          # F16: feedback / switch-node / analog nets: no new switching neighbours; length (R3) below
    if new or btk - ntk:
        for net in QUIET:
            b, n = exposure(B, net), exposure(N, net)
            sw = net in SN.SW        # R3: switch nodes keep base + 0.005 (loop area); FB and AN nets 1.05 x base + 0.30
            lim = b[0] + QUIET_LEN if sw else QUIET_RATIO * b[0] + QUIET_ADD
            if n[0] > lim:
                f.append('%s longer: %.3f -> %.3f mm (limit %.3f = %s)' % (net, b[0], n[0], lim,
                                                                         'base + %.3f, switch node' % QUIET_LEN if sw else
                                                                         '%.2f x base + %.2f' % (QUIET_RATIO, QUIET_ADD)))
            if n[1] + n[2] > b[1] + b[2] + QUIET_NEAR:
                f.append('%s near / over switching copper %.2f -> %.2f mm (near %.2f -> %.2f, over %.2f -> %.2f; most: %s)' % (
                    net, b[1] + b[2], n[1] + n[2], b[1], n[1], b[2], n[2],
                    ', '.join('%s %.2f' % q for q in n[3].most_common(3))))
    f = F['power'] = []              # F02: the supply resistance of every supply net whose copper changed
    if power:
        nets = {k[0] for k in (btk - ntk) + (ntk - btk)} | {k[0] for k in (bvk - nvk) + (nvk - bvk)}
        f += power_rows(B, N, nets, power_base)
    vchanged = bool(newv) or bool(bvk - nvk)
    A0 = PL.analyse(B) if (new or vchanged) else None
    A1 = (PL.analyse(N) if vchanged else A0) if A0 else None
    f = F['planes'] = []             # F17: new signal tracks over voids of their reference plane
    if new:
        nk = {(t['net'], t['layer']) for t in new if t['layer'] in ROUTE and t['net'] not in ('GND', 'VCC3V3')}
        ntk_new = collections.Counter(map(G.tk, new))
        for k in sorted(nk):
            runs = void_runs(N, A1, [t for t in N['tracks'] if (t['net'], t['layer']) == k])
            bad = [r for r in runs if r[0] > VOID_RUN and any(ntk_new[G.tk(t)] for t in r[2])]
            if not bad:
                continue
            base = max([r[0] for r in void_runs(B, A0, [t for t in B['tracks'] if (t['net'], t['layer']) == k])] or [0.0])
            for r in bad:
                if r[0] > base + VOID_TOL:
                    lay = 'L2-GND' if k[1] in ('Top Layer', 'L3-SIG') else 'L5-VCC3V3'
                    f.append('%.2f mm over a void of %s ending %s (base longest on this net and layer %.2f): %s%s' % (
                        r[0], lay, r[1], base, G.desc('t', r[2][-1]), ' (+%d joined pieces)' % (len(r[2]) - 1) if len(r[2]) > 1 else ''))
    if vias_ok:
        gone = bvk - nvk
        dead_ok = {G.vk(v) for v in B['vias'] if (v['net'], round(v['x'], 3), round(v['y'], 3), v['span'][0]) in DEAD_VIAS}
        bgone = {G.vk(v) for v in B['vias'] if G.vk(v) in gone and is_at(v, BRANCH_VIA)}
        pok = power and not F['power']                       # the power gate ran and passed
        bok = bool(bgone) and pok                            # R3: the C88 dead-branch buried via, only with the power gate passing
        if bok:
            dead_ok = dead_ok | bgone
        one = lambda net: len(isl.get(net, ())) == 1         # the net is one island (pads and pour)
        sgone = {G.vk(v) for v in B['vias'] if G.vk(v) in gone and is_at(v, BRANCH_STUB_VIA)}
        sok = bool(sgone) and bok and not s_trk and one(BRANCH_STUB_VIA[0]) and \
            any(N['pads'][i]['ref'] == 'C88' and N['pads'][i]['pad'] == '1' for i in isl[BRANCH_STUB_VIA[0]][0]['pads'])
        if sok:                      # R4: the C88-1 stub via with its Bottom track, branch gone, power passing, C88-1 on the net
            dead_ok = dead_ok | sgone
        mok = bool(vmove) and vmove['ok'] and pok and one(VMOVE_SITE[0])
        if mok:                      # R4: the VBATT exit stack moved <= VMOVE_MAX, power passing, the net one island
            dead_ok = dead_ok | vmove['gone']
        mnew = vmove['new'] if mok else set()
        touchedv = {v['net'] for v in B['vias'] if G.vk(v) in gone and G.vk(v) not in dead_ok} | \
            {v['net'] for v in newv if G.vk(v) not in mnew}

        def why(n):
            if n == BRANCH_VIA[0] and bgone and not bok:
                return ' (the C88 dead-branch buried via may go only when the power gate runs and passes)'
            if n == BRANCH_STUB_VIA[0] and sgone and not sok:
                return ' (the C88-1 stub via at (%.4f, %.1f) may go only with its Bottom track, once the dead-branch via is gone, with ' \
                       'the power gate passing and C88-1 still on the net)' % BRANCH_STUB_VIA[1:3]
            if n == VMOVE_SITE[0] and vmove and not mok:
                return ' (the stack at (%.2f, %.2f) moved %.3f mm: it may move at most %.2f mm, whole, with the power gate passing ' \
                       'and the net one island)' % (VMOVE_SITE[1], VMOVE_SITE[2], vmove['d'], VMOVE_MAX)
            return ''
        f = F['vias'] = ['frozen net %s: vias changed%s' % (n, why(n)) for n in sorted(touchedv & VFROZEN)]
        for nm, (a, b) in AIN.items():                       # F10: AIN legs lose layer changes together, never gain them
            s0, s1 = (sites(B, a), sites(B, b)), (sites(N, a), sites(N, b))
            f += ['%s: via sites %d -> %d (an AIN leg may lose layer changes, never gain them)' % (n, x0, x1)
                  for n, x0, x1 in ((a, s0[0], s1[0]), (b, s0[1], s1[1])) if x1 > x0]
            if abs(s1[0] - s1[1]) > max(1, abs(s0[0] - s0[1])):
                f.append('%s legs change layer apart: via sites %d / %d (base %d / %d)' % (nm, s1[0], s1[1], s0[0], s0[1]))
        for net in sorted(TIMING & touchedv):               # F07: SDRAM and clock nets
            s0, s1, d0, d1 = sites(B, net), sites(N, net), depth(B, net), depth(N, net)
            if s1 > s0 or d1 > d0:
                f.append('%s: via sites %d -> %d, stack depth %d -> %d (SDRAM and clock nets: no extra layer change)' % (net, s0, s1, d0, d1))
        site = collections.defaultdict(set)
        for v in N['vias']:
            site[(v['net'], round(v['x'], 3), round(v['y'], 3))].add((v['span'][0], v['span'][-1]))
        bs = collections.defaultdict(set)
        for v in B['vias']:
            bs[(v['net'], round(v['x'], 3), round(v['y'], 3))].add((v['span'][0], v['span'][-1]))
        near = neighbourhood(N) if any(small_laser(v) for v in newv) else None
        fneed = lambda L, ka, a, kb, b: field_need(L, ka, a, kb, b, True, is_new(kb, b, bvk, bcov), box)
        legs = {n for p in AIN.values() for n in p}      # R4: signal stacks moved whole (not frozen, AIN or timing nets)
        smv = stack_moves(B, N, {v['net'] for v in newv} - VFROZEN - legs - TIMING)
        for n in {k[0] for k in smv}:                    # the net's via sites and hops cost may not rise
            if sites(N, n) > sites(B, n) or hops_cost(N, n) > hops_cost(B, n):
                smv = {k1: k0 for k1, k0 in smv.items() if k1[0] != n}
        for v in newv:
            k = (v['net'], round(v['x'], 3), round(v['y'], 3))
            if ('L3-SIG', 'L4-SIG') in site[k] and len(site[k]) > 1 and not (len(bs[k]) > 1 and ('L3-SIG', 'L4-SIG') in bs[k]) and \
                    k not in smv:
                f.append('new stack over a buried via: %s' % G.desc('v', v))
            if G.edge_gap(N, 'v', v) < 0.40 - 1e-4:
                f.append('new via near the edge (%.3f): %s' % (G.edge_gap(N, 'v', v), G.desc('v', v)))
            if KO_LAYER in v['span']:
                f += ['X3 area %d %s' % (i, G.desc('v', v)) for i, a in enumerate(KO) if G.obj_box('v', v, a) <= 1e-6]
            if small_laser(v) and k not in smv and fits_big(N, v, near, fneed):   # F14 (R4: at the clearance new copper must keep,
                f.append('0.25/0.10 laser where a 0.30/0.15 fits: %s' % G.desc('v', v))  # field_need; a stack moved whole is no new laser)
        if vchanged:
            for lay, _ in PL.PLANES:
                f += ['pour of %s cut off: %.4f mm2 at (%.2f, %.2f)' % (lay, a, x, y) for a, x, y in PL.cut_off(A0[lay], A1[lay]) if a > 0.02]
    f = F['through'] = []            # F13: no-plug plan, >= 0.10 with no tolerance (1e-9 for float noise only)
    for v in newv:
        if v['span'][0] == G.STACK[0] and v['span'][-1] == G.STACK[-1]:
            f += ['%s within 0.10 of SMD pad %s-%s (%.6f)' % (G.desc('v', v), p['ref'], p['pad'], C.pad_point(p, v['x'], v['y']) - v['size'] / 2)
                  for p in N['pads'] if p['drill'] <= 0 and C.pad_point(p, v['x'], v['y']) < v['size'] / 2 + 0.10 - 1e-9]
    return F, P


def void_runs(M, A, tracks):
    """F17: longest runs over a void of the reference plane (L2-GND under Top / L3, L5-VCC3V3 under L4 / Bottom), measured along
    CHAINS of joined pieces of one net on one layer, so a run cut into short pieces counts whole.  The void test is lib/planes.py's
    voids(): an empty plane cell, not within the net's own through-pad / via antipad.  -> [(mm, end point, [tracks of the run])]"""
    import planes as PL
    if not tracks:
        return []
    net, layer = tracks[0]['net'], tracks[0]['layer']
    lay = 'L2-GND' if layer in ('Top Layer', 'L3-SIG') else 'L5-VCC3V3'
    lab = A[lay]['raw']['lab']
    own = [(p['x'], p['y'], p['w'] / 2 + 0.30) for p in M['pads'] if p['drill'] and p['net'] == net] + \
        [(v['x'], v['y'], v['size'] / 2 + 0.22) for v in M['vias'] if v['net'] == net]

    def void(x, y):
        i, j = min(int(round(x / PL.CELL)), lab.shape[1] - 1), min(int(round(y / PL.CELL)), lab.shape[0] - 1)
        return not lab[j, i] and not any(math.hypot(x - a, y - b) < r for a, b, r in own)
    nd = lambda x, y: (round(x, 3), round(y, 3))
    at = collections.defaultdict(list)
    for i, t in enumerate(tracks):
        at[nd(t['x1'], t['y1'])].append(i)
        at[nd(t['x2'], t['y2'])].append(i)
    seen, chains = set(), []
    for i0 in range(len(tracks)):
        if i0 in seen:
            continue
        seen.add(i0)
        ch = [(i0, False)]
        for front in (True, False):                          # grow from the far end, then from the near end
            while True:
                i, rev = ch[-1] if front else ch[0]
                t = tracks[i]
                end = (nd(t['x1'], t['y1']) if rev else nd(t['x2'], t['y2'])) if front else (nd(t['x2'], t['y2']) if rev else nd(t['x1'], t['y1']))
                nxt = [j for j in at[end] if j != i]
                if len(at[end]) != 2 or len(nxt) != 1 or nxt[0] in seen:
                    break
                j = nxt[0]
                seen.add(j)
                u = tracks[j]
                if front:
                    ch.append((j, nd(u['x2'], u['y2']) == end))
                else:
                    ch.insert(0, (j, nd(u['x1'], u['y1']) == end))
        chains.append(ch)
    out = []
    for ch in chains:
        run, best, cur = 0.0, None, []
        for i, rev in ch:
            t = tracks[i]
            x0, y0, x1, y1 = (t['x2'], t['y2'], t['x1'], t['y1']) if rev else (t['x1'], t['y1'], t['x2'], t['y2'])
            L = G.tlen(t)
            n = max(1, int(L / PL.CELL))
            for q in range(1, n + 1):
                x, y = x0 + (x1 - x0) * q / n, y0 + (y1 - y0) * q / n
                if void(x, y):
                    run += L / n
                    if not cur or cur[-1] is not t:
                        cur.append(t)
                    if best is None or run > best[0]:
                        best = (run, (round(x, 2), round(y, 2)), list(cur))
                else:
                    run, cur = 0.0, []
        if best:
            out.append(best)
    return out


def prepare(B, path_or_model):
    """the result as Altium will hold it -> (N, problems)"""
    Rz = json.load(open(path_or_model)) if isinstance(path_or_model, str) else path_or_model
    tr, vi, prob = emitted(B, Rz)
    return {'tracks': tr, 'vias': vi, 'pads': B['pads'], 'planes': B['planes'], 'board': B['board']}, prob


def main():
    a = sys.argv[1:]

    def opt(n, d):
        if n in a:
            i = a.index(n)
            v = a[i + 1]
            del a[i:i + 2]
            return v
        return d
    base, layers = opt('--base', HERE + '/model_base.json'), opt('--layers', ','.join(ROUTE)).split(',')
    dst, lst = opt('--json', None), int(opt('--list', '6'))
    flags = {x for x in a if x.startswith('--')}
    res = [x for x in a if not x.startswith('--')][0]
    B = load(base)
    N, prob = prepare(B, res)
    pb = HERE + '/power_base.json'                           # power.py's cache of the default base
    cache = json.load(open(pb)) if os.path.abspath(base) == os.path.abspath(HERE + '/model_base.json') and os.path.exists(pb) else None
    F, P = judge(B, N, layers, '--vias' in flags, '--no-dead' not in flags, prob, '--no-power' not in flags, cache)
    ok = not any(F.values())
    print('VERDICT', 'PASS' if ok else 'FAIL')
    for k, f in F.items():
        print('  %-9s %s' % (k, 'PASS' if not f else 'FAIL %d' % len(f)))
        for x in f[:lst]:
            print('            ', x)
    print('pairs', json.dumps(P))
    for nm in AIN:                   # R3: printed, not gated
        i0, i1, s0, s1 = P[nm]['info']['base'], P[nm]['info']['new'], P[nm]['base']['skew'], P[nm]['new']['skew']
        print('ain %s (not gated): coupled %.3f -> %.3f, mean gap %s -> %s mm over %.0f %% -> %.0f %% of the P leg (N leg within 0.6 mm on '
              'its layer); skew %.3f -> %.3f (limit %.3f)' % (nm, i0['coupled'], i1['coupled'], i0['gap_mean'], i1['gap_mean'],
                                                             100 * i0['within_0.6'], 100 * i1['within_0.6'], s0, s1, s0 + AIN_SKEW))
    small = lambda M: sum(1 for v in M['vias'] if small_laser(v))
    print('lasers 0.25/0.10: base %d, result %d (new vias: 0.30/0.15 unless 0.30 does not fit; gated with --vias)' % (small(B), small(N)))
    S = {}
    if '--no-style' not in flags:
        cols = ['tracks', 'off45', 'off45_mm', 'micro', 'acute', 'square', 'jog', 'tee', 'overlap', 'bends', 'detour_mm', 'tight_mm', 'length_mm', 'score']
        print('%-13s' % 'layer' + ''.join('%10s' % c for c in cols))
        tot = collections.Counter()
        for L in layers:
            for nm, M in (('base', B), ('new', N)):
                n, o = style(M, L)
                S[L + '/' + nm] = {c: round(float(n[c]), 2) for c in cols}
                if nm == 'new':
                    S[L + '/list'] = {k: v for k, v in o.items()}
                print('%-13s' % (L[:8] + ' ' + nm) + ''.join('%10.1f' % n[c] if isinstance(n[c], float) else '%10d' % n[c] for c in cols))
                for c in cols:
                    tot[(nm, c)] += n[c]
        for nm in ('base', 'new'):
            print('%-13s' % ('TOTAL ' + nm) + ''.join('%10.1f' % tot[(nm, c)] for c in cols))
    if dst:
        json.dump({'verdict': 'PASS' if ok else 'FAIL', 'gates': F, 'pairs': P, 'style': S}, open(dst, 'w'))
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
