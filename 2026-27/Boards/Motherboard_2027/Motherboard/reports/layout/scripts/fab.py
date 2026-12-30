"""Measure mask webs, via and pad annuli, and hole pairs on saved KiCad geometry."""
from boardlib import *
import csv
b=p.LoadBoard(pcb)
a=[];holes=[];rings=collections.defaultdict(list);paste=collections.Counter();board=Path(pcb).read_text()
assert '(pad_to_mask_clearance 0)' in board and '(solder_mask_margin' not in board
def put(lst,t,s,label,kind,net):
 x,y=xy(t.GetPosition());bb=t.GetBoundingBox();r=math.hypot(bb.GetWidth(),bb.GetHeight())/1e6
 lst.append((x,y,r,s,label,kind,net))
for f in b.GetFootprints():
 for q in f.Pads():
  r=f.GetReference()+'.'+q.GetNumber()
  w,h=xy(q.GetSize());d,e=xy(q.GetDrillSize())
  n=q.GetNetname()
  if d:
   k='thermal' if d==.2 else ('pad' if q.GetNumber() else 'NPTH')
   put(holes,q,q.GetEffectiveHoleShape(),r,k,n)
   if k!='NPTH':rings[k].append((min(w-d,h-e)/2,r))
  if q.IsOnLayer(p.F_Mask):put(a,q,q.GetEffectiveShape(0),r,'mask',n)
  for j in (p.F_Paste,p.B_Paste):
   if q.IsOnLayer(j):paste[b.GetLayerName(j)]+=1
for t in b.GetTracks():
 if not isinstance(t,p.PCB_VIA):continue
 r='via '+','.join(map(str,xy(t.GetPosition())))
 put(holes,t,t.GetEffectiveHoleShape(),r,'via',t.GetNetname())
 rings['via'].append(((t.GetWidth(0)-t.GetDrillValue())/2e6,r))
def pairs(table,mask=False):
 table.sort(key=lambda s:s[0])
 out=collections.defaultdict(list)
 mx=max(q[2] for q in table)
 for i,(x,y,r,s,q,k,n) in enumerate(table):
  for u,v,d,t,z,l,m in table[i+1:]:
   if u-x>r+mx+2:break
   if math.hypot(x-u,y-v)>r+d+2:continue
   gap=round(s.GetClearance(t)/1e6,6)
   if mask:
    key='mask '+('different' if n!=m else 'same')
   else:key=' + '.join(sorted([k,l]))
   out[key].append([gap,q,z])
 return out
data={**pairs(a,True),**pairs(holes)}
results={'paste_features_by_pad_layer':dict(paste),'min_ring_mm':{k:min(v) for k,v in rings.items()},'min_gap_mm':{k:min(v) for k,v in data.items()}}
print(results)
(L/'fab.json').write_text(json.dumps(results,indent=2)+'\n')
with open(L/'fab-detail.csv','w') as f:
 w=csv.writer(f);w.writerow(['kind','gap_mm','item_A','item_B'])
 for k,v in data.items():
  for row in sorted(v):
   if row[0]<(.2 if k.startswith('mask') else .45):w.writerow([k,*row])
