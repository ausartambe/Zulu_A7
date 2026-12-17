"""rc_edge.py <plan> <model> <edge> -- route_check5 with another board-edge limit for the ADDED copper"""
import os
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import route_check5 as RC  # noqa: E402
edge = float(sys.argv.pop(3))
RC.R.EDGE = edge
sys.argv[0] = 'route_check5.py'
sys.exit(RC.main())
