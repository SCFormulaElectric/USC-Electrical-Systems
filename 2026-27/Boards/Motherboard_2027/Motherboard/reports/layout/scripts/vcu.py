"""SCFE27 VCU local geometry and DDAQ circuit audit. Run with the KiCad 10 Python from the Motherboard directory."""
import pcbnew as k
from pathlib import Path
from collections import defaultdict,Counter
import math,json,sys
L=Path('reports/layout')
s=k.LoadBoard('../../DDAQ/DDAQ/DDAQ.kicad_pcb')
b=k.LoadBoard(str(L/'checkpoints/import.kicad_pcb'))
S={f.GetReference():f for f in s.GetFootprints()}
B={f.GetReference():f for f in b.GetFootprints()}
groups={};blocks=[];targets={};poses={};mappings=[]
def rnd(v):return round(v,6)
def pt(p):return tuple(rnd(q) for q in k.ToMM(p))
def vec(xy):return k.VECTOR2I(*(round(v*1e6) for v in xy))
def pad(r,n):return B[r].FindPadByNumber(str(n))
def pin(r,n):return pt(pad(r,n).GetPosition())
def net(r,n):return pad(r,n).GetNetname()
def uid(o):return str(o.m_Uuid.AsString())
def group(name):
 global g
 g=groups[name]={'name':name,'placements':{},'tracks':[],'vias':[]}
def place(r,x,y,a=0):
 assert r not in targets,r
 x,y,a=rnd(x),rnd(y),(a+180)%360-180
 targets[r]=g['name']; poses[r]=g['placements'][r]=[x,y,a]
 B[r].SetOrientationDegrees(a);B[r].SetPosition(vec((x,y)))
def block(anchor,x,y,a=0):
 global h
 ax,ay=pt(S[anchor].GetPosition());co=round(math.cos(math.radians(a)));sn=round(math.sin(math.radians(a)))
 def tf(p):
  u,v=p[0]-ax,p[1]-ay
  return rnd(x+co*u+sn*v),rnd(y+co*v-sn*u)
 h={'group':g,'anchor':anchor,'a':a,'origin':[x,y],'tf':tf,'r':{},'used':{},'mapping':{},'netmap':{}}
 blocks.append(h)
def use(d,r,dx=0,dy=0,da=0,note=None):
 assert S[d].GetLayerName()=='F.Cu'
 x,y=h['tf'](pt(S[d].GetPosition()))
 place(r,x+dx,y+dy,S[d].GetOrientationDegrees()+h['a']+da)
 h['r'][d]=r;h['used'][r]=d
 h['mapping'][d]=note or 'Same anchored pin function and local circuit'
def several(spec):
 for pair in spec.split():use(*pair.split('='))
group('vcu')
block('USBC1',4.30,49.75,90)
several('USBC1=J207 U22=U223 U1=U201 X1=X201 C1=C501 C8=C508 C12=C512 C13=C513')
use('J5','J206',-6.9775,-1.5,-90,'Moved to left wall, SWD pins verified individually')
use("C7","C507",-.7,3.6)
use('C4','C504',-.45,0)
use('C85','C260',-1.1,2.2)
use('C86','C261',.25,1.65)
use('C6','C506',.55,-.6)
use('C9','C509',-.2,-2.65)
use('C5','C585',0,0,0,'VDDA pin 36 isolated by FB501, donor supply connection cut')
use('C2','C586',-.55,0,0,'VREF pin 37 isolated by FB501, donor supply connection cut')
use('C87','C502',-4.3,-1.6,90,'100 nF reassigned from analog supply cluster to VDD49')
use('R81','R581',0,.7)
use('R12','R512',.35,0)
use('R13','R513',.3,-.6)
use('C166','C666',0,-.3)
use('R139','R639',3,-5.4)
use('R140','R640',9.8,-3.2)
for r,x,y,a in [
 ('C505',50.9,21.9,90),('C209',48.9,35.65,-90),('BAT201',71.4,58.3,180),
 ('C612',39.25,17.25,90),('C615',37.1,17.25,90),('FB501',34.62,17.14,0),
 ('S201',54,38.5,0),('S202',47,46.2,0),
 ('U202',33.5,46,0),('R220',37,46,90),('C221',32.2,48.85,180),('C222',36.15,49.1,0),
 ('R688',54.8,22.6,180),('R689',54.8,24.65,0),('C684',56.2,26.8,0)]:
 place(r,x,y,a)
