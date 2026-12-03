"""tools/route/led_port/dot_check.py on U4's pin-1 dot, before and after the move.  dot_check judges a dot against the
OTHER dots, lines, texts and openings; run on an existing dot it also meets its own entry in DOTS (-0.40) and its own
footprint outline (0.251), which a rigid move cannot change.  So U4's own DOTS entry and its own overlay lines
(picture_dump.json owner U4) are left out here, in both runs; every other part's silk, every printed text box, every
Top mask opening (U4's own pads included) and the edge are judged.  The bodies column is informational in dot_check
(U4's own body is listed).  Bodies from comps_base.json (COMPS).  Read-only.
    python dot_check_moved.py   (prints dot_check's line for the new U4 dot; base control: the old dot on model_base)"""
import json as _json
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(TOOLS, 'route', 'led_port'))
import dot_check  # noqa: E402

DX = -0.55
PCB = os.path.normpath(os.path.join(TOOLS, '..', 'Asar_feather.PrjPcb', 'asar_feather.PcbDoc'))


class Shim(object):
    """json stand-in for dot_check: drops U4-owned overlay lines from picture_dump.json (the other parts' lines stay)"""
    def load(self, f):
        d = _json.load(f)
        if isinstance(d, dict) and 'silk' in d:
            d['silk'] = [s for s in d['silk'] if s['owner'] != 'U4']     # own outline: unchanged relative to the dot
        return d

    def __getattr__(self, k):
        return getattr(_json, k)


os.environ['COMPS'] = os.path.join(HERE, 'comps_base.json')
ox, oy = dot_check.DOTS.pop('U4')
print('base control (old dot, model_base):')
dot_check.json = Shim()
sys.argv = ['dot_check', os.path.join(HERE, '..', 'model_base.json'), PCB, str(ox), str(oy)]
dot_check.main()
print('after (U4 dot moved %.2f in x with U4, model_placed):' % DX)
dot_check.json = Shim()
sys.argv = ['dot_check', os.path.join(HERE, 'model_placed.json'), PCB, str(round(ox + DX, 4)), str(oy)]
dot_check.main()
