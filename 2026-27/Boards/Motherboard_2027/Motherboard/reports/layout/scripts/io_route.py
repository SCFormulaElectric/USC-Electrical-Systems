from boardlib import *
b=p.LoadBoard(pcb)
if sys.argv[1]=='export':
 c=b.GetConnectivity()
 ids={}; netnames={}; comps=collections.defaultdict(set)
 out=open(L/'input.dat','w')
 print(W,H,file=out)
 def data(t,k,l,x,y,a,d,r,ref,nh=0):
  name=t.GetNetname(); n=t.GetNetCode() if name else -1
  if n>0:netnames[n]=name
  if uid(t) not in ids and n>0:
   group=len(ids)+1
   for q in c.GetConnectedItems(t):
    if q.GetClass()!='ZONE' and q.GetNetCode()==n:ids[uid(q)]=group
  g=ids.get(uid(t),-1)
  if k==1 and n>0:comps[name].add(g)
  print(k,n,g,l,x,y,a,d,r,ref,nh,file=out)
 for f in b.GetFootprints():
  for q in f.Pads():
   if not (q.IsOnLayer(0) or q.IsOnLayer(2)):continue
   x,y=xy(q.GetPosition()); dw,dh=xy(q.GetDrillSize()); w,h=xy(q.GetSize())
   if round(q.GetOrientationDegrees()/90)%2:w,h=h,w
   if q.GetShape()==6:w,h=(1.5,1.0) if round(q.GetOrientationDegrees()/90)%2 else (1.0,1.5)
   r=min(w,h)/2 if q.GetShape() in (0,2) else (q.GetRoundRectCornerRadius()/1e6 if q.GetShape()==4 else 0)
   data(q,1,(1 if q.IsOnLayer(0) else 0)+(2 if q.IsOnLayer(2) else 0),x,y,w,h,r,f.GetReference()+'.'+(q.GetNumber() or 'hole'),max(dw,dh))
 for t in b.GetTracks():
  if t.GetClass()=='PCB_VIA':data(t,2,7,*xy(t.GetPosition()),0,0,t.GetWidth(0)/2e6,'via',t.GetDrillValue()/1e6)
  else:data(t,3,{0:1,2:2,6:4,4:8}[t.GetLayer()],*xy(t.GetStart()),*xy(t.GetEnd()),t.GetWidth()/2e6,'track')
 print(0,file=out)
 # Plane connections use one short local via per floating cluster. Lower-current branches drop from their trunks.
 for n,t in netnames.items():
  plane=int(t in ('GND','/LV_12V') and 'repair' not in sys.argv)
  rank=60; rankw=0
  if t=='GND':rank,rankw=7,1
  if t=='/+3.3V' and 'repair' not in sys.argv:plane=2
  if t=='/LV_12V':rank,rankw=4,3
  if t in ['/CAN1_H','/CAN1_L','/CAN2_H','/CAN2_L','/USB_DP','/USB_DM'] or 'OSC' in t or 'X201' in t:rank=1
  if t in ['/Motec_12V','/Accum_12V','/Roll_12V','/DAQ_12V','/INV_12V'] or t.startswith('/SDC_') or t in ('Net-(K104-Pad4)','Net-(K105-Pad4)','Net-(K106-Pad4)'):rank,rankw=3,4
  if 'Electronic Fuses/' in t and t.endswith('_IN'):rank,rankw=3,4
  if t in ('/FAN_12V','/Power Managment/FAN_FUSED','/Power Managment/ANODE_12V','/Power Managment/SHUNT_HI','/PUMP_12V_FUSED','/LV_IN'):rank,rankw=2,4
  if t in ('/VCU/V7','/VCU/VIN_PROT','/VCU/+5V','/+3.3V','VP','5V','/USB_VBUS','/Transciever_12v','/Relay/COIL_BUS','/Speaker_Out','/RML_Signal','/TSSI_GREEN','/TSSI_RED'):rank,rankw=12,2
  if 'ADC' in t or 'LEM' in t or 'IMU' in t or 'VDDA' in t or t in ('5V_REF','BRAKE_RAW','I_SENSE','B_SENSE','/SWCLK','/SWDIO'):rank=18
  if 'SW)' in t or 'BOOT)' in t or 'Net-(L5' in t:rank,rankw=2,2
  print(n,rank,rankw,plane,t.replace(' ','~'),file=out)
 (L/'nets.json').write_text(json.dumps(netnames))
 print('Connectivity groups',sum(len(v)-1 for v in comps.values()),'open',sum(len(v)>1 for v in comps.values()),'nets')
else:
 names=json.load(open(L/'nets.json')); ledger={}
 for row in open(L/'routed.dat'):
  n,l,x,y,u,v,w=row.split(); net=names[n]; x,y,u,v,w=map(float,(x,y,u,v,w))
  t=via(b,net,x,y,w) if l=='via' else track(b,net,l,x,y,u,v,w)
  ledger[uid(t)]=[net,l,math.hypot(x-u,y-v),w]
 print(len(ledger),'new primitives')
 (L/(sys.argv[1]+'-copper.json')).write_text(json.dumps(ledger))
 save(b)
