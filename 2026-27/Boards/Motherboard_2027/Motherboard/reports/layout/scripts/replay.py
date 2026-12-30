"""Reconstruct final tracks and pours from a freshly assembled layout.py in a scratch copy."""
from boardlib import *
from sdc_boost import reinforce
from contact_flares import contact_flares
import csv
b=p.LoadBoard(str(C/'reuse.kicad_pcb'))
for z in list(b.Zones()):
 if z.GetLayer()==6 and z.GetNetname()=='GND' and z.GetBoundingBox().GetLeft()<mm(5):b.Delete(z)
zone(b,'GND','In2.Cu',4,[(2,65.9),(25.4,65.9),(35.3,75.8),(35.3,78),(31.2,78),(31.2,75.9),(26.2,70.9),(2,70.9)])
zone(b,'GND','B.Cu',0,[(0,0),(W,0),(W,H),(0,H)],.32)
reinforce(b)
contact_flares(b)
# The ledger includes the surviving module paths, all seven boost vias and every repair.
for t in list(b.GetTracks()):b.Delete(t)
for row in csv.DictReader(open(L/'copper.csv')):
 n,l=row['net'],row['layer']
 x,y,u,v,w,h=[float(row[s]) for s in 'start_x start_y end_x end_y width_mm drill_mm'.split()]
 assert b.FindNet(n),n
 if l=='via':via(b,n,x,y,w,h)
 else:track(b,n,l,x,y,u,v,w)
assert len(list(b.GetTracks()))==6426 and len(list(b.Zones()))==36
save(b)
