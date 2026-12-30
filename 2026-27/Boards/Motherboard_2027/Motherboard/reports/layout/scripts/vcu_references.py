"""Read-only continuity sampling for the saved, filled motherboard. Run with KiCad's Python."""
from collections import defaultdict,Counter
from pathlib import Path
import math,csv,hashlib,sys
import pcbnew as k
file=Path(sys.argv[1] if len(sys.argv)>1 else 'Motherboard.kicad_pcb')
board=k.LoadBoard(str(file))
digest=hashlib.sha256(file.read_bytes()).hexdigest()
out=Path(__file__).resolve().parents[1]
nets=set(('/USB_DP /USB_DM /SWCLK /SWDIO /CAN1_L /CAN1_H /CAN2_H /CAN2_L /VCU/C2L_PHY /VCU/C2H_PHY '
 '/VCU/HSE_IN /VCU/HSE_OUT /VCU/IMU_CS /VCU/IMU_SCK /VCU/IMU_MISO /VCU/IMU_MOSI /PM_SDA /PM_SCL '
 '/VCU/CAN1_TX /VCU/CAN1_RX /VCU/CAN2_TX /VCU/CAN2_RX /VCU/FB3 /VCU/FB5 /VCU/LOGIC_FB '
 '/VCU/LOGIC_SW /VCU/SW3 /VCU/SW5 LEM_CH1 LEM_CH2 BRAKE_RAW I_SENSE REF_HALF TIMER /VCU/BSPD_BRAKE /VCU/BSPD_CURRENT Net-(R282-Pad2) Net-(R285-Pad2) High_Current Hard_Brake /BUZZER_EN').split())
inner={k.F_Cu:k.In1_Cu,k.B_Cu:k.In2_Cu}
zones={l:[z for z in board.Zones() if z.IsOnLayer(l) and z.IsFilled()] for l in inner.values()}
assert all(zones.values()),'Refill zones and save before screening'
rows=defaultdict(Counter)
missing=[]
for t in board.GetTracks():
    n=t.GetNetname()
    if n not in nets and not n.endswith('_ADC'):continue
    if isinstance(t,k.PCB_VIA):
        rows[(n,'via','through')]['count']+=1
        continue
    l=t.GetLayer()
    ref=inner.get(l)
    r=rows[(n,t.GetLayerName(),board.GetLayerName(ref) if ref else 'outside screen')]
    r['count']+=1
    length=k.ToMM(t.GetLength())
    r['total']+=length
    if not ref:continue
    start=t.GetStart()
    end=t.GetEnd()
    steps=max(1,math.ceil(length/.1))
    uncovered=[]
    for i in range(steps):
        ratio=(i+.5)/steps
        pos=k.VECTOR2I(round(start.x+(end.x-start.x)*ratio),round(start.y+(end.y-start.y)*ratio))
        nets_at=[z.GetNetname() for z in zones[ref] if z.HitTestFilledArea(ref,pos)]
        r[nets_at[0] if nets_at else 'gap']+=length/steps
        if not nets_at:uncovered.append(k.ToMM(pos))
    if uncovered:
        a,b=uncovered[0],uncovered[-1]
        missing.append([n,t.GetLayerName(),board.GetLayerName(ref),len(uncovered)*length/steps,*a,*b,t.m_Uuid.AsString()])
with (out/'vcu-return-check.csv').open('w',newline='') as fh:
    writer=csv.writer(fh)
    metrics=['count','total','GND','/+3.3V','/LV_12V','gap']
    writer.writerow(['net','signal','adjacent','items','length_mm','GND_mm','3V3_mm','LV12_mm','no_zone_mm','board_sha256'])
    for k0,v in sorted(rows.items()):
        writer.writerow([*k0,*[round(v[m],4) for m in metrics],digest])
with (out/'vcu-return-gaps.csv').open('w',newline='') as fh:
    writer=csv.writer(fh)
    writer.writerow(['net','signal','adjacent','uncovered_mm','first_x_mm','first_y_mm','last_x_mm','last_y_mm','segment_id'])
    writer.writerows(sorted(missing))
print('Saved reference audit for',digest)
from vcu_report import review
review(board,digest,out,rows)
