"""Component-side service legend and mirrored solder-side pin schedule."""
from boardlib import *
b=p.LoadBoard(pcb)
F={f.GetReference():f for f in b.GetFootprints()}
# Limit screen ink to the laminate at overhanging jacks. Leave all mechanical and land data intact.
for r in ['J302','J304','J207']:
 f=F[r]
 for t in list(f.GraphicalItems()):
  if t.GetLayer()!=p.F_SilkS or t.GetClass()!='PCB_SHAPE':continue
  x,y=xy(t.GetStart());u,v=xy(t.GetEnd())
  if max(x,u)<.35 or max(y,v)<.35:f.Delete(t);continue
  if min(x,y,u,v)<.35:
   t.SetStart(vec(max(.35,x),max(.35,y)));t.SetEnd(vec(max(.35,u),max(.35,v)))
def bbox(f):
 t=f.GetBoundingBox(False,False)
 return tuple(x/1e6 for x in (t.GetLeft(),t.GetTop(),t.GetRight(),t.GetBottom()))
blocked=[bbox(f) for f in F.values()]
rear=[]
for f in F.values():
 for q in f.Pads():
  if q.IsOnLayer(p.B_Mask):
   t=q.GetBoundingBox()
   rear.append(tuple(x/1e6 for x in (t.GetLeft(),t.GetTop(),t.GetRight(),t.GetBottom())))
bank=[];skips=[]
def label(text,x,y,h=.85,a=0,rng=0,ref='',back=False,force=False):
 t=p.PCB_TEXT(b);t.SetLayer(p.B_SilkS if back else p.F_SilkS)
 t.SetText(text);t.SetTextSize(vec(h*.84,max(1.0,h)));t.SetTextThickness(mm(max(.16,h*.155)))
 t.SetTextAngleDegrees(a);t.SetMirrored(back)
 box=t.GetBoundingBox();w=box.GetWidth()/2e6+.151;d=box.GetHeight()/2e6+.151
 obs=rear if back else blocked
 near=[z for z in obs if x-w-rng<z[2] and x+w+rng>z[0] and y-d-rng<z[3] and y+d+rng>z[1]]
 pts=[(0,0)]
 for k in range(1,int(rng*4)+1):
  pts.extend([(v*.25,j*.25) for v,j in [(0,k),(0,-k),(-k,0),(k,0)]])
  for i in range(1,k):
   for c in [-1,1]:
    for e in [-1,1]:pts.append((c*i*.25,e*(k-i)*.25))
 for i,j in pts:
  m,n=x+i,y+j
  if not force and (min(m-w,n-d,W-m-w,H-n-d)<.25 or any(m+w>l and m-w<u and n+d>v and n-d<s for l,v,u,s in near)):continue
  t.SetPosition(vec(m,n));b.Add(t);bank.append((text,m,n,a,ref,back))
  obs.append((m-w,n-d,m+w,n+d));return True
 return False
def tag(r,s,h=.83,fallback=True):
 l,y,u,v=bbox(F[r]);x=(l+u)/2;m=(y+v)/2
 for a,c,d in [(0,x,v+1.05),(0,x,y-1.05),(90,l-1,m),(90,u+1,m)]:
  if label(s,c,d,h,a,1.5,r):return
 if fallback or r in ("U509","U502","U503"):
  if label(s,x,m,h,0,9,r):return
  if label(s,x,m,h,90,9,r):return
 skips.append((r,s))
label('SCFE27',250,12,3.1)
label('MOTHERBOARD   /   REV A',250,16.4,1.05)
label('ENGINEERING SAMPLE',250,19.3,.95)
label('J301   /   VEHICLE   24 + 40',37,146.5,1.15,0,4)
assert label('J303   /   GLV + COOLING',261.5,142,1,90,1)
label('J302   /   SERVICE',8,139,1.0,0,3)
label('J304   /   LEM',86,14,.95,0,4)
label('J102   RESET',232,4,.95,0,4)
label('J207   USB',6,94,1.0,0,3)
label('J206   SWD',2.3,71,.9,90,1)
label('01  GND',10.5,74.6,.82,0,2)
for i,s in enumerate('BRK1 BRK2 XCVR DASH DAQ ACC ROLL INV'.split()):
 assert label(s,227.35+5.35*i,48.55,.8,0,.5)
