"""Bilateral targets for standard MakeHuman topology. Coordinates in decimeters."""
from pathlib import Path
import math
import sys


sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from target_pack import build


def fade(x):
    x = min(1,max(0,x))
    return x*x*(3-2*x)


def ramp(t):
    return min(1,max(0,t))


def weights(x,h,d):
    ear = ramp((abs(x)-.36)/.49)*ramp((h-6.83)/.48)*ramp((7.78-h)/.39)
    ear *= ramp((.76-d)/.25)*ramp((.57-abs(d-.42))/.2)
    side = math.copysign(1,x)
    x = abs(x)
    # Progressively lengthen the symphysis, keeping the rear jaw and throat free.
    front = fade((d-1.02)/.31)*fade((.64-x)/.39)
    drop = front*fade((6.485-h)/.34)*fade((h-5.42)/.62)
    cap = drop*fade((d-1.03)/.37)
    mouth = fade((d-1.29)/.16)*fade((.37-x)/.15)
    def bell(y,r):
        return math.exp(-.5*(y/r)**2)
    upper = mouth*bell(h-6.677,.048)
    lower = mouth*bell(h-6.555,.046)
    band = mouth*bell(h-6.615,.112)
    seal = mouth*fade((.23-x)/.13)*bell(h-6.619,.052)
    return {
        "Chin_length": (0,-.51*drop,.055*drop),
        "Chin_forward": (0,0,.12*cap),
        "Chin_taper": (-side*.05*drop*fade(x/.30),0,0),
        "Helix_sweep": (0,0,-.315*ear),
        "Helix_inset": (-side*.035*ear,0,0),
        "Helix_lower": (0,-.087*ear,0),
        "Lip_upper_roll": (0,.012*upper,.052*upper),
        "Lip_lower_roll": (0,-.016*lower,.043*lower),
        "Lip_seam_compression": (0,-.39*(h-6.619)*seal,0),
        "Lip_corner_lift": (0,.048*band*fade(x/.224),0),
        "Lip_span": (side*.029*band*fade(x/.23),0,0)
    }


if __name__=="__main__":
    source = Path(sys.argv[1])

    build(source,Path(__file__).parent,"LowerFace",weights)
