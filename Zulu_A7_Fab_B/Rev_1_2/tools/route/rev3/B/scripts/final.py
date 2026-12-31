"""final.py: work/plan_routed.json (moves [], applies to prep/base_new.json) -> B/final_plan.json (same copper + the
prep part moves for emit_copper, relative to prep/base_cur.json with pads UNMOVED, rev2 final_emit.json / rev3 C
precedent) and prove: apply(base_cur, final) == apply(base_new, plan_routed) for copper, X1 / X4 / LD6 pads equal
base_new's, and the only pad differences left are the placement-script parts (R136, R84, R86, X2-10, X2-30)."""
import hashlib, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bgeo as G
sys.path.insert(0, G.TOOLS)
import compose_plan as CP  # noqa: E402

P = json.load(open(os.path.join(G.WORK, 'plan_routed.json')))
cur = json.load(open(os.path.join(G.PREP, 'base_cur.json')))
new = json.load(open(os.path.join(G.PREP, 'base_new.json')))
mvj = json.load(open(os.path.join(G.PREP, 'moves.json')))
md5 = lambda p: hashlib.md5(open(p, 'rb').read()).hexdigest()
moves = [{'ref': 'X1', 'x': 33.02, 'y': 21.2585, 'dx': 2.54, 'dy': 0.0},
         {'ref': 'X4', 'x': 33.39, 'y': 4.9, 'dx': 2.0, 'dy': 0.0},
         {'ref': 'LD6', 'x': 35.5, 'y': 20.0, 'dx': 0.3001, 'dy': -0.4}]
meta = {
    'strategy': 'B: hand-first. prep rip (prep/rip.json) + 19 more base tracks ripped and 6 kept pieces dropped for the '
                'hand routes (work/rip_B.json, scripts/hand.py + hand_south.py); hand copper: USB pair extension, USB5V0, '
                'X1 / X4 / U3-6 / C8-1 GND ties, FT-RXTX-LED, NetLD6_A / VCC3V3 (R136), VU, VBATT, D3 via, CHAN7, '
                'CHAN20, CHAN10, CHAN12, CHAN13, CHAN23, LED0_R, FPGA-TCK, TDI, CHAN19, CHAN25; router (router_a SDRAM '
                'rules, EDGE 0.40) only for GND (R86-1), LED2, N$BTN, UART_FT_RTS# (work/r4.json, 2 DFA hand tweaks in '
                'work/r4b.json); compose_rev3.py prune (work/plan_routed.json)',
    'base_moved_board': 'zulu_a7_fab_b.PcbDoc md5 e7c1957dae58028baa9ffde699cb468b; prep/base_cur.json md5 %s' % md5(
        os.path.join(G.PREP, 'base_cur.json')),
    'apply_to': 'tools/route/rev3/prep/base_cur.json (pads UNMOVED) with compose_plan.apply; the PcbDoc as released '
                '(md5 e7c1957d) after the placement step below',
    'relative_to': 'prep/base_cur.json',
    'twin': 'work/plan_routed.json = the same copper with moves [] for prep/base_new.json (md5 %s, all pads moved); '
            'every gate ran on that twin (gates/check.json)' % md5(os.path.join(G.PREP, 'base_new.json')),
    'role': 'emit input (rev2 final_emit.json): python tools/emit_copper.py tools/route/rev3/B/final_plan.json <Name>',
    'moves': 'X1 dx +2.54, X4 dx +2.00, LD6 dx +0.3001 dy -0.4 (rotation 180 unchanged): pure translations, emitted '
             'by emit_copper (it checks each part at its old origin first)',
    'placement_before_emit': {
        'note': 'emit_copper cannot rotate parts or move single pads: a placement script (FabB_SyncPlace.pas pattern '
                'for the parts, FabB_Rev2Pads2.pas reversed for the X2 pads) must do these BEFORE the emit; Bottom '
                'rotation sense is mirrored, check the pad nets land as listed (R86-1 GND at (31.75, 23.60), R86-2 '
                'N$BTN at (31.75, 22.30), R84-1 LED2 at (32.80, 20.15), R84-2 N$LD2A at (31.50, 20.15), R136-1 '
                'VCC3V3 at (35.30, 19.10), R136-2 NetLD6_A at (35.90, 19.10))',
        'x2_pads': [{'ref': 'X2', 'pad': '10', 'net': 'CHAN7', 'from': [36.83, 24.13], 'to': [26.67, 24.13],
                     'dx': -10.16, 'dy': 0.0},
                    {'ref': 'X2', 'pad': '30', 'net': 'CHAN20', 'from': [36.83, 1.27], 'to': [26.67, 1.27],
                     'dx': -10.16, 'dy': 0.0}]},
}
meta['placement_before_emit']['rotate'] = {
    'R136': {'from': [36.0, 19.05], 'rot_from': 90.0, 'to': [35.6, 19.1], 'rot_to': 0.0, 'layer': 'TOP'},
    'R84': {'from': [30.85, 20.8499], 'rot_from': 0.0, 'to': [32.15, 20.15], 'rot_to': 180.0, 'layer': 'BOTTOM'},
    'R86': {'from': [30.85, 22.0498], 'rot_from': 0.0, 'to': [31.75, 22.95], 'rot_to': 270.0, 'layer': 'BOTTOM'}}
F = {'moves': moves, 'remove': P['remove'], 'remove_vias': P['remove_vias'], 'tracks': P['tracks'], 'vias': P['vias'],
     '_meta': meta}
out = os.path.join(G.B, 'final_plan.json')
json.dump(F, open(out, 'w', newline='\n'), indent=1)

# ---- proofs
A = CP.apply(cur, F)
Bm = CP.apply(new, dict(P, moves=[]))
ck = lambda M: sorted(CP.tkey(t) for t in M['tracks'])
cv = lambda M: sorted(CP.vkey(v) for v in M['vias'])
print('copper identical (final on base_cur vs plan_routed on base_new):', ck(A) == ck(Bm) and cv(A) == cv(Bm))
pk = lambda p: (p['ref'], p['pad'])
na = {pk(p): (round(p['x'], 4), round(p['y'], 4)) for p in A['pads']}
nb = {pk(p): (round(p['x'], 4), round(p['y'], 4)) for p in new['pads']}
diff = sorted({k[0] + ('-' + k[1] if k[0] == 'X2' else '') for k in na if abs(na[k][0] - nb[k][0]) > 2e-4 or abs(na[k][1] - nb[k][1]) > 2e-4})
print('pads differing from base_new after apply(base_cur, final):', diff)
print('X1/X4/LD6 pads equal base_new:', all(na[k] == nb[k] or (abs(na[k][0] - nb[k][0]) < 2e-4 and abs(na[k][1] - nb[k][1]) < 2e-4)
                                           for k in na if k[0] in ('X1', 'X4', 'LD6')))
print('final_plan.json md5', md5(out), 'moves', len(moves), 'remove', len(F['remove']), 'remove_vias',
      len(F['remove_vias']), 'tracks', len(F['tracks']), 'vias', len(F['vias']))
