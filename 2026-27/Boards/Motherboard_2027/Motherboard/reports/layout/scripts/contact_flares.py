"""Apply once after routing, before final refill. Preserve original contact tracks."""
from boardlib import *
def contact_flares(b):
    # Conforming two-sided pours along the three series contact connections.
    # Adjacent contact nodes leave a 0.70 mm slot down the middle of each transfer.
    for i,(net,ystart,yend) in enumerate([
        ('Net-(K105-Pad4)',12.40,26.44),
        ('Net-(K104-Pad4)',26.44,40.55),
        ('Net-(K104-Pad5)',40.55,54.63),
    ]):
        pts=[(180.6,ystart-1.8),(185.2,ystart-1.8),(185.2,ystart+1.1),
             (190.4,ystart+6.3),(190.4,yend+1.8),(185.9,yend+1.8),
             (185.9,yend-1.1),(180.6,yend-6.4)]
        for face in ['F.Cu','B.Cu']:
            zone(b,net,face,34+i,pts,.23)
if __name__=='__main__':
    b=p.LoadBoard(pcb)
    contact_flares(b)
    save(b)
