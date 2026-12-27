"""Build five independent, bilateral MPFB targets from MakeHuman's standard base.obj."""
import math
import json
from pathlib import Path
import sys
import zipfile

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

def build(source, folder):
    points = [tuple(map(float, row.split()[1:4])) for row in source.read_text().splitlines() if row.startswith('v ')]
    if len(points)!=19158 or points[7459] != (.5527,6.5791,.7813):
        raise ValueError('Expected standard MPFB base.obj')
    files = {}
    for i,p in enumerate(points[:13380]):
        for name,vec in weights(*p).items():
            if max(map(abs,vec)) < .0001:
                continue
            files.setdefault(name,[]).append(str(i)+' '+' '.join(f'{t:.6f}' for t in vec))
    with zipfile.ZipFile(folder/'MakeOrc-Mandible.zip','w') as pack:
        metadata = {k: dict(type='target', category='MakeOrc', description=k.replace('_',' ')) for k in sorted(files)}
        pack.writestr(zipfile.ZipInfo('packs/makeorc_mandible.json'),json.dumps(metadata,indent=2))
        for name,rows in sorted(files.items()):
            info=zipfile.ZipInfo('targets/MakeOrc/'+name+'.target')
            pack.writestr(info, ('\n'.join(rows)+'\n').encode(), compress_type=zipfile.ZIP_DEFLATED)
            print(name,len(rows))

if __name__ == '__main__':
    build(Path(sys.argv[1]),Path(__file__).resolve().parent)
