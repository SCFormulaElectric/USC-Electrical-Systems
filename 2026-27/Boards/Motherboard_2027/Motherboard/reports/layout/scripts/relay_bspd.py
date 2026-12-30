"""SCFE27 relay and BSPD transfer. Run with KiCad 10's bundled python3
from Motherboard after import_board.py. Donors and target import are read only.
Output coordinates are relative to the upper left of each cell. The outer
integration step is responsible for the final rigid transform and object IDs.
"""
from pathlib import Path
import pcbnew as k
import json,collections as C,subprocess,shutil,math,sys
L=Path('reports/layout')
K='/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'
X=L/'donor-checks'
X.mkdir(exist_ok=True)
source={'bspd':'BSPD_2027/revised/BSPD_2027.kicad_pcb','relay':'RelayBoard_V2/relayBoard.kicad_pcb'}
bounds={'bspd':(132,49,55,62),'relay':(81,32,70,63)}
def uid(t):return t.m_Uuid.AsString()
def mm(p):return [q/1e6 for q in p]
def pos(x,y):return k.VECTOR2I(int(round(x*1e6)),int(round(y*1e6)))
def pgeom(p):
    return dict(pad=p.GetNumber(),net=p.GetNetname(),at=mm(p.GetFPRelativePosition()),
                orientation=p.GetFPRelativeOrientation().AsDegrees(),size=mm(p.GetSize()),
                shape=p.GetFrontShape(),radius_mm=p.GetFrontRoundRectRadiusSize()/1e6,
                drill=mm(p.GetDrillSize()),drill_shape=p.GetDrillShape(),attribute=p.GetAttribute(),
                layers=list(p.GetLayerSet().Seq()))
def desc(f):
    return dict(reference=f.GetReference(),value=f.GetValue(),footprint=f.GetFPIDAsString(),
                side=f.GetLayerName(),at=[*mm(f.GetPosition()),f.GetOrientationDegrees()],
                pads=sorted((pgeom(p) for p in f.Pads()),key=lambda t:t['pad']))
def geom(a):return [{k:v for k,v in p.items() if k!='net'} for p in a['pads']]
def relaymap():
    # gate/bleed resistors R13/16 exchange their reference offset roles
    # in precharge. R26 still pulls Q103 up. Q112 now isolates COIL_BUS.
    a={}
    for p,seq in [('K',[4,5,6,7]),('Q',[1,3,4,9,10,11]),
                  ('D',[1,2,3,4,5,6,10,11,13,14,15,16]),
                  ('R',[5,6,7,8,9,10,11,12,17,18,22,25,26,27])]:
        for n in seq:a[p+str(n)]=p+str(n+100)
    a.update(R13='R114',R16='R113')
    return a
# Offsets only for increased 0805 courtyards around the donor anchors.
# 0603 pads aren't transplanted. Every copper endpoint is rechecked on 0805.
offsets={'R105':(124.38,50.88),'R108':(126.50,50.88),
         'R110':(122.33,61.65),'R111':(122.34,74.325),'R112':(122.18,88.72),
         'R107':(127.65,77.05),'R109':(127.66,79.18),
         'R113':(126.19,85.05),'R114':(124.10,85.05),
         'R117':(124.33,58.04),'R118':(126.45,58.04),
         'R125':(92.98,37.27),'R127':(93.01,35.14),
         'R126':(88.94,47.56),'R122':(91.73,58.015)}
