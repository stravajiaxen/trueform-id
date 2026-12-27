"""MakeHuman brow targets. Input coordinates are lateral, vertical, anterior in dm."""
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from target_pack import build

def fade(t):
    t = min(1., max(0., t))
    return t*t*(3-2*t)

def weights(x, h, d):
    sign = math.copysign(1, x)
    x = abs(x)
    # Follow the brow rows on the neutral mesh as they curve around the temple.
    arc = 7.518 - .46 * max(0, x-.26)**1.6
    v = h - arc
    skin = fade((d - 1.422 + .84*x*x)/.072) * fade((.62-x)/.23)
    gate = skin * fade((v+.104)/.082) * fade((.32-v)/.16)
    def bell(u, radius):
        return math.exp(-.5*(u/radius)**2)
    crest = gate * bell(v+.01,.045)
    shelf = crest * (.46+.54*bell(x-.33,.21))
    outer = gate * bell(x-.415,.128) * bell(v,.11)
    inner = gate * bell(x-.124,.141) * bell(v,.086)
    # Raise paired glabellar columns and recess the groove between them.
    columns = bell(x-.072,.043) - .87*bell(x,.027) - .46*bell(x-.161,.045)
    furrow = gate * bell(v-.077,.089) * columns
    return {
        'Brow_ridge_projection': (.024*sign*x*shelf, 0, .110*shelf),
        'Brow_upper_fullness': (0, 0, .084*gate*bell(v-.080,.073)*bell(x-.22,.21)),
        'Brow_outer_sweep': (sign*.026*outer, .071*outer, .008*outer),
        'Brow_inner_press': (-sign*.016*inner*fade(x/.12), -.043*inner, .023*inner),
        'Brow_center_furrow': (0, 0, .106*furrow),
    }

if __name__ == '__main__':
    build(Path(sys.argv[1]), Path(__file__).resolve().parent, 'Brow', weights)
