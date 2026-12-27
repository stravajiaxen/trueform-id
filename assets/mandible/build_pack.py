"""Build five independent, bilateral MPFB targets from MakeHuman's standard base.obj."""
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from target_pack import build

def fade(t):
    t = min(1., max(0., t))
    return t*t*(3-2*t)

def weights(x, h, d):
    # MakeHuman coordinates in decimeters, h vertical and d anterior.
    # Weight follows the oblique line from gonion toward the chin.
    side = math.copysign(1, x)
    x = abs(x)
    bottom = 6.565 - .31*(d-.77)
    v = h - bottom
    gate = fade((x-.18)/.216)*fade((h-6.03)/.32)*fade((6.81-h)/.1)
    gate *= fade((d-.33)/.295)*fade((1.235-d)/.22)
    def bump(center, depth, level, height):
        return gate*math.exp(-.5*(((d-center)/depth)**2+((v-level)/height)**2))
    corner = bump(.786,.132,.023,.098)
    line = bump(.863,.174,.005,.081)
    muscle = bump(.79,.131,.136,.088)*fade((x-.42)/.12)
    under = bump(.797,.15,-.102,.065)
    return {
        'Mandible_rear_reach': (0,0,-.119*bump(.774,.185,.038,.146)),
        'Mandible_angle_width': (side*.113*(.72*corner+.28*line),0,0),
        'Mandible_angle_drop': (0,-.071*bump(.803,.145,-.008,.147),0),
        'Masseter_fullness': (side*.110*muscle,0,.019*muscle),
        'Mandible_lower_edge': (side*(.030*line-.046*under),0,0),
    }

if __name__ == '__main__':
    build(Path(sys.argv[1]), Path(__file__).resolve().parent, 'Mandible', weights)