place("C262",26.12,30.4,180)
# The MCU analog fingers are numbered clockwise from the east side.
# Put individual attenuators and clamps with their high-impedance ends toward U201.
for j,i in enumerate([8,9,7,1,3,6,0,2,5,4]):
 x=24+4.45*j
 if i<8:
  place('R'+str(565+i),x-1.03,6.4,-90)
  place('R'+str(573+i),x+1.03,6.4,90)
 else:
  place('R'+str(583+3*(i-8)),x-.98,6.4,-90)
  place('R'+str(582+2*(i-8)),x-1+(i-8)*.55,2.6,0)
 place('D'+str((511 if i<8 else 513)+i),x,10,90)
 place('C'+str(573+i),x,13.55,180)
# Relay input dividers in fault order. Keep clamps and FET gates together.
for i in range(4):
 y=24.3+5.35*i
 for r,x,o,a in [('R'+str(250+i),83.5,0,180),('R'+str([260,261,254,255][i]),79.3,0,180),
                 ('C'+str(250+i),75,-1.15,180),('R'+str(256+i),75,1.15,180),
                 ('D'+str(250+i),71.6,0,-90),('Q'+str(250+i),67.6,0,180),('R'+str(262+i),63.3,0,0)]:
  place(r,x,y+o,a)
