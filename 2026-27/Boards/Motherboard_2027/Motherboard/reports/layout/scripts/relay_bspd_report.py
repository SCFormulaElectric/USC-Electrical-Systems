"""Run from Motherboard using KiCad's python3 after the final fill.
Checks the actual copper geometry and physical connectivity of these two blocks.
"""
from pathlib import Path
import json,collections as C,math,xml.etree.ElementTree as ET,hashlib
import pcbnew as k
L=Path('reports/layout')
X=L/'donor-checks'
pcb=Path('Motherboard.kicad_pcb')
board=k.LoadBoard(str(pcb))
f={t.GetReference():t for t in board.GetFootprints()}
def uid(a):return a.m_Uuid.AsString()
def xy(p):return tuple(round(x/1e6,6) for x in p)
def tr(t):
    if t.GetClass()=='PCB_VIA':
        return (t.GetNetname(),'through',xy(t.GetPosition()),xy(t.GetPosition()),t.GetFrontWidth()/1e6,t.GetDrillValue()/1e6)
    return (t.GetNetname(),t.GetLayerName(),xy(t.GetStart()),xy(t.GetEnd()),t.GetWidth()/1e6,0.)
out={'board':str(pcb),'sha256':hashlib.sha256(pcb.read_bytes()).hexdigest()}
tracks={uid(t):tr(t) for t in board.GetTracks()}
index=C.defaultdict(list)
for key,item in tracks.items():index[item[:2]].append(key)
used=set()
report=['# Relay and BSPD copper review','',
 'Measured in `Motherboard.kicad_pcb`. The JSON record includes the matching board hash, final item IDs, pad coordinates, and physical connectivity checks. Rerun `reports/layout/scripts/relay_bspd_report.py` with KiCad Python after the last fill.',
 '',
 'The source maps [bspd.json](bspd.json) and [relay.json](relay.json) retain all original via and track IDs, pad geometry, terminal mappings, local transforms, reasons for rejecting branches and graph adjacency. Coordinates in those files use the source reference frame until the listed transform. Intermediate cell DRC reports cover cropped subcircuits before the motherboard routing pass. The ten local-library warnings in the cropped BSPD fixture concern the nine probe pads and U9, since the crop has no local library table. The full project reports govern acceptance.',
 '',
 'Lengths below are millimetres of centerline. The through row counts vias. Eligibility requires a retained anchored branch in the isolated cell, checked with the destination lands and the project rules. Untouched and adjusted columns match copper geometry, destination net and layer in the integrated board. An endpoint change up to 0.011 mm or a width change counts as adjusted. Larger moves and splits lose credit. New column covers only additions in these cell scripts. Later routing belongs to the integrated board ledger. No zone area or via depth is counted.']
