"""extra.py -- judge: USB / SDRAM / total copper diff from the gate-free model, X5 / plug / module boxes, rip minimality, kept copper under bodies"""
import json,sys
B=json.load(open('base.json'))
for tag,sf,pf in (('A','A/spec.json','A/plan.json'),('B','B/spec.json','B/plan.json'),('C34','C/spec.json','C/plan.json'),('C910','C/spec_910.json','C/plan_910.json')):
    S,P=json.load(open(sf)),json.load(open(pf))
    rn={o['net'] for k in('remove','remove_vias','tracks','vias') for o in P[k]}
    sd=sorted(n for n in rn if n.startswith(('SDRAM','USB','FLASH','CHAN','XADC','TDI','TDO','TCK','TMS','FPGA-','CFG','CLK','PROG','DONE','SD-','UART')))
    print(tag,'nets touched outside Pmod/I2C:',sd,'| new layers',sorted({t['layer'] for t in P['tracks']}))
    d=S['j1_d'];mod=(15.24-10.16+ (d-2.54)+0,15.24+10.16+(d-2.54))
    mod=(12.70+d-10.16,12.70+d+10.16);plug=(3.80-2.5,3.80+2.5);rib=(3.80-3.5,3.80+3.5)
    print('   module y %.2f..%.2f  plug y %.2f..%.2f (ribbed %.2f..%.2f) overlap %.2f / %.2f; vertical: module >= 8.51, header top 2.95 -> %.2f'%(*mod,*plug,*rib,max(0,plug[1]-mod[0]),max(0,rib[1]-mod[0]),8.51-2.95))
    print('   X5 housing y 0.80..6.80 to J1 body %.2f; X2-21 housing edge x ~60.96 to X5 lands 62.63'%(5.08+d-6.80))
    h=[v for v in P['vias'] if 62.6<v['x']<67.7 and 5.08+d<v['y']<20.32+d]; print('   new vias under J1 body',[(v['net'],v['x'],v['y']) for v in h])
    h=[v for v in P['vias'] if 63.73<v['x']<67.98 and .8<v['y']<6.8]; print('   new vias under X5 body',[(v['net'],v['x'],v['y'],v['from'],v['to']) for v in h])