for i,(d,r) in enumerate([(508,561),(530,630),(532,632),(751,751),(753,753),(754,754),(755,755),(761,761),(762,762),(763,763)]):
 # Two columns separate low-level status from the three fault lamps.
 x,y=[3.5,13.3][i//5],3.4+4.55*(i%5)
 place('D'+str(d),x,y,0 if d not in (761,508) else 180)
 place('R'+str(r),x+4.2,y,180 if d!=508 else 0)
 if i>=7:
  place('Q'+str(750+i-7),69.2+6.3*(i-7),12.6,-90)
  place('R'+str(764+i-7),69.2+6.3*(i-7),16.55,90)
for ix in range(2):
 group('U50'+str(2+ix))
 block('U2',8,10)
 if ix==0:
  several('U2=U502 ')
  use("R34","R534",0,-.65)
  use('C10','C610',-.35,-.43)
  use('R60','R560',-.75,-1.65)
  use('R59','R559',-.75,-.65)
  place('C611',3.25,11.82,-90)
  place('C668',28.2,7.65,0)
 else:
  several('U2=U503 ')
  use('R34','R686',0,-.65,note='Same upper divider function, 31.2k feedback sets logic supply')
  use('C10','C681',-.35,-.43)
  place('D542',4,6.4,180)
  place('D543',4,8.9,180)
 use("R21",["R521","R687"][ix],0,-.5)
 use("U6",["L502","L503"][ix],.85,0)
 use('C3',['C503','C680'][ix],.42,.21)
 for j in range(2):place('C'+str([266,682][ix]+j),28.1,11.35+3.6*j,0)
group('U509')
block('U9',12.5,25.8)
several('U9=U509 L7=L507 C95=C595 C96=C596 C97=C597 C101=C601 C102=C602 C103=C603 C104=C604 C105=C605 C106=C606 C107=C607 Q2=Q502 D9=D509 D20=D520 F1=F201 R3=R503')
use('C99','C599',1,0)
use('C100','C600',.35,-.3)
use('R88','R588',.95,.25)
use('R89','R589',.1,.25)
place('C264',3.6,33.35,180)
place('C265',3.6,35.7,180)
group('trackers')
for i in range(2):
 block('U'+str(12+i),8+18*i,5.3)
 use('U'+str(12+i),'U'+str(512+i),note='Independent +7V tracking channel with two grounded pairs and split output R/C')
 use('D'+str(33+i),'D'+str(533+i))
 use('R'+str(110+i),'R'+str(610+i),.6,1.3)
 use('C'+str(136+i),'C'+str(636+i),-1.2,1.3)
 use('C'+str(144+i),'C'+str(644+i),-.15,1.3)
 place('C'+str(669+i),3+18*i,5.1,90)
place('R612',17.25,8.7,90);place('C616',17.25,4.55,-90)
group('can')
block('U3',2,-30)
several('U3=U226 R4=R504 R5=R505 JP1=JP501')
use('C15','C515',0,-.42)
use('C16','C516',-.7,0)
use('R1','R501',.7,0)
use('C14','C514',0,.36)
use('D1','D501',0,13.7,note='Cable-side ESD replaces donor PESD, aligned at harness entry')
place('R690',6,-35,90);place('R301',11.8,-9.7,180)
block('U8',-25.75,-32)
several('U8=U227  D19=D519')
use("R14","R514",0,-.25)
use("R15","R515",0,-.25)
use("L6","L506",0,.45)
use('JP2','JP502',note='Pad functions retained with default-open jumper, do not copy donor short')
use('C19','C519',0,-.5)
use('C94','C263',-.7,0,note='VIO bypass, 100 nF target rather than 1 uF')
use('R85','R585',.7,0)
use('C20','C520',0,.35)
place('R691',-21.25,-37,90);place('R302',-17.4,-9.7,0)
expected={r for r,f in B.items() if f.GetSheetname()=='/VCU/'}-set('J102 D117 R131 R132 C101'.split())|set('J206 J207 R301 R302'.split())
assert set(targets)==expected,(set(targets)-expected,expected-set(targets))
def bounds(r):
 box=B[r].GetBoundingBox(False,False)
 return tuple(rnd(c/1e6) for c in (box.GetLeft(),box.GetTop(),box.GetRight(),box.GetBottom()))
for n,v in groups.items():
 rr=list(v['placements'])
 print(n,len(rr), [round(fn(vv),2) for fn,vv in zip((min,min,max,max),zip(*(bounds(r) for r in rr)))])
 for i,r in enumerate(rr):
  a,c,d,e=bounds(r)
  for q in rr[:i]:
   f,l,j,m=bounds(q)
   if min(d,j)-max(a,f)>0.02 and min(e,m)-max(c,l)>0.02:
    print('  overlap',r,q,round(min(d,j)-max(a,f),2),round(min(e,m)-max(c,l),2))
# Record physical, not merely logical, donor adjacency. Copper primitives are
# keyed by stable source UUIDs. KiCad shapes handle oblong/custom lands and vias.
def via(t):return isinstance(t,k.PCB_VIA)
def geom(p,ang=0):
 return dict(center=pt(p.GetPosition()),shape=p.GetShape(),rotation=rnd((p.GetOrientationDegrees()+ang)%180),
             size=pt(p.GetSize()),drill=pt(p.GetDrillSize()),layers=[p.GetBoard().GetLayerName(z) for z in p.GetLayerSet().Seq() if z in (k.F_Cu,k.B_Cu,k.F_Mask,k.B_Mask,k.F_Paste,k.B_Paste)])
def omap(hh,d):
 r=hh['r'][d];src=S[d];dst=B[r];dx,dy=hh['tf'](pt(src.GetPosition()))
 x,y,a=poses[r]; da=(a-src.GetOrientationDegrees()-hh['a']+180)%360-180
 record=dict(group=hh['group']['name'],reference=d,target=r,value=src.GetValue(),target_value=dst.GetValue(),
  footprint=src.GetFPIDAsString(),target_footprint=dst.GetFPIDAsString(),source_position=[*pt(src.GetPosition()),src.GetOrientationDegrees()],
  position=poses[r],transform=[hh['anchor'],*hh['origin'],hh['a']],adjustment=[rnd(x-dx),rnd(y-dy),da],evidence=hh['mapping'][d],pads=[])
 for old in src.Pads():
  num=old.GetNumber();sn=old.GetNetname()
  proposed=hh['tf'](pt(old.GetPosition()))
  opts=[p for p in dst.Pads() if p.GetNumber()==num]
  if not opts:
   record['pads'].append(dict(source_number=num,source_net=sn,source_geometry=geom(old),disposition='unmapped'))
   continue
  new=min(opts,key=lambda p: math.dist(proposed,pt(p.GetPosition())))
  so,ne=geom(old,hh['a']),geom(new)
  aligned=math.dist(proposed,ne['center'])<.001
  matches=aligned and all(so[z]==ne[z] for z in ('size','drill','shape','layers','rotation'))
  dn=new.GetNetname()
  if sn and dn and not sn.startswith('unconnected-') and not dn.startswith('unconnected-'):
   hh['netmap'].setdefault(sn,Counter())[dn]+=1
  record['pads'].append(dict(source_number=num,source_net=sn,target_number=num,target_net=dn,source_geometry=so,target_geometry=ne,
   disposition='geometry match' if matches else 'test actual contact after resize/relocation'))
 record['decision']='rigid' if all(abs(x)<1e-5 for x in record['adjustment']) else 'adapted for new land pattern or interface'
 if d=='U1':record['evidence']='100 pins checked by pad number. Never inherit VDD on VBAT, VREF, VDDA or retired ADC/SD GPIO.'
 mappings.append(record)
for hh in blocks:
 for d in hh['r']:omap(hh,d)
 hh['netmap']={n:c.most_common(1)[0][0] for n,c in hh['netmap'].items() if len(c)==1}
 if hh['anchor']=='USBC1':
  hh['netmap']['+3.3V']='/+3.3V'
for d,f in S.items():
 if not any(d in hh['r'] for hh in blocks):
  mappings.append(dict(reference=d,value=f.GetValue(),footprint=f.GetFPIDAsString(),source_position=[*pt(f.GetPosition()),f.GetOrientationDegrees()],
    decision='rejected',evidence='Outside matched blocks, obsolete interface or replaced topology',
    pads=[dict(source_number=p.GetNumber(),source_net=p.GetNetname(),source_geometry=geom(p)) for p in f.Pads()]))
source_copper=list(s.GetTracks())
graph={}
def shape(o,lyr):
 return o.GetEffectiveShape(lyr)
def source_graph():
 planes=[(z,l) for z in s.Zones() for l in z.GetLayerSet().Seq()]
 idx=defaultdict(list)
 for o in [p for f in S.values() for p in f.Pads()]+source_copper:
  paditem=isinstance(o,k.PAD);n=o.GetNetname()
  layers=[q for q in o.GetLayerSet().Seq() if s.GetLayerName(q).endswith('.Cu')]
  if paditem:idx[n].append((o,layers,{}));continue
  v=via(o);key=uid(o);a=o.GetStart();e=o.GetEnd()
  node=graph[key]=dict(source_net=n,layer='through' if v else o.GetLayerName(),start=pt(a),end=pt(e),
    width=rnd(k.ToMM(o.GetWidth(k.F_Cu) if v else o.GetWidth())),length=rnd(k.ToMM(o.GetLength())),
    pads=[],edges=[],planes=[],destinations=[])
  if v:node['drill']=rnd(k.ToMM(o.GetDrillValue()))
  for z,l in planes:
   if n==z.GetNetname() and l in layers and any(z.HitTestFilledArea(l,p) for p in [a,e]):
    node['planes'].append(s.GetLayerName(l))
  bb=o.GetBoundingBox();own={}
  for p,pls,cache in idx[n]:
   if not bb.Intersects(p.GetBoundingBox()):continue
   for l in layers:
    if l not in pls:continue
    if l not in own:own[l]=shape(o,l)
    if l not in cache:cache[l]=shape(p,l)
    if own[l].Collide(cache[l],1):
     if isinstance(p,k.PAD):node['pads'].append((p.GetParentFootprint().GetReference(),p.GetNumber()))
     else:
      node['edges'].append(uid(p))
      graph[uid(p)]['edges'].append(key)
     break
  idx[n].append((o,layers,own))
source_graph()
def obj(t):
 if len(t)==6:
  n,x,y,d,h,_=t
  o=k.PCB_VIA(b);o.SetPosition(vec((x,y)));o.SetLayerPair(k.F_Cu,k.B_Cu);o.SetWidth(k.FromMM(d));o.SetDrill(k.FromMM(h))
 else:
  n,l,x,y,x1,y1,w,_=t
  o=k.PCB_TRACK(b);o.SetLayer(b.GetLayerID(l));o.SetStart(vec((x,y)));o.SetEnd(vec((x1,y1)));o.SetWidth(k.FromMM(w))
 o.SetNet(b.FindNet(n))
 return o
def inside(hh,q):
 name=hh['group']['name'];x,y=q
 if name=='vcu':return .5<=x<=55 and 18<=y<=56
 if name=='can':return abs(x-hh['origin'][0])<8.5 and -39.4<y<=-7
 if name=='trackers':return abs(x-hh['origin'][0])<7 and 1.1<y<11.7
 if name in ('U502','U503'):return 2<x<25 and 2<y<18
 return .5<x<25 and .5<y<45
def label(hh,key,reason):
 rec=graph[key];rec.setdefault('cuts',{})[hh['group']['name']]=reason
def propose(hh,key,t):
 n=t['source_net'];l=t['layer'];d=hh['netmap'].get(n);name=hh['group']['name']
 if d is None:return
 a=hh['tf'](t['start']);e=hh['tf'](t['end'])
 if not inside(hh,a) or not inside(hh,e):return
 if l.startswith('In'):return label(hh,key,'inner signal must be rebuilt over a new reference')
 if not n.startswith('GND') and l=='B.Cu':return label(hh,key,'B.Cu lost donor ground reference')
 if any(r not in hh['r'] or net(hh['r'][r],pinno)!=d for r,pinno in t['pads'] if pinno):
  return label(hh,key,'cut at changed or omitted pad')
 # Changed STM32 ports, USB main pair tapers and SOT-583 loop require dedicated handling.
 if hh['anchor']=='USBC1' and n not in ('/USB+','/USB-','/VBUS','Net-(USBC1-CC1)','Net-(USBC1-CC2)','/HSE_IN','/HSE_OUT','/NRST','/BOOT0','GND','+3.3V'):
  return label(hh,key,'retired or repositioned MCU interface')
 if hh['anchor']=='U2' and n not in ('Net-(U2-FB)','Net-(U2-BST)','Net-(U2-SW)'):
  return label(hh,key,'redesigned EN, input and output filters')
 if l=='through':
  candidate=[d,*a,t['width'],t['drill'],key]
 else:
  w=max(.2,t['width'])
  if n in ('/USB+','/USB-') and min(a[0],e[0])>=11.9:
   return label(hh,key,'new four-layer pair using 0.32/0.20 mm')
  if d in ('/CAN1_H','/CAN1_L','/CAN2_H','/CAN2_L','/VCU/C2H_PHY','/VCU/C2L_PHY'):
   if hh['anchor']=='U3' and max(a[1],e[1])>-20.43:return label(hh,key,'new trunk at termination')
   if hh['anchor']=='U8' and max(a[1],e[1])>-10.4:return label(hh,key,'new trunk at ESD')
   w=.22
  if hh['anchor']=='U2' and n in ('Net-(U2-SW)','Net-(U2-BST)'):
   return label(hh,key,'larger bootstrap capacitor requires reroute')
  candidate=[d,l,*a,*e,w,key]
 o=obj(candidate)
 pads=hh['pads']
 own=shape(o,k.F_Cu)
 tbox=o.GetBoundingBox();tbox.Inflate(400000)
 for p,q in pads:
  if tbox.Intersects(p.GetBoundingBox()):
   if p.GetNetname()!=d and own.Collide(q,200000):
    return label(hh,key,'clearance to '+p.GetParentFootprint().GetReference()+'.'+p.GetNumber())
   if via(o) and q.Collide(o.GetPosition(),k.FromMM(t['drill']/2+.15)):
    return label(hh,key,'avoid via-in-pad')
 return candidate
def topological_prune(hh,potential):
 # A branch terminal is a pad, another copper junction or an actual source
 # plane via to GND. Retain only components with a usable contact to a pad.
 remaining=set(potential);contact={};anchors={};links=defaultdict(set)
 for key,t in potential.items():
  o=obj(t);v=via(o);pts=[o.GetStart()] if v else [o.GetStart(),o.GetEnd()]
  neighbors=[x for x in graph[key]['edges'] if x in potential and potential[x][0]==t[0]]
  links[key]=set(neighbors);reached=set()
  terminals=[]
  for pos in pts:
   attached=set()
   for p,q in hh['pads']:
    if p.GetNetname()==t[0] and q.Collide(pos,2000):
     reached.add((p.GetParentFootprint().GetReference(),p.GetNumber()))
   for x in neighbors:
    z=obj(potential[x])
    if shape(z,k.F_Cu).Collide(pos,2000):attached.add(x)
   terminals.append((bool(any(q.Collide(pos,2000) for p,q in hh['pads'] if p.GetNetname()==t[0])),attached))
  anchors[key]=reached;contact[key]=terminals
  if v and t[0]!='GND':remaining.discard(key);label(hh,key,'supply plane or reference removed')
 while True:
  new={i for i in remaining if all(valid or bool(nodes&remaining) for valid,nodes in contact[i])}
  if new==remaining:break
  for i in remaining-new:label(hh,i,'trim unattached branch')
  remaining=new
 keep=set()
 while remaining:
  comp=set();stack=[next(iter(remaining))];pins=set();ground=False
  while stack:
   i=stack.pop()
   if i not in remaining:continue
   remaining.remove(i);comp.add(i);stack+=sorted(links[i]&remaining);pins.update(anchors[i])
   if len(potential[i])==6 and potential[i][0]=='GND':ground=True
  if pins and len(pins)+int(ground)>=2:keep.update(comp)
  else:
   for i in comp:label(hh,i,'insufficient retained terminals')
 for key,t in sorted(potential.items()):
  if key not in keep:continue
  graph[key]['destinations'].append([hh['group']['name'],t[0],t[-2] if len(t)>6 else t[3]])
  hh['group']['vias' if len(t)==6 else 'tracks'].append(t)
for hh in blocks:
 hh['pads']=[(p,shape(p,k.F_Cu)) for r in hh['group']['placements'] for p in B[r].Pads()]
 possible={i:t for i,v in graph.items() if (t:=propose(hh,i,v))}
 topological_prune(hh,possible)
 print(hh['anchor'],'candidate',len(possible),'retained',len(hh['group']['tracks']),len(hh['group']['vias']))
# New work uses destination pin numbers exclusively. New routes are never
# attributed to the donor, including when they bridge retained sections.
def wire(n,w,*xy,l='F.Cu'):
 for a,e in zip(xy,xy[1:]):
  if math.dist(a,e)>.00001:g['tracks'].append([n,l,*map(rnd,(*a,*e)),w,'new'])
def gv(x,y,*path):
 g['vias'].append(['GND',x,y,.6,.3,'new'])
 if path:wire('GND',.32,*path,(x,y))
def trim(fn,why):
 for t in list(g['tracks']):
  if fn(t):
   g['tracks'].remove(t);d=graph[t[-1]]
   d['destinations']=[a for a in d['destinations'] if a[0]!=g['name']]
   d.setdefault('cuts',{})[g['name']]=why
g=groups['vcu']
# Equal electrical geometry between the ESD and MCU. Nominal center spacing
# 0.520, the 45-degree section accounts for perpendicular pitch.
for side,n,i,j in [(1,'/USB_DP',1,73),(-1,'/USB_DM',3,72)]:
 x=14.15+side*.26*(math.sqrt(2)-1)
 wire(n,.32,pin('U223',i),(12.9,49.75+side*.94996),(13.58996,49.75+side*.26),
      (x,49.75+side*.26),(x+14,35.75+side*.26),(29.69,35.75+side*.26))
 wire(n,.2,(29.69,35.75+side*.26),(29.70,35.75+side*.25),pin('U201',j))
gv(12.84,49.75,pin('U223',2))
# Mid-footprint ESD ground land and VBUS each get separate vias.
g['vias'].append(['/USB_VBUS',10.8,49.75,.55,.3,'new'])
wire('/USB_VBUS',.25,pin('U223',5),(10.8,49.75))
g['vias'].append(['/USB_VBUS',4.3,49.75,.6,.3,'new'])
wire('/USB_VBUS',.42,(4.3,49.75),(5.25,49.75))
wire('/USB_VBUS',.45,(4.3,49.75),(10.8,49.75),l='B.Cu')
# Dedicated SWDIO and SWCLK. Interleave through-pin THT escapes at the header.
for n,i,j,y in [('/SWCLK',4,77,39.97),('/SWDIO',3,76,40.85)]:
 a=pin('U201',j);e=pin('J206',i)
 x=a[0]-.34 if j==76 else a[0]+.48
 wire(n,.2,a,(a[0],39.46),(x,39.46+abs(a[0]-x)),(x,y))
 g['vias'].append([n,x,y,.6,.3,'new'])
 if j==76:wire(n,.2,e,(26.60,e[1]),(x,e[1]+x-26.60),(x,y),l='B.Cu')
 else:wire(n,.2,e,(x-(y-e[1]),e[1]),(x,y),l='B.Cu')
gv(6.8,32.4)
# Local analog supply, decouplers and backup battery. No inherited +3V3
# trace on pad 6 or pads 36/37, despite their connection on the donor.
wire('/VCU/RTC_BAT',.2,pin('U201',6),(48.7,34.50012),pin('C209',1))
for i,r in [(36,'C585'),(37,'C586')]:
 a=pin('U201',i);e=pin(r,1)
 wire('/VCU/VDDA_3V3',.2,a,(a[0],22.32),(e[0],22.32),e)
wire('/+3.3V',.2,pin('U201',75),(30.3275,37),(30.3275,38.75),pin('C260',1))
wire('/+3.3V',.2,pin('U201',100),(44.7275,39.375),(46.0025,40.65))
wire('/+3.3V',.2,pin('U201',24),(47.65,25.5),(48.7525,24.3975),pin('C506',1))
# Host router also ties the supply nets to the main distribution network.
wire('/+3.3V',.3,pin('C506',1),pin('C505',1))
wire('/+3.3V',.3,pin('C508',1),pin('C502',1))
wire('/+3.3V',.3,pin('C504',1),(28.22,31.55),pin('C262',1))
# SOT-583 local loops use independent enable and source assignments.
for idx in range(2):
 u=['U502','U503'][idx];g=groups[u];l=['L502','L503'][idx];bs=['C503','C680'][idx]
 cin=['C610','C681'][idx];cout=['C266','C682'][idx];cout2=['C267','C683'][idx]
 inn=net(u,3);sw=net(u,5);out=net(l,2)
 wire(inn,.28,pin(u,3),(6.50,10.25))
 wire(inn,.49,(6.50,10.25),(5.88,10.87),pin(cin,1))
 wire('GND',.28,pin(u,4),(7.26,11.33))
 wire('GND',.7,(7.26,11.33),(5.82,12.77),pin(cin,2))
 gv(7.26,11.68,(7.26,11.33));gv(5.4,13.83,pin(cin,2))
 if idx==0:
  wire(inn,.75,pin('C610',1),pin('C611',1))
  wire('GND',.75,pin('C610',2),pin('C611',2))
  gv(3.25,13.83,pin('C611',2))
  wire(net(u,2),.2,pin(u,2),(6.785,9.75),pin('R559',1),pin('R560',2))
  wire(inn,.25,pin('R560',1),(2.95,6.6),(2.30,7.25),(2.30,9.92),pin('C611',1))
 else:
  wire(inn,.3,pin(u,2),pin(u,3))
  wire(inn,.68,pin('D542',1),pin('D543',1),(5.7,10.57),pin(cin,1))
 wire(net(u,6),.25,pin(u,6),(9.28,10.25),(9.52,10.01),pin(bs,1))
 wire(sw,.28,pin(u,5),(8.74,11.22))
 wire(sw,.68,(8.74,11.22),(9.43,11.91),pin(bs,2))
 wire(sw,1.0,pin(bs,2),(12.76,11.91),pin(l,1))
 wire(out,1.8,pin(l,2),(25.225,12.75),pin(cout,1),pin(cout2,1))
 if idx==0:wire(out,.65,pin(cout,1),(26.625,7.75),pin('C668',1))
 rf=['R534','R686'][idx]
 wire(out,.3,pin(rf,1),(13.4125,3.85),(25.9,3.85),(26.625,4.575),pin(cout,1))
 for ref in (cout,cout2):
  x,y=pin(ref,2)
  for off in (-.75,.75):gv(30.65,rnd(y+off),(x,y+off))
g=groups['U509']
# Bypass VCC at the IC, stitch PGND and spread heat at the exposed pad
# perimeter. Thermal vias lie beyond the paste land.
wire(net('U509',6),.45,pin('U509',6),(15.547494,26.8),pin('C599',1))
wire(net('U509',5),.3,pin('R589',1),pin('R588',2))
wire(net('U509',2),.68,pin('Q502',2),(11.1875,30.93),(6.25,30.93),pin('C602',1))
wire(net('U509',2),.52,pin('C602',1),(5.59258,32.30742),pin('C264',1),pin('C265',1))
for y in [23.64,27.96]:
 for x in [11.7,12.5,13.3]:gv(x,y,(x,25.8))
wire('GND',.55,pin('U509',1),(11.7,23.895),(11.7,25.8))
gv(20.98,26.8,pin('C599',2))
# CAN split termination, harness ESD and 0-ohm shield links.
g=groups['can']
trim(lambda t: (t[0] in ('/CAN1_H','/CAN1_L') and min(t[3],t[5])<-27.5)
 or (t[0] in ('/VCU/T1_H','/VCU/T1_L','/VCU/T2_H','/VCU/T2_L','/CAN2_H') and math.dist(t[2:4],t[4:6])<.4),
 'remove redundant in-land stubs and alternate six-layer escapes')
seen=set()
def repeat(t):
 key=(t[0],*sorted((tuple(t[2:4]),tuple(t[4:6]))))
 if key in seen:return True
 seen.add(key);return False
trim(repeat,'coincident copper')
for n,r,p,x in [('/VCU/C2H_PHY','R514',1,-21.805),('/VCU/C2L_PHY','R515',2,-29.73)]:
 a=pin(r,2 if r=='R514' else 1);e=pin('L506',p)
 wire(n,.22,a,(x,e[1]+.2-abs(x-e[0])),(e[0],e[1]+.2))
for n,r,p in [('/CAN1_H','R505',1),('/CAN1_L','R504',2)]:
 a=pin(r,2 if r=='R505' else 1);e=pin('D501',p)
 wire(n,.22,a,(a[0],-12.0-abs(a[0]-e[0])),(e[0],-12.0),e)
gv(2,-8.15,pin('D501',3))
gv(10.8875,-8.48,pin('R301',2))
gv(-16.4875,-8.48,pin('R302',2))
# Fly-by trunk. Pin locations measured from J301. J302 pin one is at -86,-25.
h1='/CAN1_H';l1='/CAN1_L';h2='/CAN2_H';l2='/CAN2_L'
wire(h1,.22,(-83,-28),(-76,-28),(-53.8,-5.8),(-47.95,-5.8),(-46.95,-4.8),(-46.95,-.8998),(-44.7802,1.27))
x=-76+.62*(math.sqrt(2)-1)
wire(l1,.22,(-83,-31),(-81,-31),(-78.62,-28.62),(x,-28.62),(x+22.2,-6.42),(-30.55,-6.42))
g['vias'].append([l1,-30.55,-6.42,.6,.3,'new'])
gv(-30.55,-7.51)
gv(-29.45,7.12)
wire(l1,.22,(-30.55,-6.42),(-29.55,-6.42),(-28.55,-5.42),(-28.55,-1.0418),(-26.2382,1.27),l='B.Cu')
wire(h1,.22,(-44.7802,1.27),(-42.65,3.4002),(-42.65,5.5),(-41.65,6.5),(-2.9694,6.5),(-.2794,3.81),(-.2794,1.27),(1.6806,-.69),(3.5602,-.69),(4.1402,-1.27))
wire(l1,.22,(-26.2382,1.27),(-28.45,3.4818),(-28.45,7.12),l='B.Cu')
g['vias'].append([l1,-28.45,7.12,.6,.3,'new'])
wire(l1,.22,(-28.45,7.12),(.8302,7.12),(4.1402,3.81),(4.1402,1.27),(6.1002,1.27),(8.5598,-1.27))
wire(h2,.22,pin('D519',1),(-24.625,-10.2),(-23.95,-9.525),(-23.95,1.5218),(-26.2382,3.81))
wire(l2,.22,pin('D519',2),(-26.525,-10.2),(-27.89,-8.835),(-27.89,4.9),(-27.09,5.7),(-23.7086,5.7),(-21.8186,3.81))
wire(h1,.22,pin('D501',1),(2.95,-7.8),(2.0,-6.85),(2.0,-3.4102),(4.1402,-1.27))
wire(l1,.22,pin('D501',2),(1.05,-9.45),(.4,-8.8))
g['vias'].append([l1,.4,-8.8,.6,.3,'new'])
wire(l1,.22,(.4,-8.8),(3.15,-6.05),(5.45,-6.05),(6.55,-4.95),(6.55,-3.2798),(8.5598,-1.27),l='B.Cu')
g=groups['trackers']
for n,a,r in [('/Pedal1_5V',(12.738096,9.024729),'R610'),('/Pedal2_5V',(31.,8.85),'R611')]:
 wire(n,.32,a,pin(r,1))
for i in range(2):
 u='U'+str(512+i);c='C'+str(636+i);a=pin(u,8);e=pin(c,1);x,y=e
 wire('/VCU/V7',.5,a,(x,a[1]+abs(x-a[0])),e)
 wire(net('C'+str(644+i),1),.35,pin('C'+str(644+i),1),pin('R'+str(610+i),2))
def local_check():
 offsets={'vcu':(10,10),'U502':(104,10),'U503':(104,39),'U509':(147,10),'trackers':(148,70),'can':(103,143)}
 for r,pos in {'J301':(0,0,0),'J302':(-86,-25,90),'C101':(42.5,19.7,90)}.items():
  targets[r]='vcu' if r=='C101' else 'can'
  B[r].SetOrientationDegrees(pos[2]);B[r].SetPosition(vec(pos[:2]))
 for r,f in B.items():
  if r not in targets:b.Remove(f)
  else:f.Move(vec(offsets[targets[r]]))
 for name,v in groups.items():
  for x in v['tracks']+v['vias']:
   ob=obj(x);ob.Move(vec(offsets[name]));b.Add(ob)
 corners=[(10,5),(192,5),(192,152),(10,152)]
 for a,e in zip(corners,corners[1:]+corners[:1]):
  seg=k.PCB_SHAPE(b);seg.SetShape(k.SHAPE_T_SEGMENT);seg.SetStart(vec(a));seg.SetEnd(vec(e));seg.SetLayer(k.Edge_Cuts);seg.SetWidth(k.FromMM(.05));b.Add(seg)
 for layer in [k.In1_Cu,k.In2_Cu]:
  z=k.ZONE(b);z.SetLayer(layer);z.SetNet(b.FindNet('GND'))
  z.Outline().NewOutline()
  for a in corners:z.Outline().Append(vec(a))
  z.SetPadConnection(k.ZONE_CONNECTION_FULL);z.SetLocalClearance(k.FromMM(.2));b.Add(z)
 k.SaveBoard(str(L/'vcu-fixture.kicad_pcb'),b)
if '--fixture' in sys.argv:local_check()
def deliver():
 for g in groups.values():
  pads=[(p,shape(p,k.F_Cu)) for r in g['placements'] for p in B[r].Pads()]
  for n,x,y,d,h,_ in g['vias']:
   for p,q in pads:
    if q.Collide(vec((x,y)),k.FromMM(h/2+.149)):
     print('CHECK via land clearance',g['name'],n,x,y,p.GetParentFootprint().GetReference(),p.GetNumber())
  for t in g['tracks']:
   if t[0] is None:raise ValueError(t)
 for t in graph.values():
  t['decision']='retained' if t['destinations'] else 'cut'
  if not t['destinations'] and not t.get('cuts'):
   if t['layer'].startswith('In'):t['reason']='inner-layer routing to omitted or displaced peripherals, no corresponding signal layer'
   elif t['layer']=='B.Cu':t['reason']='six-layer bottom return plane removed or different endpoints'
   else:t['reason']='outside the boundary of an electrically matched circuit'
 (L/'vcu.json').write_text(json.dumps({'groups':list(groups.values())},indent=2))
 (L/'ddaq-map.json').write_text(json.dumps(mappings,indent=2))
 (L/'ddaq-copper.json').write_text(json.dumps(graph,indent=2))
if '--fixture' not in sys.argv:deliver()
