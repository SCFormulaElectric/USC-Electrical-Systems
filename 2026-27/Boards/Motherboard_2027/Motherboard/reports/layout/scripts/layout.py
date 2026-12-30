"""Apply rigid placements, common board geometry, module copper and zones."""
from boardlib import *
b=p.LoadBoard(str(C/'import.kicad_pcb'))
F={f.GetReference():f for f in b.GetFootprints()}
# The linked import predates the project-local J303 fit model.
if not list(F["J303"].Models()):
    lib=p.FootprintLoad("ECU_Libraries/Motherboard_IO.pretty","Amphenol_ATP13-6PA-BM01_2x03_P6.70mm_RA")
    assert lib and len(lib.Models())==1
    F["J303"].Models().push_back(lib.Models()[0])
places={}; groups=[]; labels=[]; ledger={}
def put(ref,x,y,a=0,area='interface'):
 assert ref not in places,ref
 f=F[ref];f.SetPosition(vec(x,y));f.SetOrientationDegrees(a)
 for t in f.GetFields():t.SetVisible(False)
 places[ref]=[x,y,a,area]
def rect(x,y,u,v):return [(x,y),(u,y),(u,v),(x,v)]
corners=rect(0,0,W,H)
for i,(start,end) in enumerate(zip(corners,corners[1:]+corners[:1])):
 s=p.PCB_SHAPE(b);s.SetShape(p.SHAPE_T_SEGMENT);s.SetStart(vec(*start));s.SetEnd(vec(*end));s.SetLayer(p.Edge_Cuts);s.SetWidth(mm(.05));b.Add(s)
for i,(x,y) in enumerate(rect(7,7,W-7,H-7)):put('H'+str(i+1),x,y)
put('J301',93,H-9)
put('J302',7,H-34,90)
put('J304',85,7,0)
put('J102',233,10)
put('D117',232.8,19)
put('R131',233,22)
put('R132',233,24.5)
put('R130',111,H-22,90)
put('C101',42.5,55.7,90)
# Status bank with common reading direction. Each row follows circuit order.
for i in range(1,15):
 x=222.0+(i if i<=8 else i-8)*5.35
 for t,y,a in [('D',84,90),('R',79.8,-90)]:
  put(t+str(700+i),x,y-(39 if i<=8 else (13 if t=='D' else 21.1)),a,'status')
 if i>=9:
  put('D'+str(720+i),x,66.8,-90,'status')
  put('R'+str(720+i),x,62.8,-90,'status')
# Low-side drivers, TVS nearest harness
for j,i in enumerate([254,255,256,258]):
 x=118+j*12.7
 put('D'+str(i),x,144,90,'roll')
 put('Q'+str(i),x,136,90,'roll')
 for m in [0,1]:put('R'+str(266+(i-254)*2+m),x+(-2.4 if m==0 else 2.4),131,90,'roll')
offsets={'vcu':(0,36),'bspd':(91,6),'relay':(150,5),'power':(227,H),'can':(93,H-9),'U502':(13,6),'U503':(47,6),'U509':(88,70),'trackers':(124,90)}
for src in ['power','relay_bspd','vcu']:
 file=L/(src+'.json')
 if not file.exists():continue
 for g in json.load(open(file))['groups']:
  k=g['name'];x0,y0=offsets[k];groups.append((k,x0,y0,g))
  for r,(x,y,a) in g['placements'].items():put(r,x+x0,y+y0,a,k)
put('J208',23.62,5.5,-90,'monitor')
put('R282',133.5,53.9,0,'monitor')
put('R285',117.85,52,0,'monitor')
put('R283',31.25,51.6,180,'monitor')
put('R284',27.95,51.6,180,'monitor')
put('R286',21.65,51.7,0,'monitor')
put('R287',21.65,53.65,180,'monitor')
missing=sorted(set(F)-set(places))
print('placed',len(places),'missing',len(missing),missing[:10])
if missing and 'partial' not in sys.argv:raise SystemExit('incomplete')
for r in missing:b.Remove(F[r])
(L/'placement.json').write_text(json.dumps(places,indent=1))
save(b,C/'placed.kicad_pcb')
for k,dx,dy,g in groups:
 for n,l,x,y,u,v,w,id0 in g.get('tracks',[]):
  assert b.FindNet(n),(n,l)
  t=track(b,n,l,dx+x,dy+y,dx+u,dy+v,w)
  ledger[uid(t)]=[k,id0,n,l,math.hypot(x-u,y-v),w]
 for n,x,y,d,h,id0 in g.get('vias',[]):
  t=via(b,n,x+dx,y+dy,d,h)
  ledger[uid(t)]=[k,id0,n,'via',0,d]
 for n,l,pr,pts in g.get('zones',[]):zone(b,n,l,pr,[(x+dx,y+dy) for x,y in pts])
(L/'module-copper.json').write_text(json.dumps(ledger,indent=1))
from distribution import distribution
distribution(b)
zone(b,'GND','In1.Cu',0,corners)
zone(b,'/LV_12V','In2.Cu',0,corners)
zone(b,'GND','In2.Cu',4,rect(1,64,15,78))
zone(b,'GND','In2.Cu',4,rect(61,H-19,106,H-1))
zone(b,'/+3.3V','In2.Cu',2,[(0,0),(239,0),(239,40),(199,40),(199,5),(86,5),(86,117),(108,117),(108,146),(0,146)])
save(b)
donor=Path('BSPD_2027/revised/BSPD_2027.kicad_pcb').read_text()
stackup=donor[donor.index('\t\t(stackup'):donor.index('\t\t(pad_to_mask_clearance')]
raw=Path(pcb).read_text()
assert '0.2104' in stackup and '0.0152' in stackup and '0.035' in stackup
raw=raw.replace('\t(setup\n','\t(setup\n'+stackup)
Path(pcb).write_text(raw);(C/'reuse.kicad_pcb').write_text(raw)
print('copper',len(ledger))
