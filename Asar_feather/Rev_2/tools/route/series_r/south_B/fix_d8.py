"""Hand octilinear D8 (Dn) joint: from the kept U1-side run's end (34.525, 8.80) along U3's row-1/row-2 channel
(y 8.63) to the G-H column channel (x 36.95), down it, south-west to the lane between R127 and R84, into R127-2.
Replaces the router's D8 tracks (gloss cannot rebuild them: the chain starts on a kept, non-new track).
    python fix_d8.py plan_in.json plan_out.json"""
import json, sys
P = json.load(open(sys.argv[1]))
pts = [(34.525, 8.8), (34.695, 8.63), (36.775, 8.63), (36.95, 8.455), (36.95, 8.0), (36.075, 7.125), (36.075, 6.4),
       (35.85, 6.175), (35.675, 6.175)]
P['tracks'] = [t for t in P['tracks'] if t['net'] != 'D8'] + [
    dict(net='D8', layer='Top Layer', w=0.0762, x1=a[0], y1=a[1], x2=b[0], y2=b[1]) for a, b in zip(pts, pts[1:])]
json.dump(P, open(sys.argv[2], 'w'), indent=0)
print('D8: %d segments' % (len(pts) - 1))
