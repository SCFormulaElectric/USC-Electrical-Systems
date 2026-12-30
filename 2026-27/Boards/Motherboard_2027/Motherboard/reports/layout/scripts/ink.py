"""Review added text strokes against actual mask lands on both faces."""
from boardlib import *
b=p.LoadBoard(pcb)
pads={l:[] for l in [p.F_SilkS,p.B_SilkS]}
for f in b.GetFootprints():
 for q in f.Pads():
  for l,m,c in [(p.F_SilkS,p.F_Mask,0),(p.B_SilkS,p.B_Mask,2)]:
   if not q.IsOnLayer(m):continue
   pads[l].append((q.GetEffectiveShape(c),f.GetReference()+'.'+q.GetNumber(),*xy(q.GetPosition())))
ts=[t for t in b.GetDrawings() if t.GetClass()=='PCB_TEXT']
ink=[]
for t in ts:
 l=t.GetLayer();x,y=xy(t.GetPosition());sh=t.GetEffectiveShape(l);bb=t.GetBoundingBox()
 span=math.hypot(bb.GetWidth(),bb.GetHeight())/2e6+12
 gap,n=min(((sh.GetClearance(a)/1e6,n)for a,n,u,v in pads[l] if abs(x-u)<span and abs(y-v)<span),default=(12,''))
 ink.append((gap,t.GetText(),n,l,x,y))
res=dict(count=len(ts),min_text_height=min(t.GetTextHeight()/1e6 for t in ts),min_text_thickness=min(t.GetTextThickness()/1e6 for t in ts),nearest=sorted(ink)[:5],under_150um=[r for r in ink if r[0]<.15])
print(str(res)[:570])
(L/'legend-check.json').write_text(json.dumps(res,indent=2)+'\n')
