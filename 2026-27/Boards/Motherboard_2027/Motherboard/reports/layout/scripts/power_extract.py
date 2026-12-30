"""KiCad Python helper. Collect terminal locations from a PCB for the DC estimate."""
import sys,json,pcbnew as p
from pathlib import Path
b=p.LoadBoard(sys.argv[1])
def pt(obj): return [round(obj.x/1e6,6),round(obj.y/1e6,6)]
d={'width':float(sys.argv[3]),'height':float(sys.argv[4]),'pads':[],'vias':[],'tracks':[]}
x0,y0=(float(i) for i in sys.argv[5:7])
def at(obj):
    x,y=pt(obj.GetPosition())
    return round(x-x0,6),round(y-y0,6)
for f in b.GetFootprints():
    for a in f.Pads():
        if not a.GetNumber(): continue
        d['pads'].append([a.GetNetname(),f.GetReference()+'.'+a.GetNumber(),*at(a),*pt(a.GetBoundingBox().GetSize()),a.GetDrillSize().x/1e6])
for t in b.GetTracks():
    if t.GetClass()=='PCB_VIA':
        d['vias'].append([t.GetNetname(),*at(t),t.GetDrillValue()/1e6])
    elif t.GetClass()=='PCB_TRACK':
        d['tracks'].append([t.GetNetname(),t.GetLayerName(),round(t.GetWidth()/1e6,6),round(t.GetLength()/1e6,6)])
Path(sys.argv[2]).write_text(json.dumps(d))