fresh={'bspd':{
    'U9':(138,56.5,0),'C13':(137,51.65,0),'R44':(136.95,61.8,0),'C14':(138.85,64.2,0),
    'C16':(141,67.15,180),'U10':(138.45,75.8,0),'C15':(133.7,75.45,-90),
    'R45':(135.5,82.2,0),'R46':(135.5,84.5,180),'R47':(135.5,86.8,0),
    'R48':(140,82.2,0),'R49':(140,84.5,180)},
'relay':{
    'Q112':(91.05,51.1,0),'Q113':(85.2,52.1,0),'R153':(85.7,49.2,0),'R154':(85.7,46.9,0),
    'R151':(84.8,55.1,180),'R152':(84.8,57.4,0),
    'Q107':(132.5,78.1,180),'R128':(136,78.1,90),
    'Q108':(132.5,85.1,180),'R129':(136,85.1,90),
    'R133':(131.7,51.1,0),'R134':(131.7,53.3,180),
    'R135':(131.7,57.2,0),'R136':(131.7,59.5,180),
    'R137':(131.7,66,0),'R138':(131.7,68.3,180),
    'R139':(131.7,71.5,0),'R140':(131.7,73.8,180),
    'U101':(139.5,63.25,-90),'C103':(141.7,58.35,0),
    'R141':(145.5,61,-90),'R142':(145.9,65.1,-90),
    'U105':(135,43,180),'C107':(132.5,48.88,180),'R147':(129.95,42.75,90),
    'U106':(136.6,52,0),'C108':(139.91,51.55,-90),
    'U103':(145.1,55.6,180),'C105':(141.8,55.3,90),
    'R144':(148.4,59.2,180),'R145':(144.7,52.13,180),'R146':(148.65,55.55,-90),
    'U102':(144.5,37.5,0),'C104':(145.75,34.25,0),
    'R143':(140.7,35.7,90),'C102':(140.7,39.9,-90),
    'U104':(145.4,44.5,0),'C106':(148.8,43.55,90),
    'R148':(143.3,47.9,180),'R149':(147.5,47.9,180),'R150':(147.5,50.2,0),
    'TP101':(136,57,0),'TP102':(148.6,62.7,0),'TP103':(149,37,0),
    'TP104':(149,40,0),'TP105':(137.65,55.1,0),'TP106':(130.5,35,0),
    'TP107':(134,35,0),'TP108':(91.5,61.9,0),'TP109':(137.5,35,0)}}
