"""delta_vs_live.py -- the same proof as ../final/delta_vs_live.py, for the plan and spec in THIS folder.
usage: delta_vs_live.py <copy of the live PcbDoc> <gate result_model.json> [addon]     writes [addon_]delta_vs_live.json here"""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.dirname(HERE), 'final', 'delta_vs_live.py')
exec(compile(open(SRC).read(), SRC, 'exec'), {'__name__': '__main__', '__file__': os.path.abspath(__file__)})
