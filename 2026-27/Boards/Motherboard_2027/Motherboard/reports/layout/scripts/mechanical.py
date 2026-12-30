"""Create mechanical.svg and port-hole CSV directly from the installed project.
Use the KiCad 10 Python executable from the Motherboard directory.
Dimension callouts and proposed enclosure geometry apply only to this placement.
"""
import pcbnew as k, math, csv, json
from pathlib import Path
from html import escape
L=Path('reports/layout')
pcb=k.LoadBoard('Motherboard.kicad_pcb')
def xy(p):return tuple(q/1e6 for q in p)
parts={f.GetReference():f for f in pcb.GetFootprints()}
def bbox(f):
    b=f.GetBoundingBox(False,False)
    return [*xy(b.GetOrigin()),*xy(b.GetEnd())]
check={'H1':(7,7,0),'H2':(267,7,0),'H3':(267,159,0),'H4':(7,159,0),
       'J301':(93,157,0),'J303':(227,155.6,0),'J302':(7,132,90),'J304':(85,7,0),
       'J206':(5.5,71,90),'J207':(4.3,85.75,-90),'J102':(233,10,0),'C428':(246,131.5,0)}
for r,expect in check.items():
    f=parts[r]
    assert math.dist([*xy(f.GetPosition()),f.GetOrientationDegrees()], expect)<.00001,r+' moved, update engineering annotations'
assert math.dist(xy(pcb.GetBoardEdgesBoundingBox().GetEnd()),(274,166))<.05
holes=[]
for r in check:
    for p in parts[r].Pads():
        if p.GetDrillSize().x:
            holes.append([r,p.GetNumber(),'NPTH' if p.IsNPTHWithNoCopper() else 'PTH',
                          *xy(p.GetPosition()),*xy(p.GetDrillSize()),p.GetOrientationDegrees(),p.GetNetname()])
with (L/'port-holes.csv').open('w',newline='') as out:
    writer=csv.writer(out)
    writer.writerow(['reference','pad','plating','X_mm','Y_mm','drill_x_mm','drill_y_mm','degrees','net'])
    writer.writerows(holes)
C='#10334a';G='#087165';B='#24648e';A='#ac4816';M='#527080';LITE='#e8eff2';W='#ffffff'
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1800" height="1790" viewBox="0 0 1800 1790"><title>SCFE27 motherboard panel and mounting review</title>',
   '<rect width="1800" height="1790" fill="white"/><g font-family="Arial, Helvetica, sans-serif">']
def p(x,y):return f'{x:.3f},{y:.3f}'
def dash(q):return ' stroke-dasharray="8 5"' if q else ''
def line(x,y,a,b,c=M,w=1.4,d=False):
    s.append(f'<line x1="{x}" y1="{y}" x2="{a}" y2="{b}" stroke="{c}" stroke-width="{w}"{dash(d)}/>')
def txt(x,y,t,z=17,c=C,m='start',weight=400,rot=0):
    s.append(f'<text x="{x}" y="{y}" text-anchor="{m}" font-size="{z}" fill="{c}" font-weight="{weight}" transform="rotate({rot} {x} {y})">{escape(t)}</text>')
def box(x,y,u,v,c=C,fill='none',w=1.6,d=False,r=0):
    s.append(f'<rect x="{x}" y="{y}" width="{u-x}" height="{v-y}" rx="{r}" stroke="{c}" fill="{fill}" stroke-width="{w}"{dash(d)}/>')
def circ(x,y,r,c=C,fill='none',w=1.4,d=False):
    s.append(f'<circle cx="{x}" cy="{y}" r="{r}" stroke="{c}" fill="{fill}" stroke-width="{w}"{dash(d)}/>')
def dim(x,y,u,v,t):
    line(x,y,u,v)
    for a,b in ((x,y),(u,v)):line(a-4,b+5,a+4,b-5)
    if y==v:txt((x+u)/2,y-7,t,16,M,'middle',600)
    else:txt(x+18,(y+v)/2,t,16,M,'middle',600,-90)
def note(x,y,title,*lines):
    txt(x,y,title,19,G,'start',700)
    for i,t in enumerate(lines):txt(x,y+(i+1)*23+5,t,16,C)