def transfer(group):
    bsp=group=='bspd'
    x0,y0,w,h=bounds[group]
    def xy(x,y):return [round(x-x0,6),round(y-y0,6)]
    donor=k.LoadBoard(source[group]); donor.BuildConnectivity()
    board=k.LoadBoard(str(L/'checkpoints/import.kicad_pcb'))
    origin={f.GetReference():f for f in donor.GetFootprints()}
    mapping={r:r for r in origin if not r.startswith(('J','H')) and r not in ('R40','D5')} if bsp else relaymap()
    expected={f.GetReference() for f in board.GetFootprints() if f.GetSheetname()==('/BSPD/' if bsp else '/Relay/')} - {'H1','H2','H3','H4','R130'}
    assert set(mapping.values())|set(fresh[group])==expected,expected^(set(mapping.values())|set(fresh[group]))
    for f in list(board.GetFootprints()):
        if f.GetReference() not in expected:board.Delete(f)
    dest={f.GetReference():f for f in board.GetFootprints()}
    for f in dest.values():
        for field in f.GetFields():field.SetVisible(False)
    byold=C.defaultdict(lambda:C.defaultdict(list))
    g=dict(name=group,placements={},tracks=[],vias=[])
    audit=dict(source=source[group],destination='Motherboard.kicad_pcb',bounds=bounds[group],
               source_origin=[x0,y0],components=[],copper=[],source_planes=[])
    for r in sorted(origin):
        f=origin[r]; fdata=desc(f)
        row=dict(source=fdata)
        audit['components'].append(row)
        if r not in mapping:
            row.update(target=None,decision='exclude',reason='mounting hardware repositioned by integration' if r.startswith('H') else 'old I/O, controller or obsolete circuitry absent from this sheet')
            continue
        rr=mapping[r]; t=dest[rr]; rotation=f.GetOrientationDegrees()
        x,y=offsets.get(rr,mm(f.GetPosition()))
        t.SetPosition(pos(x,y));t.SetOrientationDegrees(rotation)
        g['placements'][rr]=[*xy(x,y),rotation]
        tdata=desc(t)
        row.update(target=tdata,decision='transfer placement' if fdata['at']==tdata['at'] else 'adjust placement for 0805 courtyard',
                   geometry_identical=geom(fdata)==geom(tdata),equal_value=f.GetValue()==t.GetValue(),
                   transform=[*xy(x,y),rotation],pin_map=[])
        if rr.startswith('K'):
            assert all(abs(a['drill'][0]-b['drill'][0])<=.000002 and a['at']==b['at'] and a['size']==b['size']
                       for a,b in zip(fdata['pads'],tdata['pads']))
        assert len(tdata['pads'])==len(fdata['pads']) and f.GetLayer()==t.GetLayer()==k.F_Cu
        for a,b in zip(fdata['pads'],tdata['pads']):
            assert a['pad']==b['pad']
            row['pin_map'].append([a['pad'],b['pad'],a['net'],b['net']])
            byold[a['net']][b['net']].append([r+'.'+a['pad'],rr+'.'+b['pad']])
        row['reason']='F.Cu orientation and numbered pads matched to anchored signal roles'
        if not row['equal_value']:row['reason']+='; live value retained'
        if not row['geometry_identical']:row['reason']+='; destination geometry used, evaluate touched pads afresh'
    for rr,(x,y,r) in fresh[group].items():
        t=dest[rr];t.SetPosition(pos(x,y));t.SetOrientationDegrees(r)
        g['placements'][rr]=[*xy(x,y),r]
        audit['components'].append(dict(source=None,target=desc(t),decision='new placement',
                                       transform=g['placements'][rr],reason='new tracking supply / window comparator' if bsp else 'new guard, monitoring or cutoff path'))
    audit['anchor_evidence']=byold
    # Exact separation at Q103 and R9. The old branch may no longer feed
    # these pins. Only old COIL_BUS remains on the diode bus. The R9
    # branch to the former reference plane must leave via a new sense tap.
    remap={a:next(iter(v)) for a,v in byold.items() if len(v)==1}
    for a,v in byold.items():
        if len(v)==1:continue
        if bsp:assert a=='5V_REF' and set(v)=={'5V_REF','LEM_5V'};remap[a]='5V_REF'
        else:assert a=='Net-(D11-A)' and set(v)=={'/Relay/PICK_SRC','/Relay/COIL_BUS'};remap[a]='/Relay/COIL_BUS'
    # Test crop includes a new In1 reference, never donor fills. Refill
    # with the project's existing clearance before pruning the graph.
    p0=pos(x0-1,y0-1);p1=pos(x0+w+1,y0+h+1)
    edge=k.PCB_SHAPE(board);edge.SetShape(k.SHAPE_T_RECT);edge.SetLayer(k.Edge_Cuts)
    edge.SetStart(p0);edge.SetEnd(p1);edge.SetWidth(k.FromMM(.05));board.Add(edge)
    z=k.ZONE(board);z.SetLayer(k.In1_Cu);z.SetNet(board.FindNet('GND'))
    z.SetLocalClearance(k.FromMM(.2));z.SetMinThickness(k.FromMM(.2));z.SetPadConnection(k.ZONE_CONNECTION_FULL)
    for q in (p0,pos(x0+w+1,y0-1),p1,pos(x0-1,y0+h+1)):z.AppendCorner(q,-1)
    board.Add(z)
    records={}; graph=donor.GetConnectivity()
    planes=[(z,layer) for z in donor.Zones() for layer in z.GetLayerSet().Seq()]
    for z,layer in planes:
        plane_pads=[p.GetParentFootprint().GetReference()+'.'+p.GetNumber() for f in origin.values() for p in f.Pads() if p.GetNetname()==z.GetNetname() and p.IsOnLayer(layer) and z.HitTestFilledArea(layer,p.GetPosition())]
        audit['source_planes'].append(dict(uuid=uid(z),layer=donor.GetLayerName(layer),net=z.GetNetname(),
            pad_contacts=sorted(plane_pads),decision='discard donor fill, re-establish supply and reference in target'))
    def stage(net,layer,a,b,width,id,entry,drill=None):
        if drill is not None:
            t=k.PCB_VIA(board);t.SetPosition(pos(*a));t.SetLayerPair(k.F_Cu,k.B_Cu)
            t.SetFrontWidth(k.FromMM(width));t.SetDrill(k.FromMM(drill))
            output=[net,*xy(*a),width,drill,id]
        else:
            t=k.PCB_TRACK(board);t.SetStart(pos(*a));t.SetEnd(pos(*b))
            t.SetLayer(board.GetLayerID(layer));t.SetWidth(k.FromMM(width))
            output=[net,layer,*xy(*a),*xy(*b),width,id]
        t.SetNet(board.FindNet(net));board.Add(t)
        entry.update(target_net=net,candidate=output,decision='eligible')
        records[uid(t)]=(entry,t,output)
    for t in sorted(donor.GetTracks(),key=uid):
        assert t.GetClass() in ('PCB_TRACK','PCB_VIA')
        old=t.GetNetname();via=t.GetClass()=='PCB_VIA'
        layer='through' if via else t.GetLayerName()
        a=mm(t.GetStart());b=mm(t.GetEnd())
        width=(t.GetFrontWidth() if via else t.GetWidth())/1e6
        entry=dict(uuid=uid(t),source_net=old,layer=layer,start=a,end=b,width=width,length_mm=0 if via else t.GetLength()/1e6,
                   adjacent_copper=sorted(uid(item) for item in graph.GetConnectedTracks(t)),
                   pad_contacts=sorted(p.GetParentFootprint().GetReference()+'.'+p.GetNumber() for p in graph.GetConnectedPads(t)),
                   plane_contacts=sorted(uid(z) for z,ly in planes if old==z.GetNetname() and t.IsOnLayer(ly) and any(z.HitTestFilledArea(ly,p) for p in (t.GetStart(),t.GetEnd()))))
        audit['copper'].append(entry)
        if via:entry.update(drill=t.GetDrillValue()/1e6)
        reason=None
        if old not in remap:reason='no retained pad mapping'
        elif len(byold[old][remap[old]])<2:reason='only one endpoint survives, remote driver or harness changed'
        elif not all(x0+.4<=x<=x0+w-.4 and y0+.4<=y<=y0+h-.4 for x,y in (a,b)):reason='outside module boundary'
        elif bsp and old=='5V_REF' and 157.4<=a[0]<=158.6 and 74.9<=a[1]<=75.7:reason='R9.1 changed to LEM_5V, isolate from 5V_REF'
        elif not bsp and old=='Net-(D11-A)' and min(a[0],b[0])<93.0:reason='Q103.3 is upstream of the new cutoff Q112'
        elif via and old=='GND' and not entry['adjacent_copper']:reason='legacy plane stitching or controller via-in-pad'
        elif via and any(p.HitTest(t.GetPosition(),int(t.GetDrillValue()/2+.085e6)) for f in dest.values() for p in f.Pads()):reason='drill too close to target pad'
        if reason:entry.update(decision='reject',reason=reason);continue
        stage(remap[old],layer,a,b,width,uid(t),entry,t.GetDrillValue()/1e6 if via else None)
    def new(net,layer,width,*pts):
        for a,b in zip(pts,pts[1:]):
            label=f'new:{group}:{net}:{len(records)}'
            stage(net,layer,a,b,width,label,{})
    def via_new(net,point,diam=.6,drill=.3):
        stage(net,'through',point,point,diam,f'new:{group}:{net}:{len(records)}',{},drill)
    if bsp:
        new('5V_REF','In2.Cu',.36,(157,60),(157,62),(159.5,64.5),(161,64.5),(161,72.5),(163.195,74.695),(163.5,74.695),(170,74.695),(172.195,72.5),(175,72.5),(177,74.5),(177,75),(177,85),(174.8,87.2),(174.8,92.885),(176.3,94.385))
        new('5V_REF','In2.Cu',.36,(177,74.5),(182,74.5))
        new('5V_REF','In2.Cu',.36,(146,75),(152,75),(153.7,73.3),(160.2,73.3),(161,72.5))
        new('5V','F.Cu',.54,(170.36,59.17),(170.74,59.55),(172.5,59.55),(174.5,59.55),(176.5,59.55))
        # Replaces the old BRAKE_RAW connector barrel; CH1 remains
        # a continuous trace with TP4 and R3 plus the added input filter.
        via_new('BRAKE_RAW',(151.86,69.5))
        new('LEM_CH1','F.Cu',.25,(148.86,63.5),(148.86,63.64))
        new('LEM_CH1','F.Cu',.25,(141.95,67.15),(143.85,67.15),(144,67))
        new('VP','F.Cu',.4,(136.095,53.9),(136.095,51.65))
        new('LEM_5V','F.Cu',.45,(136.095,59.1),(136.095,60.55),(139.905,60.55),(139.905,59.1))
        new('LEM_5V','F.Cu',.45,(136.095,60.55),(136.095,61.8))
        new('Net-(C14-Pad1)','F.Cu',.4,(137.8625,61.8),(137.8625,64.2))
        new('VP','F.Cu',.4,(133.7,74.5),(135.975,74.5))
    # Fixed provisional board for DRC. No parity here as this crop has
    # only the relevant sheet. Full parity is required after integration.
    scratch=X/group;scratch.mkdir(exist_ok=True)
    bpath=scratch/(group+'.kicad_pcb')
    shutil.copy('Motherboard.kicad_pro',bpath.with_suffix('.kicad_pro'))
    for i in range(40):
        k.SaveBoard(str(bpath),board)
        report=scratch/'drc.json'
        subprocess.run([K,'pcb','drc','--refill-zones','--all-track-errors','--format','json','-o',str(report),str(bpath)],check=True,stdout=subprocess.PIPE)
        data=json.loads(report.read_text())
        if i==0:shutil.copy(report,scratch/'initial-drc.json')
        offenders={}
        for v in data['violations']:
            if v['type'] not in ['track_dangling','via_dangling','clearance','hole_clearance','shorting_items','tracks_crossing','hole_to_hole','solder_mask_bridge']:continue
            ids=[x['uuid'] for x in v['items'] if x['uuid'] in records and records[x['uuid']][0]['decision']=='eligible']
            if ids:
                # Preserve the uninterrupted legacy branch where new taps
                # or endpoint geometries collide. Re-route missing links.
                victim=min(ids,key=lambda i:(not records[i][2][-1].startswith('new:'),records[i][0].get('length_mm',0),records[i][2][-1]))
                offenders[victim]=v['type']
        if i==0 or not offenders:
            print(group,i,len(offenders),len(data['unconnected_items']),C.Counter(v['type'] for v in data['violations']))
        if not offenders:break
        for key,reason in offenders.items():
            row,t,_=records[key];row.update(decision='reject',reason='cropped KiCad DRC: '+reason)
            board.Delete(t)
        for _ in range(60):
            board.BuildConnectivity()
            con=board.GetConnectivity()
            drop=[t for t in board.GetTracks() if not (t.GetClass()=='PCB_VIA' and t.GetNetname()=='GND') and con.TestTrackEndpointDangling(t,True)]
            if not drop:
                # A stub shorter than the via radius is not always a
                # KiCad dangling warning. Require distinct terminal
                # landings, or a real GND pad with an In1 via.
                unexplored={uid(t):t for t in board.GetTracks()}
                while unexplored:
                    stack=[next(iter(unexplored))]
                    component=[];pads=set();isref=False
                    while stack:
                        key=stack.pop()
                        t=unexplored.pop(key,None)
                        if not t:continue
                        component.append(t)
                        if t.GetClass()=='PCB_VIA' and t.GetNetname()=='GND':isref=True
                        stack.extend(uid(v) for v in con.GetConnectedTracks(t))
                        pads.update(uid(v) for v in con.GetConnectedPads(t))
                    if len(pads)+int(isref)<2:drop.extend(component)
                if not drop:break
            for t in drop:
                records[uid(t)][0].update(decision='reject',reason='KiCad connectivity: dangling after branch cut')
                board.Delete(t)
    else:raise Exception('did not converge')
    for row,t,out in records.values():
        if row['decision']=='eligible':g['vias' if t.GetClass()=='PCB_VIA' else 'tracks'].append(out)
    for net,targets in sorted(byold.items()):
        if len(targets)>1:print(group,net,targets)
    print(group,'eligible by layer',C.Counter(t['layer'] for t in audit['copper'] if t['decision']=='eligible'))
    (X/(group+'.json')).write_text(json.dumps(audit,indent=1)+'\n')
    return g
def main():
    groups=[transfer(name) for name in ('bspd','relay')]
    (L/'relay_bspd.json').write_text(json.dumps({'groups':groups},indent=1)+'\n')
if __name__=='__main__':main()
