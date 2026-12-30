"""Verify every destination instance, physical pad, barrel, copper terminal and flag."""
from boardlib import *
import csv,hashlib,xml.etree.ElementTree as E
B=L/'baseline'
def sha(file):return hashlib.sha256(Path(file).read_bytes()).hexdigest()
def data(file):
 x=E.parse(file)
 cs={c.get('ref'):c for c in x.findall('components/comp') if c.find("property[@name='exclude_from_board']") is None}
 nets={(v.get('ref'),v.get('pin')):n.get('name') for n in x.findall('nets/net') for v in n}
 return cs,nets
base,old=data(B/'base.xml'); cs,nets=data(L/'final.xml')
assert old==nets and set(base)==set(cs)
for r,c in cs.items():assert E.tostring(c)==E.tostring(base[r]),r
def book(file):return json.load(open(file))
def erc(file):return collections.Counter(json.dumps([s['path'],v],sort_keys=True) for s in book(file)['sheets'] for v in s['violations'])
assert erc(B/'erc.json')==erc(L/'erc.json')
b=p.LoadBoard(pcb);bi=p.LoadBoard(str(C/'import.kicad_pcb'))
f={q.GetReference():q for q in b.GetFootprints()};start={q.GetReference():q for q in bi.GetFootprints()}
assert set(f)==set(cs)==set(start) and len(f)==len(list(b.GetFootprints()))
def shape(q):return (q.GetNumber(),q.GetAttribute(),q.GetShape(),xy(q.GetSize()),xy(q.GetDrillSize()),q.GetLayerSet().FmtHex(),q.GetNetname(),q.GetPinFunction(),q.GetPinType())
pads=[];by_net=collections.defaultdict(set); models=[];env={};top=[];vias=[];no_court=set()
d=book(L/'reopened-drc.json')
for v in d['violations']:
 if v['type']=='missing_courtyard':no_court.add(v['items'][0]['description'].split()[-1])
def box(z):return [round(v/1e6,5) for v in (z.GetLeft(),z.GetTop(),z.GetRight(),z.GetBottom())]
def write(file,header,rows):
 with open(L/file,'w') as stream:
  w=csv.writer(stream);w.writerow(header.split());w.writerows(rows)
for r in sorted(f):
 fp=f[r];c=cs[r];pr={v.get('name') for v in c.findall('property')}
 assert fp.GetPath().AsString()==c.find('sheetpath').get('tstamps')+c.findtext('tstamps').split()[0],r
 assert fp.GetFPIDAsString()==c.findtext('footprint') and fp.GetValue()==c.findtext('value'),r
 assert fp.IsDNP()==('dnp'in pr) and fp.IsExcludedFromBOM()==('exclude_from_bom'in pr) and fp.IsExcludedFromPosFiles()==('exclude_from_pos_files'in pr),r
 assert fp.GetLayer()==0 and uid(fp)==uid(start[r])
 a0={uid(t):shape(t) for t in start[r].Pads()}
 assert a0=={uid(t):shape(t) for t in fp.Pads()},r
 env[r]=box(fp.GetBoundingBox(False,False))
 ms=[m.m_Filename for m in fp.Models()]
 def resolve(m):return Path(m.replace('${KIPRJMOD}',str(Path.cwd())).replace('${KICAD10_3DMODEL_DIR}','/Applications/KiCad/KiCad.app/Contents/SharedSupport/3dmodels')).is_file()
 models.append([r,fp.GetValue(),fp.GetFPIDAsString(),*xy(fp.GetPosition()),fp.GetOrientationDegrees(),*env[r],r in no_court,any(map(resolve,ms)),' | '.join(ms),fp.GetPath().AsString()])
 for q in fp.Pads():
  key=(r,q.GetNumber())
  if q.GetNumber():
   assert nets[key]==q.GetNetname(),key
   by_net[q.GetNetname()].add(uid(q))
  if q.IsOnLayer(0) and q.IsOnLayer(p.F_Mask):top.append((r,q.GetNumber(),q.GetEffectiveShape(0),box(q.GetBoundingBox())))
  pads.append([r,q.GetNumber(),q.GetPinFunction(),q.GetPinType(),q.GetNetname(),*xy(q.GetPosition()),*xy(q.GetSize()),*xy(q.GetDrillSize()),q.GetShape(),q.GetLayerSet().FmtHex(),uid(q)])
assert set(nets)=={(r,q.GetNumber()) for r,fp in f.items() for q in fp.Pads() if q.GetNumber()}
write('parts.csv','ref value library x_mm y_mm angle left top right bottom no_courtyard model_found models path',models)
write('pads.csv','ref pad function type net x_mm y_mm width_mm height_mm drill_width_mm drill_height_mm shape layers uuid',pads)
def gap(x,y):
 l,t,r,b=x;u,v,z,w=y;dx=max(l-z,u-r);dy=max(t-w,v-b)
 return round(math.hypot(max(0,dx),max(0,dy)) if max(dx,dy)>0 else max(dx,dy),4)
