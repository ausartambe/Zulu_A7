import json, math, collections, heapq, sys
STACK=['Top Layer','L2-GND','L3-SIG','L4-SIG','L5-VCC3V3','Bottom Layer']
# dielectric thickness between adjacent layers (approx, mm) for via barrel length
TH=[0.1016,0.071,1.065,0.071,0.1016]
def graph(M,net):
    T=[t for t in M['tracks'] if t['net']==net]; V=[v for v in M['vias'] if v['net']==net]; P=[p for p in M['pads'] if p['net']==net]
    nodes={}; adj=collections.defaultdict(list)
    def nid(x,y,l): 
        k=(round(x,3),round(y,3),l); nodes.setdefault(k,len(nodes)); return k
    def add(a,b,w): adj[a].append((b,w)); adj[b].append((a,w))
    pts=collections.defaultdict(list)
    for t in T:
        a=nid(t['x1'],t['y1'],t['layer']); b=nid(t['x2'],t['y2'],t['layer'])
        add(a,b,math.hypot(t['x2']-t['x1'],t['y2']-t['y1']))
    # vias: connect node on each layer of span at via centre; also snap any track endpoint within via radius
    allk=list(nodes.keys())
    for v in V:
        idx=[STACK.index(l) for l in v['span']]
        for i in range(min(idx),max(idx)):
            add(nid(v['x'],v['y'],STACK[i]),nid(v['x'],v['y'],STACK[i+1]),TH[i])
        for l in v['span']:
            c=nid(v['x'],v['y'],l)
            for k in allk:
                if k[2]==l and k!=c and math.hypot(k[0]-v['x'],k[1]-v['y'])<=v['size']/2+1e-4: add(c,k,math.hypot(k[0]-v['x'],k[1]-v['y']))
    allk=list(nodes.keys())
    for p in P:
        for l in p['layers']:
            c=nid(p['x'],p['y'],l)
            for k in allk:
                if k[2]==l and k!=c and abs(k[0]-p['x'])<=p['w']/2+1e-4 and abs(k[1]-p['y'])<=p['h']/2+1e-4: add(c,k,math.hypot(k[0]-p['x'],k[1]-p['y']))
    # track endpoint touching middle of another track (T junction)
    for t in T:
        for k in list(nodes.keys()):
            if k[2]!=t['layer']: continue
            x1,y1,x2,y2=t['x1'],t['y1'],t['x2'],t['y2']; L=math.hypot(x2-x1,y2-y1)
            if L<1e-6: continue
            u=((k[0]-x1)*(x2-x1)+(k[1]-y1)*(y2-y1))/L/L
            if 0<u<1:
                d=abs((k[0]-x1)*(y2-y1)-(k[1]-y1)*(x2-x1))/L
                if d<t['w']/2+0.04: 
                    a=nid(x1,y1,t['layer']); b=nid(x2,y2,t['layer']); add(k,a,u*L); add(k,b,(1-u)*L)
    return adj,P
def dist(adj,src):
    D={src:0}; h=[(0,src)]
    while h:
        d,u=heapq.heappop(h)
        if d>D[u]: continue
        for v,w in adj[u]:
            if d+w<D.get(v,1e9): D[v]=d+w; heapq.heappush(h,(d+w,v))
    return D
if __name__=='__main__':
    for f in sys.argv[2:]:
        M=json.load(open(f)); net=sys.argv[1]
        adj,P=graph(M,net)
        print('==',f,net,'pads',[(p['ref'],p['pad'],p['x'],p['y'],p['layers'][0][:3]) for p in P])
        print('  tracks %.2f mm, vias %d'%(sum(math.hypot(t['x2']-t['x1'],t['y2']-t['y1']) for t in M['tracks'] if t['net']==net), sum(1 for v in M['vias'] if v['net']==net)))
        keys=[(round(p['x'],3),round(p['y'],3),p['layers'][0]) for p in P]
        for i,a in enumerate(keys):
            D=dist(adj,a)
            print('  from %s-%s:'%(P[i]['ref'],P[i]['pad']),', '.join('%s-%s %.2f'%(P[j]['ref'],P[j]['pad'],D.get(b,float('nan'))) for j,b in enumerate(keys) if j!=i))
