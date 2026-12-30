"""First-order DC sensitivity on KiCad SVG plots with 4-neighbour sheet conductances.
Run in project directory. Requires rsvg-convert and Python with numpy, scipy, pillow.
See power-review.md for assumptions. This is not a thermal or field solver.
"""
import argparse,subprocess,json,math,collections,csv,re
from pathlib import Path
import numpy as np
from scipy import ndimage as nd, sparse as sp
from scipy.sparse.linalg import spsolve
from PIL import Image
pr=argparse.ArgumentParser()
pr.add_argument('--workspace',type=Path,required=True)
pr.add_argument('--pcb',type=Path,default=Path('Motherboard.kicad_pcb'))
pr.add_argument('--size',type=float,nargs=2,default=[274,166])
pr.add_argument('--offset',type=float,nargs=2,default=[0,0])
pr.add_argument('--px',type=int,default=10,help='pixels/mm')
pr.add_argument('--outer-um',type=float,default=35,help='outer layer micrometres for sensitivity')
pr.add_argument('--reuse',action='store_true',help='Use pre-exported files from workspace')
pr.add_argument('--output',type=Path,default=Path('reports/layout/power-dc.csv'))
pr.add_argument('--main-only',action='store_true',help='Only main, pump and fan loop')
pr.add_argument('--select',default='',help='Optional comma-separated source designators')
a=pr.parse_args()
w=a.workspace;w.mkdir(parents=True,exist_ok=True)
K=Path('/Applications/KiCad/KiCad.app/Contents')
py=K/'Frameworks/Python.framework/Versions/Current/bin/python3'
layers=['F.Cu','In1.Cu','In2.Cu','B.Cu']
S=a.px; W,H=(round(n*S) for n in a.size)
if not a.reuse:
    subprocess.run([str(py),str(Path(__file__).with_name('power_extract.py')),str(a.pcb),str(w/'power-coords.json'),*map(str,a.size+a.offset)],check=True,stdout=subprocess.DEVNULL)
    subprocess.run([str(K/'MacOS/kicad-cli'),'pcb','export','svg','--layers',','.join(layers),'--mode-multi','--page-size-mode','2','--exclude-drawing-sheet','--drill-shape-opt','2','--check-zones','-o',str(w)+'/',str(a.pcb)],check=True)
d=json.loads((w/'power-coords.json').read_text())
masks=[]
for l in layers:
    svg=w/f"{a.pcb.stem}-{l.replace('.','_')}.svg"
    extent=re.search(r'viewBox="0.0000 0.0000 ([0-9.]+) ([0-9.]+)"',svg.read_text()[:1200])
    assert extent and all(abs(float(v)-k)<.05 for v,k in zip(extent.groups(),a.size)), 'Set --size to exact board dimensions'
    png=svg.with_suffix('.png')
    subprocess.run(['rsvg-convert','--background-color','white','--width',str(W),'--height',str(H),'-o',str(png),str(svg)],check=True)
    masks.append(np.asarray(Image.open(png).convert('L'))<191)