def b(x,y,u,v,*args,**kw):box(X(x),Y(y),X(u),Y(v),*args,**kw)
def bl(x,y,u,v,*args):line(X(x),Y(y),X(u),Y(v),*args)
def bt(x,y,t,z=16,c=C,wt=600):txt(X(x),Y(y),t,z,c,'middle',wt)
def bc(x,y,r,*args):circ(X(x),Y(y),r*4,*args)
X=lambda x:165+4*x
Y=lambda y:218+4*y
txt(38,48,'SCFE27   /   MOTHERBOARD',19,G,'start',700)
txt(38,89,'Connector fit and mounting',38,C,'start',700)
txt(1756,54,'REVIEW ONLY     •     DIMENSIONS IN mm',18,A,'end',700)
txt(1756,85,'Provisional enclosure     /     Do not machine from this view',18,M,'end',500)
line(38,112,1762,112,C,2)
txt(39,150,'01   COMPONENT SIDE',18,G,'start',700)
txt(1758,150,'Origin at top left     /     X right     /     Y down     /     Z above F.Cu',17,M,'end',600)
dim(X(0),181,X(274),181,'274')
for x in [0,274]:line(X(x),175,X(x),Y(0))
dim(X(280),Y(0),X(280),Y(166),'166')
for y in [0,166]:bl(274,y,282,y)
b(0,0,274,166,C,'#f6fbfc',2.8)
for r,f in parts.items():
    if r in check:continue
    x,y,u,v=bbox(f)
    b(x,y,u,v,'#cad8df','#e3ecef',.55)
for r,n in [('H1',1),('H2',2),('H3',3),('H4',4)]:
    x,y,a=check[r]
    bc(x,y,5,A,'#fffaf4',1.2,True)
    bc(x,y,2.8,G,'#beebe6')
    bt(x+(8 if x<100 else -8),y+1.4,r,15,C)
for r in ['F400','F404','F406','F407','F409','F410','F411','F412','F430']:
    x,y,u,v=bbox(parts[r]);b(x,y,u,v,G,'#cee9e4',1.5)
    txt(X((x+u)/2),Y((y+v)/2)+4,r,13,G,'middle',700,-90 if v-y>u-x else 0)
bc(248.5,131.5,5.25,A,'#fff0dd',1.8)
bt(248.5,132.7,'C428',12,A)
bl(249,125.7,254.5,120,A)
bt(257,118.8,'VENT',13,A)
# Service openings at the left and rear edges are provisional. Use measured
# VRML extents where available, otherwise the supplied footprint body.
b(4.17,65.92,6.83,76.08,B,'#c6dfef')
b(2.5,65,8.5,77,B,'none',1.4,True)
b(-.75,81.28,7.15,90.22,B,'#c6dfef')
b(-31,78.75,-.75,92.75,B,'#edf6ff',1.25,True)
b(-1.92,122.425,7.99,135.575,B,'#c6dfef')
b(-31,120,-1.92,138,B,'#edf6ff',1.25,True)
b(81.425,-1.92,91.575,7.99,B,'#c6dfef')
b(79,-20,94,-1.92,B,'#edf6ff',1.25,True)
b(229.425,7.53,236.575,16.3,B,'#c6dfef')
b(228,6,238,18,B,'none',1.3,True)
bt(-15,72,'J206   ↑ Z',16,B)
bl(-3,71,2,71,B)
bt(-16,87,'← J207',17,B)
bt(-16,130,'← J302',17,B)
bt(107,-5,'J304   ↑ rear',16,B)
bt(247,13,'J102   ↑ Z',16,B)
# Drawing-derived plan geometry, including separate seat planes.
b(18.5018,151.412,167.4982,172.24,C,'#d6e3eb')
b(18.5018,167.922,167.4982,172.24,C,'#a9c5d6')
b(32.42,172.24,82.56,196.751,B,'#deedf6')
b(86.79,172.24,152.27,196.751,B,'#deedf6')
b(208.5,151.1,245.5,166.4,C,'#d6e3eb')
b(196.7,166.4,257.3,179.1,C,'#a9c5d6')
b(210,179.1,244,197.8,B,'#deedf6')
bl(0,166,274,166,G,2,True)
for ref,num,pl,x,y,dx,dy,ang,net in holes:
    c=G if pl=='PTH' else A
    if dx==dy:bc(x,y,dx/2,c,W,1.1)
    else:
        if round(ang/90)%2:dx,dy=dy,dx
        b(x-dx/2,y-dy/2,x+dx/2,y+dy/2,c,W,1,False,min(dx,dy)*2)
