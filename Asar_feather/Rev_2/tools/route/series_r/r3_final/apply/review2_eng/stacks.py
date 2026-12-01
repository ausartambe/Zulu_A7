import json, collections
def cls(v):
    s=(v['span'][0],v['span'][-1])
    return {('Top Layer','Bottom Layer'):'T',('L3-SIG','L4-SIG'):'B'}.get(s,'L')+'%s-%s'%(v['span'][0][:3],v['span'][-1][:3])
for f in ('../out/model_saved_6169774b.json','model_now.json'):
    M=json.load(open(f))
    c=collections.Counter(cls(v)+' %.2f/%.2f'%(v['size'],v['hole']) for v in M['vias'])
    sites=collections.defaultdict(list)
    for v in M['vias']: sites[(round(v['x'],3),round(v['y'],3))].append(cls(v))
    depth=collections.Counter(len(x) for x in sites.values())
    lasers=sum(1 for v in M['vias'] if cls(v)[0]=='L')
    print(f, 'vias',len(M['vias']),'lasers',lasers,'buried',sum(1 for v in M['vias'] if cls(v)[0]=='B'),'through',sum(1 for v in M['vias'] if cls(v)[0]=='T'))
    print('  stack depth histogram',sorted(depth.items()))
    deep=[(k,sorted(x)) for k,x in sites.items() if len(x)>=4]
    print('  4+ deep sites',len(deep))
