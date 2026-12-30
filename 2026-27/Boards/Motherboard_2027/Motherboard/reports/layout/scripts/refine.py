from boardlib import *
b=p.LoadBoard(str(C/'route2.kicad_pcb'))
j=json.load(open(L/'auto-copper.json'))
for t in list(b.GetTracks()):
 if uid(t) in j and t.GetNetname() in ('/VCU/Reset_Button_N',):b.Delete(t)
for z in list(b.Zones()):
 if z.GetLayer()==6 and z.GetNetname()=='GND' and z.GetBoundingBox().GetLeft()<mm(5):b.Delete(z)
zone(b,'GND','In2.Cu',4,[(2,65.9),(25.4,65.9),(35.3,75.8),(35.3,78),(31.2,78),(31.2,75.9),(26.2,70.9),(2,70.9)])
save(b)
