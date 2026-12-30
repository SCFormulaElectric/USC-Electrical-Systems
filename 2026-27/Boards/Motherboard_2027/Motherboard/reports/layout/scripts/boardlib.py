from pathlib import Path
import pcbnew as p, json,math,os,sys,collections,re
L=Path('reports/layout')
C=L/'checkpoints'
pcb='Motherboard.kicad_pcb'
W,H=274,166
mm=lambda d:round(d*1e6)
def vec(x,y):return p.VECTOR2I(mm(x),mm(y))
def xy(q):return (q.x/1e6,q.y/1e6)
def uid(q):return q.m_Uuid.AsString()
def layer(name):return {'F.Cu':0,'B.Cu':2,'In1.Cu':4,'In2.Cu':6}[name]
def track(b,net,l,x,y,u,v,w):
 t=p.PCB_TRACK(b);t.SetLayer(layer(l));t.SetStart(vec(x,y));t.SetEnd(vec(u,v));t.SetWidth(mm(w));t.SetNet(b.FindNet(net));b.Add(t);return t
def via(b,net,x,y,d=.6,h=.3):
 t=p.PCB_VIA(b);t.SetLayerPair(0,2);t.SetPosition(vec(x,y));t.SetWidth(mm(d));t.SetDrill(mm(h));t.SetNet(b.FindNet(net));b.Add(t);return t
def zone(b,net,l,pr,pts,gap=.25):
 z=p.ZONE(b);z.SetLayer(layer(l));z.SetNet(b.FindNet(net));z.SetAssignedPriority(pr);z.SetLocalClearance(mm(gap));z.SetMinThickness(mm(.2));z.SetPadConnection(p.ZONE_CONNECTION_FULL)
 z.Outline().NewOutline()
 for x,y in pts:z.Outline().Append(mm(x),mm(y))
 b.Add(z)
 return z
def save(b,out=pcb):
 p.SaveBoard(str(out),b)