pads=collections.defaultdict(list)
for n,r,x,y,b,h,drill in d['pads']: pads[r].append((n,x,y,b,h,drill))
rho=1.724e-5*(1+.00393*(85-20))    # ohm mm
# A 1.6 mm board approximated by these conductive centre spacings in mm.
z=[0,.21,1.39,1.6]
via_rows=[]
def solve(src,dst):
    origin=src.split('+'); dest=dst.split('+')
    if any(k not in pads for k in origin+dest):return None
    net=pads[origin[0]][0][0]
    contacts=[]; links=[]; studs={}
    for k,r in enumerate([origin,dest]):
        for ref in r:
            for n,x,y,b,h,hole in pads[ref]:
                assert n==net,(ref,n,net)
                contacts.append((x,y,b,h,hole,k))
    # Limit the plane domain to avoid effectively shorting remote branch contacts together.
    # Both copper faces and both inner layers remain available within this window.
    if net in ['GND','/LV_12V']:
        pad=6.0
        x0=max(0,int(S*(min(t[0] for t in contacts)-pad)))
        x1=min(W,int(S*(max(t[0] for t in contacts)+pad)))
        y0=max(0,int(S*(min(t[1] for t in contacts)-pad)))
        y1=min(H,int(S*(max(t[1] for t in contacts)+pad)))
    else:
        x0,y0,x1,y1=0,0,W,H
    # Through-hole pads other than terminals are treated as equipotential within each layer.
    for n,r,x,y,b,h,hole in d['pads']:
        if n==net and hole and r not in origin+dest and x0<x*S<x1 and y0<y*S<y1:
            contacts.append((x,y,b,h,hole,None))
    for n,x,y,hole in d['vias']:
        if n==net and x0<x*S<x1 and y0<y*S<y1:contacts.append((x,y,0,0,hole,None))
    # Place via/electrode nodes at the edges of plated barrels or centre 70% of SMD pads.
    count=2
    for l,mask in enumerate(masks):
        crop=mask[y0:y1,x0:x1]
        ids,_=nd.label(crop)
        owners=[];wanted=set()
        for j,(x,y,b,h,hole,el) in enumerate(contacts):
            if not hole and l!=0:continue
            xx,yy=x*S-x0,y*S-y0
            dx=(hole/2+.13)*S if hole else max(b*.35*S,.51)
            dy=(hole/2+.13)*S if hole else max(h*.35*S,.51)
            ix=np.arange(max(0,math.floor(xx-dx)),min(crop.shape[1],math.ceil(xx+dx)))
            iy=np.arange(max(0,math.floor(yy-dy)),min(crop.shape[0],math.ceil(yy+dy)))
            u,v=np.meshgrid(ix,iy)
            if hole:
                radius=np.hypot(u+.5-xx,v+.5-yy)
                keep=(radius>=hole*S/2-.05)&(radius<=dx)
            else:keep=(abs(u+.5-xx)<=dx)&(abs(v+.5-yy)<=dy)
            keep&=crop[v,u]
            if not np.any(keep):continue
            active=ids[v[keep],u[keep]]
            chosen=int(np.bincount(active).argmax())
            wanted.add(chosen)
            if el is None:
                node=count;count+=1
                studs.setdefault(j,[]).append((l,node,hole))
            else:node=el
            owners.append((u[keep][active==chosen],v[keep][active==chosen],node))
        if not wanted:continue
        sel=np.zeros(ids.max()+1,dtype=bool); sel[list(wanted)]=True
        which=sel[ids]
        if which.sum()>650000:raise RuntimeError(f'Unexpected region {net} layer {l}, check raster scale and plot')
        area=np.where(which)
        if not len(area[0]):continue
        ys,xs=area[0].min(),area[1].min()
        which=which[ys:area[0].max()+1,xs:area[1].max()+1]
        q=np.full(which.shape,-1,np.int32)
        for u,v,node in owners:q[v-ys,u-xs]=node
        free=(q==-1)&which
        q[free]=np.arange(count,count+free.sum());count+=free.sum()
        for i,o in [(q[:,:-1],q[:,1:]),(q[:-1],q[1:])]:
            keep=(i>=0)&(o>=0)&(i!=o)
            if np.any(keep):
                links.append((i[keep],o[keep],np.full(keep.sum(),(a.outer_um*.001 if l in [0,3] else .0152)/rho),l))
    tap=[]
    for vs in studs.values():
        for (l1,i,hole),(l2,j,_) in zip(vs,vs[1:]):
            # 18 micrometres assumed plating.
            g=math.pi*hole*.018/(rho*(z[l2]-z[l1]))
            links.append((np.array([i]),np.array([j]),np.array([g]),4))
            tap.append((i,j,g,hole))
    if not links:return (net,None)
    I,J,G=[np.concatenate([t[k] for t in links]) for k in range(3)]
    A=sp.coo_matrix((G,(I,J)),shape=(count,count)).tocsr()
    A=A+A.T
    _,lab=sp.csgraph.connected_components(A,directed=False)
    if lab[0]!=lab[1]:return (net,None)
    # Set sink to zero, inject 1 A at source.
    keep=lab==lab[0];keep[1]=False
    L=sp.diags(A.sum(axis=1).A1,format='csr')-A
    b=np.zeros(count);b[0]=1
    V=np.zeros(count); V[keep]=spsolve(L[keep,:][:,keep].tocsc(),b[keep])
    loss=G*(V[I]-V[J])**2
    assert abs(V[0]-loss.sum())<1e-8
    via=max([abs(V[i]-V[j])*g for i,j,g,h in tap if h<.7] or [0])
    for key,vs in studs.items():
        x,y=contacts[key][:2]
        for (l1,i,hole),(l2,j,_) in zip(vs,vs[1:]):
            if hole>=.7:continue
            fraction=abs(V[i]-V[j])*math.pi*hole*.018/(rho*(z[l2]-z[l1]))
            if fraction>.005:
                via_rows.append([net,src,dst,x,y,hole,layers[l1],layers[l2],round(fraction,5)])
    return net,V[0]*1e3,via,int(keep.sum())