for g in json.load(open(L/'relay_bspd.json'))['groups']:
    name=g['name']
    source=json.load(open(X/(name+'.json')))
    offsets=C.Counter((round(xy(f[r].GetPosition())[0]-x,6),round(xy(f[r].GetPosition())[1]-y,6)) for r,(x,y,rot) in g['placements'].items())
    (dx,dy),_=offsets.most_common()[0]
    a={'translation_mm':[dx,dy],'placements':{},'copper':{},'totals':{}}
    out[name]=a
    for row in source['components']:
        if not row.get('target'): continue
        r=row['target']['reference']
        x,y,rot=g['placements'][r]
        actual=[*xy(f[r].GetPosition()),f[r].GetOrientationDegrees()]
        status=row['decision'] if math.dist([x+dx,y+dy,rot],actual)<.000002 else 'changed in integration'
        a['placements'][r]={'actual':actual,'status':status}
    tally=C.Counter(v['status'] for v in a['placements'].values())
    metrics=C.defaultdict(C.Counter)
    for item in source['copper']:
        l=item['layer'];amount=1 if l=='through' else item['length_mm'];metrics[l]['source']+=amount
        if item['decision']=='eligible':metrics[l]['eligible']+=amount
    for line in g['tracks']+g['vias']:
        if len(line)==6:
            n,x,y,w,d,h=line;l='through';u=x;v=y
        else:
            n,l,x,y,u,v,w,h=line;d=0.
        p,q=(x+dx,y+dy),(u+dx,v+dy)
        best=None
        for key in index[(n,l)]:
            if key in used:continue
            _,_,s,e,width,drill=tracks[key]
            error=min(max(math.dist(s,p),math.dist(e,q)),max(math.dist(s,q),math.dist(e,p)))
            if error>.011:continue
            test=(error+abs(width-w)+abs(drill-d),key)
            if best is None or test<best:best=test
        if not best:
            a['copper'][h]={'status':'replaced or deleted'}
            continue
        error,key=best;used.add(key)
        status='new' if h.startswith('new:') else ('untouched' if error<.0000005 else 'adjusted')
        a['copper'][h]={'status':status,'board_uuid':key,'geometry':tracks[key]}
        metrics[l][status]+=1 if l=='through' else math.dist(*tracks[key][2:4])
    a['totals']=metrics
    report.extend(['','## '+('Hardware BSPD' if name=='bspd' else 'Relay and reset guard'),'',
      f"The cell origin is ({dx:g}, {dy:g}) mm. The final placement contains {tally['transfer placement']} rigid donor positions, {tally['adjust placement for 0805 courtyard']} locally adjusted positions and {tally['new placement']} new positions. Another {tally['changed in integration']} moved after the cell was built.",
      '','| Layer | Source | Eligible | Untouched | Adjusted | New in cell |','|---|---:|---:|---:|---:|---:|'])
    for l in ('F.Cu','In2.Cu','B.Cu','through'):
        row=metrics[l]
        if row:report.append('| '+l+' | '+' | '.join(format(row[s],'.0f' if l=='through' else '.2f') for s in ('source','eligible','untouched','adjusted','new'))+' |')
    report+=['','The layout omits the standalone mounts and J1. The regulator feeds and comparator reference spine replace the old local fills. R9.1 takes LEM_5V through new routing, with the original 5V_REF spur removed. TP4 takes LEM_CH1. The destination uses R9 24 kΩ, R18 270 kΩ, R20 11.3 kΩ and R22 51.1 kΩ. The 1.75 V brake requirement, timing, offsets, common sensor failures and latch behavior require physical validation. Check R9.1 against J304.3 at loaded supply and verify the CH1 return against J304.4. Probe both channels independently.' if name=='bspd' else 'K6 → K5 → K4 → K7 becomes K106 → K105 → K104 → K107. The source pad drill records differ by 0.000001 mm at the relays. The destination library supplies each actual land and drill. The four local low-side drivers are Q101, Q109, Q110 and Q111, respectively. D101, D103, D106 and D110 clamp the coils. The bus diodes are D102, D104, D105 and D111. The reset guard replaces the donor controller. Q103.3 now feeds Q112.2, and only Q112.3 feeds the common pickup bus. R13 maps to R114 and R16 to R113 by the gate-drive and bleed paths. All sixteen mapped 0603 resistors use their live 0805 lands. R130 is placed separately near J301.34.']
# Query KiCad copper reachability for every signal on either sheet, including
# inter-sheet terminals and both LEM channels. Separate groups for open nets.
netlist=ET.parse(L/'baseline/base.xml')
sel=set(out['relay']['placements'])|set(out['bspd']['placements'])|{'J304','J102','R130','R132'}
c=board.GetConnectivity()
checks={}
for net in netlist.findall('nets/net'):
    n=net.get('name')
    if n in ('GND','/LV_12V','/+3.3V') or len(net)<2:continue
    if not (n.startswith('/SDC_') or any(q.get('ref') in sel for q in net)):continue
    pins={q.get('ref')+'.'+q.get('pin'):f[q.get('ref')].FindPadByNumber(q.get('pin')) for q in net}
    assert all(p and p.GetNetname()==n for p in pins.values()),n
    groups=[]
    todo=set(pins)
    while todo:
        ref=min(todo)
        attached={uid(q) for q in c.GetConnectedItems(pins[ref]) if q.GetClass()=='PAD'}
        group={ref}|{r for r in todo if uid(pins[r]) in attached}
        groups.append(sorted(group))
        todo-=group
    checks[n]=groups
out['reached_pad_groups']=checks
opens=sorted(n for n,v in checks.items() if len(v)>1)
report+=['','## Physical checks','',f'KiCad connectivity groups all baseline terminals together on {len(checks)-len(opens)} of {len(checks)} multi-pin nets touching either cell, J304, J102, R130, R132 or shutdown signals. The common GND, +3.3 V and LV_12V planes are evaluated in the integrated DRC. See [retention.json](retention.json) for exact pad groups.']
if opens:report+=['','Still open in this board revision — '+', '.join('**'+n+'**' for n in opens)+'.']
report+=['','Check the shutdown path from F409.2 through K106.4, K106.5 → K105.4, K105.5 → K104.4, K104.5 → K107.4, and K107.5 → J301.53. The three internal contact spans should preserve the donor geometry. Prove each interruption and pickup with traction isolated. Measure pickup and hold voltages, release from each fault, held reset, broken conductors, power loss, stuck inputs, firmware timing, and no automatic restart. Validate return paths and threshold drift with the motor loads switching.']
(X/'retention.json').write_text(json.dumps(out,indent=1)+'\n')
(X/'retention.md').write_text('\n'.join(report)+'\n')
print(out['sha256'],len(checks),'signal groups',opens)