for i,s in enumerate('FEED RELAY HVIL ROLL FRT ACC'.split()):
 assert label(s,227.35+5.35*i,74.2,.80,0,1)
label('FUSED OUTPUTS',246,36,.95)
label('SHUTDOWN LOOP',241,54.35,.92)
for i,(ref,text) in enumerate([('409','2A SDC'),('407','3A ROLL'),('406','3A ACC'),('404','5A DASH')]):
 label('F'+ref+'  '+text,180,126.9+11*i,.98,0,1)
for i,s in zip([410,411,412,400,430],['2A','4A','3A','15A','10A']):tag('F'+str(i),'F'+str(i)+'  '+s,.98)
for i,s in [(106,'BSPD'),(105,'IMD'),(104,'BMS'),(107,'PRE')]:
 if i==105:label("K105 IMD",191.32,29.54,.8,90,0,"K105",False,True)
 elif i==104:label('K104 BMS',192,40.75,.80,90,1)
 else:tag('K'+str(i),'K'+str(i)+' '+s,.85)
for r,s in [('S201','NRST'),('S202','BOOT'),('JP501','CAN1 TERM'),('JP502','CAN2 TERM'),('F201','F201 3A'),('F1','F1 250mA'),('D6','BSPD FLT'),('BAT201','RTC   + UP'),('C428','C428'),('D402','12V'),('R412','DNP')]:
 tag(r,s)
for i in (1,2,3,4,5,6,7,8,9,101,102,103,104,105,106,107,108,109):
 r='TP'+str(i);tag(r,r,.8)
for r,s in zip('D508 D530 D532 D751 D753 D754 D755 D761 D762 D763'.split(),'3V3 CAN RUN 5V P1 P2 USB IMD BMS PRE'.split()):
 tag(r,s,.8,False)
for r in ('F401','F402','F403','F405','F408','U509','U502','U503','U201','U202','U226','U227','U402','U403','R401','Q401','U9','U10','U101','U105'):
 tag(r,r,.8,False)
for name,x,y in [('CONTROLLER',39,33),('BSPD',118,3),('SHUTDOWN',176,4.5),('ROLL HOOP',137,125),('CAN 2',66,113),('CAN 1',97,116),('POWER',254,103)]:
 label(name,x,y,1.25,0,3)
# Pin identification, read from underneath.
for q in F['J301'].Pads():
 if q.GetNumber():
  x,y=xy(q.GetPosition());label(q.GetNumber(),x+2.2,y,.80,0,.4,'J301',True)
for r in ['J302','J304','J102','J206','J303']:
 for q in F[r].Pads():
  if not q.GetNumber():continue
  x,y=xy(q.GetPosition())
  if r=='J303':continue
  else:label(q.GetNumber(),x+1.5,y,.8,0,2,r,True)
for s,x,y,h in [('J301   VEHICLE   /   PCB NUMBERS',94,146,.95),('J303    1 MAIN+   2 GND   3 FAN+',227,142,.94),('4 GND    5 PUMP IN    6 PUMP OUT',227,145,.9),('PUMP REQUIRES SOURCE FUSE',227,139,1.03),('SCFE27   /   MOTHERBOARD',139,80,2.6),('REV A     ENGINEERING SAMPLE',139,85,1.25),('H1 - H4    BONDED TO GND',139,89,1.0)]:
 label(s,x,y,h,0,4,'',True)
for r in ['J304','J302','J206','J102','J207']:
 x,y=xy(F[r].GetPosition());label(r,x+7,y,.95,0,7,r,True)
for r in ['H1','H2','H3','H4']:tag(r,r+' GND',.8)
# Supply socket, in the order seen from the component side.
for x,rail in [(16,'V7'),(18.54,'5V'),(21.08,'3V3'),(23.62,'G')]:
 assert label(rail,x,2.55,.80,0,0,'J208')
assert label('J208   TEST ONLY',19.81,8.55,.83,0,0,'J208')
tag('R282','R282',.8)
tag('R285','R285',.8)
print('legend',len(bank),'no free space:',skips)
(L/'legend.json').write_text(json.dumps(bank,indent=1))
save(b)
