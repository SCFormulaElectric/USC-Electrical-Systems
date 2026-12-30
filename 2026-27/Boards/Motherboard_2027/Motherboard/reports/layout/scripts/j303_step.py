"""Local fit model for J303 using CadQuery 2.6.1. No manufacturer CAD data.
Amphenol Sine ATP13-6Px-BM0Xxxx Rev A1, sheet 1 and BM01 product photos.
https://www.amphenol-sine.com/pdf/datasheet/ATP13-6PA-BM01.pdf
Pin 2 origin at the PCB surface. Model -Y points out of the +Y edge in KiCad.
Dimensions not called out (key, seal, standoffs, bends, ribs, tip, shell wall,
height datum) are approximations. Not for tooling, sealing or mating approval.
"""
import cadquery as c
from math import sqrt
from pathlib import Path
W=c.Workplane
top=18.25
def box(x,y,z,w,d,h,r=0,axis='Z'):
    obj=W().box(w,d,h).translate((x,-y,z))
    return obj.edges('|'+axis).fillet(r) if r else obj
def post(x,y,z,r,h):
    return W('XY',origin=(x,-y,z)).circle(r).extrude(h)
def axial(x,y,z,r,h):
    return W('XZ',origin=(x,-y,z)).circle(r).extrude(h)
def hexagon(gap,y,depth):
    r=6.35-gap
    a=30.30-gap+r*(2/sqrt(3)-1)
    h=18.25-gap
    b=a-h/sqrt(3)
    return (W('XZ',origin=(0,-y,top)).polyline([(-a,0),(-b,h),(b,h),(a,0),(b,-h),(-b,-h)])
            .close().extrude(depth).edges('|Y').fillet(r))
def ring(w,h,r,wi,hi,ri,y,depth):
    return box(0,y+depth/2,top,w,depth,h,r,'Y').cut(box(0,y+depth/2,top,wi,depth+1,hi,ri,'Y'))
assembly=c.Assembly(name='J303_ATP13_6PA_BM01_REFERENCE')
grey=c.Color(.73,.755,.78)
gold=c.Color(.91,.68,.23)
red=c.Color(.86,.092,.068)
def add(obj,name,color=grey):
    assert obj.val().isValid(),name
    assembly.add(obj,name=name,color=color)
# Rear face with the vertical shoulder relieved over the PCB, reinforcing webs
# and paired blind screw bosses. Panel screw axes are 47.90 mm apart.
body=hexagon(0,10.8,12.7).faces('|Y').edges().fillet(.32)
body=body.cut(hexagon(1.4,9.8,8.9))
body=body.union(box(0,14.75,top,57,7.9,1.3)).union(box(0,14.75,32,1.3,7.9,7))
body=body.union(box(0,14.75,16.8,25,7.9,25,3.8,'Y'))
body=body.cut(box(0,14.55,16.8,22.8,8.3,22.7,3.0,'Y'))
for s in [-1,1]:
    body=body.union(axial(s*23.95,8.85,top,4.1,10.1))
    body=body.cut(axial(s*23.95,12.25,top,1.55,13.2))
    body=body.union(axial(s*17.5,8.4,27.4,3.25,10.4)).cut(axial(s*17.5,8,27.4,1.4,9.5))
    body=body.union(box(s*16,14.75,top,10,7.9,1.3))
body=body.cut(box(0,9,1,72,19,9.8))
# Uncompressed red flange seal. Gasket section and recess are illustrative.
seal=hexagon(.95,23.5,1.02).cut(box(0,24,top,32.2,4,28.55,8.6,'Y'))
for x in [-23.95,23.95]:
    seal=seal.cut(axial(x,23,top,1.88,2))
