"""MakeHuman nose and muzzle targets. Input coordinates are lateral, vertical, anterior in dm."""
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from target_pack import build

def fade(t):
    t = min(1., max(0., t))
    return t*t*(3-2*t)

def weights(x, h, d):
    side = math.copysign(1, x)
    x = abs(x)

    def bell(u, radius):
        return math.exp(-.5*(u/radius)**2)

    # Fade out before the eyelids and the rear of the oral cavity.
    skin = fade((d-1.18)/.219) * fade((7.33-h)/.16)
    nose = skin * fade((d-1.365)/.145) * fade((.29-x)/.125)
    bridge = nose * fade((h-6.93)/.12) * bell(h-7.118,.125) * bell(x,.091)
    tip = nose * fade((d-1.576)/.093) * bell(h-6.95,.18) * bell(x,.097)
    lift = nose * bell(h-6.948,.144)
    wing = nose * bell(h-6.902,.064)*bell(x-.131,.053)
    # Blend both lips together at the seam, with the strongest effect above it.
    muzzle = skin * fade((h-6.37)/.22) * fade((7.24-h)/.32)
    pad = muzzle * fade((.52-x)/.27)
    fold_x = .187 + .63*(6.95-h)
    offset = x-fold_x
    fold = skin*bell(h-6.794,.123)*fade((x-.185)/.109)
    ridge = fold*(bell(offset-.060,.047)-.82*bell(offset+.008,.034))
    return {
        'Nose_bridge_breadth': (side*.036*bridge*fade(x/.074),0,-.018*bridge),
        'Nose_tip_projection': (0,0,.072*tip),
        'Nose_tip_lift': (0,.068*lift,0),
        'Nose_wing_flare': (side*.031*wing*fade(x/.09),.025*wing,.032*wing),
        'Muzzle_projection': (0,0,.077*pad),
        'Muzzle_width': (side*.061*pad*fade(x/.25),0,0),
        'Muzzle_side_fullness': (side*.029*pad*fade(x/.23),0,.069*pad*bell(x-.212,.136)),
        'Muzzle_cheek_fold': (side*.009*ridge,0,.051*ridge),
    }

if __name__ == '__main__':
    build(Path(sys.argv[1]), Path(__file__).resolve().parent, 'Muzzle', weights)