for x in [25.69,160.31,203.05,250.95]:bl(x,167,x,183,C,1,True)
bl(13,172.24,171,172.24,A,2.7)
bl(193,179.1,261,179.1,A,2.7)
bl(0,181.1,274,181.1,A,1.8,True)
bt(92,170.9,'J301    /    DRC23-64PAA',14,C)
bt(227,174.2,'J303    /    ATP13',15,C)
bt(8,179.7,'DATUM',13,A)
bt(57.49,190,'24 way',18,B)
bt(119.67,190,'40 way',18,B)
bt(227,190,'6 way',18,B)
for x,w,dep,l,y in [(57.49,50.9,36.45,'DRC26-24SA',196.751),(119.67,68.58,32.64,'DRC26-40SA',196.751),(227,30,34.7,'ATP06-6S',197.8)]:
    b(x-w/2,y,x+w/2,y+dep,B,'#edf6ff',1.5,True)
    bt(x,y+dep*.46,l,16,B)
    bt(x,y+dep*.71,'↓',21,B)
dim(X(167.4982),Y(191),X(196.7),Y(191),'29.20')
txt(40,1185,'Green holes use plated drills. Orange holes are unplated. Dashed blue indicates proposed plug or access space. Grey shows footprint bounds.',16,M)
note(1330,226,'Mounting and tool access',
    'Four Ø5.20 plated GND holes',
    'H1  (7, 7)         H2  (267, 7)',
    'H4  (7, 159)     H3  (267, 159)',
    'Center spacing 260 × 152',
    'Dashed rings reserve Ø10 hardware.')
note(1330,398,'PCB holes at the harness edge',
    'J301 at (93, 157)    •    64 × Ø1.45 PTH',
    'NPTH at Y157, from left to right',
    'X27.468   Ø4.50       X57.491   Ø3.60',
    'X119.670 Ø5.80       X158.532 Ø4.50',
    'J303 at (227, 155.6)    •    6 × Ø2.65 PTH',
    'Ø3.43 NPTH  X212.975 and 241.025',
    'See port-holes.csv for the full pattern.')
note(1330,616,'Common wall and two seat depths',
    'PCB edge Y166.00',
    'J301 seat Y172.24, nose Y196.75',
    'J303 seat Y179.10, nose Y197.80',
    'Trial outer wall Y181.10',
    'Provide a 6.86 step at J301.',
    'Allow for both compressed seals.')
note(1330,814,'Plug insertion and removal',
    'Outline shows the plug before insertion.',
    'Keep both DRC screws and the ATP latch',
    'accessible. Allow extra room for overmolds,',
    'backshells, wire bends and strain relief.',
    'Install and extract each plug with its',
    'neighbors present before freezing CAD.')
note(1330,1020,'Lid off for service',
    'J206 and J102 mate from above.',
    'Provide vertical fuse-puller clearance',
    'at all nine green fuse positions.',
    'Keep the C428 pressure vent clear.')
line(38,1213,1762,1213,C,2)
txt(38,1247,'02   MAIN HARNESS WALL     /     OUTSIDE LOOKING TOWARD −Y',18,G,'start',700)
Z=lambda z:1432-z*4
def wall(x,z,u,t,*args):box(X(x),Z(t),X(u),Z(z),*args)
wall(0,-10,274,43,C,'#eef4f6',1.8)
for x,cx,z,w,h,r,g,f1,f2,clr,t in [(93,93,17.018,123.95,29.97,8.36,134.62,149,38.1,5.59,'J301    •    123.95 × 29.97    •    R8.36'),
                                   (227,225.225,18.25,34.45,27.95,8,47.9,60.6,36.5,3.96,'J303')]:
    wall(x-f1/2,z-f2/2,x+f1/2,z+f2/2,A,'#ffead7',1.2,True,14)
    wall(cx-w/2,z-h/2,cx+w/2,z+h/2,B,W,2,False,r*4)
    for ph in [x-g/2,x+g/2]:
        circ(X(ph),Z(z),2*clr,C,W,1.7)
    line(X(x-g/2-6),Z(z),X(x+g/2+6),Z(z),M,1,True)
    txt(X(cx),Z(z+3),t,17,C,'middle',700)
    dim(X(x-g/2),Z(-7),X(x+g/2),Z(-7),f'{g:.2f} pitch')
line(X(0),Z(0),X(274),Z(0),G,1.6,True)
txt(X(1),Z(1),'Z0',14,G)
txt(1330,1282,'Panel features only',19,G,'start',700)
for i,t in enumerate(['J301   2 × Ø5.59 at X25.69 and 160.31','Slot and screws at Z17.02 from STEP.','J303   2 × Ø3.96 at X203.05 and 250.95','34.45 × 27.95 opening, corner R8.','Check drawing hand and 8.50 offset.','J303 Z18.25 is provisional.','Confirm both seal lands and thickness.']):
    txt(1330,1312+i*23,t,16)