seal=seal.faces('<Y').edges().fillet(.37)
add(seal,'Silicone_flange_seal',red)
# Recessed face and projecting key A hood. Latch is to the left viewed from outside.
hood=ring(29.65,26.9,7.32,23.36,20.55,4.22,23.5,18.32).edges('<Y').fillet(.3)
hood=hood.union(box(-15.45,32.85,top,6.15,18.7,13.15,1.5,'Y'))
hood=hood.cut(box(-13.1,33.45,top,8,19,10.1,.65,'Y'))
hood=hood.union(box(-16.45,32.85,top,1.55,18.7,5.4,.35,'Y'))
hood=hood.union(box(-14.85,32.85,top,2.3,18.7,8.6,.28,'Y'))
hood=hood.cut(box(-13.5,33.75,top,2.7,18.1,3.9,.25,'Y'))
hood=hood.cut(box(0,41.65,top,23.9,2.1,21.25,4.45,'Y'))
hood=hood.cut(seal)
body=body.union(hood)
body=body.union(ring(21.5,18.9,3.55,19.55,16.95,2.6,23.5,2.85))
add(ring(23.32,20.52,4.20,21.52,18.92,3.58,23.5,3.55),'Mating_seal_retainer',red)
# Visible rear contact guides.
for x in (-6.7,0,6.7):
    for z,d in [(23.35,1.15),(13.15,8.1)]:
        body=body.union(box(x,(d+18.8)/2,z-3.46,5.8,18.8-d,3.7,.48,'Y'))
        body=body.cut(axial(x,17.9,z,1.19,6.6))
add(body,'Key_A_receptacle')
# Mounting foot, with 28.05 mm hole spacing. Feet sit on Z=0.
base=box(0,0,2.85,37.05,9,1.9,4.499)
base=base.union(box(0,7.55,2.85,20.5,11.5,1.9,2.1))
base=base.union(box(0,14.45,2.85,36.2,7.9,1.9,1.3))
base=base.union(box(0,15.55,4.8,22,5.9,2.2,.9))
for x in [-14.025,14.025]:
    base=base.union(post(x,0,0,3.35,2.1)).cut(post(x,0,-.1,2.79/2,4.1))
for x in [-6.7,0,6.7]:
    for y in [0,7]:
        base=base.union(post(x,y,3.6,2.21,3.70)).cut(post(x,y,1.78,1.19,6.1))
add(base,'Pin_spacer')
for n,x,y in [(1,-6.7,0),(2,0,0),(3,6.7,0),(4,6.7,7),(5,0,7),(6,-6.7,7)]:
    z,r=(23.35,6.2) if y==0 else (13.15,3.3)
    path=(W('YZ',origin=(x,0,0)).moveTo(-y,-3.7).lineTo(-y,z-r)
         .threePointArc((-y-r+r/sqrt(2),z-r+r/sqrt(2)),(-y-r,z)).lineTo(-37.85,z))
    pin=W('XY',origin=(x,-y,-3.7)).circle(1.19).sweep(path)
    pin=pin.faces('<Z').edges().chamfer(.32).faces('<Y').edges().fillet(1.07)
    add(pin,'Contact_'+str(n),gold)
out=Path('ATP13-6PA-BM01-fit.step')
assembly.save(str(out))
# Validate by reading the exchanged STEP file independently of the build shapes.
solid=c.importers.importStep(str(out)).val()
assert solid.isValid()
b=solid.BoundingBox()
limits=[round(v,4) for v in (b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)]
print('limits',limits,'solids',len(solid.Solids()))
assert limits==[-30.3,30.3,-42.2,4.5,-3.7,36.5]
tails=[]
for part in solid.Solids():
    if part.BoundingBox().zmin < -3:
        face=min(part.Faces(),key=lambda f:f.Center().z)
        tails.append(tuple(round(v,4) for v in face.Center().toTuple()))
print('pins',sorted(tails))
assert sorted(tails)==[(x,y,-3.7) for x in (-6.7,0,6.7) for y in (-7,0)]
for x in (-14.025,14.025):
    assert solid.intersect(post(x,0,-1,1.39,5).val()).Volume()<1e-5
for x in (-23.95,23.95):
    assert solid.intersect(axial(x,12.26,top,1.54,13).val()).Volume()<1e-5
print('mounts OK')
