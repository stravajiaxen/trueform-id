"""Symmetric orbital soft tissue on the standard MakeHuman skin in dm."""
import math
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from target_pack import build


def fade(t):
    t=min(1.,max(0.,t))
    return t*t*(3-2*t)


def bell(t,r):
    return math.exp(-.5*(t/r)**2)


def weights(x,h,d):
    side=math.copysign(1,x)
    x=abs(x)
    # Compensate for the recession of the outer orbit around the head.
    face=fade((d+.86*x*x-1.385)/.072)*fade((.68-x)/.18)
    lid=face*fade((x-.14)/.09)*fade((.49-x)/.1)
    arc=7.334-.63*(x-.31)**2
    upper=lid*bell(h-arc,.050)*fade((h-7.278)/.048)
    roll=lid*bell(h-7.216,.034)
    tilt=face*bell(x-.443,.077)*bell(h-7.286,.085)
    brow=face*fade((7.84-h)/.12)*fade((h-7.408)/.096)
    # Two raised edges separated by a recessed groove.
    g=x-.078-.24*(h-7.54)
    pinch=brow*bell(h-7.59,.115)*(bell(g+.045,.032)-bell(g,.020)+.64*bell(g-.048,.038))
    crease=h-7.555-.26*(x-.28)
    arch=brow*bell(x-.335,.146)*(bell(crease+.052,.05)-.85*bell(crease,.024))
    tail=h-7.27+.29*(x-.45)
    lines=face*fade((x-.426)/.073)*bell(x-.523,.08)
    lines*=bell(tail-.027,.024)-.82*bell(tail,.016)
    cheek=face*fade((x-.145)/.17)*fade((7.185-h)/.113)*fade((h-6.8)/.17)
    ledge=cheek*bell(h-7.066-.19*(x-.32),.082)*bell(x-.44,.155)
    trough=cheek*bell(x-.341,.109)*bell(h-7.147-.55*(x-.31)**2,.027)
    hollow=cheek*bell(x-.478,.112)*bell(h-6.914,.086)
    return {
        "Lid_upper_reveal":(0,.016*upper,.009*upper),
        "Lid_lower_roll":(0,.006*roll,.027*roll),
        "Lid_outer_tilt":(0,.020*tilt,.006*tilt),
        "Crease_glabella":(0,0,.041*pinch),
        "Crease_brow_arc":(0,0,.043*arch),
        "Crease_outer_eye":(0,0,.022*lines),
        "Malar_crest":(side*.032*ledge,.019*ledge,.051*ledge),
        "Malar_tear_trough":(0,0,-.029*trough),
        "Malar_hollow":(-side*.021*hollow,0,-.06*hollow)
    }


if __name__=="__main__":
    build(Path(sys.argv[1]),Path(__file__).resolve().parent,"Orbit",weights)