line(38,1493,1762,1493,C,2)
txt(38,1529,'03   LEFT WALL     /     OUTSIDE LOOKING TOWARD +X',18,G,'start',700)
S=lambda y:165+y*6
U=lambda z:1688-z*6
box(S(0),U(21),S(166),U(-7),C,'#eef4f6',1.8)
for y,w,z,h,n in [(85.75,14,1.65,8,'J207    USB-C'),(129,18,6,15,'J302    Micro-Fit')]:
    box(S(y-w/2),U(z+h/2),S(y+w/2),U(z-h/2),B,W,2,False,8)
    line(S(y),U(z+h/2),S(y),U(16),M,1.2,True)
    txt(S(y),U(17),n,15,C,'middle',700)
box(S(65),U(19),S(77),U(0),A,'#ffead7',1.4,True)
txt(S(61),U(11),'J206   ↑ Z',16,A,'end',700)
line(S(0),U(0),S(166),U(0),G,1.6,True)
txt(S(1),U(1),'Z0',14,G)
txt(S(0),1756,'REAR    /    Y0',15,M)
txt(S(166),1756,'HARNESS    /    Y166',15,M,'end')
note(1210,1559,'Trial access apertures',
    'J207 center Y85.75   •   14 × 8 at Z1.65',
    'J302 center Y129.00   •   18 × 15 at Z6.00',
    'J206 has no side cutout. Lift the lid.',
    'Rear J304 center X86.50   •   15 × 15 at Z6.00',
    'Confirm plug shoulder travel, wall thickness and sealing',
    'on the actual enclosure before manufacture.')
s.append('</g></svg>')
(L/'mechanical.svg').write_text('\n'.join(s))
# Conservative top projections. Positive separation is geometric margin.
# Negative separation is overlap of axis-aligned rectangles.
def sep(a,b):
    x,y,u,v=a;i,j,p,q=b
    d1=max(x-p,i-u);d2=max(y-q,j-v)
    if d1<0 and d2<0:return max(d1,d2)
    return math.hypot(max(d1,0),max(d2,0))
rows=[]
D={r:bbox(f) for r,f in parts.items()}
def probe(n,kind,area):
    d,r=min((sep(area,box),r) for r,box in D.items() if r!=n)
    rows.append([n,kind,*[round(i,5) for i in area],r,round(d,5)])
for r,(x,y,a) in check.items():
    if r.startswith('H'):probe(r,'10 mm hardware square',(x-5,y-5,x+5,y+5))
    if r.startswith('J'):probe(r,'footprint bounding box',D[r])
probe('J206','trial 6x12 plug',(2.5,65,8.5,77))
probe('J102','trial 10x12 plug',(228,6,238,18))
for r in ['F400','F404','F406','F407','F409','F410','F411','F412','F430']:
    x,y,u,v=D[r];a=(x+u)/2;c=(y+v)/2
    probe(r,'holder envelope',D[r])
    for span in (8,9):
        w,h=(6,span/2) if u-x>v-y else (span/2,6)
        probe(r,'trial puller 12x'+str(span),(a-w,c-h,a+w,c+h))
with (L/'service-gaps.csv').open('w',newline='') as out:
    writer=csv.writer(out)
    writer.writerow(['reference','envelope','min_X_mm','min_Y_mm','max_X_mm','max_Y_mm','nearest','gap_mm'])
    writer.writerows(rows)
# Cross-check the existing cavity table with actual pads. Physical cavity
# validation still requires the keyed mating harness.
pins={int(t[1]):t for t in holes if t[0]=='J301' and t[1]}
checked=set()
with Path('reports/J301-DRC23-64PAA.tsv').open() as inp:
    for r in csv.DictReader(inp,delimiter='\t'):
        code=int(r['J301 pad'])
        p=pins[code]
        assert p[8].lstrip('/')==r['ECU net'] or (r['ECU net']=='NC' and p[8].startswith('unconnected-'))
        assert math.dist(p[3:5],[93+float(r['X mm']),157+float(r['Y mm'])])<.000002
        assert code==int(r['Molded cavity'])+(0 if r['Harness plug']=='DRC26-24SA' else 24)
        checked.add(code)
assert checked==set(range(1,65))
print('Mechanical review generated. 64 connector rows checked.')
