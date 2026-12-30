"""Tabulate power_dc.py results. Run from the KiCad project root."""
from pathlib import Path
from collections import OrderedDict
import csv,math
L=Path('reports/layout')
def read(name):
    out=OrderedDict()
    with (L/name).open() as file:
        for row in csv.DictReader(file):
            key=(row['Source'],row['Sink'])
            if key not in out:
                out[key]=float(row['R_mOhm_at_85C']) if row['R_mOhm_at_85C']!='unresolved' else math.nan
    return out
r=read('power-dc.csv')
heavy=read('power-dc-70um.csv')
fine=read('power-dc-fine.csv')
assert list(r)==list(heavy) and len(fine)==8 and len(r)==33
q=list(r.values())
z=list(heavy.values())
rows=[]
def add(line=''):
    rows.append(line)
def values(units,inds,currents):
    a=sum(q[i] for i in inds)
    b=sum(z[i] for i in inds)
    if math.isnan(a) or math.isnan(b):
        add(f'| {units} | unresolved | — | — | — | — |')
        return
    for i,amp in enumerate(currents):
        add(f'| {units if i==0 else " "} | {amp:g} | {a:.3f} | {a*amp:.1f} | {a*amp**2:.1f} | {b*amp:.1f} |')
add('# Copper voltage drop and dissipation')
add()
add('Read with the [power review](power-review.md). The rows isolate each test load. They exclude contact, fuse, switch, shunt and harness resistances. Current points are sensitivity tests. A 70 µm result keeps the same geometry and via plating to isolate the copper effect.')
add()
failed=[a+' to '+b for (a,b),v in r.items() if math.isnan(v)]
if failed:
    add('**Unresolved raster paths** — '+' · '.join(failed)+'. Check the KiCad connectivity report before interpreting them.')
    add()
add('| Copper leg at 85 °C | A | 35 µm mΩ | 35 µm mV | 35 µm mW | 70 µm mV |')
add('|---|---:|---:|---:|---:|---:|')
values('J303.1 → F400 → Q401 → R401.1',range(3),[8,12,15,25])
values('R401.2 → F430 → U403 → J303.3 plus J303.4 → .2',range(3,7),[5,6,8,10,20])
values('J303.5 → J303.6', [7],[6,7,15,25])
values('R401.2 → F404 → J301.20', [12,20],[2,4,5])
values('R401.2 → F406 → J301.42', [13,21],[1,2,3])
values('R401.2 → F407 → J301.51', [14,22],[1,2,3])
values('R401.2 → F410 → F401 → J301.1', [9,15,23],[.1,.2])
values('R401.2 → F411 → F402 → J301.4', [8,16,24],[.1,.2])
values('R401.2 → F411 → F403 → J301.18', [8,17,25],[.75,1.5])
values('R401.2 → F411 → F405 → J301.25', [8,18,26],[2.5,5])
values('R401.2 → F412 → F408 → J301.58 and .59', [10,19,27],[2.25,4.5])
values('R401.2 → F409 → K106 → K105 → K104 → K107 → J301.53', [11,28,29,30,31,32],[1,2,3.9])
add()
main=sum(q[:3]);fan=sum(q[3:7]);pump=q[7]
add('## Simultaneous sensitivity case')
add()
add(f'With 12 A through F400, including 8 A for the fan, and 7 A on the separate pump branch, main copper loses {main*12**2:.0f} mW, the local fan loop loses {fan*8**2:.0f} mW and the pump pass-through loses {pump*7**2:.0f} mW. The local copper contribution to fan drop is about {12*main+8*fan:.1f} mV. The other 4 A of main load is undefined after the shunt. Downstream current sharing in the LV plane, off-board returns, supply impedance and contact heating require a loaded-board test.')
add()
add('## Mesh cross-check')
add()
add('| Source | Sink | 100 µm grid mΩ | 50 µm grid mΩ | Change |')
add('|---|---|---:|---:|---:|')
for k,v in fine.items():
    add(f'| {k[0]} | {k[1]} | {r[k]:.4f} | {v:.4f} | {100*(v/r[k]-1):+.2f}% |')
add()
add('Raster discretization can change the apparent width of a narrow diagonal. The grid comparison covers only the eight main, cooling and pump pair solves. Keep added uncertainty for fine auxiliary tracks. See [all pair results](power-dc.csv), [fine grid](power-dc-fine.csv), [70 µm sensitivity](power-dc-70um.csv) and [all segment lengths by width](power-dc-tracks.csv).')
(L/'power-results.md').write_text('\n'.join(rows)+'\n')
print('Power pair solves',len(r),'unresolved',len(failed))
