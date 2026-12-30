"""Make vector callouts on KiCad's orthogonal render and a searchable offline board viewer."""
from pathlib import Path
import csv,base64,json,html
L=Path('reports/layout')
V=L/'views'
def rows(n):return list(csv.DictReader(open(L/(n+'.csv'))))
parts={a['ref']:a for a in rows('parts')}
pins={k:[] for k in parts}
for p in rows('pads'):
 if p['pad']:pins[p['ref']].append([p['pad'],p['net'],p['x_mm'],p['y_mm']])
def callouts(side,points):
    img=base64.b64encode((V/(side+'.png')).read_bytes()).decode()
    title='Component side' if side=='top' else 'Solder side'
    sub='Looking down on F.Cu' if side=='top' else 'Viewed from below  /  X reversed'
    color='#166269' if side=='top' else '#315b85'
    out=['<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 1660 1090" width="1660" height="1090" font-family="Helvetica Neue,Helvetica,sans-serif" fill="#142e38">',
    '<rect width="1660" height="1090" fill="#f3f5f5"/><rect x="1172" width="488" height="1090" fill="#fff"/>',
    f'<text x="48" y="53" fill="{color}" font-weight="bold" font-size="17" letter-spacing="2">SCFE27    /    MOTHERBOARD    •    REV A</text><text x="48" y="111" font-size="45" font-weight="bold">{title}</text>',
    f'<text x="1120" y="106" font-size="21" text-anchor="end">{sub}   ·   274 × 166 mm</text>',
    f'<image x="-29" y="44" width="1220" height="946.55" xlink:href="data:image/png;base64,{img}"/>',
    '<text x="1208" y="60" font-weight="bold" font-size="19" fill="#ad4516" letter-spacing="1">ENGINEERING REVIEW</text><path stroke="#b2c3c8" d="M1208 81H1620"/>']
    def pos(x,y):
        return 581+(x-137)*3.818*(1 if side=='top' else -1),517.28+(y-83)*3.82
    if side=='top':
        for key in ['J102','J302','J304','U403']:
            d=parts[key];x,y=pos(float(d['left']),float(d['top']));x1,y1=pos(float(d['right']),float(d['bottom']))
            out.append(f'<rect x="{x}" y="{y}" width="{x1-x}" height="{y1-y}" fill="#f8bc61" fill-opacity=".23" stroke="#e99b30" stroke-width="2" stroke-dasharray="7 4"/>')
        out.append('<text x="48" y="1013" fill="#99510f" font-size="18">J303 uses a drawing-based fit model. Amber boxes mark J102, J302, J304 and U403.</text>')
    else:
        out.append('<text x="48" y="1013" fill="#425c67" font-size="18">Numbers identify inspection areas. All fitted components are on the opposite face.</text>')
    for i,(x,y,dx,dy,name,note) in enumerate(points,1):
        u,v=pos(x,y);a=u+dx;b=v+dy;h=134+86*(i-1)
        out.append(f'<path d="M{u} {v}L{a} {b}" stroke="#fff" stroke-width="3"/><circle cx="{u}" cy="{v}" r="4.5" fill="white" stroke="{color}" stroke-width="2"/>')
        for cx,cy in [(a,b),(1227,h)]:
            out.append(f'<circle cx="{cx}" cy="{cy}" r="17" fill="{color}" stroke="#fff" stroke-width="2.3"/><text x="{cx}" y="{cy+6}" text-anchor="middle" fill="#fff" font-size="17" font-weight="bold">{i}</text>')
        out.append(f'<text x="1260" y="{h+1}" font-weight="bold" font-size="21">{html.escape(name)}</text><text x="1260" y="{h+29}" font-size="17" fill="#45606a">{html.escape(note)}</text>')
    out.append('<text x="48" y="1052" fill="#415964" font-size="18">Main harness edge below    /    KiCad 10.0.6    /    See mechanical.svg for dimensions and provisional wall geometry</text></svg>')
    (V/(side+'-annotated.svg')).write_text(''.join(out))
callouts('top',[
 (38,67,48,-55,'U201  ·  STM32','Internal ADC and local oscillator'),
 (5.5,71,-37,-38,'J206  ·  Debug','Allow vertical access above SWD'),
 (4.3,85.75,-34,35,'J207  ·  USB-C','Left entry with U223 protection'),
 (7,132,-40,-32,'J302  ·  Service','Check latch and cable exit to left'),
 (85,7,0,-64,'J304  ·  LEM','CH1 hardware and CH2 telemetry'),
 (123,33,58,-41,'BSPD  ·  TP1–TP9','Check reference and brake threshold'),
 (178,30,70,-30,'K106 → K105 → K104 → K107','Shutdown contacts and reset guard'),
 (233,10,18,-69,'J102  ·  Reset','Vertical plug near status indicators'),
 (93,157,0,71,'J301  ·  Vehicle','24 + 40 positions, seat Y172.24 mm'),
 (227,155.6,0,74,'J303  ·  GLV and cooling','6 positions, seat Y179.10 mm')])
callouts('bottom',[
 (227,162.6,-34,60,'Pump feed  ·  J303.5–6','Separate source fuse required'),
 (233.7,155.6,-50,-30,'Fan  ·  J303.3–4','Measure return offset to J303.2'),
 (220.3,147.2,45,-28,'Main input  ·  F400','Check contact and barrel heating'),
 (180,156,43,58,'F404–F409  ·  Holder bank','Check wetting of all spring legs'),
 (143.3,150.2,-30,-49,'J301.53  ·  Shutdown','Inspect HVIL transition barrels'),
 (93,157,0,74,'J301  ·  Numbered pins','Confirm the harness crosswalk'),
 (187,34,-58,-27,'Relay contact links','Parallel outer pours for current sharing'),
 (5.5,71,39,-30,'J206  ·  SWD','Check In2 return region at left edge'),
 (39,68,-49,-49,'U201  ·  Controller underside','Review transitions near analog inputs'),
 (267,7,-25,-61,'H2  ·  Grounded mounting','All four holes can bond to chassis')])
lookup={k:[v['value'],v['library'],*[float(v[i]) for i in 'x_mm y_mm angle left top right bottom'.split()],v['model_found']=='True',pins[k]] for k,v in parts.items()}
(L/'review.html').write_text(Path(__file__).with_name('viewer.html').read_text().replace('/*PARTS*/',json.dumps(lookup,ensure_ascii=False).replace('</','<\\/')))
