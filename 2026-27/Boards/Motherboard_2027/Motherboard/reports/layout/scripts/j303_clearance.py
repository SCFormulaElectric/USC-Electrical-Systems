import cadquery as cq,csv,sys
from pathlib import Path
m=cq.importers.importStep('ATP13-6PA-BM01-fit.step').val()
# Place relative to KiCad J303 pin 2. Slab ends at Y166.
board=cq.Workplane().box(80,30,1.6).translate((0,4.6,-.8))
for p in csv.DictReader(open(sys.argv[1])):
 if p['ref']!='J303': continue
 x,y,d=float(p['x_mm'])-227,155.6-float(p['y_mm']),float(p['drill_width_mm'])
 board=board.cut(cq.Workplane('XY',origin=(x,y,-2)).circle(d/2).extrude(3))
assert board.val().isValid()
print('intersection with board after all 8 holes, cubic mm', m.intersect(board.val()).Volume())