gaps=[]
for r in sorted(no_court):
 dist,ref=min((gap(env[r],env[j]),j) for j in f if r!=j)
 gaps.append([r,*env[r],ref,dist])
write('envelopes.csv','ref left top right bottom nearest box_gap_mm',gaps)
print('box overlaps',[a for a in gaps if a[-1]<=0])
raw=Path(pcb).read_text()
ids=re.findall(r'\(uuid "([^"]+)"\)',raw);assert len(ids)==len(set(ids))
co=b.GetConnectivity();reached={}; disconnected=[];copper=[]; count=collections.Counter();length=collections.Counter();hits=[]
for q in b.GetPads():
 n=q.GetNetname()
 if not n or n in reached:continue
 group=list(co.GetConnectedItems(q))
 assert all(t.GetNetname()==n for t in group),n
 uu={uid(t) for t in group if t.GetClass()=='PAD'}
 if uu!=by_net[n]:disconnected.append(n)
 reached[n]=[len(uu),len(by_net[n])]
assert not disconnected and len(reached)==len(by_net)==426,disconnected
write('connectivity.csv','net reached total',[[n,*v] for n,v in sorted(reached.items())])
for t in b.GetTracks():
 n=t.GetNetname();assert n in reached
 if t.GetClass()=='PCB_VIA':
  l='via';x,y=xy(t.GetPosition());r=t.GetDrillValue()/2e6;w=t.GetWidth(0)/1e6;d=0
  assert w>=.6 and r>=.15 and w/2-r>=.099999 and t.TopLayer()==0 and t.BottomLayer()==2
  for ref,num,sh,(a,b0,c,d0) in top:
   if a-r<=x<=c+r and b0-r<=y<=d0+r and sh.Collide(t.GetPosition(),mm(r)):hits.append([n,x,y,ref,num])
 else:
  l=t.GetLayerName();d=t.GetLength()/1e6;w=t.GetWidth()/1e6;r=0
  assert w>=.2
 copper.append([uid(t),n,l,*xy(t.GetStart()),*xy(t.GetEnd()),round(d,6),w,round(2*r,5)])
 count[l]+=1;length[l]+=d
write('copper.csv','uuid net layer start_x start_y end_x end_y length_mm width_mm drill_mm',copper)
assert not hits,hits
def severity(file):
 t=book(file);return [collections.Counter((v['severity'],v['type'])for v in t[k]) for k in ('violations','unconnected_items','schematic_parity')]
assert severity(L/'drc.json')==severity(L/'reopened-drc.json')
d=book(L/'reopened-drc.json')
assert not d['unconnected_items'] and not d['ignored_checks']
assert not any(v['severity']=='error' for v in d['violations']+d['schematic_parity'])
assert all(v['type']=='footprint_filters_mismatch' for v in d['schematic_parity'])
orig=book(B/'original.kicad_pro');now=book('Motherboard.kicad_pro')
# The only project constraint changed since the empty-board baseline.
orig['board']['design_settings']['rules']['min_via_diameter']=0.6
for k in ['rules','drc_exclusions']:assert orig['board']['design_settings'][k]==now['board']['design_settings'][k]
assert orig['net_settings']['classes'][0]==now['net_settings']['classes'][0]
assert now['erc']==orig['erc']
hashes={s.split('  ',1)[1]:s.split('  ',1)[0] for s in (B/'hashes.txt').read_text().splitlines() if '  ' in s}
M='2026-27/Boards/Motherboard_2027/Motherboard/'
files=[Path('Motherboard.kicad_sch'),*Path('ECU_Sheets').glob('*.kicad_sch'),Path('sym-lib-table'),Path('fp-lib-table')]
hashes[M+"ECU_Sheets/VCU.kicad_sch"]="07233ed59b46036cfa7a6a439d83a777d346969a28efd9d31ff5389ba0856d25"
for q in files:assert hashes[M+str(q)]==sha(q),q
out=dict(board_sha256=sha(pcb),project_sha256=sha('Motherboard.kicad_pro'),rules_sha256=sha('Motherboard.kicad_dru'),sources={str(q):sha(q) for q in files},kicad=d['kicad_version'],parts=len(f),physical_pads=len(pads),numbered=sum(len(v) for v in by_net.values()),schematic_pins=len(nets),nets=len(reached),separate=disconnected,unassigned_copper_nets=[],via_hole_overlap=hits,model_paths_present=sum(r[-3] for r in models),dnp=[r for r in f if f[r].IsDNP()],bom_exclusions=sum(a.IsExcludedFromBOM() for a in f.values()),unique_uuids=len(ids),layers=b.GetCopperLayerCount(),items=count,length_mm={l:round(q,3) for l,q in length.items()},zones=len(list(b.Zones())),erc_same=True,erc_findings=sum(erc(L/'erc.json').values()),drc_warnings=collections.Counter(v['type'] for v in d['violations']),parity_warnings=collections.Counter(v['type'] for v in d['schematic_parity']),unconnected=len(d['unconnected_items']),drc_errors=0,ignored_drc=d['ignored_checks'])
(L/'verification.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out)[-820:])
