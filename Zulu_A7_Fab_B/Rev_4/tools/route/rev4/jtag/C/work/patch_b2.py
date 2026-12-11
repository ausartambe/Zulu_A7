s = open('build.py').read()
a = s.index("for f in sys.argv[2:]:")
new = '''# ---------------------------------------------------------------- dead east-end spurs to the old JP3-1 / JP3-2 holes
TOP = 'Top Layer'
rt('TCK', TOP, (60.228, 19.378), (61.76, 20.91))
rt('TCK', TOP, (61.76, 20.91), (61.76, 21.68))
rt('TMS', TOP, (60.15, 18.578), (62.0, 19.5))
rt('TMS', TOP, (62.0, 19.5), (64.3, 21.68))

'''
s = s[:a] + new + s[a:]
open('build.py', 'w', newline='').write(s)
