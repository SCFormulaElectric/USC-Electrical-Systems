from boardlib import *
b=p.LoadBoard(pcb)
zone(b,'GND','B.Cu',0,[(0,0),(W,0),(W,H),(0,H)],.32)
# Bring existing minute near-misses onto the via axes. No moves of the vias.
items={uid(t):t for t in b.GetTracks()}
pairs=json.load(open(L/'route2.json'))['violations']
for v in pairs:
 if v['type']!='track_not_centered_on_via':continue
 if any(q['uuid'] not in items for q in v['items']):continue
 a,z=[items[q['uuid']] for q in v['items']]
 if a.GetClass()=='PCB_VIA':a,z=z,a
 u=z.GetPosition()
 for get,set_ in [(a.GetStart,a.SetStart),(a.GetEnd,a.SetEnd)]:
  if math.dist(xy(get()),xy(u))<.19:set_(u)
save(b)