main=[
  ('J303.1','F400.1',[8,12,15,25]),
  ('F400.2','Q401.2',[8,12,15,25]),
  ('Q401.3','R401.1',[8,12,15,25]),
  ('R401.2','F430.1',[5,6,8,10,20]),
  ('F430.2','U403.15',[5,6,8,10,20]),
  ('U403.8+U403.9+U403.10+U403.12+U403.13+U403.14','J303.3',[5,6,8,10,20]),
  ('J303.4','J303.2',[5,6,8,10,20]),
  ('J303.5','J303.6',[6,7,15,25])]
branches=[
  ('R401.2','F411.1',[1,2.31,4]),('R401.2','F410.1',[.1,.2]),('R401.2','F412.1',[2.25,3]),
  ('R401.2','F409.1',[1,2,3.9]),('R401.2','F404.1',[2,4,5]),('R401.2','F406.1',[1,2,3]),('R401.2','F407.1',[1,2,3]),
  ('F410.2','F401.8+F401.9',[.1,.2]),('F411.2','F402.8+F402.9',[.1,.2]),
  ('F411.2','F403.8+F403.9',[.75,1.5]),('F411.2','F405.1+F405.2+F405.5',[2.5,5]),
  ('F412.2','F408.1+F408.2+F408.5',[2.25,4.5]),('F404.2','J301.20',[2,4,5]),
  ('F406.2','J301.42',[1,2,3]),('F407.2','J301.51',[1,2,3]),
  ('F401.23+F401.24','J301.1',[.1,.2]),('F402.23+F402.24','J301.4',[.1,.2]),
  ('F403.23+F403.24','J301.18',[.75,1.5]),('F405.15+F405.17+F405.18','J301.25',[2.5,5]),
  ('F408.15+F408.17+F408.18','J301.58+J301.59',[2.25,4.5]),
  ('F409.2','K106.4',[1,2,3.9]),('K106.5','K105.4',[1,2,3.9]),
  ('K105.5','K104.4',[1,2,3.9]),('K104.5','K107.4',[1,2,3.9]),
  ('K107.5','J301.53',[1,2,3.9])]
if not a.select and not a.main_only and a.outer_um==35:
    route_bins=collections.Counter()
    watched={pads[s.split('+')[0]][0][0] for s,_d,_c in main+branches if s.split('+')[0] in pads}
    for n,l,width,length in d['tracks']:
        if n in watched:route_bins[n,l,width]+=length
    with a.output.with_name(a.output.stem+'-tracks.csv').open('w') as g:
        tr=csv.writer(g)
        tr.writerow(['Net','Layer','Width_mm','All_segments_sum_mm'])
        for (n,l,width),length in sorted(route_bins.items()):
            tr.writerow([n,l,width,round(length,4)])
with a.output.open('w') as f:
    csvout=csv.writer(f)
    csvout.writerow(['Net','Source','Sink','Outer_um','Pitch_mm','Mesh_nodes','R_mOhm_at_85C','Test_A','Drop_mV','Loss_mW','Max_via_segment_A'])
    for src,dst,currents in (main if a.main_only else main+branches):
        if a.select and src.split('+')[0] not in a.select.split(','):continue
        result=solve(src,dst)
        if not result:raise ValueError(f'Missing endpoint {src} or {dst}')
        print(src,dst,result,flush=True)
        if result[1] is None:
            csvout.writerow([result[0],src,dst,a.outer_um,1/S,0,'unresolved'])
            continue
        n,r,v,nodes=result
        for current in currents:
            csvout.writerow([n,src,dst,a.outer_um,1/S,nodes,round(r,5),current,round(current*r,4),round(current**2*r,4),round(current*v,4)])

if not a.select and not a.main_only and a.outer_um==35:
    with a.output.with_name(a.output.stem+'-vias.csv').open('w') as g:
        out=csv.writer(g)
        out.writerow(['Net','Source','Sink','X_mm','Y_mm','Drill_mm','Layer_1','Layer_2','Fraction_at_1A'])
        out.writerows(via_rows)
